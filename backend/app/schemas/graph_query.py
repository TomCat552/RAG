from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class GraphExtractionJobResponse(BaseModel):
    document_id: str
    space_id: str
    status: str
    model: str | None = None
    chunk_count: int
    entity_count: int
    relation_count: int
    aliases_merged: int
    error_message: str | None = None
    updated_at: datetime


class GraphNodeResponse(BaseModel):
    id: str
    label: str
    node_type: str
    degree: int = 0
    description: str | None = None
    document_count: int = 0
    aliases: list[str] = []


class GraphEdgeResponse(BaseModel):
    source: str
    target: str
    relation_type: str
    description: str | None = None
    weight: int = 1


class GraphOverviewResponse(BaseModel):
    space_id: str
    entity_count: int
    relation_count: int
    chunk_count: int
    document_count: int
    jobs: list[GraphExtractionJobResponse]
    top_entities: list[GraphNodeResponse]
    edges: list[GraphEdgeResponse]


class GraphEntityDetailResponse(BaseModel):
    entity: GraphNodeResponse
    neighbors: list[GraphNodeResponse]
    relations: list[GraphEdgeResponse]
    documents: list[dict]


class GraphNormalizeResponse(BaseModel):
    merged_groups: int
    affected_entities: int
