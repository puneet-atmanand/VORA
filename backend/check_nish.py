import asyncio
from database.mongodb_client import connect_db, users_col, projects_col
async def main():
    await connect_db()
    user = await users_col().find_one({'email': 'nish@gmail.com'})
    print('Nish ID:', user['id'] if user else 'Not found')
    projects = await projects_col().count_documents({'user_id': user['id']})
    print('Projects for Nish:', projects)
asyncio.run(main())