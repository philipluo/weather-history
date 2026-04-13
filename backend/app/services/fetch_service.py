# backend/app/services/fetch_service.py
import asyncio
from datetime import date, timedelta, datetime
from typing import List, Optional, Literal
from sqlalchemy.orm import Session

from app.external.qweather import QWeatherClient, MockQWeatherClient
from app.external.weathercom import WeatherComClient
from app.utils.rate_limiter import RateLimiter, MockRateLimiter
from app.repositories.city_repo import CityRepository
from app.repositories.weather_repo import WeatherRepository
from app.repositories.prediction_repo import PredictionRepository
from app.repositories.fetch_log_repo import FetchLogRepository
from app.models.weather import WeatherRecord
from app.models.prediction import PredictionRecord
from app.models.fetch_log import FetchLog
from app.external.exceptions import RateLimitExceeded
from app.schemas.fetch import FetchResultResponse, FetchResultDetail
from app.config import settings
from app.logging_config import get_logger

logger = get_logger("fetch_service")


class FetchService:
    """数据采集服务 - 使用免费API采集天气数据"""

    def __init__(
        self,
        db: Session,
        source: Literal["qweather_api", "weathercom"] = "qweather_api",
        rate_limiter: Optional[RateLimiter] = None,
        qweather_client: Optional[QWeatherClient] = None,
        use_mock: bool = False
    ):
        self.db = db
        self.source = source
        self.city_repo = CityRepository(db)
        self.weather_repo = WeatherRepository(db)
        self.prediction_repo = PredictionRepository(db)
        self.fetch_log_repo = FetchLogRepository(db)
        self.max_retries = 3
        self.retry_delay = 5  # 秒
        self.request_interval = 0.1  # 请求间隔

        # 使用 Mock 或真实客户端
        if use_mock:
            self.rate_limiter = MockRateLimiter()
            self.client = MockQWeatherClient()
        elif source == "weathercom":
            self.rate_limiter = None  # weathercom 无需限流
            self.client = WeatherComClient()
        else:
            self.rate_limiter = rate_limiter or RateLimiter(
                max_requests=settings.RATE_LIMIT_MAX_REQUESTS,
                period_hours=settings.RATE_LIMIT_PERIOD_HOURS
            )
            self.client = qweather_client or QWeatherClient(settings.QWEATHER_API_KEY)

    async def fetch_all_cities(self) -> FetchResultResponse:
        """采集所有城市三天的天气数据"""
        cities = self.city_repo.get_all()
        logger.info(f"开始采集所有城市数据，共 {len(cities)} 个城市")
        return await self._fetch_cities(cities)

    async def fetch_city(self, city_id: int) -> FetchResultResponse:
        """采集单个城市三天的天气数据"""
        city = self.city_repo.get_by_id(city_id)
        if not city:
            raise ValueError(f"城市 ID {city_id} 不存在")
        logger.info(f"开始采集城市: {city.name} (ID: {city_id})")
        return await self._fetch_cities([city])

    async def _fetch_cities(self, cities: List) -> FetchResultResponse:
        """批量采集城市数据（三天的天气预报）"""
        results = {
            "success": [],
            "failed": [],
            "skipped": [],
            "total_requests": 0,
            "total_records": 0
        }

        # 检查限流（weathercom 无需限流）
        if self.rate_limiter and self.rate_limiter.remaining < len(cities):
            raise RateLimitExceeded(
                f"请求配额不足，需要 {len(cities)} 次，"
                f"剩余 {self.rate_limiter.remaining} 次"
            )

        start_time = datetime.now()
        fetch_date = date.today()
        logger.debug(f"采集日期: {fetch_date}, 数据源: {self.source}")

        for city in cities:
            try:
                records = await self._fetch_single(city, fetch_date)
                results["success"].append({
                    "city_id": city.id,
                    "city_name": city.name,
                    "date": str(fetch_date),
                    "records": records
                })
                results["total_records"] += len(records)
                logger.debug(f"城市 {city.name} 采集成功，获取 {len(records)} 条记录")
            except RateLimitExceeded:
                results["skipped"].append({
                    "city_id": city.id,
                    "city_name": city.name,
                    "date": str(fetch_date),
                    "error": "请求次数超限"
                })
                logger.warning(f"城市 {city.name} 因限流跳过")
            except Exception as e:
                results["failed"].append({
                    "city_id": city.id,
                    "city_name": city.name,
                    "date": str(fetch_date),
                    "error": str(e)
                })
                logger.error(f"城市 {city.name} 采集失败: {str(e)}")

            results["total_requests"] += 1

            # 请求间隔，避免触发限流
            await asyncio.sleep(self.request_interval)

        # 记录采集日志
        duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
        log = FetchLog(
            city_id=None,
            fetch_date=datetime.now(),
            status="success" if not results["failed"] else "partial",
            records_count=results["total_records"],
            error_message=str(results["failed"]) if results["failed"] else None,
            duration_ms=duration_ms
        )
        self.fetch_log_repo.create(log)

        logger.info(
            f"采集完成: 成功 {len(results['success'])} 个城市, "
            f"失败 {len(results['failed'])} 个, 耗时 {duration_ms}ms"
        )

        return FetchResultResponse(
            success=[FetchResultDetail(**s) for s in results["success"]],
            failed=[FetchResultDetail(**f) for f in results["failed"]],
            skipped=[FetchResultDetail(**s) for s in results["skipped"]],
            total_requests=results["total_requests"]
        )

    async def _fetch_single(self, city, fetch_date: date) -> List[WeatherRecord]:
        """采集单个城市三天的天气预报数据"""
        for attempt in range(self.max_retries):
            try:
                if self.rate_limiter:
                    await self.rate_limiter.acquire()

                # 获取天气数据（根据 source 选择客户端）
                if self.source == "weathercom":
                    # weathercom 是同步客户端（40天预报），用线程池
                    response = await asyncio.to_thread(
                        self.client.get_weather_40d, city.qweather_id
                    )
                else:
                    # qweather 是异步客户端
                    response = await self.client.get_weather_3d(
                        location=city.qweather_id
                    )

                # 解析三天的数据
                daily_list = response.get("daily", [])
                if not daily_list:
                    raise ValueError("无天气数据")

                records = []
                for i, weather_data in enumerate(daily_list):
                    target_date = fetch_date + timedelta(days=i)

                    # 解析天气数据
                    parsed_data = self._parse_weather_data(weather_data, response)

                    # 1. 存入 prediction_records（使用 upsert 覆盖更新）
                    prediction = PredictionRecord(
                        city_id=city.id,
                        target_date=target_date,
                        prediction_date=fetch_date,
                        data_source=self.source,
                        **parsed_data
                    )
                    self.prediction_repo.upsert(prediction)

                    # 2. 更新 weather_records（覆盖更新）
                    weather = WeatherRecord(
                        city_id=city.id,
                        record_date=target_date,
                        prediction_date=fetch_date,
                        data_source=self.source,
                        **parsed_data
                    )
                    saved = self.weather_repo.upsert(weather)
                    records.append(saved)

                return records

            except RateLimitExceeded:
                raise
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(self.retry_delay * (attempt + 1))

    def _compact_weather_json(self, response: dict, source: str) -> dict:
        """
        精简 JSON 字段，去除冗余数据和 null 值

        Args:
            response: API 原始响应
            source: 数据来源 ("qweather_api" 或 "weathercom")

        Returns:
            精简后的 JSON，只保留 daily 数组的必要字段
        """
        daily_list = response.get("daily", [])

        compacted_daily = []
        for day in daily_list:
            compact_day = {
                "fxDate": day.get("fxDate"),
                "tempMax": self._safe_float(day.get("tempMax")),
                "tempMin": self._safe_float(day.get("tempMin")),
                "tempAvg": self._safe_float(day.get("tempAvg")),
            }

            # 可选字段（非空时保留）
            # 注意：textNight/iconNight/wind 即使可能与其他字段重复，也保留以支持扩展
            optional_fields = {
                "textDay": day.get("textDay"),
                "textNight": day.get("textNight"),
                "iconDay": day.get("iconDay"),
                "iconNight": day.get("iconNight"),
                "windDirDay": day.get("windDirDay"),
                "windScaleDay": day.get("windScaleDay"),
                "wind": day.get("wind"),  # 保留完整风况描述
                "humidity": self._safe_float(day.get("humidity")),
                "precip": self._safe_float(day.get("precip")),
                "pressure": self._safe_float(day.get("pressure")),
                "uvIndex": self._safe_int(day.get("uvIndex")),
            }

            for key, value in optional_fields.items():
                if value is not None and value != "":
                    compact_day[key] = value

            compacted_daily.append(compact_day)

        return {"daily": compacted_daily}

    def _parse_weather_data(self, weather_data: dict, response: dict) -> dict:
        """解析天气数据，返回字段字典（兼容 qweather 和 weathercom 数据源）"""
        temp_max_val = weather_data.get("tempMax")
        temp_min_val = weather_data.get("tempMin")

        # 精简 JSON 字段
        compacted_json = self._compact_weather_json(response, self.source)

        return {
            "weather_json": compacted_json,  # 存储精简后的 JSON
            "temp_max": self._safe_float(temp_max_val),
            "temp_min": self._safe_float(temp_min_val),
            "temp_avg": self._calc_avg_temp(temp_max_val, temp_min_val),
            # 天气现象
            "text_day": weather_data.get("textDay", "") or "",
            "text_night": weather_data.get("textNight", "") or "",
            "icon_day": weather_data.get("iconDay", "") or "",
            "icon_night": weather_data.get("iconNight", "") or "",
            # 风
            "wind_dir_day": weather_data.get("windDirDay", "") or "",
            "wind_dir_night": weather_data.get("windDirNight", "") or "",
            "wind_scale_day": weather_data.get("windScaleDay", "") or "",
            "wind_scale_night": weather_data.get("windScaleNight", "") or "",
            "wind_speed_day": self._safe_float(weather_data.get("windSpeedDay")),
            "wind_speed_night": self._safe_float(weather_data.get("windSpeedNight")),
            # 其他气象数据（weathercom 40d 数据源可能不提供这些字段）
            "humidity": self._safe_float(weather_data.get("humidity")),
            "precip": self._safe_float(weather_data.get("precip")),
            "pressure": self._safe_float(weather_data.get("pressure")),
            "vis": self._safe_float(weather_data.get("vis")),
            "cloud": self._safe_int(weather_data.get("cloud")),
            "uv_index": self._safe_int(weather_data.get("uvIndex")),
            # 日月
            "sunrise": weather_data.get("sunrise", "") or "",
            "sunset": weather_data.get("sunset", "") or "",
            "moonrise": weather_data.get("moonrise", "") or "",
            "moonset": weather_data.get("moonset", "") or "",
            "moon_phase": weather_data.get("moonPhase", "") or "",
            "moon_phase_icon": weather_data.get("moonPhaseIcon", "") or "",
        }

    def _safe_float(self, value) -> Optional[float]:
        """安全转换为 float"""
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _safe_int(self, value) -> Optional[int]:
        """安全转换为 int"""
        if value is None or value == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _get_date_range(self, start: date, end: date) -> List[date]:
        """生成日期范围"""
        dates = []
        current = start
        while current <= end:
            dates.append(current)
            current += timedelta(days=1)
        return dates

    def _calc_avg_temp(self, temp_max, temp_min) -> Optional[float]:
        """计算平均温度"""
        try:
            if temp_max is not None and temp_min is not None:
                return (float(temp_max) + float(temp_min)) / 2
        except (TypeError, ValueError):
            pass
        return None

    async def close(self):
        """关闭客户端"""
        if hasattr(self.client, "close"):
            if asyncio.iscoroutinefunction(self.client.close):
                await self.client.close()
            else:
                self.client.close()