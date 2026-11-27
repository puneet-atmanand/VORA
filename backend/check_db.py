import asyncio
from database.mongodb_client import connect_db, projects_col, reports_col
async def main():
    await connect_db()
    projects = await projects_col().find().to_list(10)
    reports = await reports_col().find().to_list(10)
    print(f'Projects count: {len(projects)}')
    print(f'Reports count: {len(reports)}')
    if projects:
        print('First project:', {k:v for k,v in projects[0].items() if k != 'market_data'})
asyncio.run(main())