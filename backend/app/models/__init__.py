# backend/app/models/__init__.py
from app.models.city import City
from app.models.weather import WeatherRecord
from app.models.fetch_log import FetchLog

__all__ = ["City", "WeatherRecord", "FetchLog"]