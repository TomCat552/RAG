from __future__ import annotations

import logging
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import SystemConfig, User, UserRole, UserStatus
from app.db.postgres import session_scope
from app.core.security import hash_password
from app.services.graph_service import sync_user_node

logger = logging.getLogger(__name__)


def is_superadmin(user_id: UUID) -> bool:
    """检查用户是否是超级管理员"""
    with session_scope() as session:
        user = session.scalar(
            select(User).where(User.id == user_id, User.role == UserRole.SUPER_ADMIN)
        )
        return user is not None


def list_configs(user_id: UUID) -> list[dict]:
    """列出所有系统配置（仅超级管理员）"""
    if not is_superadmin(user_id):
        raise HTTPException(status_code=403, detail="Only superadmin can access system configs")
    
    with session_scope() as session:
        configs = session.execute(
            select(SystemConfig).order_by(SystemConfig.config_key)
        ).scalars().all()
        
        return [
            {
                "id": str(config.id),
                "config_key": config.config_key,
                "config_value": config.config_value,
                "description": config.description,
                "updated_at": config.updated_at.isoformat() if config.updated_at else None,
            }
            for config in configs
        ]


def get_config(config_key: str) -> str | None:
    """获取单个配置值"""
    with session_scope() as session:
        config = session.scalar(
            select(SystemConfig).where(SystemConfig.config_key == config_key)
        )
        return config.config_value if config else None


def get_config_or_raise(config_key: str, error_msg: str = "配置未找到") -> str:
    """获取配置值，不存在则抛出异常"""
    value = get_config(config_key)
    if not value:
        raise HTTPException(status_code=500, detail=error_msg)
    return value


def update_config(user_id: UUID, config_key: str, config_value: str, description: str | None = None) -> dict:
    """更新系统配置（仅超级管理员）"""
    if not is_superadmin(user_id):
        raise HTTPException(status_code=403, detail="Only superadmin can update system configs")
    
    with session_scope() as session:
        config = session.scalar(
            select(SystemConfig).where(SystemConfig.config_key == config_key)
        )
        
        if config:
            config.config_value = config_value
            if description is not None:
                config.description = description
        else:
            config = SystemConfig(
                id=uuid4(),
                config_key=config_key,
                config_value=config_value,
                description=description or '',
            )
            session.add(config)
        
        session.flush()
        
        return {
            "id": str(config.id),
            "config_key": config.config_key,
            "config_value": config.config_value,
            "description": config.description,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None,
        }


def delete_config(user_id: UUID, config_key: str) -> None:
    """删除系统配置（仅超级管理员）"""
    if not is_superadmin(user_id):
        raise HTTPException(status_code=403, detail="Only superadmin can delete system configs")
    
    with session_scope() as session:
        config = session.scalar(
            select(SystemConfig).where(SystemConfig.config_key == config_key)
        )
        
        if not config:
            raise HTTPException(status_code=404, detail="Config not found")
        
        session.delete(config)


def init_system_configs() -> None:
    """从环境变量初始化系统配置到数据库
    
    如果配置已存在则更新值，如果环境变量缺失则跳过（由 superadmin 手动配置）
    """
    from app.core.settings import get_settings
    
    settings = get_settings()
    
    # 定义需要从环境变量同步的配置项
    config_mapping = [
        # Embedding 配置
        {
            "key": "EMBEDDING_API_URL",
            "value": settings.embedding_api_url,
            "desc": "Embedding API 地址"
        },
        {
            "key": "EMBEDDING_API_KEY",
            "value": settings.embedding_api_key,
            "desc": "Embedding API 密钥"
        },
        {
            "key": "EMBEDDING_MODEL",
            "value": settings.embedding_model,
            "desc": "Embedding 模型名称"
        },
        {
            "key": "EMBEDDING_DIMENSION",
            "value": str(settings.embedding_dimension),
            "desc": "Embedding 向量维度"
        },
        # Reranker 配置
        {
            "key": "RERANKER_API_URL",
            "value": settings.reranker_api_url,
            "desc": "Reranker API 地址"
        },
        {
            "key": "RERANKER_API_KEY",
            "value": settings.reranker_api_key,
            "desc": "Reranker API 密钥"
        },
        {
            "key": "RERANKER_MODEL",
            "value": settings.reranker_model,
            "desc": "Reranker 模型名称"
        },
        {
            "key": "RERANKER_TOP_N",
            "value": str(settings.reranker_top_n),
            "desc": "Reranker 返回数量"
        },
        # MinerU 配置
        {
            "key": "MINERU_API_URL",
            "value": settings.mineru_api_url,
            "desc": "MinerU API 地址"
        },
        {
            "key": "MINERU_API_KEY",
            "value": settings.mineru_api_key,
            "desc": "MinerU API 密钥"
        },
        {
            "key": "MINERU_MODEL_VERSION",
            "value": settings.mineru_model_version,
            "desc": "MinerU 模型版本"
        },
        {
            "key": "MINERU_LANGUAGE",
            "value": settings.mineru_language,
            "desc": "MinerU 文档语言"
        },
        # 图床配置
        {
            "key": "LSKY_API_URL",
            "value": settings.lsky_api_url,
            "desc": "Lsky Pro API 地址"
        },
        {
            "key": "LSKY_API_TOKEN",
            "value": settings.lsky_api_token,
            "desc": "Lsky Pro API Token"
        },
        # Reranker 超时配置
        {
            "key": "RERANKER_TIMEOUT_SECONDS",
            "value": str(settings.reranker_timeout_seconds),
            "desc": "Reranker 超时时间（秒）"
        },
        # Redis 配置
        {
            "key": "REDIS_HOST",
            "value": settings.redis_host,
            "desc": "Redis 主机地址"
        },
        {
            "key": "REDIS_PORT",
            "value": str(settings.redis_port),
            "desc": "Redis 端口"
        },
        {
            "key": "REDIS_DB",
            "value": str(settings.redis_db),
            "desc": "Redis 数据库编号"
        },
        {
            "key": "REDIS_PASSWORD",
            "value": settings.redis_password or "",
            "desc": "Redis 密码（可选）"
        },
        # Neo4j 配置
        {
            "key": "NEO4J_URI",
            "value": settings.neo4j_uri,
            "desc": "Neo4j 连接地址"
        },
        {
            "key": "NEO4J_USER",
            "value": settings.neo4j_user,
            "desc": "Neo4j 用户名"
        },
        {
            "key": "NEO4J_PASSWORD",
            "value": settings.neo4j_password,
            "desc": "Neo4j 密码"
        },
        # Graph Extraction 配置
        {
            "key": "GRAPH_API_URL",
            "value": settings.graph_api_url,
            "desc": "Graph Extraction API 地址"
        },
        {
            "key": "GRAPH_API_KEY",
            "value": settings.graph_api_key,
            "desc": "Graph Extraction API 密钥"
        },
        {
            "key": "GRAPH_MODEL",
            "value": settings.graph_model,
            "desc": "Graph Extraction 模型名称"
        },
        {
            "key": "GRAPH_TIMEOUT_SECONDS",
            "value": str(settings.graph_timeout_seconds),
            "desc": "Graph Extraction 超时时间（秒）"
        },
        {
            "key": "GRAPH_MAX_ENTITIES_PER_CHUNK",
            "value": str(settings.graph_max_entities_per_chunk),
            "desc": "每个 Chunk 最多抽取实体数"
        },
        {
            "key": "GRAPH_ENTITY_TYPES",
            "value": settings.graph_entity_types,
            "desc": "实体类型列表（逗号分隔）"
        },
        {
            "key": "GRAPH_RELATION_TYPES",
            "value": settings.graph_relation_types,
            "desc": "关系类型列表（逗号分隔）"
        },
        {
            "key": "GRAPH_CONCURRENCY",
            "value": str(settings.graph_concurrency),
            "desc": "图谱抽取并发数"
        },
    ]
    
    with session_scope() as session:
        for item in config_mapping:
            config_value = item["value"] if item["value"] is not None else ""
            
            # 检查是否已存在
            config = session.scalar(
                select(SystemConfig).where(SystemConfig.config_key == item["key"])
            )
            
            if config:
                # 更新现有配置
                config.config_value = config_value
                config.description = item["desc"]
                logger.info("[Config Init] Updated %s", item['key'])
            else:
                # 创建新配置
                config = SystemConfig(
                    id=uuid4(),
                    config_key=item["key"],
                    config_value=config_value,
                    description=item["desc"],
                )
                session.add(config)
                logger.info("[Config Init] Created %s", item['key'])
        
        session.flush()
    
    logger.info("[Config Init] System configs initialization completed")


def ensure_superadmin() -> None:
    """确保 superadmin 用户存在
    
    如果不存在，从环境变量读取用户名密码创建
    """
    from app.core.settings import get_settings
    
    settings = get_settings()
    
    # 从环境变量获取 superadmin 配置
    admin_username = settings.admin_username
    admin_password = settings.admin_password
    
    if not admin_username or not admin_password:
        logger.warning("[SuperAdmin Init] ADMIN_USERNAME or ADMIN_PASSWORD not set in env, skipping auto-creation")
        return
    
    with session_scope() as session:
        # 检查是否已存在 superadmin
        existing = session.scalar(
            select(User).where(User.username == admin_username)
        )
        
        if existing:
            # 如果存在但不是 superadmin，升级角色
            if existing.role != UserRole.SUPER_ADMIN:
                existing.role = UserRole.SUPER_ADMIN
                sync_user_node(
                    user_id=existing.id,
                    username=existing.username,
                    role=existing.role.value,
                    status=existing.status.value,
                    created_at=existing.created_at,
                )
                logger.info("[SuperAdmin Init] Upgraded user '%s' to SUPER_ADMIN", admin_username)
            else:
                logger.info("[SuperAdmin Init] SuperAdmin '%s' already exists", admin_username)
            return
        
        # 创建 superadmin
        user = User(
            id=uuid4(),
            username=admin_username,
            password_hash=hash_password(admin_password),
            role=UserRole.SUPER_ADMIN,
            status=UserStatus.ACTIVE,
        )
        session.add(user)
        session.flush()
        sync_user_node(
            user_id=user.id,
            username=user.username,
            role=user.role.value,
            status=user.status.value,
            created_at=user.created_at,
        )
        logger.info("[SuperAdmin Init] Created SuperAdmin user: %s", admin_username)
