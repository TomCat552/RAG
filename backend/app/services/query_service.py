from __future__ import annotations

from sqlalchemy import select

from app.core.settings import get_settings
from app.db.postgres import build_tenant_metadata, session_scope
from app.services.embedding_service import embed_text
from app.services.reranker_service import rerank


def query_space(schema_name: str, question: str, top_k: int) -> list[dict]:
    metadata = build_tenant_metadata(schema_name)
    chunks_table = metadata.tables[f"{schema_name}.chunks"]
    query_embedding = embed_text(question.strip())
    distance_expr = chunks_table.c.embedding.cosine_distance(query_embedding)
    settings = get_settings()
    recall_k = max(top_k, settings.reranker_top_n)
    stmt = (
        select(
            chunks_table.c.document_id,
            chunks_table.c.content,
            chunks_table.c.metadata,
            distance_expr.label("distance"),
        )
        .where(chunks_table.c.embedding.is_not(None))
        .order_by(distance_expr.asc(), chunks_table.c.created_at.desc())
        .limit(recall_k)
    )

    with session_scope() as session:
        rows = session.execute(stmt).mappings().all()
        candidates = [
            {
                "document_id": str(row["document_id"]),
                "filename": row["metadata"].get("filename", ""),
                "chunk_index": row["metadata"].get("chunk_index", 0),
                "content": row["content"],
                "vector_score": float(1 - row["distance"]),
            }
            for row in rows
        ]
    if not candidates:
        return []

    rerank_results = rerank(
        query=question.strip(),
        documents=[item["content"] for item in candidates],
        top_n=min(top_k, len(candidates)),
    )

    if rerank_results is None:
        return [
            {
                "document_id": item["document_id"],
                "filename": item["filename"],
                "chunk_index": item["chunk_index"],
                "content": item["content"],
                "score": item["vector_score"],
            }
            for item in candidates[:top_k]
        ]

    ranked_hits: list[dict] = []
    for item in rerank_results:
        index = item.get("index")
        if index is None or index >= len(candidates):
            continue
        candidate = candidates[index]
        ranked_hits.append(
            {
                "document_id": candidate["document_id"],
                "filename": candidate["filename"],
                "chunk_index": candidate["chunk_index"],
                "content": candidate["content"],
                "score": float(item.get("relevance_score", candidate["vector_score"])),
            }
        )
    return ranked_hits
