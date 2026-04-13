# backend/app/logging_config.py
"""应用日志配置"""
import logging
from logging.handlers import RotatingFileHandler
from app.config import LOG_DIR


def setup_logging(level: str = "INFO") -> logging.Logger:
    """配置应用日志系统

    Args:
        level: 日志级别，默认 INFO

    Returns:
        配置好的 logger
    """
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 文件日志（带轮转，10MB，保留5个备份）
    file_handler = RotatingFileHandler(
        LOG_DIR / "app.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)

    # 控制台日志
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.DEBUG)

    # 配置应用日志
    app_logger = logging.getLogger("app")
    app_logger.setLevel(getattr(logging, level.upper()))
    app_logger.addHandler(file_handler)
    app_logger.addHandler(console_handler)

    # 配置 uvicorn 日志
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.setLevel(logging.INFO)
    uvicorn_logger.addHandler(file_handler)

    # 配置 scheduler 日志
    scheduler_logger = logging.getLogger("apscheduler")
    scheduler_logger.setLevel(logging.INFO)
    scheduler_logger.addHandler(file_handler)

    return app_logger


def get_logger(name: str) -> logging.Logger:
    """获取指定模块的 logger

    Args:
        name: 模块名称，通常使用 __name__

    Returns:
        Logger 实例
    """
    return logging.getLogger(f"app.{name}")