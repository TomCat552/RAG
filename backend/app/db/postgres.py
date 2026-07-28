from __future__ import annotations

import re
from contextlib import contextmanager
from typing import Iterator

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Column, DateTime, Index, MetaData, Table, Text, create_engine, func, text
from sqlalchemy.engine import Connection
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Session, sessionmaker

from app.core.settings import get_settings
from app.db.base import Base


SCHEMA_PATTERN = re.compile(r"^(space|shared)_[0-9a-f]{12}$")


def validate_schema_name(schema_name: str) -> str:
    if not SCHEMA_PATTERN.fullmatch(schema_name):
        raise ValueError("Invalid tenant schema name")
    return schema_name


def build_database_url() -> str:
    settings = get_settings()
    return (
        f"postgresql+psycopg://{settings.pg_user}:{settings.pg_password}"
        f"@{settings.pg_host}:{settings.pg_port}/{settings.pg_database}"
    )


engine = create_engine(
    build_database_url(),
    future=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False, class_=Session)


@contextmanager
def session_scope() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_session() -> Session:
    return SessionLocal()


def ensure_extensions() -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))


def create_public_tables() -> None:
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def build_tenant_metadata(schema_name: str) -> MetaData:
    settings = get_settings()
    metadata = MetaData(schema=schema_name)
    chunks = Table(
        "chunks",
        metadata,
        Column("id", PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
        Column("document_id", PGUUID(as_uuid=True), nullable=False),
        Column("content", Text, nullable=False),
        Column("embedding", Vector(settings.embedding_dimension)),
        Column("metadata", JSON, nullable=False, server_default=text("'{}'::jsonb")),
        Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    )
    Index("chunks_document_idx", chunks.c.document_id)
    Index(
        "chunks_embedding_idx",
        chunks.c.embedding,
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    return metadata


def create_tenant_schema_with_connection(connection: Connection, schema_name: str) -> None:
    safe_name = validate_schema_name(schema_name)
    metadata = build_tenant_metadata(safe_name)
    connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{safe_name}"'))
    metadata.create_all(bind=connection)


def create_tenant_schema(schema_name: str) -> None:
    with engine.begin() as connection:
        create_tenant_schema_with_connection(connection, schema_name)
