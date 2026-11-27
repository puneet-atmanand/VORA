import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from models.schemas import ShareLinkResponse
from database.mongodb_client import reports_col, share_links_col
from utils.jwt_utils import decode_token
from config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["share"])
security = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Unauthorized")
    return payload


@router.post("/reports/{report_id}/share", response_model=ShareLinkResponse)
async def create_share_link(report_id: str, current_user: dict = Depends(get_current_user)):
    """Generate a public shareable link for a report."""
    try:
        rep_col = reports_col()
        sl_col = share_links_col()

        # Verify ownership
        report = await rep_col.find_one({"id": report_id, "user_id": current_user["sub"]}, {"id": 1})
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")

        # Return existing share link if present
        existing = await sl_col.find_one({"report_id": report_id})
        if existing:
            return ShareLinkResponse(
                slug=existing["slug"],
                share_url=f"{settings.frontend_url}/share/{existing['slug']}"
            )

        # Create new share link
        slug = uuid.uuid4().hex[:10]
        now = datetime.utcnow().isoformat()

        await sl_col.insert_one({
            "_id": slug,
            "slug": slug,
            "report_id": report_id,
            "user_id": current_user["sub"],
            "is_public": True,
            "view_count": 0,
            "created_at": now,
        })

        return ShareLinkResponse(
            slug=slug,
            share_url=f"{settings.frontend_url}/share/{slug}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Share link error: {e}")
        raise HTTPException(status_code=500, detail="Failed to create share link")


@router.get("/share/{slug}")
async def get_shared_report(slug: str):
    """Public endpoint to get a shared report by slug."""
    try:
        sl_col = share_links_col()
        rep_col = reports_col()

        # Get share link
        link = await sl_col.find_one({"slug": slug, "is_public": True})
        if not link:
            raise HTTPException(status_code=404, detail="Share link not found or expired")

        report_id = link["report_id"]

        # Increment view count
        await sl_col.update_one({"slug": slug}, {"$inc": {"view_count": 1}})

        # Get report
        row = await rep_col.find_one({"id": report_id})
        if not row:
            raise HTTPException(status_code=404, detail="Report not found")

        # Remove MongoDB internal fields before returning
        row.pop("_id", None)
        return row

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get shared report error: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch shared report")
