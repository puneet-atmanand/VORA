"""Quick script to check MongoDB reports collection."""
import asyncio
import sys
sys.path.insert(0, '.')

from database.mongodb_client import connect_db, reports_col, projects_col, users_col


async def main():
    await connect_db()

    users = await users_col().count_documents({})
    projects = await projects_col().count_documents({})
    reports = await reports_col().count_documents({})

    print(f"Users:    {users}")
    print(f"Projects: {projects}")
    print(f"Reports:  {reports}")

    if reports > 0:
        latest = await reports_col().find_one({}, sort=[("created_at", -1)])
        print(f"\nLatest report:")
        print(f"  id:           {latest.get('id')}")
        print(f"  startup_name: {latest.get('startup_name')}")
        print(f"  overall_score:{latest.get('overall_score')}")
        print(f"  verdict:      {latest.get('verdict')}")
        print(f"  user_id:      {latest.get('user_id')}")
    else:
        print("\nNo reports yet — run a validation first.")


asyncio.run(main())
