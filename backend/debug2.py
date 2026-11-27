import asyncio, sys, json
sys.path.insert(0, '.')
from database.mongodb_client import connect_db, reports_col, projects_col, users_col

async def main():
    await connect_db()
    
    out = {"users": [], "projects": [], "reports": [], "target_check": {}}
    
    async for u in users_col().find({}, {"_id": 0, "id": 1, "email": 1, "name": 1}):
        out["users"].append({"id": u.get("id"), "email": u.get("email"), "name": u.get("name")})
    
    async for p in projects_col().find({}, {"_id": 0, "id": 1, "user_id": 1, "startup_name": 1, "status": 1}):
        out["projects"].append({"id": p.get("id"), "user_id": p.get("user_id"), "name": p.get("startup_name"), "status": p.get("status")})
    
    async for r in reports_col().find({}, {"_id": 0, "id": 1, "user_id": 1, "startup_name": 1, "overall_score": 1, "verdict": 1}):
        out["reports"].append({"id": r.get("id"), "user_id": r.get("user_id"), "startup_name": r.get("startup_name"), "score": r.get("overall_score"), "verdict": r.get("verdict")})
    
    target = "17b2c2d2-1596-4ce7-8120-baeaec475fb1"
    found = await reports_col().find_one({"id": target}, {"_id": 0, "id": 1, "user_id": 1})
    out["target_check"] = {"looking_for": target, "found": found}
    
    print(json.dumps(out, indent=2, default=str))

asyncio.run(main())
