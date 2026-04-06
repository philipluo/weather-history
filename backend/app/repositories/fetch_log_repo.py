# backend/app/repositories/fetch_log_repo.py
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.fetch_log import FetchLog


class FetchLogRepository:
    """采集日志数据访问层"""

    def __init__(self, db: Session):
        self.db = db

    def create(self, log: FetchLog) -> FetchLog:
        """创建采集日志"""
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def get_recent(self, days: int = 7) -> List[FetchLog]:
        """获取最近N天的采集日志"""
        cutoff = datetime.now() - timedelta(days=days)
        return self.db.query(FetchLog).filter(
            FetchLog.created_at >= cutoff
        ).order_by(FetchLog.created_at.desc()).all()

    def get_latest(self) -> Optional[FetchLog]:
        """获取最新采集日志"""
        return self.db.query(FetchLog).order_by(FetchLog.created_at.desc()).first()

    def get_success_rate(self, days: int = 30) -> float:
        """获取采集成功率"""
        cutoff = datetime.now() - timedelta(days=days)
        total = self.db.query(FetchLog).filter(
            FetchLog.created_at >= cutoff
        ).count()

        if total == 0:
            return 0.0

        success = self.db.query(FetchLog).filter(
            FetchLog.created_at >= cutoff,
            FetchLog.status == "success"
        ).count()

        return success / total

    def get_recent_stats(self, days: int = 7) -> List[dict]:
        """获取最近N天的采集统计"""
        cutoff = datetime.now() - timedelta(days=days)

        stats = self.db.query(
            func.strftime("%Y-%m-%d", FetchLog.fetch_date).label("date"),
            func.sum(func.iif(FetchLog.status == "success", 1, 0)).label("success"),
            func.sum(func.iif(FetchLog.status != "success", 1, 0)).label("failed")
        ).filter(
            FetchLog.created_at >= cutoff
        ).group_by(
            func.strftime("%Y-%m-%d", FetchLog.fetch_date)
        ).all()

        return [{"date": s.date, "success": s.success, "failed": s.failed} for s in stats]