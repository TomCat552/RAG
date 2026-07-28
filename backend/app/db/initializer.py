from __future__ import annotations

from app.db.postgres import create_public_tables, ensure_extensions


def initialize_database() -> None:
    ensure_extensions()
    create_public_tables()
