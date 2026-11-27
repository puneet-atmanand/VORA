from fastapi import APIRouter, HTTPException, Depends, Header
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from datetime import datetime, timedelta
import uuid
import httpx
import urllib.parse
import secrets

from pydantic import BaseModel
from models.schemas import (
    RegisterRequest, LoginRequest, TokenResponse, UserProfile,
    ForgotPasswordRequest, ResetPasswordRequest
)
from utils.jwt_utils import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from database.mongodb_client import users_col, auth_codes_col
from utils.email import send_welcome_email, send_password_reset_email
from config import settings
import logging
import asyncio
import hashlib

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])
security = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    token = credentials.credentials
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload


@router.post("/register", response_model=TokenResponse)
async def register(data: RegisterRequest):
    try:
        col = users_col()

        # Check if user already exists
        existing = await col.find_one({"email": data.email})
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        # Hash password and create user document
        hashed = hash_password(data.password)
        user_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()

        user_doc = {
            "_id": user_id,
            "id": user_id,
            "email": data.email,
            "name": data.name,
            "password_hash": hashed,
            "provider": "email",
            "avatar_url": None,
            "created_at": now,
        }

        await col.insert_one(user_doc)

        # Fire-and-forget welcome email
        asyncio.create_task(send_welcome_email(
            to_email=data.email,
            user_name=data.name,
        ))

        token_data = {"sub": user_id, "email": data.email}
        return TokenResponse(
            access_token=create_access_token(token_data),
            refresh_token=create_refresh_token(token_data),
            user={"id": user_id, "email": data.email, "name": data.name}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Register error: {e}")
        raise HTTPException(status_code=500, detail="Registration failed")


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    try:
        col = users_col()

        user = await col.find_one({"email": data.email})
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if not await verify_password(data.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        token_data = {"sub": user["id"], "email": data.email}
        return TokenResponse(
            access_token=create_access_token(token_data),
            refresh_token=create_refresh_token(token_data),
            user={"id": user["id"], "email": data.email, "name": user.get("name", "")}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {type(e).__name__}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Login error: {type(e).__name__}: {str(e)}")


@router.get("/me", response_model=UserProfile)
async def get_me(current_user: dict = Depends(get_current_user)):
    try:
        col = users_col()
        user = await col.find_one({"id": current_user["sub"]})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return UserProfile(
            id=user["id"],
            email=user["email"],
            name=user.get("name"),
            avatar_url=user.get("avatar_url"),
            created_at=user.get("created_at"),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get me error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user profile")


@router.post("/refresh")
async def refresh_token(authorization: str = Header(...)):
    token = authorization.replace("Bearer ", "")
    payload = decode_token(token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    token_data = {"sub": payload["sub"], "email": payload["email"]}
    return {
        "access_token": create_access_token(token_data),
        "token_type": "bearer"
    }


@router.get("/usage")
async def get_usage(current_user: dict = Depends(get_current_user)):
    try:
        from database.mongodb_client import reports_col
        import calendar
        
        col = reports_col()
        now = datetime.utcnow()
        start_of_month = datetime(now.year, now.month, 1).isoformat()
        
        count = await col.count_documents({
            "user_id": current_user["sub"],
            "created_at": {"$gte": start_of_month}
        })
        
        return {
            "used": count,
            "limit": 10,
            "current_month": now.strftime("%B %Y")
        }
    except Exception as e:
        logger.error(f"Usage error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch usage")


@router.get("/stats")
async def get_stats(current_user: dict = Depends(get_current_user)):
    try:
        from database.mongodb_client import users_col, reports_col
        
        ucol = users_col()
        rcol = reports_col()
        
        user_id = current_user["sub"]
        user = await ucol.find_one({"id": user_id})
        created_at = user.get("created_at") if user else None
        
        reports_count = await rcol.count_documents({"user_id": user_id})
        starred_count = await rcol.count_documents({"user_id": user_id, "is_starred": True})
        
        return {
            "created_at": created_at,
            "reports_generated": reports_count,
            "starred_reports": starred_count
        }
    except Exception as e:
        logger.error(f"Stats error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch stats")


# ─── Google OAuth ─────────────────────────────────────────────────────────────

GOOGLE_AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO  = "https://www.googleapis.com/oauth2/v3/userinfo"


@router.get("/google")
async def google_login():
    """Return the Google OAuth authorization URL for the frontend to redirect to."""
    if not settings.google_client_id:
        raise HTTPException(status_code=500, detail="Google OAuth not configured (missing GOOGLE_CLIENT_ID)")

    params = {
        "client_id":     settings.google_client_id,
        "redirect_uri":  f"{settings.backend_url}/api/auth/google/callback",
        "response_type": "code",
        "scope":         "openid email profile",
        "access_type":   "offline",
        "prompt":        "select_account",
    }
    url = GOOGLE_AUTH_URL + "?" + urllib.parse.urlencode(params)
    return {"url": url}


@router.get("/google/callback")
async def google_callback(code: str = None, error: str = None):
    """Google redirects here with ?code=. Exchange it for user info, upsert user, issue VORA JWT."""
    frontend = settings.frontend_url

    if error or not code:
        return RedirectResponse(f"{frontend}/auth/login?error=google_denied")

    # 1. Exchange auth code for tokens
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            token_res = await client.post(GOOGLE_TOKEN_URL, data={
                "code":          code,
                "client_id":     settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri":  f"{settings.backend_url}/api/auth/google/callback",
                "grant_type":    "authorization_code",
            })
            token_res.raise_for_status()
            tokens = token_res.json()

            # 2. Fetch user profile from Google
            user_res = await client.get(
                GOOGLE_USERINFO,
                headers={"Authorization": f"Bearer {tokens['access_token']}"}
            )
            user_res.raise_for_status()
            guser = user_res.json()
    except Exception as e:
        logger.error(f"[Google OAuth] Token exchange failed: {e}")
        return RedirectResponse(f"{frontend}/auth/login?error=google_failed")

    email      = guser.get("email", "")
    name       = guser.get("name", email.split("@")[0])
    avatar_url = guser.get("picture", "")
    google_id  = guser.get("sub", "")

    if not email:
        return RedirectResponse(f"{frontend}/auth/login?error=no_email")

    # 3. Upsert user in MongoDB
    try:
        col = users_col()
        existing = await col.find_one({"email": email})

        if existing:
            # Link existing email account to Google, or just update avatar
            user_id = existing["id"]
            await col.update_one(
                {"id": user_id},
                {"$set": {"provider": "google", "google_id": google_id, "avatar_url": avatar_url}}
            )
        else:
            # Create new Google user (no password)
            user_id = str(uuid.uuid4())
            now     = datetime.utcnow().isoformat()
            await col.insert_one({
                "_id":           user_id,
                "id":            user_id,
                "email":         email,
                "name":          name,
                "password_hash": None,
                "provider":      "google",
                "google_id":     google_id,
                "avatar_url":    avatar_url,
                "created_at":    now,
            })
    except Exception as e:
        logger.error(f"[Google OAuth] DB upsert failed: {e}")
        return RedirectResponse(f"{frontend}/auth/login?error=db_error")

    # 4. Generate a short-lived authorization code
    auth_code = secrets.token_urlsafe(32)
    code_hash = hashlib.sha256(auth_code.encode()).hexdigest()
    expires_at = datetime.utcnow() + timedelta(seconds=30)
    
    await auth_codes_col().insert_one({
        "code_hash": code_hash,
        "user_id": user_id,
        "email": email,
        "expires_at": expires_at
    })

    params = urllib.parse.urlencode({
        "code": auth_code
    })
    return RedirectResponse(f"{frontend}/auth/callback#{params}")

class ExchangeRequest(BaseModel):
    code: str

@router.post("/exchange", response_model=TokenResponse)
async def exchange_code(req: ExchangeRequest):
    code_hash = hashlib.sha256(req.code.encode()).hexdigest()
    now = datetime.utcnow()
    
    col = auth_codes_col()
    
    # Atomically find and delete to prevent replay attacks
    doc = await col.find_one_and_delete({
        "code_hash": code_hash,
        "expires_at": {"$gt": now}
    })
    
    if not doc:
        raise HTTPException(status_code=401, detail="Invalid, expired, or already used authorization code")
        
    user_col = users_col()
    user = await user_col.find_one({"id": doc["user_id"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    token_data = {"sub": user["id"], "email": user["email"]}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        user={"id": user["id"], "email": user["email"], "name": user.get("name", "")}
    )



# ==========================================
# PASSWORD RESET FLOW
# ==========================================

@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest):
    try:
        col = users_col()
        user = await col.find_one({"email": str(req.email).lower()})
        if not user:
            # Don't reveal if user exists or not
            return {"message": "If an account exists, a reset link has been sent."}

        # Generate token (32 bytes url-safe base64)
        reset_token = secrets.token_urlsafe(32)
        # Expiry 15 minutes from now
        expiry = datetime.utcnow() + timedelta(minutes=15)
        
        # Store token in DB
        await col.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_token": reset_token, "reset_token_expiry": expiry}}
        )

        # Dispatch email
        FRONTEND_URL = settings.frontend_url if hasattr(settings, "frontend_url") else "http://localhost:3000"
        reset_link = f"{FRONTEND_URL}/auth/reset?token={reset_token}"
        
        asyncio.create_task(send_password_reset_email(user["email"], reset_link))
        
        return {"message": "If an account exists, a reset link has been sent."}
    except Exception as e:
        import traceback
        trace = traceback.format_exc()
        logger.error(trace)
        raise HTTPException(status_code=500, detail=trace)


@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest):
    """
    Validate the token and update the user's password.
    """
    col = users_col()
    user = await col.find_one({"reset_token": req.token})
    if not user:
        raise HTTPException(status_code=400, detail="Invalid reset token.")
    
    # Check expiry
    expiry = user.get("reset_token_expiry")
    if not expiry or datetime.utcnow() > expiry:
        # Clear token if expired
        await col.update_one({"_id": user["_id"]}, {"$unset": {"reset_token": "", "reset_token_expiry": ""}})
        raise HTTPException(status_code=400, detail="Reset token has expired. Please request a new one.")
    
    # Hash new password
    hashed_pw = hash_password(req.new_password)
    
    # Update DB and clear tokens
    await col.update_one(
        {"_id": user["_id"]},
        {
            "$set": {"password_hash": hashed_pw},
            "$unset": {"reset_token": "", "reset_token_expiry": ""}
        }
    )
    
    return {"message": "Password successfully reset."}

