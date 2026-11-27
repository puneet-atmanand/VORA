import asyncio
from database.mongodb_client import connect_db, reports_col
from models.schemas import ReportListItem
async def main():
    await connect_db()
    cursor = reports_col().find({'user_id': '028921f7-2446-4006-a6fa-7ddba91ce3bc'}).sort('created_at', -1)
    items = []
    try:
        async for row in cursor:
            print('Row from DB:', row.get('id'), 'Overall_score:', row.get('overall_score'))
            items.append(ReportListItem(
                id=row['id'],
                project_id=row['project_id'],
                startup_name=row.get('startup_name', 'Unknown'),
                industry=row.get('industry', ''),
                overall_score=row.get('overall_score', 0) or 0,
                verdict=row.get('verdict', 'Potential') or 'Potential',
                created_at=row.get('created_at', ''),
            ))
        print('Items OK')
    except Exception as e:
        import traceback; traceback.print_exc()
asyncio.run(main())