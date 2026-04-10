# backend/app/services/weather_service.py
from typing import Optional
from datetime import date
from sqlalchemy.orm import Session
from app.repositories.weather_repo import WeatherRepository
from app.repositories.city_repo import CityRepository
from app.schemas.weather import WeatherListResponse, WeatherResponse, WeatherTrendResponse


class WeatherService:
    """天气查询服务"""

    def __init__(self, db: Session):
        self.weather_repo = WeatherRepository(db)
        self.city_repo = CityRepository(db)

    def get_weather_by_city(
        self,
        qweather_id: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        page: int = 1,
        page_size: int = 30
    ) -> WeatherListResponse:
        """查询城市历史天气"""
        # 检查城市是否存在
        city = self.city_repo.get_by_qweather_id(qweather_id)
        if not city:
            raise ValueError(f"城市 qweather_id {qweather_id} 不存在")

        result = self.weather_repo.get_paginated(city.id, start_date, end_date, page, page_size)

        return WeatherListResponse(
            total=result["total"],
            page=result["page"],
            page_size=result["page_size"],
            city=result["city"],
            data=[WeatherResponse.model_validate(r) for r in result["data"]]
        )

    def get_weather_trend(
        self,
        qweather_id: str,
        days: int = 7,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> WeatherTrendResponse:
        """获取天气趋势"""
        # 检查城市是否存在
        city = self.city_repo.get_by_qweather_id(qweather_id)
        if not city:
            raise ValueError(f"城市 qweather_id {qweather_id} 不存在")

        # 限制天数范围
        if days < 1:
            days = 1
        elif days > 90:
            days = 90

        result = self.weather_repo.get_trend(city.id, days, start_date, end_date)

        return WeatherTrendResponse(
            city_id=result["city_id"],
            city_name=result["city_name"],
            days=days,  # 返回限制后的天数
            start_date=result["start_date"],
            end_date=result["end_date"],
            dates=result["dates"],
            temp_max=result["temp_max"],
            temp_min=result["temp_min"],
            temp_avg=result["temp_avg"],
            humidity=result["humidity"],
            weather_stats=result["weather_stats"]
        )

    def count_records(self, city_id: Optional[int] = None) -> int:
        """统计记录数"""
        return self.weather_repo.count(city_id)