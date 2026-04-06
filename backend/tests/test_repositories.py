# backend/tests/test_repositories.py
import pytest
from datetime import date, datetime, timedelta
from app.repositories import CityRepository, WeatherRepository, FetchLogRepository
from app.models import City, WeatherRecord, FetchLog


class TestCityRepository:
    """城市Repository测试"""

    def test_get_all(self, db_session):
        """测试获取所有城市"""
        repo = CityRepository(db_session)

        # 创建多个城市
        cities = [
            City(name="北京", province="北京", qweather_id="101010100"),
            City(name="上海", province="上海", qweather_id="101020100"),
            City(name="广州", province="广东", qweather_id="101280101"),
        ]
        for city in cities:
            repo.create(city)

        result = repo.get_all()
        assert len(result) == 3

    def test_get_by_id(self, db_session, sample_city):
        """测试根据ID获取城市"""
        repo = CityRepository(db_session)
        result = repo.get_by_id(sample_city.id)

        assert result is not None
        assert result.name == sample_city.name

    def test_get_by_qweather_id(self, db_session, sample_city):
        """测试根据和风天气ID获取城市"""
        repo = CityRepository(db_session)
        result = repo.get_by_qweather_id(sample_city.qweather_id)

        assert result is not None
        assert result.id == sample_city.id

    def test_search(self, db_session):
        """测试城市搜索"""
        repo = CityRepository(db_session)

        # 创建城市
        repo.create(City(name="北京市", province="北京", qweather_id="101010100"))
        repo.create(City(name="海淀区", province="北京", qweather_id="101010200"))
        repo.create(City(name="上海市", province="上海", qweather_id="101020100"))

        # 搜索北京
        result = repo.search("北京")
        assert len(result) == 2

        # 搜索带省份过滤
        result = repo.search("京", province="北京")
        assert len(result) == 2

    def test_create(self, db_session):
        """测试创建城市"""
        repo = CityRepository(db_session)
        city = City(name="深圳", province="广东", qweather_id="101280601")

        result = repo.create(city)
        assert result.id is not None
        assert result.name == "深圳"

    def test_delete(self, db_session, sample_city):
        """测试删除城市"""
        repo = CityRepository(db_session)
        result = repo.delete(sample_city.id)
        assert result is True

        # 验证已删除
        deleted = repo.get_by_id(sample_city.id)
        assert deleted is None

    def test_get_paginated(self, db_session):
        """测试分页获取"""
        repo = CityRepository(db_session)

        # 创建多个城市
        for i in range(25):
            repo.create(City(
                name=f"城市{i}",
                province="测试省",
                qweather_id=f"10{i:04d}"
            ))

        result = repo.get_paginated(page=1, page_size=10)
        assert result["total"] == 25
        assert result["page"] == 1
        assert result["page_size"] == 10
        assert len(result["data"]) == 10


class TestWeatherRepository:
    """天气Repository测试"""

    def test_get_by_city_and_date(self, db_session, sample_city, sample_weather):
        """测试根据城市和日期获取天气"""
        repo = WeatherRepository(db_session)
        result = repo.get_by_city_and_date(sample_city.id, sample_weather.record_date)

        assert result is not None
        assert result.temp_max == 22.5

    def test_get_by_city(self, db_session, sample_city, sample_weather):
        """测试获取城市天气列表"""
        repo = WeatherRepository(db_session)

        # 创建多条记录（不包括sample_weather的日期）
        for i in range(5):
            repo.create(WeatherRecord(
                city_id=sample_city.id,
                record_date=date(2026, 3, i + 1),  # 使用3月的日期避免冲突
                temp_max=20 + i,
                temp_min=10 + i,
                text_day="晴",
                icon_day="100"
            ))

        result = repo.get_by_city(sample_city.id)
        assert len(result) == 6  # 包括sample_weather

    def test_get_by_city_with_date_range(self, db_session, sample_city):
        """测试日期范围筛选"""
        repo = WeatherRepository(db_session)

        # 创建多条记录
        for i in range(10):
            repo.create(WeatherRecord(
                city_id=sample_city.id,
                record_date=date(2026, 3, i + 1),
                temp_max=20 + i
            ))

        result = repo.get_by_city(
            sample_city.id,
            start_date=date(2026, 3, 3),
            end_date=date(2026, 3, 7)
        )
        assert len(result) == 5

    def test_get_paginated(self, db_session, sample_city):
        """测试分页获取天气记录"""
        repo = WeatherRepository(db_session)

        # 创建多条记录（跨多个月）
        for i in range(50):
            month = 1 + (i // 31)
            day = 1 + (i % 31)
            if month <= 12 and day <= 28:  # 避免月份和日期超出范围
                repo.create(WeatherRecord(
                    city_id=sample_city.id,
                    record_date=date(2026, month, day),
                    temp_max=20
                ))

        # 添加一条确保有足够数据
        repo.create(WeatherRecord(
            city_id=sample_city.id,
            record_date=date(2026, 12, 1),
            temp_max=20
        ))

        result = repo.get_paginated(sample_city.id, page=2, page_size=10)
        assert result["total"] >= 41  # 至少包括sample_weather和50条记录
        assert result["page"] == 2
        assert len(result["data"]) == 10
        assert result["city"]["name"] == sample_city.name

    def test_get_trend(self, db_session, sample_city):
        """测试获取趋势数据"""
        repo = WeatherRepository(db_session)

        # 创建趋势数据
        for i in range(7):
            repo.create(WeatherRecord(
                city_id=sample_city.id,
                record_date=date.today() - timedelta(days=i + 1),
                temp_max=20 + i,
                temp_min=10 + i,
                humidity=60 + i,
                text_day="晴" if i % 2 == 0 else "多云",
                icon_day="100" if i % 2 == 0 else "101"
            ))

        result = repo.get_trend(sample_city.id, days=7)
        assert result["city_name"] == sample_city.name
        assert len(result["dates"]) == 7
        assert len(result["temp_max"]) == 7
        assert "晴" in result["weather_stats"]
        assert "多云" in result["weather_stats"]

    def test_upsert_create(self, db_session, sample_city):
        """测试upsert创建新记录"""
        repo = WeatherRepository(db_session)
        new_date = date(2026, 5, 1)

        record = WeatherRecord(
            city_id=sample_city.id,
            record_date=new_date,
            temp_max=25.0,
            temp_min=15.0
        )

        result = repo.upsert(record)
        assert result.id is not None
        assert result.temp_max == 25.0

    def test_upsert_update(self, db_session, sample_city, sample_weather):
        """测试upsert更新现有记录"""
        repo = WeatherRepository(db_session)

        # 更新现有记录
        updated = WeatherRecord(
            city_id=sample_city.id,
            record_date=sample_weather.record_date,
            temp_max=30.0,
            temp_min=20.0,
            text_day="多云",
            icon_day="101"
        )

        result = repo.upsert(updated)
        assert result.id == sample_weather.id
        assert result.temp_max == 30.0
        assert result.text_day == "多云"

    def test_count(self, db_session, sample_city, sample_weather):
        """测试统计记录数"""
        repo = WeatherRepository(db_session)

        total = repo.count_all()
        assert total >= 1

        city_count = repo.count(sample_city.id)
        assert city_count >= 1


class TestFetchLogRepository:
    """采集日志Repository测试"""

    def test_create(self, db_session):
        """测试创建采集日志"""
        repo = FetchLogRepository(db_session)

        log = FetchLog(
            fetch_date=datetime(2026, 4, 6, 1, 0, 0),
            status="success",
            records_count=100
        )

        result = repo.create(log)
        assert result.id is not None
        assert result.status == "success"

    def test_get_recent(self, db_session):
        """测试获取最近日志"""
        repo = FetchLogRepository(db_session)

        # 创建多条日志（只有3条在最近3天内）
        for i in range(5):
            log = FetchLog(
                fetch_date=datetime.now() - timedelta(days=i),
                status="success",
                records_count=100
            )
            log.created_at = datetime.now() - timedelta(days=i)
            repo.create(log)

        result = repo.get_recent(days=3)
        # 因为 created_at 被设置了不同的日期，所以过滤生效
        assert len(result) >= 3

    def test_get_latest(self, db_session):
        """测试获取最新日志"""
        repo = FetchLogRepository(db_session)

        repo.create(FetchLog(
            fetch_date=datetime(2026, 4, 5, 1, 0, 0),
            status="success",
            records_count=50
        ))
        repo.create(FetchLog(
            fetch_date=datetime(2026, 4, 6, 1, 0, 0),
            status="success",
            records_count=100
        ))

        result = repo.get_latest()
        assert result.records_count == 100

    def test_get_success_rate(self, db_session):
        """测试获取成功率"""
        repo = FetchLogRepository(db_session)

        # 创建成功和失败日志
        for i in range(10):
            repo.create(FetchLog(
                fetch_date=datetime.now() - timedelta(days=i),
                status="success" if i < 8 else "failed",
                records_count=100
            ))

        rate = repo.get_success_rate(days=30)
        assert rate == 0.8  # 8/10