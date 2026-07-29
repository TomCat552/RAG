from __future__ import annotations

import json
import logging

import redis

from app.core.settings import get_settings

logger = logging.getLogger(__name__)


DOCUMENT_QUEUE_KEY = "lightrag:document_tasks"
DOCUMENT_PROGRESS_KEY_PREFIX = "lightrag:document_progress:"

# 全局连接池
_redis_pool: redis.ConnectionPool | None = None


def _get_redis_pool() -> redis.ConnectionPool:
    """获取 Redis 连接池（单例）"""
    global _redis_pool
    if _redis_pool is None:
        settings = get_settings()
        _redis_pool = redis.ConnectionPool(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            password=settings.redis_password,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=30,
            retry_on_timeout=True,
            max_connections=20,
        )
    return _redis_pool


def get_redis_client() -> redis.Redis:
    """获取 Redis 客户端（使用连接池）"""
    return redis.Redis(connection_pool=_get_redis_pool())


def ping_redis() -> None:
    get_redis_client().ping()


def enqueue_document_task(payload: dict) -> None:
    get_redis_client().rpush(DOCUMENT_QUEUE_KEY, json.dumps(payload, ensure_ascii=False))


def pop_document_task(timeout_seconds: int = 5) -> dict | None:
    try:
        result = get_redis_client().blpop(DOCUMENT_QUEUE_KEY, timeout=timeout_seconds)
        if not result:
            return None
        _, raw_payload = result
        return json.loads(raw_payload)
    except redis.exceptions.TimeoutError:
        return None
    except Exception as e:
        logger.error("Redis error: %s", e)
        return None


def set_document_progress(document_id: str, payload: dict) -> None:
    get_redis_client().set(f"{DOCUMENT_PROGRESS_KEY_PREFIX}{document_id}", json.dumps(payload, ensure_ascii=False))


def get_document_progress(document_id: str) -> dict | None:
    raw_payload = get_redis_client().get(f"{DOCUMENT_PROGRESS_KEY_PREFIX}{document_id}")
    if not raw_payload:
        return None
    return json.loads(raw_payload)


def delete_document_progress(document_id: str) -> None:
    get_redis_client().delete(f"{DOCUMENT_PROGRESS_KEY_PREFIX}{document_id}")
