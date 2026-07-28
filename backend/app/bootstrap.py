from __future__ import annotations

from app.db.initializer import initialize_database
from app.db.neo4j import ensure_neo4j_constraints
from app.db.redis import ping_redis
from app.services.config_service import init_system_configs, ensure_superadmin


def bootstrap_application() -> None:
    initialize_database()
    ensure_neo4j_constraints()
    ping_redis()
    init_system_configs()
    ensure_superadmin()
