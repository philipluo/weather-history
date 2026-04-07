# backend/tests/conftest.py
import pytest
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 添加 backend 目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base
from app.models import City, WeatherRecord, FetchLog
from app.config import Settings


@pytest.fixture(scope="session")
def test_settings():
    """测试配置"""
    return Settings(
        QWEATHER_API_KEY="test_key",
        DATABASE_URL="sqlite:///./data/test_weather.db",
        RATE_LIMIT_MAX_REQUESTS=950,
        RATE_LIMIT_PERIOD_HOURS=24,
        ADMIN_API_KEY="test_admin_key"
    )


@pytest.fixture(scope="function")
def db_session(test_settings):
    """创建测试数据库会话"""
    engine = create_engine(
        test_settings.DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # 创建表
    Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        # 清理测试数据库
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def sample_city(db_session):
    """创建测试城市"""
    city = City(
        name="北京",
        province="北京",
        qweather_id="101010100",
        latitude=39.9042,
        longitude=116.4074,
        is_capital=True
    )
    db_session.add(city)
    db_session.commit()
    db_session.refresh(city)
    return city


@pytest.fixture
def sample_weather(db_session, sample_city):
    """创建测试天气记录"""
    from datetime import date
    weather = WeatherRecord(
        city_id=sample_city.id,
        record_date=date(2026, 4, 6),
        temp_max=22.5,
        temp_min=12.3,
        temp_avg=17.4,
        humidity=65,
        text_day="晴",
        icon_day="100"
    )
    db_session.add(weather)
    db_session.commit()
    db_session.refresh(weather)
    return weather