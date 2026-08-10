from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.db.models import (
    Document,
    DocumentGraphEntity,
    DocumentGraphRelation,
    GraphExtractionJob,
    GraphExtractionStatus,
    Space,
    SpaceMember,
    User,
)
from app.db.neo4j import get_driver
from app.db.postgres import build_tenant_metadata, session_scope
from app.services.graph_extraction_service import extract_chunk_graph, normalize_space_graph_with_ai

logger = logging.getLogger(__name__)


def _entity_id(space_id: UUID, name: str, entity_type: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"entity:{space_id}:{entity_type.casefold()}:{name.casefold()}"))


def _chunk_id(document_id: UUID, chunk_index: int) -> str:
    return str(uuid5(NAMESPACE_URL, f"chunk:{document_id}:{chunk_index}"))


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _graph_model_name() -> str | None:
    from app.services.config_service import get_config

    return get_config("GRAPH_MODEL")


def _serialize_job(job: GraphExtractionJob) -> dict:
    return {
        "document_id": str(job.document_id),
        "space_id": str(job.space_id),
        "status": job.status.value,
        "model": job.model,
        "chunk_count": job.chunk_count,
        "entity_count": job.entity_count,
        "relation_count": job.relation_count,
        "aliases_merged": job.aliases_merged,
        "error_message": job.error_message,
        "updated_at": job.updated_at,
    }


def replace_document_graph_mappings(
    *,
    document_id: UUID,
    space_id: UUID,
    entity_rows: list[dict],
    relation_rows: list[dict],
) -> None:
    with session_scope() as session:
        session.execute(delete(DocumentGraphRelation).where(DocumentGraphRelation.document_id == document_id))
        session.execute(delete(DocumentGraphEntity).where(DocumentGraphEntity.document_id == document_id))

        for row in entity_rows:
            session.add(
                DocumentGraphEntity(
                    id=uuid4(),
                    document_id=document_id,
                    space_id=space_id,
                    entity_id=row["entity_id"],
                    entity_name=row["entity_name"],
                    entity_type=row["entity_type"],
                    mention_count=row["mention_count"],
                )
            )

        for row in relation_rows:
            session.add(
                DocumentGraphRelation(
                    id=uuid4(),
                    document_id=document_id,
                    space_id=space_id,
                    chunk_index=row["chunk_index"],
                    source_entity_id=row["source_entity_id"],
                    source_entity_name=row["source_entity_name"],
                    target_entity_id=row["target_entity_id"],
                    target_entity_name=row["target_entity_name"],
                    relation_type=row["relation_type"],
                    description=row.get("description"),
                )
            )


def ensure_graph_job(document_id: UUID, space_id: UUID) -> None:
    with session_scope() as session:
        ensure_graph_job_in_session(session, document_id, space_id)


def ensure_graph_job_in_session(session: Session, document_id: UUID, space_id: UUID) -> None:
    job = session.scalar(select(GraphExtractionJob).where(GraphExtractionJob.document_id == document_id))
    if job:
        job.space_id = space_id
        job.model = _graph_model_name()
        return
    session.add(
        GraphExtractionJob(
            id=uuid4(),
            document_id=document_id,
            space_id=space_id,
            status=GraphExtractionStatus.PENDING,
            model=_graph_model_name(),
        )
    )


def update_graph_job(
    *,
    document_id: UUID,
    status: GraphExtractionStatus,
    space_id: UUID | None = None,
    chunk_count: int | None = None,
    entity_count: int | None = None,
    relation_count: int | None = None,
    aliases_merged: int | None = None,
    error_message: str | None = None,
) -> None:
    with session_scope() as session:
        job = session.scalar(select(GraphExtractionJob).where(GraphExtractionJob.document_id == document_id))
        if not job:
            if space_id is None:
                raise HTTPException(status_code=404, detail="Graph extraction job not found")
            job = GraphExtractionJob(
                id=uuid4(),
                document_id=document_id,
                space_id=space_id,
                status=status,
                model=_graph_model_name(),
                chunk_count=chunk_count or 0,
                entity_count=entity_count or 0,
                relation_count=relation_count or 0,
                aliases_merged=aliases_merged or 0,
                error_message=error_message,
                updated_at=_utc_now(),
            )
            session.add(job)
            return
        job.status = status
        job.model = _graph_model_name()
        if chunk_count is not None:
            job.chunk_count = chunk_count
        if entity_count is not None:
            job.entity_count = entity_count
        if relation_count is not None:
            job.relation_count = relation_count
        if aliases_merged is not None:
            job.aliases_merged = aliases_merged
        job.error_message = error_message
        job.updated_at = _utc_now()


def get_graph_jobs(space_id: UUID) -> list[dict]:
    with session_scope() as session:
        jobs = session.execute(
            select(GraphExtractionJob)
            .where(GraphExtractionJob.space_id == space_id)
            .order_by(GraphExtractionJob.updated_at.desc())
        ).scalars().all()
        return [_serialize_job(job) for job in jobs]


def sync_user_node(*, user_id: UUID, username: str, role: str, status: str, created_at: object) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MERGE (u:User {id: $user_id})
            SET u.username = $username,
                u.role = $role,
                u.status = $status,
                u.created_at = $created_at
            """,
            user_id=str(user_id),
            username=username,
            role=role,
            status=status,
            created_at=str(created_at),
        )


def sync_space_node(
    *,
    space_id: UUID,
    name: str,
    owner_id: UUID,
    schema_name: str,
    is_shared: bool,
    status: str,
    created_at: object,
) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MERGE (s:Space {id: $space_id})
            SET s.name = $name,
                s.owner_id = $owner_id,
                s.schema_name = $schema_name,
                s.is_shared = $is_shared,
                s.status = $status,
                s.created_at = $created_at
            """,
            space_id=str(space_id),
            name=name,
            owner_id=str(owner_id),
            schema_name=schema_name,
            is_shared=is_shared,
            status=status,
            created_at=str(created_at),
        )


def sync_membership(*, user_id: UUID, space_id: UUID, role: str, status: str, assigned_at: object) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MERGE (u:User {id: $user_id})
            MERGE (s:Space {id: $space_id})
            MERGE (u)-[r:MEMBER_OF]->(s)
            SET r.role = $role,
                r.status = $status,
                r.assigned_at = $assigned_at
            """,
            user_id=str(user_id),
            space_id=str(space_id),
            role=role,
            status=status,
            assigned_at=str(assigned_at),
        )


def delete_membership(user_id: UUID, space_id: UUID) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MATCH (u:User {id: $user_id})-[r:MEMBER_OF]->(s:Space {id: $space_id})
            DELETE r
            """,
            user_id=str(user_id),
            space_id=str(space_id),
        )


def sync_document_node(
    *,
    document_id: UUID,
    space_id: UUID,
    uploaded_by: UUID,
    filename: str,
    file_path: str,
    chunk_count: int,
    status: str,
    created_at: object,
) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MERGE (d:Document {id: $document_id})
            SET d.filename = $filename,
                d.file_path = $file_path,
                d.chunk_count = $chunk_count,
                d.status = $status,
                d.created_at = $created_at,
                d.uploaded_by = $uploaded_by,
                d.space_id = $space_id
            WITH d
            MATCH (s:Space {id: $space_id})
            MERGE (d)-[:IN_SPACE]->(s)
            WITH d
            MATCH (u:User {id: $uploaded_by})
            MERGE (u)-[:UPLOADED]->(d)
            """,
            document_id=str(document_id),
            space_id=str(space_id),
            uploaded_by=str(uploaded_by),
            filename=filename,
            file_path=file_path,
            chunk_count=chunk_count,
            status=status,
            created_at=str(created_at),
        )


def _extract_with_retry(chunk_content: str, max_retries: int = 3) -> object:
    """带重试的图谱抽取，处理限流等临时错误"""
    from app.services.graph_extraction_service import extract_chunk_graph

    last_exc = None
    for attempt in range(max_retries):
        try:
            return extract_chunk_graph(chunk_content)
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                logger.warning("[Graph Extract] Attempt %d failed, retrying in %ds: %s", attempt + 1, wait, exc)
                time.sleep(wait)
    raise last_exc  # type: ignore[misc]


def _get_graph_concurrency() -> int:
    from app.services.config_service import get_config

    value = get_config("GRAPH_CONCURRENCY")
    if value:
        try:
            return max(1, int(value))
        except ValueError:
            pass
    return 5


def sync_document_graph(*, document_id: UUID, space_id: UUID, filename: str, chunks: list[dict]) -> dict:
    driver = get_driver()
    entity_counter = 0
    relation_counter = 0
    alias_merges = 0
    entity_mentions: dict[str, dict] = {}
    relation_rows: list[dict] = []

    concurrency = _get_graph_concurrency()
    logger.info("[Graph Sync] Starting graph sync for document %s, chunks: %d, concurrency: %d", document_id, len(chunks), concurrency)

    # Phase 1: 并发抽取所有 chunk 的图谱
    extractions: dict[int, object] = {}
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        future_to_index = {
            executor.submit(_extract_with_retry, chunk["content"]): int(chunk["chunk_index"])
            for chunk in chunks
        }
        for future in as_completed(future_to_index):
            chunk_index = future_to_index[future]
            try:
                extractions[chunk_index] = future.result()
            except Exception as exc:
                logger.warning("[Graph Sync] Chunk %d extraction failed permanently: %s", chunk_index, exc)
                from app.services.graph_extraction_service import ChunkGraph
                extractions[chunk_index] = ChunkGraph(entities=[], relations=[])

    # Phase 2: 顺序写入 Neo4j
    with driver.session() as session:
        session.run(
            """
            MATCH (d:Document {id: $document_id})-[r:HAS_CHUNK]->(:Chunk)
            DELETE r
            """,
            document_id=str(document_id),
        )
        session.run(
            """
            MATCH (c:Chunk {document_id: $document_id})
            DETACH DELETE c
            """,
            document_id=str(document_id),
        )

        for chunk in chunks:
            chunk_index = int(chunk["chunk_index"])
            chunk_content = chunk["content"]
            chunk_node_id = _chunk_id(document_id, chunk_index)
            extracted = extractions.get(chunk_index)
            if not extracted:
                continue
            entity_types: dict[str, str] = {}

            logger.info("[Graph Sync] Chunk %d: extracted %d entities, %d relations",
                      chunk_index, len(extracted.entities), len(extracted.relations))

            session.run(
                """
                MERGE (c:Chunk {id: $chunk_id})
                SET c.document_id = $document_id,
                    c.space_id = $space_id,
                    c.filename = $filename,
                    c.chunk_index = $chunk_index,
                    c.content = $content
                WITH c
                MATCH (d:Document {id: $document_id})
                MERGE (d)-[:HAS_CHUNK]->(c)
                """,
                chunk_id=chunk_node_id,
                document_id=str(document_id),
                space_id=str(space_id),
                filename=filename,
                chunk_index=chunk_index,
                content=chunk_content,
            )

            for entity in extracted.entities:
                entity_name = " ".join(entity.name.strip().split())
                if not entity_name:
                    continue
                entity_types[entity_name] = entity.entity_type
                entity_id = _entity_id(space_id, entity_name, entity.entity_type)
                entity_counter += 1
                mention_entry = entity_mentions.get(entity_id)
                if mention_entry:
                    mention_entry["mention_count"] += 1
                else:
                    entity_mentions[entity_id] = {
                        "entity_id": entity_id,
                        "entity_name": entity_name,
                        "entity_type": entity.entity_type,
                        "mention_count": 1,
                    }
                session.run(
                    """
                    MERGE (e:Entity {id: $entity_id})
                    SET e.space_id = $space_id,
                        e.name = $name,
                        e.entity_type = $entity_type,
                        e.aliases = CASE
                            WHEN e.aliases IS NULL OR size(e.aliases) = 0 THEN [$name]
                            ELSE e.aliases
                        END,
                        e.description = CASE
                            WHEN $description = '' THEN coalesce(e.description, '')
                            ELSE $description
                        END
                    WITH e
                    MATCH (c:Chunk {id: $chunk_id})
                    MERGE (c)-[r:MENTIONS]->(e)
                    SET r.document_id = $document_id,
                        r.chunk_index = $chunk_index
                    WITH e
                    MATCH (d:Document {id: $document_id})
                    MERGE (d)-[:MENTIONS_ENTITY]->(e)
                    """,
                    entity_id=entity_id,
                    space_id=str(space_id),
                    name=entity_name,
                    entity_type=entity.entity_type,
                    description=entity.description,
                    chunk_id=chunk_node_id,
                    document_id=str(document_id),
                    chunk_index=chunk_index,
                )

            for relation in extracted.relations:
                source_name = " ".join(relation.source.strip().split())
                target_name = " ".join(relation.target.strip().split())
                source_type = entity_types.get(source_name)
                target_type = entity_types.get(target_name)
                if not source_type or not target_type or source_name == target_name:
                    continue
                source_id = _entity_id(space_id, source_name, source_type)
                target_id = _entity_id(space_id, target_name, target_type)
                relation_counter += 1
                relation_rows.append(
                    {
                        "chunk_index": chunk_index,
                        "source_entity_id": source_id,
                        "source_entity_name": source_name,
                        "target_entity_id": target_id,
                        "target_entity_name": target_name,
                        "relation_type": relation.relation_type,
                        "description": relation.description,
                    }
                )
                session.run(
                    """
                    MATCH (source:Entity {id: $source_id})
                    MATCH (target:Entity {id: $target_id})
                    MERGE (source)-[r:RELATED_TO {relation_type: $relation_type, chunk_id: $chunk_id}]->(target)
                    SET r.description = $description,
                        r.document_id = $document_id,
                        r.chunk_index = $chunk_index
                    """,
                    source_id=source_id,
                    target_id=target_id,
                    relation_type=relation.relation_type,
                    chunk_id=chunk_node_id,
                    description=relation.description,
                    document_id=str(document_id),
                    chunk_index=chunk_index,
                )

    logger.info("[Graph Sync] Document %s: total entities=%d, relations=%d, entity_mentions=%d",
              document_id, entity_counter, relation_counter, len(entity_mentions))

    replace_document_graph_mappings(
        document_id=document_id,
        space_id=space_id,
        entity_rows=list(entity_mentions.values()),
        relation_rows=relation_rows,
    )

    logger.info("[Graph Sync] Document %s: wrote %d entity rows, %d relation rows to PG",
              document_id, len(entity_mentions), len(relation_rows))

    return {
        "chunk_count": len(chunks),
        "entity_count": entity_counter,
        "relation_count": relation_counter,
        "aliases_merged": alias_merges,
    }


def normalize_space_graph_with_ai_and_persist(space_id: UUID) -> dict:
    driver = get_driver()
    with driver.session() as session:
        entities = session.run(
            """
            MATCH (e:Entity {space_id: $space_id})
            RETURN e.id AS id,
                   e.name AS name,
                   e.entity_type AS entity_type,
                   coalesce(e.description, '') AS description,
                   coalesce(e.aliases, [e.name]) AS aliases
            ORDER BY e.name ASC
            """,
            space_id=str(space_id),
        ).data()
        relations = session.run(
            """
            MATCH (source:Entity {space_id: $space_id})-[r:RELATED_TO]->(target:Entity {space_id: $space_id})
            RETURN source.id AS source_id,
                   source.name AS source_name,
                   target.id AS target_id,
                   target.name AS target_name,
                   r.relation_type AS relation_type,
                   coalesce(r.description, '') AS description
            ORDER BY source.name ASC, target.name ASC
            """,
            space_id=str(space_id),
        ).data()

    groups = normalize_space_graph_with_ai(entities, relations)
    if not groups:
        return {"merged_groups": 0, "affected_entities": 0}

    entity_lookup = {item["id"]: item for item in entities}
    merged_groups = 0
    affected_entities = 0
    old_to_canonical: dict[str, str] = {}

    driver = get_driver()
    with driver.session() as session:
        consumed_entity_ids: set[str] = set()
        for group in groups:
            entity_ids = [
                entity_id
                for entity_id in group.get("entity_ids", [])
                if entity_id in entity_lookup and entity_id not in consumed_entity_ids
            ]
            if not entity_ids:
                continue
            consumed_entity_ids.update(entity_ids)
            merged_groups += 1
            affected_entities += len(entity_ids)
            canonical_name = str(group.get("canonical_name", "")).strip() or entity_lookup[entity_ids[0]]["name"]
            entity_type = str(group.get("entity_type", "")).strip() or entity_lookup[entity_ids[0]]["entity_type"]
            description = str(group.get("description", "")).strip()
            aliases = sorted({str(alias).strip() for alias in group.get("aliases", []) if str(alias).strip()} | {entity_lookup[entity_id]["name"] for entity_id in entity_ids})
            canonical_id = _entity_id(space_id, canonical_name, entity_type)

            for entity_id in entity_ids:
                if entity_id != canonical_id:
                    old_to_canonical[entity_id] = canonical_id

            session.run(
                """
                MERGE (canonical:Entity {id: $canonical_id})
                SET canonical.space_id = $space_id,
                    canonical.name = $canonical_name,
                    canonical.entity_type = $entity_type,
                    canonical.aliases = $aliases,
                    canonical.description = CASE
                        WHEN $description = '' THEN coalesce(canonical.description, '')
                        ELSE $description
                    END
                """,
                canonical_id=canonical_id,
                space_id=str(space_id),
                canonical_name=canonical_name,
                entity_type=entity_type,
                aliases=aliases,
                description=description,
            )

            for entity_id in entity_ids:
                if entity_id == canonical_id:
                    continue
                session.run(
                    """
                    MATCH (old:Entity {id: $old_id, space_id: $space_id})
                    MATCH (canonical:Entity {id: $canonical_id, space_id: $space_id})
                    OPTIONAL MATCH (chunk:Chunk)-[m:MENTIONS]->(old)
                    FOREACH (_ IN CASE WHEN m IS NULL THEN [] ELSE [1] END |
                        MERGE (chunk)-[newm:MENTIONS]->(canonical)
                        SET newm.document_id = m.document_id,
                            newm.chunk_index = m.chunk_index
                    )
                    OPTIONAL MATCH (doc:Document)-[:MENTIONS_ENTITY]->(old)
                    FOREACH (_ IN CASE WHEN doc IS NULL THEN [] ELSE [1] END |
                        MERGE (doc)-[:MENTIONS_ENTITY]->(canonical)
                    )
                    OPTIONAL MATCH (source:Entity {space_id: $space_id})-[r1:RELATED_TO]->(old)
                    FOREACH (_ IN CASE WHEN r1 IS NULL THEN [] ELSE [1] END |
                        MERGE (source)-[newr1:RELATED_TO {relation_type: r1.relation_type, chunk_id: r1.chunk_id}]->(canonical)
                        SET newr1.description = r1.description,
                            newr1.document_id = r1.document_id,
                            newr1.chunk_index = r1.chunk_index
                    )
                    OPTIONAL MATCH (old)-[r2:RELATED_TO]->(target:Entity {space_id: $space_id})
                    FOREACH (_ IN CASE WHEN r2 IS NULL THEN [] ELSE [1] END |
                        MERGE (canonical)-[newr2:RELATED_TO {relation_type: r2.relation_type, chunk_id: r2.chunk_id}]->(target)
                        SET newr2.description = r2.description,
                            newr2.document_id = r2.document_id,
                            newr2.chunk_index = r2.chunk_index
                    )
                    DETACH DELETE old
                    """,
                    old_id=entity_id,
                    canonical_id=canonical_id,
                    space_id=str(space_id),
                )

    with session_scope() as db_session:
        jobs = db_session.execute(select(GraphExtractionJob).where(GraphExtractionJob.space_id == space_id)).scalars().all()
        for job in jobs:
            job.aliases_merged = affected_entities - merged_groups
            job.updated_at = _utc_now()

    # 同步更新 PG 中的 document_graph_entities 和 document_graph_relations
    if old_to_canonical:
        with session_scope() as db_session:
            for old_id, canonical_id in old_to_canonical.items():
                db_session.execute(
                    update(DocumentGraphEntity)
                    .where(DocumentGraphEntity.entity_id == old_id)
                    .values(entity_id=canonical_id)
                )
                db_session.execute(
                    update(DocumentGraphRelation)
                    .where(DocumentGraphRelation.source_entity_id == old_id)
                    .values(source_entity_id=canonical_id)
                )
                db_session.execute(
                    update(DocumentGraphRelation)
                    .where(DocumentGraphRelation.target_entity_id == old_id)
                    .values(target_entity_id=canonical_id)
                )

    return {
        "merged_groups": merged_groups,
        "affected_entities": affected_entities,
    }


def delete_document_node(document_id: UUID) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MATCH (d:Document {id: $document_id})
            OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:Chunk)
            OPTIONAL MATCH (c)-[mentions:MENTIONS]->(e:Entity)
            DELETE mentions
            WITH d, collect(DISTINCT c) AS chunks
            FOREACH (chunk IN chunks | DETACH DELETE chunk)
            WITH d
            DETACH DELETE d
            WITH 1 AS _
            MATCH (e:Entity)
            WHERE NOT EXISTS { MATCH (:Chunk)-[:MENTIONS]->(e) }
              AND NOT EXISTS { MATCH (:Document)-[:MENTIONS_ENTITY]->(e) }
            DETACH DELETE e
            """,
            document_id=str(document_id),
        )


def delete_user_node(user_id: UUID) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MATCH (u:User {id: $user_id})
            DETACH DELETE u
            """,
            user_id=str(user_id),
        )


def delete_space_node(space_id: UUID) -> None:
    driver = get_driver()
    with driver.session() as session:
        session.run(
            """
            MATCH (s:Space {id: $space_id})
            OPTIONAL MATCH (d:Document {space_id: $space_id})
            OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:Chunk)
            OPTIONAL MATCH (e:Entity {space_id: $space_id})
            WITH s, collect(DISTINCT d) AS documents, collect(DISTINCT c) AS chunks, collect(DISTINCT e) AS entities
            FOREACH (chunk IN chunks | DETACH DELETE chunk)
            FOREACH (document IN documents | DETACH DELETE document)
            FOREACH (entity IN entities | DETACH DELETE entity)
            DETACH DELETE s
            """,
            space_id=str(space_id),
        )


def sync_pg_to_graph() -> dict:
    synced_chunks = 0
    synced_entities = 0
    synced_relations = 0
    with session_scope() as session:
        users = session.execute(select(User)).scalars().all()
        spaces = session.execute(select(Space)).scalars().all()
        memberships = session.execute(select(SpaceMember)).scalars().all()
        documents = session.execute(select(Document)).scalars().all()

    driver = get_driver()
    with driver.session() as session:
        for user in users:
            session.run(
                """
                MERGE (u:User {id: $id})
                SET u.username = $username,
                    u.role = $role,
                    u.status = $status,
                    u.created_at = $created_at
                """,
                id=str(user.id),
                username=user.username,
                role=user.role.value,
                status=user.status.value,
                created_at=str(user.created_at),
            )

        for space in spaces:
            session.run(
                """
                MERGE (s:Space {id: $id})
                SET s.name = $name,
                    s.owner_id = $owner_id,
                    s.schema_name = $schema_name,
                    s.is_shared = $is_shared,
                    s.status = $status,
                    s.created_at = $created_at
                """,
                id=str(space.id),
                name=space.name,
                owner_id=str(space.owner_id),
                schema_name=space.schema_name,
                is_shared=space.is_shared,
                status=space.status.value,
                created_at=str(space.created_at),
            )

        for membership in memberships:
            session.run(
                """
                MATCH (u:User {id: $user_id})
                MATCH (s:Space {id: $space_id})
                MERGE (u)-[r:MEMBER_OF]->(s)
                SET r.role = $role,
                    r.status = $status,
                    r.assigned_at = $assigned_at
                """,
                user_id=str(membership.user_id),
                space_id=str(membership.space_id),
                role=membership.role,
                status=membership.status,
                assigned_at=str(membership.assigned_at),
            )

        for document in documents:
            session.run(
                """
                MATCH (s:Space {id: $space_id})
                MATCH (u:User {id: $uploaded_by})
                MERGE (d:Document {id: $document_id})
                SET d.filename = $filename,
                    d.file_path = $file_path,
                    d.chunk_count = $chunk_count,
                    d.status = $status,
                    d.created_at = $created_at,
                    d.uploaded_by = $uploaded_by,
                    d.space_id = $space_id
                MERGE (d)-[:IN_SPACE]->(s)
                MERGE (u)-[:UPLOADED]->(d)
                """,
                document_id=str(document.id),
                space_id=str(document.space_id),
                uploaded_by=str(document.uploaded_by),
                filename=document.filename,
                file_path=document.file_path,
                chunk_count=document.chunk_count,
                status=document.status.value,
                created_at=str(document.created_at),
            )

    with session_scope() as session:
        for document in documents:
            space = session.scalar(select(Space).where(Space.id == document.space_id))
            if not space:
                continue
            ensure_graph_job(document.id, document.space_id)
            metadata = build_tenant_metadata(space.schema_name)
            chunks_table = metadata.tables[f"{space.schema_name}.chunks"]
            rows = session.execute(
                select(chunks_table.c.content, chunks_table.c.metadata)
                .where(chunks_table.c.document_id == document.id)
                .order_by(chunks_table.c.created_at.asc())
            ).mappings().all()
            graph_stats = sync_document_graph(
                document_id=document.id,
                space_id=document.space_id,
                filename=document.filename,
                chunks=[
                    {
                        "content": row["content"],
                        "chunk_index": int(row["metadata"].get("chunk_index", 0)),
                    }
                    for row in rows
                ],
            )
            update_graph_job(
                document_id=document.id,
                status=GraphExtractionStatus.COMPLETED,
                chunk_count=graph_stats["chunk_count"],
                entity_count=graph_stats["entity_count"],
                relation_count=graph_stats["relation_count"],
                aliases_merged=graph_stats["aliases_merged"],
                error_message=None,
            )
            synced_chunks += len(rows)
            synced_entities += graph_stats["entity_count"]
            synced_relations += graph_stats["relation_count"]

    return {
        "synced_users": len(users),
        "synced_spaces": len(spaces),
        "synced_memberships": len(memberships),
        "synced_documents": len(documents),
        "synced_chunks": synced_chunks,
        "synced_entities": synced_entities,
        "synced_relations": synced_relations,
    }


def resync_document_graph(*, document_id: UUID, space_id: UUID) -> dict:
    with session_scope() as session:
        document = session.scalar(
            select(Document).where(Document.id == document_id, Document.space_id == space_id)
        )
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        if document.status.value != "COMPLETED":
            raise HTTPException(status_code=400, detail="Document is not in COMPLETED status")

        space = session.scalar(select(Space).where(Space.id == space_id))
        if not space:
            raise HTTPException(status_code=404, detail="Space not found")

        ensure_graph_job_in_session(session, document_id, space_id)

        metadata = build_tenant_metadata(space.schema_name)
        chunks_table = metadata.tables[f"{space.schema_name}.chunks"]
        rows = session.execute(
            select(chunks_table.c.content, chunks_table.c.metadata)
            .where(chunks_table.c.document_id == document_id)
            .order_by(chunks_table.c.created_at.asc())
        ).mappings().all()

    if not rows:
        raise HTTPException(status_code=400, detail="Document has no chunks")

    chunks = [
        {
            "content": row["content"],
            "chunk_index": int(row["metadata"].get("chunk_index", 0)),
        }
        for row in rows
    ]

    graph_stats = None
    graph_error = None
    try:
        graph_stats = sync_document_graph(
            document_id=document_id,
            space_id=space_id,
            filename=document.filename,
            chunks=chunks,
        )
    except Exception as exc:
        graph_error = str(exc)
        logger.warning("Graph resync failed for document %s: %s", document_id, exc)

    if graph_stats:
        update_graph_job(
            document_id=document_id,
            status=GraphExtractionStatus.COMPLETED,
            chunk_count=graph_stats["chunk_count"],
            entity_count=graph_stats["entity_count"],
            relation_count=graph_stats["relation_count"],
            aliases_merged=graph_stats["aliases_merged"],
            error_message=None,
        )
    else:
        update_graph_job(
            document_id=document_id,
            status=GraphExtractionStatus.FAILED,
            error_message=graph_error,
        )

    return {
        "document_id": str(document_id),
        "filename": document.filename,
        "success": graph_stats is not None,
        "chunk_count": graph_stats["chunk_count"] if graph_stats else 0,
        "entity_count": graph_stats["entity_count"] if graph_stats else 0,
        "relation_count": graph_stats["relation_count"] if graph_stats else 0,
        "error_message": graph_error,
    }


def get_space_graph(space_id: UUID, limit: int = 20) -> dict:
    driver = get_driver()
    with driver.session() as session:
        counts = session.run(
            """
            MATCH (s:Space {id: $space_id})<-[:IN_SPACE]-(d:Document)
            OPTIONAL MATCH (d)-[:HAS_CHUNK]->(c:Chunk)
            OPTIONAL MATCH (c)-[:MENTIONS]->(e:Entity {space_id: $space_id})
            RETURN count(DISTINCT d) AS document_count,
                   count(DISTINCT c) AS chunk_count,
                   count(DISTINCT e) AS entity_count
            """,
            space_id=str(space_id),
        ).single()
        relation_count_record = session.run(
            """
            MATCH (:Entity {space_id: $space_id})-[r:RELATED_TO]->(:Entity {space_id: $space_id})
            RETURN count(r) AS relation_count
            """,
            space_id=str(space_id),
        ).single()
        entities = session.run(
            """
            MATCH (e:Entity {space_id: $space_id})
            OPTIONAL MATCH (c:Chunk)-[:MENTIONS]->(e)
            OPTIONAL MATCH (e)-[r:RELATED_TO]-(:Entity {space_id: $space_id})
            RETURN e.id AS id,
                   e.name AS label,
                   e.entity_type AS node_type,
                   coalesce(e.description, '') AS description,
                   size(coalesce(e.aliases, [])) AS alias_count,
                   coalesce(e.aliases, []) AS aliases,
                   count(DISTINCT c) AS document_count,
                   count(DISTINCT r) AS degree
            ORDER BY degree DESC, document_count DESC, label ASC
            LIMIT $limit
            """,
            space_id=str(space_id),
            limit=limit,
        ).data()
        edges = session.run(
            """
            MATCH (source:Entity {space_id: $space_id})-[r:RELATED_TO]->(target:Entity {space_id: $space_id})
            RETURN source.id AS source,
                   target.id AS target,
                   r.relation_type AS relation_type,
                   coalesce(r.description, '') AS description,
                   count(r) AS weight
            ORDER BY weight DESC, relation_type ASC
            LIMIT $limit
            """,
            space_id=str(space_id),
            limit=limit,
        ).data()

    return {
        "space_id": str(space_id),
        "entity_count": int(counts["entity_count"] if counts else 0),
        "relation_count": int(relation_count_record["relation_count"] if relation_count_record else 0),
        "chunk_count": int(counts["chunk_count"] if counts else 0),
        "document_count": int(counts["document_count"] if counts else 0),
        "jobs": get_graph_jobs(space_id),
        "top_entities": [
            {
                "id": row["id"],
                "label": row["label"],
                "node_type": row["node_type"],
                "degree": int(row["degree"]),
                "description": row["description"] or None,
                "document_count": int(row["document_count"]),
                "aliases": list(row["aliases"] or []),
            }
            for row in entities
        ],
        "edges": [
            {
                "source": row["source"],
                "target": row["target"],
                "relation_type": row["relation_type"],
                "description": row["description"] or None,
                "weight": int(row["weight"]),
            }
            for row in edges
        ],
    }


def get_entity_graph_detail(space_id: UUID, entity_id: str, limit: int = 20) -> dict:
    driver = get_driver()
    with driver.session() as session:
        entity = session.run(
            """
            MATCH (e:Entity {id: $entity_id, space_id: $space_id})
            OPTIONAL MATCH (e)-[r:RELATED_TO]-(:Entity {space_id: $space_id})
            OPTIONAL MATCH (c:Chunk)-[:MENTIONS]->(e)
            RETURN e.id AS id,
                   e.name AS label,
                   e.entity_type AS node_type,
                   coalesce(e.description, '') AS description,
                   coalesce(e.aliases, []) AS aliases,
                   count(DISTINCT r) AS degree,
                   count(DISTINCT c) AS document_count
            """,
            entity_id=entity_id,
            space_id=str(space_id),
        ).single()
        if not entity:
            raise HTTPException(status_code=404, detail="Entity not found")

        neighbors = session.run(
            """
            MATCH (e:Entity {id: $entity_id, space_id: $space_id})-[r:RELATED_TO]-(n:Entity {space_id: $space_id})
            OPTIONAL MATCH (c:Chunk)-[:MENTIONS]->(n)
            RETURN n.id AS id,
                   n.name AS label,
                   n.entity_type AS node_type,
                   coalesce(n.description, '') AS description,
                   coalesce(n.aliases, []) AS aliases,
                   count(DISTINCT c) AS document_count,
                   count(DISTINCT r) AS degree
            ORDER BY degree DESC, document_count DESC, label ASC
            LIMIT $limit
            """,
            entity_id=entity_id,
            space_id=str(space_id),
            limit=limit,
        ).data()
        relations = session.run(
            """
            MATCH (e:Entity {id: $entity_id, space_id: $space_id})-[r:RELATED_TO]-(n:Entity {space_id: $space_id})
            RETURN startNode(r).id AS source,
                   endNode(r).id AS target,
                   r.relation_type AS relation_type,
                   coalesce(r.description, '') AS description,
                   count(r) AS weight
            ORDER BY weight DESC, relation_type ASC
            LIMIT $limit
            """,
            entity_id=entity_id,
            space_id=str(space_id),
            limit=limit,
        ).data()
        documents = session.run(
            """
            MATCH (e:Entity {id: $entity_id, space_id: $space_id})<-[:MENTIONS]-(c:Chunk)<-[:HAS_CHUNK]-(d:Document)
            RETURN DISTINCT d.id AS document_id,
                            d.filename AS filename,
                            c.chunk_index AS chunk_index,
                            c.content AS content
            ORDER BY d.filename ASC, c.chunk_index ASC
            LIMIT $limit
            """,
            entity_id=entity_id,
            space_id=str(space_id),
            limit=limit,
        ).data()

    return {
        "entity": {
            "id": entity["id"],
            "label": entity["label"],
            "node_type": entity["node_type"],
            "degree": int(entity["degree"]),
            "description": entity["description"] or None,
            "document_count": int(entity["document_count"]),
            "aliases": list(entity["aliases"] or []),
        },
        "neighbors": [
            {
                "id": row["id"],
                "label": row["label"],
                "node_type": row["node_type"],
                "degree": int(row["degree"]),
                "description": row["description"] or None,
                "document_count": int(row["document_count"]),
                "aliases": list(row["aliases"] or []),
            }
            for row in neighbors
        ],
        "relations": [
            {
                "source": row["source"],
                "target": row["target"],
                "relation_type": row["relation_type"],
                "description": row["description"] or None,
                "weight": int(row["weight"]),
            }
            for row in relations
        ],
        "documents": [
            {
                "document_id": row["document_id"],
                "filename": row["filename"],
                "chunk_index": int(row["chunk_index"]),
                "content": row["content"],
            }
            for row in documents
        ],
    }
