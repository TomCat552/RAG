from __future__ import annotations

import logging

import httpx

from app.services.config_service import get_config
from app.core.settings import get_settings

logger = logging.getLogger(__name__)


def rerank(query: str, documents: list[str], top_n: int) -> list[dict] | None:
    if not documents:
        return []

    api_key = get_config("RERANKER_API_KEY")
    api_url = get_config("RERANKER_API_URL")
    model = get_config("RERANKER_MODEL")

    if not api_key or not api_url or not model:
        logger.info("[Reranker] Config not fully set, skipping rerank")
        return None

    timeout_str = get_config("RERANKER_TIMEOUT_SECONDS")
    timeout = int(timeout_str) if timeout_str else get_settings().reranker_timeout_seconds

    payload = {
        "model": model,
        "input": {
            "query": query,
            "documents": documents,
        },
        "parameters": {
            "top_n": top_n,
        },
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(api_url, headers=headers, json=payload)
            response.raise_for_status()
            body = response.json()
    except Exception as exc:
        logger.warning("[Reranker] Request failed, skipping rerank: %s", exc)
        return None

    results = body.get("output", {}).get("results")
    if results is None:
        logger.warning("[Reranker] Response missing results, skipping rerank")
        return None

    return results
