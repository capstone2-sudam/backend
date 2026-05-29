# app/core/redis_client.py

import redis.asyncio as redis
from app.core.config import settings

# 비동기 Redis 클라이언트 생성
redis_db = redis.from_url(settings.REDIS_URL, decode_responses=True)