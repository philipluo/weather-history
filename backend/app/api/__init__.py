# backend/app/api/__init__.py
from app.api.weather import router as weather_router
from app.api.cities import router as cities_router
from app.api.admin import router as admin_router
from app.api.health import router as health_router

__all__ = ["weather_router", "cities_router", "admin_router", "health_router"]