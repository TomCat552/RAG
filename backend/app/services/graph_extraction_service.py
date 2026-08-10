from __future__ import annotations

import json
from dataclasses import dataclass

from fastapi import HTTPException
from openai import OpenAI

from app.core.settings import get_settings


@dataclass
class ExtractedEntity:
    name: str
    entity_type: str
    description: str


@dataclass
class ExtractedRelation:
    source: str
    target: str
    relation_type: str
    description: str


@dataclass
class ChunkGraph:
    entities: list[ExtractedEntity]
    relations: list[ExtractedRelation]


def normalize_entity_name(name: str) -> tuple[str, list[str]]:
    normalized = " ".join(name.strip().split())
    if not normalized:
        return "", []
    return normalized, [normalized]


def build_graph_normalization_prompt(entities: list[dict], relations: list[dict]) -> str:
    payload = {
        "entities": entities,
        "relations": relations,
    }
    return (
        "你是知识图谱规范化助手。请基于输入的当前空间图谱实体和关系，只返回 JSON，"
        "输出格式必须为: "
        '{"groups":[{"canonical_name":"","entity_type":"","entity_ids":[""],"aliases":[""],"description":""}]}'
        "。要求: 1) 仅合并语义上明确等价的实体；2) 不要创造不存在的新实体；"
        "3) canonical_name 使用更稳定、更常见的名称；4) entity_ids 必须来自输入；"
        "5) aliases 包含该组内不同写法；6) 如果不需要合并，也应返回每个实体单独成组。\n\n"
        f"输入数据:\n{json.dumps(payload, ensure_ascii=False)}"
    )


def normalize_space_graph_with_ai(entities: list[dict], relations: list[dict]) -> list[dict]:
    api_key, api_url, model, timeout, max_entities, entity_types, relation_types = _get_graph_config()
    client = _client(api_key, api_url, timeout)
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": "你只输出合法 JSON，不输出解释。",
            },
            {
                "role": "user",
                "content": build_graph_normalization_prompt(entities, relations),
            },
        ],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="Graph normalization response is not valid JSON") from exc
    return list(payload.get("groups", []))


def _get_graph_config() -> tuple[str, str, str, int, int, str, str]:
    from app.services.config_service import get_config, get_config_or_raise

    api_key = get_config_or_raise("GRAPH_API_KEY", "Graph API Key 未配置，请在系统管理中配置")
    api_url = get_config_or_raise("GRAPH_API_URL", "Graph API URL 未配置，请在系统管理中配置")
    model = get_config_or_raise("GRAPH_MODEL", "Graph 模型未配置，请在系统管理中配置")
    timeout_str = get_config("GRAPH_TIMEOUT_SECONDS")
    max_entities_str = get_config("GRAPH_MAX_ENTITIES_PER_CHUNK")
    entity_types_str = get_config("GRAPH_ENTITY_TYPES")
    relation_types_str = get_config("GRAPH_RELATION_TYPES")
    
    settings = get_settings()
    timeout = int(timeout_str) if timeout_str else settings.graph_timeout_seconds
    max_entities = int(max_entities_str) if max_entities_str else settings.graph_max_entities_per_chunk
    
    # 默认的需求场景实体类型
    default_entity_types = "Requirement,Module,Feature,TestScenario,Actor,Constraint,BusinessRule,Risk,Priority,DataEntity,Interface,Process"
    default_relation_types = "BELONGS_TO,DEPENDS_ON,DERIVES_FROM,EXTENDS,IMPLEMENTS,TESTS,COVERS,RELATES_TO,TRIGGERS,FLOWS_TO,CONTRADICTS,HAS_PRIORITY"
    
    entity_types = entity_types_str if entity_types_str else default_entity_types
    relation_types = relation_types_str if relation_types_str else default_relation_types
    
    return api_key, api_url, model, timeout, max_entities, entity_types, relation_types


def _client(api_key: str, api_url: str, timeout: int) -> OpenAI:
    return OpenAI(api_key=api_key, base_url=api_url, timeout=timeout)


def _build_prompt(chunk_text: str, max_entities: int, entity_types: str, relation_types: str) -> str:
    return (
        "你是需求分析知识图谱抽取器。请从给定文本中抽取需求相关的实体及实体之间的关系，并只返回 JSON。"
        "JSON 格式必须为: "
        '{"entities":[{"name":"","entity_type":"","description":""}],'
        '"relations":[{"source":"","target":"","relation_type":"","description":""}]}'
        f"。要求: "
        f"1) 实体名使用文本中的原始中文或英文名称；"
        f"2) entity_type 必须从以下类型中选择: {entity_types}；"
        f"3) relation_type 必须从以下类型中选择: {relation_types}；"
        f"4) 最多抽取 {max_entities} 个实体；"
        f"5) 重点关注需求、功能、模块、测试场景、约束、业务规则等；"
        f"6) 如果没有可抽取内容，返回空数组；"
        f"7) 不要输出 markdown 代码块。\n\n"
        f"文本内容:\n{chunk_text}"
    )


def extract_chunk_graph(chunk_text: str) -> ChunkGraph:
    normalized_text = chunk_text.strip()
    if not normalized_text:
        return ChunkGraph(entities=[], relations=[])

    api_key, api_url, model, timeout, max_entities, entity_types, relation_types = _get_graph_config()
    client = _client(api_key, api_url, timeout)
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": "你只输出合法 JSON，不输出解释。",
            },
            {
                "role": "user",
                "content": _build_prompt(normalized_text, max_entities, entity_types, relation_types),
            },
        ],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"

    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="Graph extraction response is not valid JSON") from exc

    entities: list[ExtractedEntity] = []
    seen_entities: set[tuple[str, str]] = set()
    for item in payload.get("entities", []):
        name = str(item.get("name", "")).strip()
        entity_type = str(item.get("entity_type", "Concept")).strip() or "Concept"
        description = str(item.get("description", "")).strip()
        key = (name.casefold(), entity_type.casefold())
        if not name or key in seen_entities:
            continue
        seen_entities.add(key)
        entities.append(ExtractedEntity(name=name, entity_type=entity_type, description=description))

    entity_name_map = {entity.name.casefold(): entity.name for entity in entities}
    relations: list[ExtractedRelation] = []
    seen_relations: set[tuple[str, str, str]] = set()
    for item in payload.get("relations", []):
        source = str(item.get("source", "")).strip()
        target = str(item.get("target", "")).strip()
        relation_type = str(item.get("relation_type", "RELATED_TO")).strip().upper() or "RELATED_TO"
        description = str(item.get("description", "")).strip()
        source_key = source.casefold()
        target_key = target.casefold()
        if source_key not in entity_name_map or target_key not in entity_name_map:
            continue
        dedupe_key = (source_key, target_key, relation_type)
        if source_key == target_key or dedupe_key in seen_relations:
            continue
        seen_relations.add(dedupe_key)
        relations.append(
            ExtractedRelation(
                source=entity_name_map[source_key],
                target=entity_name_map[target_key],
                relation_type=relation_type,
                description=description,
            )
        )

    return ChunkGraph(entities=entities, relations=relations)
