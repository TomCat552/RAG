from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

import httpx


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


DEFAULT_BASE_URL = os.getenv("LIGHTRAG_API_BASE", "http://127.0.0.1:8001/api/v1")
DEFAULT_SPACE_ID = os.getenv("LIGHTRAG_SPACE_ID")
DEFAULT_TOP_K = int(os.getenv("LIGHTRAG_TOP_K", "5"))
DEFAULT_GRAPH_LIMIT = int(os.getenv("LIGHTRAG_GRAPH_LIMIT", "20"))


class ApiClient:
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
        payload = response.json()
        token = payload.get("access_token")
        if not token:
            raise RuntimeError("Login succeeded but access_token is missing")
        self._token = token
        return token

    def request(self, method: str, path: str, *, json_body: dict[str, Any] | None = None) -> Any:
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

    def query_space(self, space_id: str, question: str, top_k: int) -> Any:
        return self.request(
            "POST",
            f"/spaces/{space_id}/query",
            json_body={"question": question, "top_k": top_k},
        )

    def graph_overview(self, space_id: str, limit: int) -> Any:
        return self.request("GET", f"/graph/spaces/{space_id}?limit={limit}")

    def graph_entity(self, space_id: str, entity_id: str, limit: int) -> Any:
        return self.request("GET", f"/graph/spaces/{space_id}/entities/{entity_id}?limit={limit}")


def normalize_text_list(values: list[str] | None) -> list[str]:
    if not values:
        return []

    normalized: list[str] = []
    seen: set[str] = set()
    for value in values:
        item = value.strip()
        if not item or item in seen:
            continue
        seen.add(item)
        normalized.append(item)
    return normalized


def build_context_topics(requirement_name: str, feature_name: str, module_names: list[str]) -> list[str]:
    topics = normalize_text_list([requirement_name, feature_name])
    if not module_names:
        return topics

    expanded_topics = list(topics)
    for module_name in module_names:
        expanded_topics.append(module_name)
        for topic in topics:
            expanded_topics.append(f"{module_name} / {topic}")
    return normalize_text_list(expanded_topics)


def build_context_questions(requirement_name: str, feature_name: str, module_names: list[str]) -> list[dict[str, str]]:
    questions: list[dict[str, str]] = []
    for topic in build_context_topics(requirement_name, feature_name, module_names):
        questions.extend(
            [
                {"topic": topic, "question": f"找出该空间内与“{topic}”相关的历史需求、业务规则和变更点"},
                {"topic": topic, "question": f"找出该空间内与“{topic}”相关的历史测试用例、异常场景和回归点"},
                {"topic": topic, "question": f"找出该空间内与“{topic}”相关的边界条件、错误处理、权限差异和租户隔离规则"},
                {"topic": topic, "question": f"找出与当前主题“{topic}”最相似的旧需求，并总结差异点"},
            ]
        )
    return questions


def dump_json(payload: Any) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def require_text(value: str | None, label: str) -> str:
    if value and value.strip():
        return value.strip()
    raise SystemExit(f"Missing required value: {label}")


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="API base url, default: %(default)s")
    parser.add_argument("--username", default=os.getenv("LIGHTRAG_USERNAME"), help="Login username")
    parser.add_argument("--password", default=os.getenv("LIGHTRAG_PASSWORD"), help="Login password")
    parser.add_argument("--space-id", default=DEFAULT_SPACE_ID, help="Target space id")
    parser.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds")


def main() -> None:
    parser = argparse.ArgumentParser(description="Query the current LightRAG knowledge base and graph APIs")
    subparsers = parser.add_subparsers(dest="command", required=True)

    query_parser = subparsers.add_parser("query", help="Run one space query")
    add_common_arguments(query_parser)
    query_parser.add_argument("--question", required=True, help="Query text")
    query_parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K, help="Top K hits")

    context_parser = subparsers.add_parser("context", help="Run a bundle of retrieval queries for testcase generation")
    add_common_arguments(context_parser)
    context_parser.add_argument("--requirement-name", required=True, help="Original requirement name from the new document")
    context_parser.add_argument("--feature-name", required=True, help="Feature name from the new requirement")
    context_parser.add_argument("--module-name", action="append", dest="module_names", help="Module name from the new requirement, can be repeated")
    context_parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K, help="Top K hits per query")
    context_parser.add_argument("--graph-limit", type=int, default=DEFAULT_GRAPH_LIMIT, help="Graph overview limit")
    context_parser.add_argument("--include-graph", action="store_true", help="Include graph overview")

    graph_parser = subparsers.add_parser("graph-overview", help="Fetch graph overview for a space")
    add_common_arguments(graph_parser)
    graph_parser.add_argument("--limit", type=int, default=DEFAULT_GRAPH_LIMIT, help="Max graph items")

    entity_parser = subparsers.add_parser("graph-entity", help="Fetch graph detail for one entity")
    add_common_arguments(entity_parser)
    entity_parser.add_argument("--entity-id", required=True, help="Graph entity id")
    entity_parser.add_argument("--limit", type=int, default=DEFAULT_GRAPH_LIMIT, help="Max neighbor/relation items")

    args = parser.parse_args()
    username = require_text(args.username, "username")
    password = require_text(args.password, "password")
    space_id = require_text(args.space_id, "space_id")
    client = ApiClient(args.base_url, username, password, timeout=args.timeout)
    try:
        if args.command == "query":
            dump_json(
                {
                    "command": "query",
                    "space_id": space_id,
                    "question": args.question,
                    "result": client.query_space(space_id, args.question, args.top_k),
                }
            )
            return

        if args.command == "context":
            module_names = normalize_text_list(args.module_names)
            questions = build_context_questions(args.requirement_name, args.feature_name, module_names)
            results = []
            for question in questions:
                results.append(
                    {
                        "topic": question["topic"],
                        "question": question["question"],
                        "result": client.query_space(space_id, question["question"], args.top_k),
                    }
                )

            payload: dict[str, Any] = {
                "command": "context",
                "space_id": space_id,
                "requirement_name": args.requirement_name,
                "feature_name": args.feature_name,
                "module_names": module_names,
                "queries": results,
            }
            if args.include_graph:
                payload["graph_overview"] = client.graph_overview(space_id, args.graph_limit)
            dump_json(payload)
            return

        if args.command == "graph-overview":
            dump_json(
                {
                    "command": "graph-overview",
                    "space_id": space_id,
                    "result": client.graph_overview(space_id, args.limit),
                }
            )
            return

        if args.command == "graph-entity":
            dump_json(
                {
                    "command": "graph-entity",
                    "space_id": space_id,
                    "entity_id": args.entity_id,
                    "result": client.graph_entity(space_id, args.entity_id, args.limit),
                }
            )
            return

        raise SystemExit(f"Unsupported command: {args.command}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
