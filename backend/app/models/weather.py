# backend/app/models/weather.py
from datetime import datetime, timezone, date
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


class WeatherRecord(Base):
    """天气记录表 - 存储最新采集的天气数据"""

    __tablename__ = "weather_records"

    id = Column(Integer, primary_key=True, index=True)
    city_id = Column(
        Integer,
        ForeignKey("cities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    record_date = Column(Date, nullable=False, index=True)
    prediction_date = Column(Date)  # 数据来源的采集日期
    weather_json = Column(JSON)

    # 温度
    temp_max = Column(Float)
    temp_min = Column(Float)
    temp_avg = Column(Float)

    # 天气现象
    text_day = Column(String)
    text_night = Column(String)
    icon_day = Column(String)
    icon_night = Column(String)

    # 风
    wind_dir_day = Column(String)
    wind_dir_night = Column(String)
    wind_scale_day = Column(String)
    wind_scale_night = Column(String)
    wind_speed_day = Column(Float)
    wind_speed_night = Column(Float)

    # 其他气象数据
    humidity = Column(Float)
    precip = Column(Float)  # 降水量(mm)
    pressure = Column(Float)  # 大气压强(mb)
    vis = Column(Float)  # 能见度(km)
    cloud = Column(Integer)  # 云量(%)
    uv_index = Column(Integer)  # 紫外线指数

    # 日月
    sunrise = Column(String)
    sunset = Column(String)
    moonrise = Column(String)
    moonset = Column(String)
    moon_phase = Column(String)
    moon_phase_icon = Column(String)

    # 数据来源
    data_source = Column(String, default='qweather_api')  # 数据来源标识

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    city = relationship("City", back_populates="weather_records")

    __table_args__ = (UniqueConstraint("city_id", "record_date", name="uq_city_date"),)