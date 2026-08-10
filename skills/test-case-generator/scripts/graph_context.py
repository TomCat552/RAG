from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

import httpx
from neo4j import GraphDatabase

SCRIPT_DIR = Path(__file__).resolve().parent
ENV_FILE = SCRIPT_DIR / ".env"


def load_env_file(file_path: Path) -> None:
    if not file_path.exists():
        return
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


load_env_file(ENV_FILE)


DEFAULT_API_BASE = os.getenv("LIGHTRAG_API_BASE", "http://127.0.0.1:8001/api/v1")
DEFAULT_SPACE_ID = os.getenv("LIGHTRAG_SPACE_ID")
DEFAULT_ENTITY_DETAIL_LIMIT = int(os.getenv("GRAPH_ENTITY_DETAIL_LIMIT", "30"))
DEFAULT_KB_TOP_K = int(os.getenv("GRAPH_KB_TOP_K", "5"))
DEFAULT_MAX_MATCH_ENTITIES = int(os.getenv("GRAPH_MAX_MATCH_ENTITIES", "20"))

DEFAULT_NEO4J_URI = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
DEFAULT_NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
DEFAULT_NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")

DEFAULT_GRAPH_API_URL = os.getenv("GRAPH_API_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
DEFAULT_GRAPH_API_KEY = os.getenv("GRAPH_API_KEY", "")
DEFAULT_GRAPH_MODEL = os.getenv("GRAPH_MODEL", "qwen-plus")
DEFAULT_GRAPH_TIMEOUT = int(os.getenv("GRAPH_TIMEOUT_SECONDS", "60"))
DEFAULT_MAX_ENTITIES = int(os.getenv("GRAPH_MAX_ENTITIES_PER_CHUNK", "20"))
DEFAULT_ENTITY_TYPES = os.getenv(
    "GRAPH_ENTITY_TYPES",
    "Requirement,Module,Feature,TestScenario,Actor,Constraint,BusinessRule,Risk,Priority,DataEntity,Interface,Process",
)
DEFAULT_RELATION_TYPES = os.getenv(
    "GRAPH_RELATION_TYPES",
    "BELONGS_TO,DEPENDS_ON,DERIVES_FROM,EXTENDS,IMPLEMENTS,TESTS,COVERS,RELATES_TO,TRIGGERS,FLOWS_TO,CONTRADICTS,HAS_PRIORITY",
)


EXTRACT_SYSTEM_PROMPT = "你只输出合法 JSON，不输出解释。"


def build_extract_prompt(chunk_text: str, max_entities: int, entity_types: str, relation_types: str) -> str:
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


class LightRAGClient:
    def __init__(self, base_url: str, username: str, password: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.timeout = timeout
        self._token: str | None = None
        self._client = httpx.Client(timeout=self.timeout)

    def close(self) -> None:
        self._client.close()

    def login(self) -> str:
        if self._token:
            return self._token
        response = self._client.post(
            f"{self.base_url}/auth/login",
            json={"username": self.username, "password": self.password},
        )
        response.raise_for_status()
        token = response.json().get("access_token")
        if not token:
            raise RuntimeError("Login succeeded but access_token is missing")
        self._token = token
        return token

    def _request(self, method: str, path: str, *, json_body: dict[str, Any] | None = None) -> Any:
        token = self.login()
        response = self._client.request(
            method,
            f"{self.base_url}{path}",
            headers={"Authorization": f"Bearer {token}"},
            json=json_body,
        )
        response.raise_for_status()
        if response.status_code == 204:
            return None
        return response.json()

    def graph_overview(self, space_id: str, limit: int) -> Any:
        return self._request("GET", f"/graph/spaces/{space_id}?limit={limit}")

    def graph_entity(self, space_id: str, entity_id: str, limit: int) -> Any:
        return self._request("GET", f"/graph/spaces/{space_id}/entities/{entity_id}?limit={limit}")

    def query_space(self, space_id: str, question: str, top_k: int) -> Any:
        return self._request(
            "POST",
            f"/spaces/{space_id}/query",
            json_body={"question": question, "top_k": top_k},
        )


def extract_entities_from_text(
    text: str,
    api_url: str,
    api_key: str,
    model: str,
    timeout: int,
    max_entities: int,
    entity_types: str,
    relation_types: str,
) -> dict[str, list[dict]]:
    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=api_url, timeout=timeout)
    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": EXTRACT_SYSTEM_PROMPT},
            {"role": "user", "content": build_extract_prompt(text, max_entities, entity_types, relation_types)},
        ],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        payload = {}

    entities = []
    seen: set[tuple[str, str]] = set()
    for item in payload.get("entities", []):
        name = str(item.get("name", "")).strip()
        entity_type = str(item.get("entity_type", "Concept")).strip() or "Concept"
        description = str(item.get("description", "")).strip()
        key = (name.casefold(), entity_type.casefold())
        if not name or key in seen:
            continue
        seen.add(key)
        entities.append({"name": name, "entity_type": entity_type, "description": description})

    entity_names = {e["name"].casefold(): e["name"] for e in entities}
    relations = []
    seen_rel: set[tuple[str, str, str]] = set()
    for item in payload.get("relations", []):
        source = str(item.get("source", "")).strip()
        target = str(item.get("target", "")).strip()
        relation_type = str(item.get("relation_type", "RELATED_TO")).strip().upper() or "RELATED_TO"
        description = str(item.get("description", "")).strip()
        s_key = source.casefold()
        t_key = target.casefold()
        if s_key not in entity_names or t_key not in entity_names:
            continue
        dedupe = (s_key, t_key, relation_type)
        if s_key == t_key or dedupe in seen_rel:
            continue
        seen_rel.add(dedupe)
        relations.append({
            "source": entity_names[s_key],
            "target": entity_names[t_key],
            "relation_type": relation_type,
            "description": description,
        })

    return {"entities": entities, "relations": relations}


def find_matching_entity(extracted_name: str, entities: list[dict]) -> dict | None:
    extracted_lower = extracted_name.casefold()
    for ent in entities:
        label = str(ent.get("label", "")).strip()
        if not label:
            continue
        aliases = [a for a in ent.get("aliases", []) if a]
        all_names = [label] + aliases
        for n in all_names:
            if n.casefold() == extracted_lower:
                return ent
            if extracted_lower in n.casefold() or n.casefold() in extracted_lower:
                return ent
    return None


def fetch_all_entities_from_neo4j(uri: str, user: str, password: str, space_id: str) -> list[dict]:
    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        with driver.session() as session:
            result = session.run(
                """
                MATCH (e:Entity {space_id: $space_id})
                OPTIONAL MATCH (c:Chunk)-[:MENTIONS]->(e)
                OPTIONAL MATCH (e)-[r:RELATED_TO]-(:Entity {space_id: $space_id})
                RETURN e.id AS id,
                       e.name AS label,
                       e.entity_type AS node_type,
                       coalesce(e.description, '') AS description,
                       coalesce(e.aliases, []) AS aliases,
                       count(DISTINCT c) AS document_count,
                       count(DISTINCT r) AS degree
                ORDER BY degree DESC, document_count DESC, label ASC
                """,
                space_id=space_id,
            )
            return result.data()
    finally:
        driver.close()


def fetch_entity_neighbors_from_neo4j(uri: str, user: str, password: str, space_id: str, entity_id: str, limit: int) -> dict:
    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        with driver.session() as session:
            entity = session.run(
                """
                MATCH (e:Entity {id: $entity_id, space_id: $space_id})
                OPTIONAL MATCH (c:Chunk)-[:MENTIONS]->(e)
                RETURN e.id AS id,
                       e.name AS label,
                       e.entity_type AS node_type,
                       coalesce(e.description, '') AS description,
                       coalesce(e.aliases, []) AS aliases,
                       count(DISTINCT c) AS document_count
                """,
                entity_id=entity_id,
                space_id=space_id,
            ).single()

            if not entity:
                return {}

            neighbors = session.run(
                """
                MATCH (e:Entity {id: $entity_id, space_id: $space_id})-[r:RELATED_TO]-(n:Entity {space_id: $space_id})
                RETURN n.id AS id,
                       n.name AS label,
                       n.entity_type AS node_type,
                       coalesce(n.description, '') AS description,
                       r.relation_type AS relation_type,
                       coalesce(r.description, '') AS relation_description,
                       count(r) AS weight
                ORDER BY weight DESC
                LIMIT $limit
                """,
                entity_id=entity_id,
                space_id=space_id,
                limit=limit,
            )

            return {
                "entity": dict(entity),
                "neighbors": [dict(n) for n in neighbors],
            }
    finally:
        driver.close()


def query_related_context(
    space_id: str,
    entity_name: str,
    rag_client: LightRAGClient,
    top_k: int = 5,
) -> dict:
    search_result = rag_client.query_space(
        space_id,
        f"找出与{entity_name}相关的历史需求、测试用例、业务规则和边界条件",
        top_k,
    )
    return {
        "entity_name": entity_name,
        "search_hits": search_result.get("hits", []),
    }


def dump_json(payload: object) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query graph + knowledge base for related context based on extracted entities"
    )
    parser.add_argument("file", nargs="?", default=None, help="Path to requirement markdown file (ignored if --extracted-json is used)")
    parser.add_argument("--extracted-json", help="Path to pre-extracted entities/relations JSON file (skip LLM extraction)")
    parser.add_argument("--base-url", default=DEFAULT_API_BASE)
    parser.add_argument("--username", default=os.getenv("LIGHTRAG_USERNAME"))
    parser.add_argument("--password", default=os.getenv("LIGHTRAG_PASSWORD"))
    parser.add_argument("--space-id", default=DEFAULT_SPACE_ID)
    parser.add_argument("--neo4j-uri", default=DEFAULT_NEO4J_URI)
    parser.add_argument("--neo4j-user", default=DEFAULT_NEO4J_USER)
    parser.add_argument("--neo4j-password", default=DEFAULT_NEO4J_PASSWORD)
    parser.add_argument("--entity-detail-limit", type=int, default=DEFAULT_ENTITY_DETAIL_LIMIT, help="Neighbors/relations per matched entity")
    parser.add_argument("--kb-top-k", type=int, default=DEFAULT_KB_TOP_K, help="KB hits per entity")
    parser.add_argument("--max-match-entities", type=int, default=DEFAULT_MAX_MATCH_ENTITIES, help="Max extracted entities to match against graph")

    parser.add_argument("--graph-api-url", default=DEFAULT_GRAPH_API_URL)
    parser.add_argument("--graph-api-key", default=DEFAULT_GRAPH_API_KEY)
    parser.add_argument("--graph-model", default=DEFAULT_GRAPH_MODEL)
    parser.add_argument("--graph-timeout", type=int, default=DEFAULT_GRAPH_TIMEOUT)
    parser.add_argument("--max-entities", type=int, default=DEFAULT_MAX_ENTITIES)
    parser.add_argument("--entity-types", default=DEFAULT_ENTITY_TYPES)
    parser.add_argument("--relation-types", default=DEFAULT_RELATION_TYPES)

    args = parser.parse_args()

    if not args.space_id:
        raise SystemExit("Missing space_id. Set LIGHTRAG_SPACE_ID in .env or pass --space-id")

    # Mode 1: use pre-extracted JSON from AI
    if args.extracted_json:
        json_path = Path(args.extracted_json).resolve()
        if not json_path.exists():
            raise SystemExit(f"Extracted JSON not found: {json_path}")
        extracted = json.loads(json_path.read_text(encoding="utf-8"))
        if "entities" not in extracted:
            raise SystemExit("Extracted JSON must contain 'entities' key")
    else:
        # Mode 2: call LLM to extract
        if not args.graph_api_key:
            raise SystemExit("Missing GRAPH_API_KEY. Set it in .env or pass --graph-api-key")
        if not args.file:
            raise SystemExit("Missing file argument. Provide a markdown file path or use --extracted-json")

        if args.file == "-":
            text = sys.stdin.read()
        else:
            file_path = Path(args.file).resolve()
            if not file_path.exists():
                raise SystemExit(f"File not found: {file_path}")
            text = file_path.read_text(encoding="utf-8")

        if not text.strip():
            raise SystemExit("Input text is empty")

        extracted = extract_entities_from_text(
            text,
            api_url=args.graph_api_url,
            api_key=args.graph_api_key,
            model=args.graph_model,
            timeout=args.graph_timeout,
            max_entities=args.max_entities,
            entity_types=args.entity_types,
            relation_types=args.relation_types,
        )

    # Fetch full entity list from Neo4j directly
    all_entities = fetch_all_entities_from_neo4j(args.neo4j_uri, args.neo4j_user, args.neo4j_password, args.space_id)

    matched_entities = []
    matched_entity_ids: set[str] = set()
    unmatched_entities = []

    entities_to_match = extracted["entities"][:args.max_match_entities]
    remaining_entities = extracted["entities"][args.max_match_entities:]

    for ent in entities_to_match:
        match = find_matching_entity(ent["name"], all_entities)
        if match:
            eid = match["id"]
            if eid not in matched_entity_ids:
                matched_entity_ids.add(eid)
                matched_entities.append({
                    "extracted_name": ent["name"],
                    "extracted_type": ent["entity_type"],
                    "extracted_description": ent["description"],
                    "matched_id": eid,
                    "matched_label": match.get("label", ""),
                    "matched_type": match.get("node_type", ""),
                    "matched_description": match.get("description", ""),
                    "matched_degree": match.get("degree", 0),
                    "matched_aliases": match.get("aliases", []),
                })
        else:
            unmatched_entities.append(ent)

    unmatched_entities.extend(remaining_entities)

    # Fetch entity details with neighbors from Neo4j
    entity_details = []
    for matched in matched_entities:
        try:
            detail = fetch_entity_neighbors_from_neo4j(
                args.neo4j_uri, args.neo4j_user, args.neo4j_password,
                args.space_id, matched["matched_id"], args.entity_detail_limit,
            )
            if detail:
                entity_details.append(detail)
        except Exception:
            pass

    # Query knowledge base via platform API
    rag_client = LightRAGClient(args.base_url, args.username, args.password)
    kb_contexts = []
    seen_questions: set[str] = set()
    for ent in entities_to_match:
        question = f"找出与{ent['name']}相关的历史需求、测试用例、业务规则和边界条件"
        if question in seen_questions:
            continue
        seen_questions.add(question)
        try:
            ctx = query_related_context(args.space_id, ent["name"], rag_client, args.kb_top_k)
            if ctx.get("search_hits"):
                kb_contexts.append(ctx)
        except Exception:
            pass

    result = {
        "extracted": extracted,
        "graph_stats": {
            "total_entities": len(all_entities),
            "matched_count": len(matched_entities),
            "unmatched_count": len(unmatched_entities),
        },
        "matched_entities": matched_entities,
        "unmatched_entities": unmatched_entities,
        "entity_details": entity_details,
        "kb_contexts": kb_contexts,
    }

    dump_json(result)
    rag_client.close()


if __name__ == "__main__":
    main()
