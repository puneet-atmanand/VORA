import asyncio
from database.mongodb_client import connect_db, users_col
async def main():
    await connect_db()
    users = await users_col().find().to_list(100)
    for u in users:
        print('User:', u.get('email'))
    if not users:
        print('NO USERS FOUND IN DATABASE')
asyncio.run(main())