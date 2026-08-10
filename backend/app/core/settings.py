from __future__ import annotations

from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "LightRAG Service"
    api_prefix: str = "/api/v1"
    cors_origins: str = Field(default="*", alias="CORS_ORIGINS")
    jwt_secret: str = Field(default="change-me", alias="JWT_SECRET")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 120

    pg_host: str = Field(default="10.50.1.72", alias="PGHOST")
    pg_port: int = Field(default=5432, alias="PGPORT")
    pg_database: str = Field(default="lightrag", alias="PGDATABASE")
    pg_user: str = Field(default="lightrag", alias="PGUSER")
    pg_password: str = Field(default="lightrag123", alias="PGPASSWORD")
    pg_schema_prefix: str = "tenant"
    embedding_dimension: int = Field(
        default=1024,
        validation_alias=AliasChoices("PLATFORM_EMBEDDING_DIMENSION", "EMBEDDING_DIMENSION"),
    )
    embedding_api_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        alias="EMBEDDING_API_URL",
    )
    embedding_api_key: str = Field(default="", alias="EMBEDDING_API_KEY")
    embedding_model: str = Field(default="text-embedding-v4", alias="EMBEDDING_MODEL")
    reranker_api_url: str = Field(
        default="https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank",
        alias="RERANKER_API_URL",
    )
    reranker_api_key: str = Field(default="", alias="RERANKER_API_KEY")
    reranker_model: str = Field(default="qwen3-rerank", alias="RERANKER_MODEL")
    reranker_top_n: int = Field(default=10, alias="RERANKER_TOP_N")
    reranker_timeout_seconds: int = 60
    graph_api_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        alias="GRAPH_API_URL",
    )
    graph_api_key: str = Field(default="", alias="GRAPH_API_KEY")
    graph_model: str = Field(default="qwen-plus", alias="GRAPH_MODEL")
    graph_timeout_seconds: int = 60
    graph_max_entities_per_chunk: int = 10
    graph_concurrency: int = Field(default=5, alias="GRAPH_CONCURRENCY")
    graph_entity_types: str = Field(
        default="Requirement,Module,Feature,TestScenario,Actor,Constraint,BusinessRule,Risk,Priority,DataEntity,Interface,Process,Technology,Product,Project,Organization,Person,System,Component,Function,IP_Address,Domain,Vulnerability,Concept,Time,Location,Event,Device,Service,Network,Operation,Document,Field,Software",
        alias="GRAPH_ENTITY_TYPES",
    )
    graph_relation_types: str = Field(
        default="BELONGS_TO,DEPENDS_ON,DERIVES_FROM,EXTENDS,IMPLEMENTS,TESTS,COVERS,RELATES_TO,TRIGGERS,FLOWS_TO,CONTRADICTS,HAS_PRIORITY,PART_OF,USES,CONTAINS,INCLUDES,SUPPORTS,ASSIGNS_TO,VALIDATES,VERIFIES,LOCATED_IN,WORKS_WITH,IS_A,HAS,PROVIDES,ENABLES,MANAGES,MONITORS,ATTACKS,TARGETS",
        alias="GRAPH_RELATION_TYPES",
    )

    redis_host: str = Field(default="10.50.1.72", alias="REDIS_HOST")
    redis_port: int = Field(default=6379, alias="REDIS_PORT")
    redis_db: int = Field(default=0, alias="REDIS_DB")
    redis_password: str | None = Field(default=None, alias="REDIS_PASSWORD")

    neo4j_uri: str = Field(default="bolt://10.50.1.72:7687", alias="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", alias="NEO4J_USER")
    neo4j_password: str = Field(default="lightrag123", alias="NEO4J_PASSWORD")

    upload_dir: str = "storage/uploads"
    mineru_api_url: str = Field(default="https://mineru.net/api/v4", alias="MINERU_API_URL")
    mineru_api_key: str = Field(default="", alias="MINERU_API_KEY")
    mineru_model_version: str = Field(default="vlm", alias="MINERU_MODEL_VERSION")
    mineru_language: str = Field(default="ch", alias="MINERU_LANGUAGE")
    lsky_api_url: str = Field(default="http://10.50.1.72:8089/api/v1", alias="LSKY_API_URL")
    lsky_api_token: str = Field(default="", alias="LSKY_API_TOKEN")
    mineru_poll_interval_seconds: float = 2.0
    mineru_poll_timeout_seconds: int = 300
    worker_poll_timeout_seconds: int = 5
    document_task_max_retries: int = 2

    # Admin配置
    admin_username: str = Field(default="", alias="ADMIN_USERNAME")
    admin_password: str = Field(default="", alias="ADMIN_PASSWORD")
    
    # 日志配置
    log_dir: str = Field(default="logs", alias="LOG_DIR")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")


@lru_cache
def get_settings() -> Settings:
    return Settings()
