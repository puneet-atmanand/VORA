import asyncio
from database.mongodb_client import connect_db, users_col
from utils.jwt_utils import create_access_token
import httpx
async def main():
    await connect_db()
    user = await users_col().find_one({'email': 'nish@gmail.com'})
    token_data = {'sub': user['id'], 'email': user['email']}
    token = create_access_token(token_data)
    async with httpx.AsyncClient() as client:
        res = await client.get('http://localhost:8000/api/reports', headers={'Authorization': f'Bearer {token}'})
        print(res.status_code, res.text)
asyncio.run(main())