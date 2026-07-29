from __future__ import annotations

import logging

from app.core.logging import setup_logging
from app.core.settings import get_settings
from app.db.initializer import initialize_database
from app.db.neo4j import ensure_neo4j_constraints
from app.db.redis import ping_redis
from app.services.config_service import init_system_configs, ensure_superadmin

logger = logging.getLogger(__name__)


def bootstrap_application() -> None:
    settings = get_settings()
    
    # 初始化日志系统
    setup_logging(
        log_dir=settings.log_dir,
        log_level=settings.log_level,
        app_name="lightrag",
    )
    
    logger.info("应用启动中...")
    
    initialize_database()
    logger.info("数据库初始化完成")
    
    ensure_neo4j_constraints()
    logger.info("Neo4j 约束初始化完成")
    
    ping_redis()
    logger.info("Redis 连接测试完成")
    
    init_system_configs()
    logger.info("系统配置初始化完成")
    
    ensure_superadmin()
    logger.info("超级管理员初始化完成")
    
    logger.info("应用启动完成")
