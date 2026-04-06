# backend/app/services/fetch_service.py
import asyncio
from datetime import date, timedelta, datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from app.external.qweather import QWeatherClient, MockQWeatherClient
from app.utils.rate_limiter import RateLimiter, MockRateLimiter
from app.repositories.city_repo import CityRepository
from app.repositories.weather_repo import WeatherRepository
from app.repositories.fetch_log_repo import FetchLogRepository
from app.models.weather import WeatherRecord
from app.models.fetch_log import FetchLog
from app.external.exceptions import RateLimitExceeded
from app.schemas.fetch import FetchResultResponse, FetchResultDetail
from app.config import settings


class FetchService:
    """数据采集服务 - 使用免费API采集天气数据"""

    def __init__(
        self,
        db: Session,
        rate_limiter: Optional[RateLimiter] = None,
        qweather_client: Optional[QWeatherClient] = None,
        use_mock: bool = False
    ):
        self.db = db
        self.city_repo = CityRepository(db)
        self.weather_repo = WeatherRepository(db)
        self.fetch_log_repo = FetchLogRepository(db)
        self.max_retries = 3
        self.retry_delay = 5  # 秒
        self.request_interval = 0.1  # 请求间隔

        # 使用 Mock 或真实客户端
        if use_mock:
            self.rate_limiter = MockRateLimiter()
            self.client = MockQWeatherClient()
        else:
            self.rate_limiter = rate_limiter or RateLimiter(
                max_requests=settings.RATE_LIMIT_MAX_REQUESTS,
                period_hours=settings.RATE_LIMIT_PERIOD_HOURS
            )
            self.client = qweather_client or QWeatherClient(settings.QWEATHER_API_KEY)

    async def fetch_all_cities(self) -> FetchResultResponse:
        """采集所有城市今天的天气数据"""
        cities = self.city_repo.get_all()
        return await self._fetch_cities(cities)

    async def fetch_city(self, city_id: int) -> FetchResultResponse:
        """采集单个城市今天的天气数据"""
        city = self.city_repo.get_by_id(city_id)
        if not city:
            raise ValueError(f"城市 ID {city_id} 不存在")
        return await self._fetch_cities([city])

    async def _fetch_cities(self, cities: List) -> FetchResultResponse:
        """批量采集城市数据（今天的天气预报）"""
        results = {
            "success": [],
            "failed": [],
            "skipped": [],
            "total_requests": 0
        }

        # 检查限流
        if self.rate_limiter.remaining < len(cities):
            raise RateLimitExceeded(
                f"请求配额不足，需要 {len(cities)} 次，"
                f"剩余 {self.rate_limiter.remaining} 次"
            )

        start_time = datetime.now()
        today = date.today()

        for city in cities:
            try:
                await self._fetch_single(city, today)
                results["success"].append({
                    "city_id": city.id,
                    "city_name": city.name,
                    "date": str(today)
                })
            except RateLimitExceeded:
                results["skipped"].append({
                    "city_id": city.id,
                    "city_name": city.name,
                    "date": str(today),
                    "error": "请求次数超限"
                })
            except Exception as e:
                results["failed"].append({
                    "city_id": city.id,
                    "city_name": city.name,
                    "date": str(today),
                    "error": str(e)
                })

            results["total_requests"] += 1

            # 请求间隔，避免触发限流
            await asyncio.sleep(self.request_interval)

        # 记录采集日志
        duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        log = FetchLog(
            city_id=None,
            fetch_date=datetime.now(),
            status="success" if not results["failed"] else "partial",
            records_count=len(results["success"]),
            error_message=str(results["failed"]) if results["failed"] else None,
            duration_ms=duration_ms
        )
        self.fetch_log_repo.create(log)

        return FetchResultResponse(
            success=[FetchResultDetail(**s) for s in results["success"]],
            failed=[FetchResultDetail(**f) for f in results["failed"]],
            skipped=[FetchResultDetail(**s) for s in results["skipped"]],
            total_requests=results["total_requests"]
        )

    async def _fetch_single(self, city, target_date: date) -> WeatherRecord:
        """采集单个城市今天的天气预报数据"""
        for attempt in range(self.max_retries):
            try:
                await self.rate_limiter.acquire()

                # 使用3天预报API（免费）
                response = await self.client.get_weather_3d(
                    location=city.qweather_id
                )

                # 解析数据 - 取今天的数据（daily[0]）
                daily_list = response.get("daily", [])
                if not daily_list:
                    raise ValueError("无天气数据")

                # 取今天的预报数据
                weather_data = daily_list[0]
                record = WeatherRecord(
                    city_id=city.id,
                    record_date=target_date,
                    weather_json=response,
                    temp_max=float(weather_data.get("tempMax", 0)),
                    temp_min=float(weather_data.get("tempMin", 0)),
                    temp_avg=self._calc_avg_temp(
                        weather_data.get("tempMax"),
                        weather_data.get("tempMin")
                    ),
                    humidity_avg=float(weather_data.get("humidity", 0)) if weather_data.get("humidity") else None,
                    weather_text=weather_data.get("textDay", ""),
                    weather_icon=weather_data.get("iconDay", "")  # 天气图标代码
                )

                # 存储（使用 upsert 避免重复）
                return self.weather_repo.upsert(record)

            except RateLimitExceeded:
                raise
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(self.retry_delay * (attempt + 1))

    def _get_date_range(self, start: date, end: date) -> List[date]:
        """生成日期范围"""
        dates = []
        current = start
        while current <= end:
            dates.append(current)
            current += timedelta(days=1)
        return dates

    def _calc_avg_temp(self, temp_max, temp_min) -> float:
        """计算平均温度"""
        try:
            return (float(temp_max) + float(temp_min)) / 2
        except (TypeError, ValueError):
            return 0.0

    async def close(self):
        """关闭客户端"""
        await self.client.close()