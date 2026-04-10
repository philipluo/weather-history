# backend/app/api/weather.py
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import date
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.services.weather_service import WeatherService
from app.schemas.weather import WeatherListResponse, WeatherTrendResponse

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.get("/{qweather_id}", response_model=WeatherListResponse)
def get_weather(
    qweather_id: str,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db_dep)
):
    """查询城市历史天气"""
    service = WeatherService(db)
    try:
        return service.get_weather_by_city(qweather_id, start_date, end_date, page, page_size)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/trends/{qweather_id}", response_model=WeatherTrendResponse)
def get_weather_trend(
    qweather_id: str,
    days: int = Query(7, ge=1, le=90),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db_dep)
):
    """获取天气趋势"""
    service = WeatherService(db)
    try:
        return service.get_weather_trend(qweather_id, days, start_date, end_date)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))