import json
import logging
import hashlib
from typing import Callable, Any
from functools import wraps
import redis.asyncio as redis
from config import settings

logger = logging.getLogger(__name__)

# Initialize redis connection lazily
_redis_client = None

def get_redis():
    global _redis_client
    if _redis_client is None:
        try:
            if settings.redis_url and "your_" not in settings.redis_url:
                _redis_client = redis.from_url(settings.redis_url, decode_responses=True)
                logger.info("✅ Redis caching enabled and connected.")
            else:
                logger.warning("No valid REDIS_URL found. Caching disabled.")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
    return _redis_client

def cached(ttl: int = 86400, is_user_specific: bool = False):
    """
    Decorator for caching async function results in Redis.
    If is_user_specific is True, requires a 'user_id' kwarg to isolate the cache key per user.
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            rc = get_redis()
            if not rc:
                return await func(*args, **kwargs)
            
            # Construct a stable hash of the arguments
            # We filter out user_id from the hash payload since it will be part of the key prefix
            hash_kwargs = {k: v for k, v in kwargs.items() if k != "user_id"}
            hash_payload = {"args": args, "kwargs": hash_kwargs}
            
            try:
                hash_str = json.dumps(hash_payload, sort_keys=True, default=str)
                key_hash = hashlib.md5(hash_str.encode()).hexdigest()
            except Exception as e:
                logger.warning(f"Failed to generate cache hash for {func.__name__}: {e}")
                return await func(*args, **kwargs)

            # Build Cache Key Strategy
            if is_user_specific:
                user_id = kwargs.get("user_id", "global")
                cache_key = f"vora:cache:user:{user_id}:{func.__name__}:{key_hash}"
            else:
                cache_key = f"vora:cache:global:{func.__name__}:{key_hash}"
                
            try:
                cached_val = await rc.get(cache_key)
                if cached_val:
                    logger.info(f"✅ Cache HIT > {func.__name__}")
                    return json.loads(cached_val)
            except Exception as e:
                logger.warning(f"Redis get error: {e}")
                
            logger.info(f"⏳ Cache MISS > execution {func.__name__}")
            result = await func(*args, **kwargs)
            
            try:
                if result is not None:
                    # Don't cache empty results for data fetching
                    if hasattr(result, '__len__') and len(result) == 0:
                        pass
                    else:
                        await rc.set(cache_key, json.dumps(result), ex=ttl)
            except Exception as e:
                logger.warning(f"Redis set error: {e}")
                
            return result
        return wrapper
    return decorator
