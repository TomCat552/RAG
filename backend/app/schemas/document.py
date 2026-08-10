from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: UUID
    space_id: UUID
    filename: str
    chunk_count: int
    status: str
    created_at: datetime
    progress: dict | None = None
    graph_status: str | None = None
    graph_error: str | None = None


class UploadDocumentResponse(DocumentResponse):
    pass


class DocumentPreviewResponse(BaseModel):
    document_id: UUID
    filename: str
    content: str


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class BatchDeleteRequest(BaseModel):
    document_ids: list[UUID] = Field(min_length=1, max_length=100)


class BatchUploadResponse(BaseModel):
    success_count: int
    failed_count: int
    failed_files: list[str]
    results: list[DocumentResponse]
