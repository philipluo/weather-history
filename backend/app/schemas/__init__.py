# backend/app/schemas/__init__.py
from app.schemas.city import CityCreate, CityResponse, CityListResponse
from app.schemas.weather import WeatherResponse, WeatherListResponse, WeatherTrendResponse
from app.schemas.fetch import FetchRequest, FetchResponse, FetchStatsResponse

__all__ = [
    "CityCreate",
    "CityResponse",
    "CityListResponse",
    "WeatherResponse",
    "WeatherListResponse",
    "WeatherTrendResponse",
    "FetchRequest",
    "FetchResponse",
    "FetchStatsResponse",
]