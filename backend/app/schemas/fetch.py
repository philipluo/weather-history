# backend/app/schemas/fetch.py
from datetime import date
from pydantic import BaseModel
from typing import Optional, List


class FetchRequest(BaseModel):
    city_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class FetchStats(BaseModel):
    total_cities: int
    total_dates: int
    estimated_requests: int


class FetchResponse(BaseModel):
    success: bool
    message: str
    task_id: str
    stats: FetchStats


class FetchResultDetail(BaseModel):
    city_id: int
    city_name: str
    date: str
    error: Optional[str] = None


class FetchResultResponse(BaseModel):
    success: List[FetchResultDetail]
    failed: List[FetchResultDetail]
    skipped: List[FetchResultDetail]
    total_requests: int


class RecentFetchStat(BaseModel):
    """最近采集统计项"""
    date: str
    success: int
    failed: int


class FetchStatsResponse(BaseModel):
    cities_count: int
    records_count: int
    last_fetch_time: Optional[str] = None
    fetch_success_rate: float
    recent_fetches: List[RecentFetchStat]
    storage_used_mb: float