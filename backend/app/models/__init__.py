# backend/app/models/__init__.py
from app.models.city import City
from app.models.weather import WeatherRecord
from app.models.fetch_log import FetchLog
from app.models.prediction import PredictionRecord

__all__ = ["City", "WeatherRecord", "FetchLog", "PredictionRecord"]