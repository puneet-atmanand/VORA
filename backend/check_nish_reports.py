import asyncio
from database.mongodb_client import connect_db, users_col, reports_col
async def main():
    await connect_db()
    user = await users_col().find_one({'email': 'nish@gmail.com'})
    reports = await reports_col().count_documents({'user_id': user['id']})
    print('Reports for Nish:', reports)
asyncio.run(main())