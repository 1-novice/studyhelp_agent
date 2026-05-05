import redis.asyncio as redis
from typing import Optional, Any
import json
from src.core.config import settings
from src.core.logger import get_logger

logger = get_logger("cache_service")


class CacheService:
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.ttl = settings.REDIS_CACHE_TTL

    async def connect(self):
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=True
            )
            await self.redis_client.ping()
            logger.info("Redis connection established")
        except Exception as e:
            logger.warning(f"Redis connection failed, using in-memory cache: {e}")
            self.redis_client = None

    async def get(self, key: str) -> Optional[Any]:
        if not self.redis_client:
            return None
        try:
            value = await self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        if not self.redis_client:
            return False
        try:
            serialized = json.dumps(value, default=str)
            await self.redis_client.setex(key, ttl or self.ttl, serialized)
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        if not self.redis_client:
            return False
        try:
            await self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False

    async def get_student_profile(self, student_id: str) -> Optional[dict]:
        key = f"student:profile:{student_id}"
        return await self.get(key)

    async def set_student_profile(self, student_id: str, profile: dict) -> bool:
        key = f"student:profile:{student_id}"
        return await self.set(key, profile, ttl=86400)

    async def get_job_state(self, job_id: str) -> Optional[dict]:
        key = f"job:state:{job_id}"
        return await self.get(key)

    async def set_job_state(self, job_id: str, state: dict) -> bool:
        key = f"job:state:{job_id}"
        return await self.set(key, state, ttl=3600)

    async def close(self):
        if self.redis_client:
            await self.redis_client.close()


cache_service = CacheService()
