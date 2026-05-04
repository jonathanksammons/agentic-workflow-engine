import logging
import time
from collections import defaultdict, deque

from fastapi import HTTPException, status

from app.config import get_settings

logger = logging.getLogger(__name__)


class RateLimiter:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._memory_store: defaultdict[str, deque[float]] = defaultdict(deque)
        self._redis_client = self._build_redis_client()

    def enforce(self, client_id: str) -> None:
        if self._redis_client is not None:
            self._enforce_redis(client_id)
            return
        self._enforce_memory(client_id)

    def _build_redis_client(self):
        if self.settings.rate_limit_backend.lower() != "redis":
            logger.info("Rate limiting backend: memory")
            return None
        try:
            import redis

            client = redis.Redis.from_url(
                self.settings.redis_url,
                socket_connect_timeout=0.25,
                socket_timeout=0.25,
                decode_responses=True,
            )
            client.ping()
            logger.info("Rate limiting backend: redis")
            return client
        except Exception as exc:
            logger.warning("Redis rate limiting unavailable; using memory fallback: %s", exc)
            return None

    def _enforce_redis(self, client_id: str) -> None:
        key = f"rate-limit:{client_id}:{int(time.time() // self.settings.rate_limit_window_seconds)}"
        count = int(self._redis_client.incr(key))
        if count == 1:
            self._redis_client.expire(key, self.settings.rate_limit_window_seconds)
        if count > self.settings.rate_limit_max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )

    def _enforce_memory(self, client_id: str) -> None:
        current_time = time.time()
        request_times = self._memory_store[client_id]
        while request_times and current_time - request_times[0] > self.settings.rate_limit_window_seconds:
            request_times.popleft()
        if len(request_times) >= self.settings.rate_limit_max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )
        request_times.append(current_time)
