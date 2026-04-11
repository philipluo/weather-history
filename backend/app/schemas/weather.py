# backend/app/schemas/weather.py
from datetime import datetime, date
from pydantic import BaseModel, ConfigDict
from typing import List, Optional, Dict, Any


class WeatherBase(BaseModel):
    record_date: date
    prediction_date: Optional[date] = None
    temp_max: Optional[float] = None
    temp_min: Optional[float] = None
    temp_avg: Optional[float] = None
    # 天气现象
    text_day: Optional[str] = None
    text_night: Optional[str] = None
    icon_day: Optional[str] = None
    icon_night: Optional[str] = None
    # 风
    wind_dir_day: Optional[str] = None
    wind_dir_night: Optional[str] = None
    wind_scale_day: Optional[str] = None
    wind_scale_night: Optional[str] = None
    wind_speed_day: Optional[float] = None
    wind_speed_night: Optional[float] = None
    # 其他气象数据
    humidity: Optional[float] = None
    precip: Optional[float] = None
    pressure: Optional[float] = None
    vis: Optional[float] = None
    cloud: Optional[int] = None
    uv_index: Optional[int] = None
    # 日月
    sunrise: Optional[str] = None
    sunset: Optional[str] = None
    moonrise: Optional[str] = None
    moonset: Optional[str] = None
    moon_phase: Optional[str] = None
    moon_phase_icon: Optional[str] = None
    # 数据来源
    data_source: Optional[str] = None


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
    humidity: List[Optional[float]]
    weather_stats: Dict[str, int]