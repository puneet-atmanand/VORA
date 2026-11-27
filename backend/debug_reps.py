import asyncio
from database.mongodb_client import connect_db, users_col, reports_col
async def main():
    await connect_db()
    user = await users_col().find_one({'email': 'nish@gmail.com'})
    reports = await reports_col().find({'user_id': user['id']}).to_list(10)
    for r in reports:
        print('Report:', r.get('id'), r.get('startup_name'), r.get('created_at'))
asyncio.run(main())