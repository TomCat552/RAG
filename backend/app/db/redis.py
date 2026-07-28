from __future__ import annotations

import json

import redis

from app.core.settings import get_settings


DOCUMENT_QUEUE_KEY = "lightrag:document_tasks"
DOCUMENT_PROGRESS_KEY_PREFIX = "lightrag:document_progress:"


def get_redis_client() -> redis.Redis:
    settings = get_settings()
    return redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        password=settings.redis_password,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=30,
        retry_on_timeout=True,
    )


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
        print(f"Redis error: {e}")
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
