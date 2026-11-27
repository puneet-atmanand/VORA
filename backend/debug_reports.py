"""
Deep diagnostic: Check all reports in MongoDB and test the exact API call.
"""
import asyncio, sys, json
sys.path.insert(0, '.')

from database.mongodb_client import connect_db, reports_col, projects_col, users_col


async def main():
    await connect_db()

    print("=" * 60)
    print("ALL USERS IN DB")
    print("=" * 60)
    async for u in users_col().find({}, {"_id": 0, "id": 1, "email": 1, "name": 1}):
        print(f"  id={u.get('id')} | email={u.get('email')} | name={u.get('name')}")

    print()
    print("=" * 60)
    print("ALL PROJECTS IN DB")
    print("=" * 60)
    async for p in projects_col().find({}, {"_id": 0, "id": 1, "user_id": 1, "startup_name": 1, "status": 1}):
        print(f"  id={p.get('id')} | user_id={p.get('user_id')} | name={p.get('startup_name')} | status={p.get('status')}")

    print()
    print("=" * 60)
    print("ALL REPORTS IN DB")
    print("=" * 60)
    async for r in reports_col().find({}, {"_id": 0, "id": 1, "user_id": 1, "startup_name": 1, "overall_score": 1, "verdict": 1, "created_at": 1}):
        print(f"  id={r.get('id')}")
        print(f"  user_id={r.get('user_id')}")
        print(f"  startup_name={r.get('startup_name')}")
        print(f"  overall_score={r.get('overall_score')} | verdict={r.get('verdict')}")
        print(f"  created_at={r.get('created_at')}")
        print()

    # Now check the specific report shown in screenshot
    target_id = "17b2c2d2-1596-4ce7-8120-baeaec475fb1"
    print("=" * 60)
    print(f"CHECKING SPECIFIC REPORT: {target_id}")
    print("=" * 60)
    r = await reports_col().find_one({"id": target_id})
    if r:
        print("  FOUND by 'id' field!")
        print(f"  user_id={r.get('user_id')}")
    else:
        print("  NOT FOUND by 'id' field.")
        # Try _id
        r2 = await reports_col().find_one({"_id": target_id})
        if r2:
            print("  FOUND by '_id' field (but not 'id')!")
            print(f"  user_id={r2.get('user_id')}")
        else:
            print("  NOT FOUND by '_id' either — this report does not exist!")


asyncio.run(main())
