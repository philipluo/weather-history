# backend/app/models/weather.py
from datetime import datetime, timezone, date
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


class WeatherRecord(Base):
    __tablename__ = "weather_records"

    id = Column(Integer, primary_key=True, index=True)
    city_id = Column(
        Integer,
        ForeignKey("cities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    record_date = Column(Date, nullable=False, index=True)
    weather_json = Column(JSON)
    temp_max = Column(Float)
    temp_min = Column(Float)
    temp_avg = Column(Float)
    humidity_avg = Column(Float)
    weather_text = Column(String)
    weather_icon = Column(String)  # 天气图标代码，如 100, 101 等
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    city = relationship("City", back_populates="weather_records")

    __table_args__ = (UniqueConstraint("city_id", "record_date", name="uq_city_date"),)