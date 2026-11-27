import logging
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from database.mongodb_client import comments_col, reports_col

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/reports", tags=["comments"])

class CommentInput(BaseModel):
    text: str
    author_name: str
    user_id: Optional[str] = None

class CommentResponse(BaseModel):
    id: str
    report_id: str
    text: str
    author_name: str
    user_id: Optional[str] = None
    created_at: str

@router.get("/{report_id}/comments", response_model=List[CommentResponse])
async def get_comments(report_id: str):
    """Fetch all comments for a specific report."""
    try:
        col = comments_col()
        cursor = col.find({"report_id": report_id}).sort("created_at", 1)
        
        comments = []
        async for row in cursor:
            comments.append(CommentResponse(
                id=row["id"],
                report_id=row["report_id"],
                text=row["text"],
                author_name=row["author_name"],
                user_id=row.get("user_id"),
                created_at=row["created_at"]
            ))
        return comments
    except Exception as e:
        logger.error(f"Get comments error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch comments")

@router.post("/{report_id}/comments", response_model=CommentResponse)
async def create_comment(report_id: str, payload: CommentInput):
    """Post a new comment to a report thread."""
    try:
        rep_col = reports_col()
        report = await rep_col.find_one({"id": report_id})
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")

        col = comments_col()
        comment_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()

        doc = {
            "_id": comment_id,
            "id": comment_id,
            "report_id": report_id,
            "text": payload.text,
            "author_name": payload.author_name,
            "user_id": payload.user_id,
            "created_at": now
        }

        await col.insert_one(doc)

        return CommentResponse(**doc)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create comment error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create comment")
