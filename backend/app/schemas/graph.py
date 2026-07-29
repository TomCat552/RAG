from __future__ import annotations

from pydantic import BaseModel


class GraphSyncResponse(BaseModel):
    synced_users: int
    synced_spaces: int
    synced_memberships: int
    synced_documents: int
    synced_chunks: int
    synced_entities: int = 0
    synced_relations: int = 0
