"""
Async MongoDB client using Motor.
Call connect_db() on startup and close_db() on shutdown.
Use get_db() anywhere in your app to get the database handle.
"""
import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from config import settings
import dns.resolver

# Global patch for Windows DNS timeout issues with dnspython (MongoDB Atlas SRV)
dns.resolver.default_resolver = dns.resolver.Resolver(configure=False)
dns.resolver.default_resolver.nameservers = ['8.8.8.8']

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db() -> None:
    """Open the MongoDB connection pool. Call from FastAPI lifespan startup."""
    global _client, _db
    logger.info("🔌 Initialising MongoDB Atlas client...")

    try:
        _client = AsyncIOMotorClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=10000,
            socketTimeoutMS=30000,
        )
        # Set _db IMMEDIATELY - Motor connects lazily on first real query.
        # This avoids blocking startup on a slow Atlas ping.
        _db = _client[settings.mongodb_db_name]
        logger.info(f"✅ MongoDB client ready – database: '{settings.mongodb_db_name}'")

    except Exception as e:
        logger.error(f"❌ MongoDB client error: {type(e).__name__}: {e}")
        logger.warning("⚠️  Continuing startup – DB operations may fail.")


async def close_db() -> None:
    """Close the MongoDB connection pool. Call from FastAPI lifespan shutdown."""
    global _client
    if _client is not None:
        _client.close()
        logger.info("👋 MongoDB connection closed")


def get_db() -> AsyncIOMotorDatabase:
    """Return the active database handle."""
    global _client, _db
    if _db is None:
        logger.info("lazy init of MongoDB client triggered")
        _client = AsyncIOMotorClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=10000,
            socketTimeoutMS=30000,
        )
        _db = _client[settings.mongodb_db_name]
    return _db


# ---------------------------------------------------------------------------
# Handy collection accessors (avoids magic strings scattered across the app)
# ---------------------------------------------------------------------------

def users_col():
    return get_db()["users"]


def projects_col():
    return get_db()["projects"]


def reports_col():
    return get_db()["reports"]


def share_links_col():
    return get_db()["share_links"]


def comments_col():
    return get_db()["comments"]


def geo_col():
    return get_db()["geo_analysis"]

def auth_codes_col():
    return get_db()["auth_codes"]

