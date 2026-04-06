# backend/app/schemas/weather.py
from datetime import datetime, date
from pydantic import BaseModel, ConfigDict
from typing import List, Optional, Dict, Any


class WeatherBase(BaseModel):
    record_date: date
    temp_max: Optional[float] = None
    temp_min: Optional[float] = None
    temp_avg: Optional[float] = None
    humidity_avg: Optional[float] = None
    weather_text: Optional[str] = None
    weather_icon: Optional[str] = None  # 天气图标代码


class WeatherResponse(WeatherBase):
    id: int
    city_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WeatherListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    city: Optional[Dict[str, Any]] = None
    data: List[WeatherResponse]


class WeatherTrendResponse(BaseModel):
    city_id: int
    city_name: str
    days: int
    start_date: str
    end_date: str
    dates: List[str]
    temp_max: List[Optional[float]]
    temp_min: List[Optional[float]]
    temp_avg: List[Optional[float]]
    humidity_avg: List[Optional[float]]
    weather_stats: Dict[str, int]