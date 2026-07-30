from __future__ import annotations

from fastapi import APIRouter, File, Query, Response, UploadFile
from uuid import UUID

from app.api.deps import CurrentUser
from app.api.space_deps import SpaceAccess, SpaceAdminAccess, SpaceMemberAccess, SpaceWriteAccess
from app.schemas.document import BatchDeleteRequest, BatchUploadResponse, DocumentListResponse, DocumentPreviewResponse, DocumentResponse, UploadDocumentResponse
from app.schemas.member import MemberCreateRequest, MemberResponse, MemberRoleUpdateRequest
from app.schemas.query import QueryRequest, QueryResponse
from app.schemas.space import SpaceCreateRequest, SpaceResponse
from app.services.document_service import batch_delete_documents, batch_upload_documents, delete_document, get_document_preview, get_document_stats, list_documents, store_document
from app.services.query_service import query_space
from app.services.space_service import add_member_by_username, create_space, delete_space, list_members, list_shared_spaces, list_spaces, remove_member, update_member_role


router = APIRouter()


@router.post("", response_model=SpaceResponse, status_code=201)
def create_space_endpoint(payload: SpaceCreateRequest, user: CurrentUser) -> dict:
    return create_space(user["id"], payload.name, payload.is_shared)


@router.get("", response_model=list[SpaceResponse])
def list_spaces_endpoint(user: CurrentUser) -> list[dict]:
    return list_spaces(user["id"])


@router.get("/shared", response_model=list[SpaceResponse])
def list_shared_spaces_endpoint() -> list[dict]:
    return list_shared_spaces()


@router.delete("/{space_id}")
def delete_space_endpoint(space_id: UUID, user: CurrentUser) -> Response:
    """删除空间 - 仅空间所有者或管理员可操作"""
    delete_space(space_id, user["id"])
    return Response(status_code=204)


@router.post("/{space_id}/documents", response_model=UploadDocumentResponse, status_code=201)
def upload_document_endpoint(file: UploadFile = File(...), access: SpaceWriteAccess = ..., user: CurrentUser = ...) -> dict:
    """上传文档 - 成员和管理员可操作，只读不可"""
    return store_document(access["space_id"], access["schema_name"], user["id"], file)


@router.post("/{space_id}/documents/batch-upload", response_model=BatchUploadResponse, status_code=201)
def batch_upload_documents_endpoint(files: list[UploadFile] = File(...), access: SpaceWriteAccess = ..., user: CurrentUser = ...) -> dict:
    """批量上传文档 - 成员和管理员可操作，只读不可"""
    return batch_upload_documents(access["space_id"], access["schema_name"], user["id"], files)


@router.get("/{space_id}/documents", response_model=DocumentListResponse)
def list_documents_endpoint(
    access: SpaceAccess = ...,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    keyword: str | None = Query(default=None),
) -> dict:
    """查看文档列表 - 所有有权限的用户可操作"""
    return list_documents(access["space_id"], page, page_size, keyword)


@router.get("/{space_id}/documents/stats")
def get_document_stats_endpoint(access: SpaceAccess = ...) -> dict:
    """获取文档统计数据 - 所有有权限的用户可操作"""
    return get_document_stats(access["space_id"])


@router.delete("/{space_id}/documents/{document_id}")
def delete_document_endpoint(document_id: UUID, access: SpaceAdminAccess = ...) -> Response:
    """删除文档 - 仅管理员可操作"""
    delete_document(access["space_id"], access["schema_name"], document_id)
    return Response(status_code=204)


@router.post("/{space_id}/documents/batch-delete")
def batch_delete_documents_endpoint(
    payload: BatchDeleteRequest,
    access: SpaceAdminAccess = ...,
) -> dict:
    """批量删除文档 - 仅管理员可操作"""
    return batch_delete_documents(access["space_id"], access["schema_name"], payload.document_ids)


@router.get("/{space_id}/documents/{document_id}/preview", response_model=DocumentPreviewResponse)
def preview_document_endpoint(document_id: UUID, access: SpaceAccess = ...) -> dict:
    """预览文档 - 所有有权限的用户可操作"""
    return get_document_preview(access["space_id"], access["schema_name"], document_id)


@router.get("/{space_id}/members", response_model=list[MemberResponse])
def list_members_endpoint(access: SpaceAccess = ...) -> list[dict]:
    """查看成员列表 - 所有有权限的用户可操作"""
    return list_members(access["space_id"])


@router.post("/{space_id}/members", response_model=MemberResponse, status_code=201)
def add_member_endpoint(payload: MemberCreateRequest, access: SpaceAdminAccess = ...) -> dict:
    """添加成员 - 仅管理员可操作"""
    return add_member_by_username(access["space_id"], payload.username, payload.role)


@router.put("/{space_id}/members/{user_id}", response_model=MemberResponse)
def update_member_role_endpoint(
    space_id: UUID,
    user_id: UUID,
    payload: MemberRoleUpdateRequest,
    access: SpaceAdminAccess = ...,
) -> dict:
    """修改成员角色 - 仅管理员可操作"""
    return update_member_role(space_id, user_id, payload.role)


@router.delete("/{space_id}/members/{user_id}")
def remove_member_endpoint(
    space_id: UUID,
    user_id: UUID,
    access: SpaceAdminAccess = ...,
) -> Response:
    """移除成员 - 仅管理员可操作"""
    remove_member(space_id, user_id)
    return Response(status_code=204)


@router.post("/{space_id}/query", response_model=QueryResponse)
def query_space_endpoint(payload: QueryRequest, access: SpaceAccess = ...) -> dict:
    """查询知识库 - 所有有权限的用户可操作"""
    return {"hits": query_space(access["schema_name"], payload.question, payload.top_k)}
