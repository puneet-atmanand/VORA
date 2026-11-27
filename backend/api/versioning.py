"""
Report Versioning — GET /api/startups/{name}/history

Returns all report versions for a given startup_name owned by the current user,
sorted oldest → newest so the frontend can render a score trend line.
"""
import logging
from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List
from pydantic import BaseModel

from database.mongodb_client import reports_col
from utils.jwt_utils import decode_token

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["versioning"])
security = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Unauthorized")
    return payload


class VersionHistoryItem(BaseModel):
    id: str
    startup_name: str
    overall_score: int
    verdict: str
    created_at: str
    version: int  # 1-based index (oldest = 1)


@router.get("/startups/{startup_name}/history", response_model=List[VersionHistoryItem])
async def get_startup_history(
    startup_name: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Return all validation reports for a given startup_name owned by the current user.
    Results are ordered oldest → newest and each item has a `version` number.
    startup_name is URL-decoded so names with spaces work fine.
    """
    try:
        decoded_name = unquote(startup_name)
        rep_col = reports_col()

        # Case-insensitive match so "EduLens AI" == "edulens ai"
        import re
        name_regex = re.compile(f"^{re.escape(decoded_name)}$", re.IGNORECASE)

        cursor = rep_col.find(
            {"user_id": current_user["sub"], "startup_name": name_regex},
            {"id": 1, "startup_name": 1, "overall_score": 1, "verdict": 1, "created_at": 1},
        ).sort("created_at", 1)  # ascending = oldest first

        items = []
        async for row in cursor:
            items.append(row)

        if not items:
            return []

        return [
            VersionHistoryItem(
                id=row["id"],
                startup_name=row.get("startup_name", ""),
                overall_score=row.get("overall_score") or 0,
                verdict=row.get("verdict") or "Potential",
                created_at=row.get("created_at") or "",
                version=idx + 1,
            )
            for idx, row in enumerate(items)
        ]

    except Exception as e:
        logger.error(f"Startup history error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch startup history")
