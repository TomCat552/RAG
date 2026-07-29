import logging

from app.core.logging import setup_logging
from app.core.settings import get_settings
from app.worker import run_worker

if __name__ == "__main__":
    # 初始化日志系统
    settings = get_settings()
    setup_logging(
        log_dir=settings.log_dir,
        log_level=settings.log_level,
        app_name="lightrag-worker",
    )
    
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("Worker 启动中...")
        run_worker()
    except KeyboardInterrupt:
        logger.info("Worker 已停止")
    except Exception as e:
        logger.exception("Worker 异常退出: %s", e)
