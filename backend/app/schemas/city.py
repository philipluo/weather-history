# backend/app/schemas/city.py
from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import List, Optional


class CityBase(BaseModel):
    name: str
    province: str
    qweather_id: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_capital: bool = False


class CityCreate(CityBase):
    pass


class CityResponse(CityBase):
    id: int
    created_at: datetime
    is_favorite: bool = False
    record_count: Optional[int] = 0
    latest_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CityListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    data: List[CityResponse]


class CitySearchResult(BaseModel):
    id: int
    name: str
    province: str
    qweather_id: str

    model_config = ConfigDict(from_attributes=True)


class CitySearchResponse(BaseModel):
    data: List[CitySearchResult]