# backend/tests/test_api.py
import pytest
from datetime import date
from fastapi.testclient import TestClient

from app.main import app
from app.database import Base
from app.models import City, WeatherRecord, FetchLog
from app.repositories import CityRepository, WeatherRepository


@pytest.fixture
def setup_data(db_session):
    """初始化测试数据 - 使用测试数据库"""
    # 创建城市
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

    # 创建天气记录
    weather = WeatherRecord(
        city_id=city.id,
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

    return {"city": city, "weather": weather}


class TestHealthAPI:
    """健康检查 API 测试"""

    def test_health_check(self, client):
        """测试健康检查"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"


class TestCitiesAPI:
    """城市 API 测试"""

    def test_get_cities(self, client, setup_data):
        """测试获取城市列表"""
        response = client.get("/api/cities")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert len(data["data"]) >= 1

    def test_get_cities_with_pagination(self, client, setup_data):
        """测试分页获取城市"""
        response = client.get("/api/cities?page=1&page_size=10")
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == 10

    def test_search_cities(self, client, setup_data):
        """测试城市搜索"""
        response = client.get("/api/cities/search?keyword=北京")
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) >= 1
        assert data["data"][0]["name"] == "北京"

    def test_get_city_by_id(self, client, setup_data):
        """测试获取城市详情"""
        qweather_id = setup_data["city"].qweather_id
        response = client.get(f"/api/cities/{qweather_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["qweather_id"] == qweather_id
        assert data["name"] == "北京"

    def test_get_city_not_found(self, client):
        """测试获取不存在城市"""
        response = client.get("/api/cities/999999999")
        assert response.status_code == 404

    def test_create_city(self, client):
        """测试创建城市"""
        response = client.post(
            "/api/cities",
            json={
                "name": "上海",
                "province": "上海",
                "qweather_id": "101020100",
                "latitude": 31.2304,
                "longitude": 121.4737,
                "is_capital": True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "上海"
        assert data["qweather_id"] == "101020100"

    def test_create_city_duplicate(self, client, setup_data):
        """测试创建重复城市应返回 400 错误"""
        qweather_id = setup_data["city"].qweather_id
        response = client.post(
            "/api/cities",
            json={
                "name": "北京副本",
                "province": "北京",
                "qweather_id": qweather_id,  # 使用已存在的 qweather_id
                "latitude": 39.9042,
                "longitude": 116.4074,
                "is_capital": False
            }
        )
        assert response.status_code == 400

    def test_delete_city(self, client, setup_data):
        """测试删除城市"""
        qweather_id = setup_data["city"].qweather_id
        response = client.delete(f"/api/cities/{qweather_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


class TestWeatherAPI:
    """天气 API 测试"""

    def test_get_weather(self, client, setup_data):
        """测试查询天气"""
        qweather_id = setup_data["city"].qweather_id
        response = client.get(f"/api/weather/{qweather_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert data["city"]["name"] == "北京"
        assert len(data["data"]) >= 1

    def test_get_weather_with_date_range(self, client, setup_data):
        """测试日期范围筛选"""
        qweather_id = setup_data["city"].qweather_id
        response = client.get(
            f"/api/weather/{qweather_id}?start_date=2026-04-01&end_date=2026-04-10"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    def test_get_weather_city_not_found(self, client):
        """测试查询不存在城市天气"""
        response = client.get("/api/weather/999999999")
        assert response.status_code == 404

    def test_get_weather_trend(self, client, setup_data):
        """测试获取天气趋势"""
        qweather_id = setup_data["city"].qweather_id
        response = client.get(f"/api/weather/trends/{qweather_id}?days=7")
        assert response.status_code == 200
        data = response.json()
        assert data["city_name"] == "北京"

    def test_get_weather_trend_days_validation(self, client, setup_data):
        """测试趋势天数验证"""
        qweather_id = setup_data["city"].qweather_id

        # 测试天数超出范围会返回验证错误
        response = client.get(f"/api/weather/trends/{qweather_id}?days=100")
        assert response.status_code == 422  # Validation error

        # 测试天数正常
        response = client.get(f"/api/weather/trends/{qweather_id}?days=7")
        assert response.status_code == 200
        data = response.json()
        assert data["days"] == 7


class TestAdminAPI:
    """管理 API 测试"""

    def test_get_stats(self, client, setup_data):
        """测试获取统计"""
        response = client.get("/api/admin/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["cities_count"] >= 1
        assert data["records_count"] >= 1

    def test_trigger_fetch_single_city(self, client, setup_data):
        """测试触发单个城市采集"""
        city_id = setup_data["city"].id
        response = client.post(f"/api/admin/fetch?city_id={city_id}")
        assert response.status_code == 200
        data = response.json()
        assert "success" in data

    def test_trigger_fetch_all_cities(self, client, setup_data):
        """测试触发全量采集"""
        response = client.post("/api/admin/fetch")
        assert response.status_code == 200
        data = response.json()
        assert "success" in data


class TestRootAPI:
    """根路径测试"""

    def test_root(self, client):
        """测试根路径"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data