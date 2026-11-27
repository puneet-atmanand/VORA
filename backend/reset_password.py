import asyncio
import bcrypt
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import dotenv_values

cfg = dotenv_values(".env")

new_password = "Puneet2005iti"
pw_bytes = new_password.encode("utf-8")
salt = bcrypt.gensalt()
new_hash = bcrypt.hashpw(pw_bytes, salt).decode("utf-8")
print(f"New hash generated OK")

client = AsyncIOMotorClient(cfg["MONGODB_URI"], serverSelectionTimeoutMS=8000)
db = client[cfg["MONGODB_DB_NAME"]]

async def main():
    result = await db["users"].update_one(
        {"email": "atmananditi50@gmail.com"},
        {"$set": {"password_hash": new_hash}}
    )
    print(f"Matched: {result.matched_count} | Modified: {result.modified_count}")
    if result.modified_count:
        print(f"Password for atmananditi50@gmail.com reset to: {new_password}")
    else:
        print("No document updated — check the email address")

asyncio.run(main())
client.close()
