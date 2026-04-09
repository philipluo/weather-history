# backend/tests/test_prediction_api.py
import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.database import Base
from app.models import City, WeatherRecord, PredictionRecord


@pytest.fixture(scope="function")
def client_with_prediction_data(db_session):
    """创建测试客户端并初始化数据 - 使用测试数据库"""
    # 在测试数据库中创建表
    engine = db_session.get_bind()
    Base.metadata.create_all(bind=engine)

    # 创建城市
    city = City(
        name="北京",
        province="北京",
        qweather_id="101010100",
        is_capital=True
    )
    db_session.add(city)
    db_session.commit()
    db_session.refresh(city)

    # 创建预测记录（模拟 4/5 预测 4/6, 4/7）
    today = date.today()
    for i in range(3):
        target_date = today + timedelta(days=i)
        # 4/5 的预测
        pred = PredictionRecord(
            city_id=city.id,
            target_date=target_date,
            prediction_date=today - timedelta(days=1),
            temp_max=20 + i,
            temp_min=10 + i,
            temp_avg=15 + i,
            text_day="晴" if i % 2 == 0 else "多云",
            icon_day="100" if i % 2 == 0 else "101",
            humidity=60 + i
        )
        db_session.add(pred)

        # 4/6 的预测（部分重叠）
        if i < 2:
            pred2 = PredictionRecord(
                city_id=city.id,
                target_date=target_date,
                prediction_date=today,
                temp_max=21 + i,
                temp_min=11 + i,
                temp_avg=16 + i,
                text_day="晴",
                icon_day="100",
                humidity=61 + i
            )
            db_session.add(pred2)

    # 创建实际天气记录（用于准确度分析）
    for i in range(2):
        actual = WeatherRecord(
            city_id=city.id,
            record_date=today + timedelta(days=i),
            prediction_date=today,
            temp_max=22 + i,
            temp_min=12 + i,
            temp_avg=17 + i,
            text_day="晴",
            icon_day="100",
            humidity=62 + i
        )
        db_session.add(actual)

    db_session.commit()

    client = TestClient(app)
    yield client

    # 清理测试数据库表
    Base.metadata.drop_all(bind=engine)


class TestPredictionAPI:
    """预测 API 测试"""

    def test_get_predictions(self, client_with_prediction_data):
        """测试获取预测记录"""
        target_date = date.today()

        response = client_with_prediction_data.get(
            f"/api/predictions/101010100",
            params={"target_date": str(target_date)}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["city_name"] == "北京"
        assert data["target_date"] == str(target_date)
        assert len(data["predictions"]) >= 1

    def test_get_predictions_city_not_found(self, client_with_prediction_data):
        """测试城市不存在"""
        response = client_with_prediction_data.get(
            f"/api/predictions/999999999",
            params={"target_date": str(date.today())}
        )
        assert response.status_code == 404

    def test_get_prediction_accuracy(self, client_with_prediction_data):
        """测试预测准确度分析"""
        response = client_with_prediction_data.get(
            "/api/predictions/101010100/accuracy",
            params={"days": 7}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["city_name"] == "北京"
        assert "avg_temp_max_error" in data
        assert "weather_match_rate" in data
        assert "by_lead_days" in data
        assert "details" in data

    def test_get_prediction_accuracy_days_validation(self, client_with_prediction_data):
        """测试天数验证"""
        # 天数超过最大值
        response = client_with_prediction_data.get(
            "/api/predictions/101010100/accuracy",
            params={"days": 100}
        )
        assert response.status_code == 422

        # 天数小于最小值
        response = client_with_prediction_data.get(
            "/api/predictions/101010100/accuracy",
            params={"days": 0}
        )
        assert response.status_code == 422

    def test_get_prediction_accuracy_city_not_found(self, client_with_prediction_data):
        """测试城市不存在"""
        response = client_with_prediction_data.get(
            "/api/predictions/999999999/accuracy",
            params={"days": 7}
        )
        assert response.status_code == 404