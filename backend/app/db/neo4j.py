from __future__ import annotations

import logging

from neo4j import GraphDatabase

from app.core.settings import get_settings

logger = logging.getLogger(__name__)

# 全局驱动实例
_driver = None


def get_driver():
    """获取 Neo4j 驱动实例（单例）"""
    global _driver
    if _driver is None:
        settings = get_settings()
        _driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
            max_connection_pool_size=50,
            connection_acquisition_timeout=30,
        )
    return _driver


def close_driver() -> None:
    """关闭 Neo4j 驱动"""
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def ensure_neo4j_constraints() -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            "CREATE CONSTRAINT tenant_user_id IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT tenant_space_id IF NOT EXISTS FOR (s:Space) REQUIRE s.id IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT tenant_document_id IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT tenant_chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT tenant_entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE"
        )
