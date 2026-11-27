import asyncio
from database.mongodb_client import connect_db, reports_col
async def main():
    await connect_db()
    try:
        cursor = reports_col().find({'user_id': '028921f7-2446-4006-a6fa-7ddba91ce3bc'}).sort('created_at', -1)
        items = []
        async for row in cursor:
             items.append(row['id'])
        print('Items:', items)
    except Exception as e:
        print('ERROR:', e)
asyncio.run(main())