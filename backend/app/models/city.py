# backend/app/models/city.py
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.database import Base


class City(Base):
    __tablename__ = "cities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    province = Column(String, nullable=False, index=True)
    qweather_id = Column(String, unique=True, nullable=False, index=True)
    latitude = Column(Float)
    longitude = Column(Float)
    is_capital = Column(Boolean, default=False)
    is_favorite = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    weather_records = relationship(
        "WeatherRecord", back_populates="city", cascade="all, delete-orphan"
    )
    prediction_records = relationship(
        "PredictionRecord", back_populates="city", cascade="all, delete-orphan"
    )