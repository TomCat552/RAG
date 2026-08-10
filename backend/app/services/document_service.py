from __future__ import annotations

import logging
import shutil
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile
from sqlalchemy import delete, insert, select

from app.core.settings import get_settings
from app.db.redis import delete_document_progress, enqueue_document_task, get_document_progress, set_document_progress
from app.db.models import Document, DocumentGraphEntity, DocumentGraphRelation, DocumentStatus, GraphExtractionJob, GraphExtractionStatus
from app.db.postgres import build_tenant_metadata, session_scope
from app.services.embedding_service import embed_texts
from app.services.graph_service import (
    delete_document_node,
    ensure_graph_job_in_session,
    sync_document_graph,
    sync_document_node,
    update_graph_job,
)

logger = logging.getLogger(__name__)
from app.services.mineru_service import parse_file as parse_with_mineru
from app.services.mineru_service import should_use_mineru


SUPPORTED_EXTENSIONS = {
    ".txt",
    ".md",
    ".pdf",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
    ".xls",
    ".xlsx",
    ".png",
    ".jpg",
    ".jpeg",
    ".jp2",
    ".webp",
    ".gif",
    ".bmp",
}
CHUNK_SIZE = 800


def build_document_response(document: Document, graph_job: object | None = None) -> dict:
    result = {
        "id": document.id,
        "space_id": document.space_id,
        "filename": document.filename,
        "chunk_count": document.chunk_count,
        "status": document.status.value,
        "created_at": document.created_at,
        "progress": get_document_progress(str(document.id)),
        "graph_status": None,
        "graph_error": None,
    }
    if graph_job is not None:
        result["graph_status"] = graph_job.status.value
        result["graph_error"] = graph_job.error_message
    return result


def save_uploaded_document(space_id: UUID, file: UploadFile) -> tuple[Path, str]:
    filename = Path(file.filename or "upload.bin").name
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported document type")

    settings = get_settings()
    target_dir = Path(settings.upload_dir) / str(space_id)
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / filename
    with target_path.open("wb") as handle:
        shutil.copyfileobj(file.file, handle)
    return target_path, filename


def extract_text(file_path: Path) -> str:
    suffix = file_path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return file_path.read_text(encoding="utf-8")
    if should_use_mineru(file_path):
        return parse_with_mineru(file_path)
    raise HTTPException(status_code=422, detail="Document content is empty or unreadable")


def chunk_text(text: str) -> list[str]:
    normalized = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not normalized:
        return []

    chunks: list[str] = []
    buffer = ""
    for paragraph in normalized.split("\n"):
        candidate = paragraph if not buffer else f"{buffer}\n{paragraph}"
        if len(candidate) <= CHUNK_SIZE:
            buffer = candidate
            continue
        if buffer:
            chunks.append(buffer)
            buffer = ""
        while len(paragraph) > CHUNK_SIZE:
            chunks.append(paragraph[:CHUNK_SIZE])
            paragraph = paragraph[CHUNK_SIZE:]
        buffer = paragraph
    if buffer:
        chunks.append(buffer)
    return chunks


def store_document(space_id: UUID, schema_name: str, uploaded_by: UUID, file: UploadFile) -> dict:
    target_path, filename = save_uploaded_document(space_id, file)

    with session_scope() as session:
        document = Document(
            space_id=space_id,
            filename=filename,
            file_path=str(target_path),
            chunk_count=0,
            status=DocumentStatus.PROCESSING,
            uploaded_by=uploaded_by,
        )
        session.add(document)
        session.flush()
        sync_document_node(
            document_id=document.id,
            space_id=document.space_id,
            uploaded_by=document.uploaded_by,
            filename=document.filename,
            file_path=document.file_path,
            chunk_count=document.chunk_count,
            status=document.status.value,
            created_at=document.created_at,
        )
        ensure_graph_job_in_session(session, document.id, document.space_id)
        document_id = document.id
        max_attempts = get_settings().document_task_max_retries + 1
        set_document_progress(
            str(document_id),
            {
                "stage": "QUEUED",
                "attempt": 0,
                "max_attempts": max_attempts,
                "message": "任务已入队，等待 worker 处理",
                "last_error": None,
            },
        )
        result = build_document_response(document)

    enqueue_document_task(
        {
            "document_id": str(document_id),
            "space_id": str(space_id),
            "schema_name": schema_name,
            "uploaded_by": str(uploaded_by),
            "file_path": str(target_path),
            "filename": filename,
            "attempt": 1,
        }
    )
    update_graph_job(document_id=document_id, space_id=space_id, status=GraphExtractionStatus.PENDING, error_message=None)
    return result


def process_document_task(document_id: UUID, space_id: UUID, schema_name: str, file_path: str, filename: str) -> None:
    target_path = Path(file_path)
    settings = get_settings()
    progress = get_document_progress(str(document_id))
    max_attempts = progress["max_attempts"] if progress else settings.document_task_max_retries + 1
    update_graph_job(document_id=document_id, space_id=space_id, status=GraphExtractionStatus.PROCESSING, error_message=None)

    set_document_progress(
        str(document_id),
        {
            "stage": "PARSING",
            "attempt": progress["attempt"] if progress else 1,
            "max_attempts": max_attempts,
            "message": "MinerU / 文本解析中",
            "last_error": None,
        },
    )
    text = extract_text(target_path)

    # 图片上传到图床（在切分和向量化之前，确保后续流程使用最终内容）
    from app.services.lsky_service import upload_and_replace_images
    from app.services.mineru_service import get_parsed_dir
    try:
        parsed_dir = get_parsed_dir(target_path)
        if parsed_dir.exists():
            image_base_dir = parsed_dir
        else:
            image_base_dir = Path(settings.upload_dir) / str(space_id)

        logger.info("[Document Processing] Image base directory: %s", image_base_dir)
        text = upload_and_replace_images(document_id, text, image_base_dir)
    except Exception as e:
        logger.warning("Failed to process document images: %s", e)
        import traceback
        traceback.print_exc()

    set_document_progress(
        str(document_id),
        {
            "stage": "CHUNKING",
            "attempt": progress["attempt"] if progress else 1,
            "max_attempts": max_attempts,
            "message": "文本切分中",
            "last_error": None,
        },
    )
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("Document content is empty after parsing")

    set_document_progress(
        str(document_id),
        {
            "stage": "EMBEDDING",
            "attempt": progress["attempt"] if progress else 1,
            "max_attempts": max_attempts,
            "message": "向量生成中",
            "last_error": None,
        },
    )
    embeddings = embed_texts(chunks)

    metadata = build_tenant_metadata(schema_name)
    chunks_table = metadata.tables[f"{schema_name}.chunks"]

    set_document_progress(
        str(document_id),
        {
            "stage": "INDEXING",
            "attempt": progress["attempt"] if progress else 1,
            "max_attempts": max_attempts,
            "message": "向量写库中",
            "last_error": None,
        },
    )

    with session_scope() as session:
        document = session.scalar(
            select(Document).where(Document.id == document_id, Document.space_id == space_id)
        )
        if not document:
            raise ValueError("Document record not found")
        session.execute(delete(chunks_table).where(chunks_table.c.document_id == document_id))
        session.execute(
            insert(chunks_table),
            [
                {
                    "document_id": document_id,
                    "content": chunk,
                    "embedding": embeddings[index],
                    "metadata": {"filename": filename, "chunk_index": index},
                }
                for index, chunk in enumerate(chunks)
            ],
        )
        document.chunk_count = len(chunks)
        document.status = DocumentStatus.COMPLETED
        sync_document_node(
            document_id=document.id,
            space_id=document.space_id,
            uploaded_by=document.uploaded_by,
            filename=document.filename,
            file_path=document.file_path,
            chunk_count=document.chunk_count,
            status=document.status.value,
            created_at=document.created_at,
        )

    set_document_progress(
        str(document_id),
        {
            "stage": "GRAPH_SYNC",
            "attempt": progress["attempt"] if progress else 1,
            "max_attempts": max_attempts,
            "message": "知识图谱抽取中",
            "last_error": None,
        },
    )
    try:
        graph_stats = sync_document_graph(
            document_id=document_id,
            space_id=space_id,
            filename=filename,
            chunks=[
                {
                    "content": chunk,
                    "chunk_index": index,
                }
                for index, chunk in enumerate(chunks)
            ],
        )
        update_graph_job(
            document_id=document_id,
            space_id=space_id,
            status=GraphExtractionStatus.COMPLETED,
            chunk_count=graph_stats["chunk_count"],
            entity_count=graph_stats["entity_count"],
            relation_count=graph_stats["relation_count"],
            aliases_merged=graph_stats["aliases_merged"],
            error_message=None,
        )
    except Exception as exc:
        logger.warning("Graph sync failed for document %s, continuing: %s", document_id, exc)
        update_graph_job(
            document_id=document_id,
            space_id=space_id,
            status=GraphExtractionStatus.FAILED,
            error_message=str(exc),
        )
    
    set_document_progress(
        str(document_id),
        {
            "stage": "COMPLETED",
            "attempt": progress["attempt"] if progress else 1,
            "max_attempts": max_attempts,
            "message": "处理完成",
            "last_error": None,
        },
    )


def mark_document_failed(document_id: UUID, space_id: UUID) -> None:
    with session_scope() as session:
        document = session.scalar(
            select(Document).where(Document.id == document_id, Document.space_id == space_id)
        )
        if document:
            document.status = DocumentStatus.FAILED
            sync_document_node(
                document_id=document.id,
                space_id=document.space_id,
                uploaded_by=document.uploaded_by,
                filename=document.filename,
                file_path=document.file_path,
                chunk_count=document.chunk_count,
                status=document.status.value,
                created_at=document.created_at,
            )
            update_graph_job(
                document_id=document.id,
                space_id=document.space_id,
                status=GraphExtractionStatus.FAILED,
                error_message="Document processing failed before graph extraction completed",
            )


def get_document_stats(space_id: UUID) -> dict:
    """获取文档统计数据"""
    with session_scope() as session:
        from sqlalchemy import func
        
        # 总文档数
        total = session.scalar(
            select(func.count()).where(Document.space_id == space_id)
        )
        
        # 各状态文档数
        completed = session.scalar(
            select(func.count()).where(
                Document.space_id == space_id,
                Document.status == DocumentStatus.COMPLETED
            )
        )
        
        processing = session.scalar(
            select(func.count()).where(
                Document.space_id == space_id,
                Document.status == DocumentStatus.PROCESSING
            )
        )
        
        failed = session.scalar(
            select(func.count()).where(
                Document.space_id == space_id,
                Document.status == DocumentStatus.FAILED
            )
        )
        
        # 总 chunk 数
        total_chunks = session.scalar(
            select(func.sum(Document.chunk_count)).where(
                Document.space_id == space_id,
                Document.status == DocumentStatus.COMPLETED
            )
        ) or 0
        
        return {
            "total": total,
            "completed": completed,
            "processing": processing,
            "failed": failed,
            "total_chunks": total_chunks,
        }


def list_documents(space_id: UUID, page: int = 1, page_size: int = 20, keyword: str | None = None) -> dict:
    """列出文档（支持分页和搜索）"""
    with session_scope() as session:
        query = select(Document).where(Document.space_id == space_id)
        
        # 搜索过滤
        if keyword:
            query = query.where(Document.filename.ilike(f"%{keyword}%"))
        
        # 获取总数
        from sqlalchemy import func
        count_query = select(func.count()).select_from(query.subquery())
        total = session.scalar(count_query)
        
        # 分页查询
        offset = (page - 1) * page_size
        rows = session.execute(
            query.order_by(Document.created_at.desc())
            .offset(offset)
            .limit(page_size)
        ).scalars().all()

        # 批量查询图谱 job，避免 N+1
        doc_ids = [row.id for row in rows]
        jobs = session.execute(
            select(GraphExtractionJob).where(GraphExtractionJob.document_id.in_(doc_ids))
        ).scalars().all()
        job_map = {job.document_id: job for job in jobs}
        
        return {
            "items": [build_document_response(row, job_map.get(row.id)) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }


def get_document_preview(space_id: UUID, schema_name: str, document_id: UUID) -> dict:
    metadata = build_tenant_metadata(schema_name)
    chunks_table = metadata.tables[f"{schema_name}.chunks"]

    with session_scope() as session:
        document = session.scalar(
            select(Document).where(Document.id == document_id, Document.space_id == space_id)
        )
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        rows = session.execute(
            select(chunks_table.c.content, chunks_table.c.metadata)
            .where(chunks_table.c.document_id == document_id)
            .order_by(chunks_table.c.created_at.asc())
        ).mappings().all()

    sorted_rows = sorted(rows, key=lambda item: int(item["metadata"].get("chunk_index", 0)))
    content = "\n\n".join(item["content"] for item in sorted_rows)
    return {
        "document_id": document.id,
        "filename": document.filename,
        "content": content,
    }


def delete_document(space_id: UUID, schema_name: str, document_id: UUID) -> None:
    """删除文档及其向量数据和图床图片"""
    metadata = build_tenant_metadata(schema_name)
    chunks_table = metadata.tables[f"{schema_name}.chunks"]
    
    # 先删除图床图片（在删除文档记录之前）
    from app.services.lsky_service import delete_document_images
    try:
        delete_document_images(document_id)
    except Exception as e:
        logger.warning("Failed to delete document images from Lsky: %s", e)
    
    with session_scope() as session:
        # 查找文档
        document = session.scalar(
            select(Document).where(Document.id == document_id, Document.space_id == space_id)
        )
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # 删除租户 schema 中的 chunks（向量数据）
        session.execute(
            delete(chunks_table).where(chunks_table.c.document_id == document_id)
        )

        # 删除 PG 中的图谱映射数据
        session.execute(delete(DocumentGraphRelation).where(DocumentGraphRelation.document_id == document_id))
        session.execute(delete(DocumentGraphEntity).where(DocumentGraphEntity.document_id == document_id))
        
        # 删除文档记录（会级联删除 document_images 表中的关联记录）
        delete_document_node(document_id)
        session.delete(document)
        
        # 删除上传的文件
        file_path = Path(document.file_path)
        if file_path.exists():
            try:
                file_path.unlink()
            except Exception as e:
                logger.warning("Failed to delete file %s: %s", file_path, e)
        
        # 清理 Redis 中的进度信息
        delete_document_progress(str(document_id))


def batch_delete_documents(space_id: UUID, schema_name: str, document_ids: list[UUID]) -> dict:
    """批量删除文档"""
    deleted_count = 0
    failed_ids = []
    
    for doc_id in document_ids:
        try:
            delete_document(space_id, schema_name, doc_id)
            deleted_count += 1
        except Exception as e:
            logger.warning("Failed to delete document %s: %s", doc_id, e)
            failed_ids.append(str(doc_id))
    
    return {
        "deleted_count": deleted_count,
        "failed_count": len(failed_ids),
        "failed_ids": failed_ids,
    }


def batch_upload_documents(space_id: UUID, schema_name: str, uploaded_by: UUID, files: list[UploadFile]) -> dict:
    """批量上传文档"""
    success_count = 0
    failed_count = 0
    failed_files = []
    results = []
    
    for file in files:
        try:
            result = store_document(space_id, schema_name, uploaded_by, file)
            results.append(result)
            success_count += 1
        except Exception as e:
            logger.warning("Failed to upload document %s: %s", file.filename, e)
            failed_count += 1
            failed_files.append(file.filename or "unknown")
    
    return {
        "success_count": success_count,
        "failed_count": failed_count,
        "failed_files": failed_files,
        "results": results,
    }
