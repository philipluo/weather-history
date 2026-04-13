# backend/app/scheduler/jobs.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

from app.config import settings
from app.database import SessionLocal
from app.models.fetch_log import FetchLog
from app.services.fetch_service import FetchService
from app.logging_config import get_logger

logger = get_logger("scheduler")

scheduler = AsyncIOScheduler()


async def scheduled_fetch():
    """定时采集任务"""
    logger.info("开始执行定时采集任务")

    db = SessionLocal()
    try:
        # 使用真实客户端进行采集
        fetch_service = FetchService(db)

        result = await fetch_service.fetch_all_cities()
        await fetch_service.close()

        # 记录日志
        log = FetchLog(
            city_id=None,  # 全量采集
            fetch_date=datetime.now(),
            status="success" if not result.failed else "partial",
            records_count=len(result.success),
            error_message=str([f.dict() for f in result.failed]) if result.failed else None
        )
        db.add(log)
        db.commit()

        logger.info(f"采集完成: 成功 {len(result.success)}, 失败 {len(result.failed)}")

    except Exception as e:
        logger.error(f"采集任务失败: {str(e)}")

        log = FetchLog(
            city_id=None,
            fetch_date=datetime.now(),
            status="failed",
            error_message=str(e)
        )
        db.add(log)
        db.commit()
    finally:
        db.close()


def setup_scheduler():
    """配置定时任务"""
    # 每天凌晨 1 点执行采集
    scheduler.add_job(
        scheduled_fetch,
        CronTrigger(hour=1, minute=0),
        id="daily_fetch",
        name="每日天气数据采集",
        replace_existing=True
    )

    logger.info("定时任务已配置: 每天凌晨1点执行采集")
    return scheduler


def start_scheduler():
    """启动调度器"""
    if not scheduler.running:
        setup_scheduler()
        scheduler.start()
        logger.info("调度器已启动")


def stop_scheduler():
    """停止调度器"""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("调度器已停止")