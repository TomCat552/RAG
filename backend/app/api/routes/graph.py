from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query

from app.api.deps import CurrentUser
from app.schemas.graph import GraphSyncResponse
from app.schemas.graph_query import GraphEntityDetailResponse, GraphExtractionJobResponse, GraphNormalizeResponse, GraphOverviewResponse
from app.api.space_deps import SpaceAccess, SpaceAdminAccess
from app.services.config_service import is_superadmin
from app.services.graph_service import get_entity_graph_detail, get_graph_jobs, get_space_graph, normalize_space_graph_with_ai_and_persist, resync_document_graph, sync_pg_to_graph


router = APIRouter()


@router.post("/sync", response_model=GraphSyncResponse)
def sync_graph_endpoint(user: CurrentUser) -> dict:
    if not is_superadmin(user["id"]):
        raise HTTPException(status_code=403, detail="Only superadmin can sync graph data")
    return sync_pg_to_graph()


@router.get("/spaces/{space_id}", response_model=GraphOverviewResponse)
def get_space_graph_endpoint(
    access: SpaceAccess = ...,
    limit: int = Query(default=20, ge=1, le=100),
) -> dict:
    return get_space_graph(access["space_id"], limit)


@router.get("/spaces/{space_id}/jobs", response_model=list[GraphExtractionJobResponse])
def list_graph_jobs_endpoint(access: SpaceAccess = ...) -> list[dict]:
    return get_graph_jobs(access["space_id"])


@router.get("/spaces/{space_id}/entities/{entity_id}", response_model=GraphEntityDetailResponse)
def get_entity_detail_endpoint(
    entity_id: str,
    access: SpaceAccess = ...,
    limit: int = Query(default=20, ge=1, le=100),
) -> dict:
    return get_entity_graph_detail(access["space_id"], entity_id, limit)


@router.post("/spaces/{space_id}/normalize", response_model=GraphNormalizeResponse)
def normalize_space_graph_endpoint(access: SpaceAdminAccess = ...) -> dict:
    return normalize_space_graph_with_ai_and_persist(access["space_id"])


@router.post("/spaces/{space_id}/documents/{document_id}/resync")
def resync_document_graph_endpoint(
    space_id: UUID,
    document_id: UUID,
    access: SpaceAdminAccess = ...,
) -> dict:
    return resync_document_graph(document_id=document_id, space_id=space_id)
