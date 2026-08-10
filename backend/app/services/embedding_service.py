from __future__ import annotations

from openai import OpenAI

from app.services.config_service import get_config_or_raise


MAX_BATCH_SIZE = 10


def _get_embedding_config() -> tuple[str, str, str, int]:
    """从数据库获取 Embedding 配置"""
    api_key = get_config_or_raise("EMBEDDING_API_KEY", "Embedding API Key 未配置，请在系统管理中配置")
    api_url = get_config_or_raise("EMBEDDING_API_URL", "Embedding API URL 未配置，请在系统管理中配置")
    model = get_config_or_raise("EMBEDDING_MODEL", "Embedding 模型未配置，请在系统管理中配置")
    dimension = int(get_config_or_raise("EMBEDDING_DIMENSION", "Embedding 维度未配置，请在系统管理中配置"))
    return api_key, api_url, model, dimension


def _client() -> OpenAI:
    api_key, api_url, _, _ = _get_embedding_config()
    return OpenAI(api_key=api_key, base_url=api_url)


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    _, _, model, dimension = _get_embedding_config()
    client = _client()
    vectors: list[list[float]] = []
    for index in range(0, len(texts), MAX_BATCH_SIZE):
        batch = texts[index : index + MAX_BATCH_SIZE]
        response = client.embeddings.create(model=model, input=batch, dimensions=dimension)
        vectors.extend(list(item.embedding) for item in response.data)
    return vectors


def embed_text(text: str) -> list[float]:
    vectors = embed_texts([text])
    return vectors[0]
