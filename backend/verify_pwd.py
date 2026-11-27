import asyncio
import bcrypt
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import dotenv_values

cfg = dotenv_values(".env")

client = AsyncIOMotorClient(cfg["MONGODB_URI"], serverSelectionTimeoutMS=8000)
db = client[cfg["MONGODB_DB_NAME"]]

async def main():
    user = await db["users"].find_one({"email": "atmananditi50@gmail.com"})
    if not user:
        print("User NOT FOUND")
        return
    
    print("User found:", user.get("email"), user.get("name"))
    stored_hash = user.get("password_hash", "")
    print("Stored hash prefix:", stored_hash[:30])
    
    # test password
    password = "Puneet2005"
    try:
        result = bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
        print(f"Password '{password}' matches: {result}")
    except Exception as e:
        print(f"bcrypt error: {e}")

asyncio.run(main())
client.close()
