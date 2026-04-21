# backend/tests/conftest.py
import pytest
import os
import sys
import tempfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

# 添加 backend 目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base
from app.models import City, WeatherRecord, FetchLog
from app.main import app
from app.api.deps import get_db_dep


@pytest.fixture(scope="function")
def db_engine():
    """创建测试数据库引擎 - 使用临时文件避免影响生产数据"""
    db_fd, db_path = tempfile.mkstemp(suffix='.db')

    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False}
    )

    # 创建表
    Base.metadata.create_all(bind=engine)

    yield engine

    # 清理测试数据库
    Base.metadata.drop_all(bind=engine)
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """创建测试数据库会话"""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = SessionLocal()

    yield session

    session.close()


@pytest.fixture(scope="function")
def client(db_session):
    """创建测试客户端 - 覆盖数据库依赖使用测试数据库"""

    def override_get_db_dep():
        try:
            yield db_session
        finally:
            pass  # 由 db_session fixture 管理关闭

    # 覆盖依赖
    app.dependency_overrides[get_db_dep] = override_get_db_dep

    from fastapi.testclient import TestClient
    test_client = TestClient(app)

    yield test_client

    # 清理依赖覆盖
    app.dependency_overrides.clear()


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