"""Quick MongoDB Atlas connection check."""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

from config import settings

MONGODB_URI = settings.mongodb_uri
MONGODB_DB_NAME = settings.mongodb_db_name


async def check_connection():
    print("=" * 50)
    print("  MongoDB Atlas Connection Check")
    print("=" * 50)
    try:
        print("\n🔌 Connecting to MongoDB Atlas...")
        client = AsyncIOMotorClient(MONGODB_URI, serverSelectionTimeoutMS=10000)

        # Ping the server
        result = await client.admin.command("ping")
        print(f"✅ SUCCESS — MongoDB Atlas is CONNECTED!")
        print(f"   Ping response: {result}")

        # Check the VORA database
        db = client[MONGODB_DB_NAME]
        collections = await db.list_collection_names()
        print(f"\n📦 Database : '{MONGODB_DB_NAME}'")
        if collections:
            print(f"   Collections: {collections}")
        else:
            print("   Collections: (none yet — database is empty)")

        client.close()
        print("\n🎉 Connection test PASSED.\n")

    except Exception as e:
        print(f"\n❌ FAILED — Could not connect to MongoDB Atlas!")
        print(f"   Error: {e}")
        print("\n💡 Possible causes:")
        print("   1. Wrong URI / credentials in .env")
        print("   2. Your IP is not whitelisted in MongoDB Atlas Network Access")
        print("   3. No internet connection")
        print()


if __name__ == "__main__":
    asyncio.run(check_connection())
