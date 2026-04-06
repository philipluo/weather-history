# backend/tests/test_models.py
import pytest
from datetime import date, datetime
from app.models import City, WeatherRecord, FetchLog


class TestCityModel:
    """城市模型测试"""

    def test_create_city(self, db_session):
        """测试创建城市"""
        city = City(
            name="上海",
            province="上海",
            qweather_id="101020100",
            latitude=31.2304,
            longitude=121.4737,
            is_capital=True
        )
        db_session.add(city)
        db_session.commit()

        assert city.id is not None
        assert city.name == "上海"
        assert city.province == "上海"
        assert city.qweather_id == "101020100"
        assert city.is_capital is True
        assert city.created_at is not None

    def test_city_unique_qweather_id(self, db_session, sample_city):
        """测试和风天气ID唯一性"""
        from sqlalchemy.exc import IntegrityError

        duplicate_city = City(
            name="北京2",
            province="北京",
            qweather_id=sample_city.qweather_id  # 重复ID
        )
        db_session.add(duplicate_city)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_city_relationship_with_weather(self, db_session, sample_city, sample_weather):
        """测试城市与天气记录的关系"""
        assert len(sample_city.weather_records) == 1
        assert sample_city.weather_records[0].temp_max == 22.5


class TestWeatherRecordModel:
    """天气记录模型测试"""

    def test_create_weather_record(self, db_session, sample_city):
        """测试创建天气记录"""
        weather = WeatherRecord(
            city_id=sample_city.id,
            record_date=date(2026, 4, 5),
            temp_max=20.0,
            temp_min=10.0,
            temp_avg=15.0,
            humidity=60,
            text_day="多云",
            icon_day="101"
        )
        db_session.add(weather)
        db_session.commit()

        assert weather.id is not None
        assert weather.city_id == sample_city.id
        assert weather.record_date == date(2026, 4, 5)
        assert weather.temp_max == 20.0
        assert weather.text_day == "多云"

    def test_weather_unique_city_date(self, db_session, sample_city, sample_weather):
        """测试同一城市同一天唯一性"""
        from sqlalchemy.exc import IntegrityError

        duplicate_weather = WeatherRecord(
            city_id=sample_city.id,
            record_date=sample_weather.record_date  # 重复日期
        )
        db_session.add(duplicate_weather)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_weather_json_field(self, db_session, sample_city):
        """测试JSON字段存储"""
        json_data = {"code": "100", "text": "晴", "temp": "22"}
        weather = WeatherRecord(
            city_id=sample_city.id,
            record_date=date(2026, 4, 7),
            weather_json=json_data
        )
        db_session.add(weather)
        db_session.commit()
        db_session.refresh(weather)

        assert weather.weather_json == json_data


class TestFetchLogModel:
    """采集日志模型测试"""

    def test_create_fetch_log(self, db_session):
        """测试创建采集日志"""
        log = FetchLog(
            fetch_date=datetime(2026, 4, 6, 1, 0, 0),
            status="success",
            records_count=100
        )
        db_session.add(log)
        db_session.commit()

        assert log.id is not None
        assert log.status == "success"
        assert log.records_count == 100

    def test_fetch_log_with_error(self, db_session):
        """测试带错误信息的采集日志"""
        log = FetchLog(
            fetch_date=datetime(2026, 4, 6, 1, 0, 0),
            status="failed",
            records_count=0,
            error_message="API请求超时"
        )
        db_session.add(log)
        db_session.commit()

        assert log.status == "failed"
        assert log.error_message == "API请求超时"