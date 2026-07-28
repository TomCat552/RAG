from __future__ import annotations

from neo4j import GraphDatabase

from app.core.settings import get_settings


def get_driver():
    settings = get_settings()
    return GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))


def ensure_neo4j_constraints() -> None:
    driver = get_driver()
    try:
        with driver.session() as session:
            session.run(
                "CREATE CONSTRAINT tenant_space_id IF NOT EXISTS FOR (s:Space) REQUIRE s.id IS UNIQUE"
            )
            session.run(
                "CREATE CONSTRAINT tenant_entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE"
            )
    finally:
        driver.close()
