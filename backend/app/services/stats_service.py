# backend/app/services/stats_service.py
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from app.repositories.city_repo import CityRepository
from app.repositories.weather_repo import WeatherRepository
from app.repositories.fetch_log_repo import FetchLogRepository
from app.schemas.fetch import FetchStatsResponse


class StatsService:
    """统计服务"""

    def __init__(self, db: Session):
        self.city_repo = CityRepository(db)
        self.weather_repo = WeatherRepository(db)
        self.fetch_log_repo = FetchLogRepository(db)

    def get_stats(self) -> FetchStatsResponse:
        """获取系统统计"""
        # 城市数量
        cities_count = self.city_repo.count()

        # 记录总数
        records_count = self.weather_repo.count_all()

        # 最新采集时间
        latest_log = self.fetch_log_repo.get_latest()
        last_fetch_time = None
        if latest_log:
            last_fetch_time = latest_log.created_at.isoformat()

        # 采集成功率
        fetch_success_rate = self.fetch_log_repo.get_success_rate(days=30)

        # 最近采集统计
        recent_fetches = self.fetch_log_repo.get_recent_stats(days=7)

        # 计算存储使用量
        storage_used_mb = self._calculate_storage_mb()

        return FetchStatsResponse(
            cities_count=cities_count,
            records_count=records_count,
            last_fetch_time=last_fetch_time,
            fetch_success_rate=fetch_success_rate,
            recent_fetches=recent_fetches,
            storage_used_mb=storage_used_mb
        )

    def _calculate_storage_mb(self) -> float:
        """计算数据库文件大小"""
        try:
            db_path = Path("./data/weather.db")
            if db_path.exists():
                size_bytes = db_path.stat().st_size
                return size_bytes / (1024 * 1024)
        except Exception:
            pass
        return 0.0