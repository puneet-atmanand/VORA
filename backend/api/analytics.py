import logging
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, List

from database.mongodb_client import reports_col
from api.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("")
async def get_platform_analytics(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Returns platform-wide analytics using MongoDB aggregation.
    Shows average scores by industry, top countries, and score distribution.
    """
    try:
        col = reports_col()

        # 1. Average Score by Industry
        industry_pipeline = [
            {"$match": {
                "user_id": current_user["sub"],
                "overall_score": {"$exists": True, "$ne": None}
            }},
            {"$group": {
                "_id": "$industry",
                "avg_score": {"$avg": "$overall_score"},
                "count": {"$sum": 1}
            }},
            {"$sort": {"count": -1}}
        ]
        industry_data = []
        async for row in col.aggregate(industry_pipeline):
            if row["_id"]:  # ignore empty industries
                industry_data.append({
                    "industry": row["_id"],
                    "avg_score": round(row["avg_score"], 1),
                    "count": row["count"]
                })

        # 2. Top Countries
        country_pipeline = [
            {"$match": {
                "user_id": current_user["sub"],
                "target_country": {"$exists": True, "$ne": None}
            }},
            {"$group": {
                "_id": "$target_country",
                "count": {"$sum": 1}
            }},
            {"$sort": {"count": -1}},
            {"$limit": 5}
        ]
        country_data = []
        async for row in col.aggregate(country_pipeline):
            if row["_id"]:
                country_data.append({
                    "country": row["_id"],
                    "count": row["count"]
                })

        # 3. Score Distribution (Histogram buckets: 0-20, 21-40, 41-60, 61-80, 81-100)
        # We can just fetch all scores and bucket them in python, or use $bucket
        bucket_pipeline = [
            {"$match": {
                "user_id": current_user["sub"],
                "overall_score": {"$exists": True, "$ne": None}
            }},
            {"$bucket": {
                "groupBy": "$overall_score",
                "boundaries": [0, 20, 40, 60, 80, 101],
                "default": "Unknown",
                "output": {"count": {"$sum": 1}}
            }}
        ]
        
        # Initialize default buckets to ensure all ranges exist in UI
        distribution_dict = {
            "0-19": 0,
            "20-39": 0,
            "40-59": 0,
            "60-79": 0,
            "80-100": 0
        }
        
        async for row in col.aggregate(bucket_pipeline):
            bucket_id = row["_id"]
            if isinstance(bucket_id, int):
                if bucket_id == 0: distribution_dict["0-19"] = row["count"]
                elif bucket_id == 20: distribution_dict["20-39"] = row["count"]
                elif bucket_id == 40: distribution_dict["40-59"] = row["count"]
                elif bucket_id == 60: distribution_dict["60-79"] = row["count"]
                elif bucket_id == 80: distribution_dict["80-100"] = row["count"]

        distribution_data = [
            {"range": k, "count": v} for k, v in distribution_dict.items()
        ]

        # 4. Total overall stats
        total_reports = await col.count_documents({"user_id": current_user["sub"]})
        total_avg_cursor = col.aggregate([
             {"$match": {"user_id": current_user["sub"]}},
             {"$group": {"_id": None, "avg": {"$avg": "$overall_score"}}}
        ])
        total_avg = 0
        async for row in total_avg_cursor:
            total_avg = row.get("avg", 0)

        return {
            "total_reports": total_reports,
            "average_score": round(total_avg, 1),
            "industry_stats": industry_data,
            "country_stats": country_data,
            "score_distribution": distribution_data
        }

    except Exception as e:
        logger.error(f"Analytics query error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch analytics data")
