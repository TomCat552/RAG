from __future__ import annotations

import httpx
from fastapi import HTTPException

from app.services.config_service import get_config_or_raise, get_config
from app.core.settings import get_settings


def rerank(query: str, documents: list[str], top_n: int) -> list[dict]:
    if not documents:
        return []

    # 从数据库读取配置
    api_key = get_config_or_raise("RERANKER_API_KEY", "Reranker API Key 未配置，请在系统管理中配置")
    api_url = get_config_or_raise("RERANKER_API_URL", "Reranker API URL 未配置，请在系统管理中配置")
    model = get_config_or_raise("RERANKER_MODEL", "Reranker 模型未配置，请在系统管理中配置")
    
    # 超时配置有默认值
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

    with httpx.Client(timeout=timeout) as client:
        response = client.post(api_url, headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()

    if body.get("output", {}).get("results") is None:
        raise HTTPException(status_code=502, detail="Reranker response does not contain results")

    return body["output"]["results"]
