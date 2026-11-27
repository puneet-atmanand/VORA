from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from api.auth import get_current_user
from database.mongodb_client import users_col, projects_col, reports_col

router = APIRouter(prefix="/api/admin", tags=["admin"])

async def get_admin_user(current_user: dict = Depends(get_current_user)) -> dict:
    """Dependency to check if the current user has is_admin=True."""
    user = await users_col().find_one({"_id": current_user["user_id"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not user.get("is_admin", False):
        raise HTTPException(status_code=403, detail="Forbidden. Administrative access required.")
    
    return user


@router.get("/stats", response_model=Dict[str, Any])
async def get_platform_stats(admin_user: dict = Depends(get_admin_user)):
    """Fetch high-level platform statistics for the dashboard."""
    total_users = await users_col().count_documents({})
    total_projects = await projects_col().count_documents({})
    total_reports = await reports_col().count_documents({})
    
    return {
        "total_users": total_users,
        "total_projects": total_projects,
        "total_reports": total_reports,
    }


@router.get("/users", response_model=List[Dict[str, Any]])
async def get_all_users(admin_user: dict = Depends(get_admin_user)):
    """Fetch all users on the platform."""
    cursor = users_col().find({}).sort("created_at", -1).limit(50)
    users = []
    async for u in cursor:
        users.append({
            "id": u["_id"],
            "email": u.get("email"),
            "name": u.get("name"),
            "is_admin": u.get("is_admin", False),
            "created_at": u.get("created_at")
        })
    return users


@router.get("/recent-reports", response_model=List[Dict[str, Any]])
async def get_recent_reports(admin_user: dict = Depends(get_admin_user)):
    """Fetch the most recent validation reports generated across the platform."""
    cursor = reports_col().find({}).sort("created_at", -1).limit(20)
    reports = []
    async for r in cursor:
        reports.append({
            "id": r["_id"],
            "startup_name": r.get("startup_name", "Unknown"),
            "industry": r.get("industry", "Unknown"),
            "overall_score": r.get("overall_score", 0),
            "verdict": r.get("verdict", "Unknown"),
            "created_at": r.get("created_at")
        })
    return reports
