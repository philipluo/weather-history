# backend/tests/test_services.py
import pytest
from datetime import date, datetime
from app.services import CityService, WeatherService, FetchService, StatsService
from app.repositories import CityRepository, WeatherRepository, FetchLogRepository
from app.models import City, WeatherRecord, FetchLog
from app.schemas.city import CityCreate
from app.external.exceptions import RateLimitExceeded


class TestCityService:
    """城市服务测试"""

    def test_get_all(self, db_session):
        """测试获取所有城市"""
        service = CityService(db_session)

        # 创建多个城市
        repo = CityRepository(db_session)
        repo.create(City(name="北京", province="北京", qweather_id="101010100"))
        repo.create(City(name="上海", province="上海", qweather_id="101020100"))

        result = service.get_all()
        assert len(result) == 2

    def test_get_by_id(self, db_session, sample_city):
        """测试根据ID获取城市"""
        service = CityService(db_session)
        result = service.get_by_id(sample_city.id)

        assert result is not None
        assert result.name == sample_city.name

    def test_get_paginated(self, db_session):
        """测试分页获取"""
        service = CityService(db_session)

        # 创建多个城市
        repo = CityRepository(db_session)
        for i in range(25):
            repo.create(City(name=f"城市{i}", province="测试省", qweather_id=f"10{i:04d}"))

        result = service.get_paginated(page=1, page_size=10)
        assert result.total == 25
        assert result.page == 1
        assert result.page_size == 10
        assert len(result.data) == 10

    def test_search(self, db_session):
        """测试城市搜索"""
        service = CityService(db_session)

        repo = CityRepository(db_session)
        repo.create(City(name="北京市", province="北京", qweather_id="101010100"))
        repo.create(City(name="上海市", province="上海", qweather_id="101020100"))

        result = service.search("北京")
        assert len(result.data) == 1
        assert result.data[0].name == "北京市"

    def test_create(self, db_session):
        """测试创建城市"""
        service = CityService(db_session)
        city_data = CityCreate(
            name="广州",
            province="广东",
            qweather_id="101280101",
            latitude=23.1291,
            longitude=113.2644,
            is_capital=True
        )

        result = service.create(city_data)
        assert result.id is not None
        assert result.name == "广州"

    def test_delete(self, db_session, sample_city):
        """测试删除城市"""
        service = CityService(db_session)
        result = service.delete(sample_city.id)
        assert result is True

        # 验证已删除
        deleted = service.get_by_id(sample_city.id)
        assert deleted is None

    def test_count(self, db_session, sample_city):
        """测试统计城市数量"""
        service = CityService(db_session)

        repo = CityRepository(db_session)
        repo.create(City(name="上海", province="上海", qweather_id="101020100"))
        repo.create(City(name="广州", province="广东", qweather_id="101280101"))

        count = service.count()
        assert count == 3  # sample_city + 2


class TestWeatherService:
    """天气服务测试"""

    def test_get_weather_by_city(self, db_session, sample_city, sample_weather):
        """测试查询城市天气"""
        service = WeatherService(db_session)

        result = service.get_weather_by_city(sample_city.qweather_id)
        assert result.total >= 1
        assert result.city["name"] == sample_city.name
        assert len(result.data) >= 1

    def test_get_weather_by_city_not_found(self, db_session):
        """测试查询不存在城市的天气"""
        service = WeatherService(db_session)

        with pytest.raises(ValueError) as exc_info:
            service.get_weather_by_city("999999999")

        assert "999999999 不存在" in str(exc_info.value)

    def test_get_weather_by_city_with_date_range(self, db_session, sample_city):
        """测试日期范围筛选"""
        service = WeatherService(db_session)

        # 创建多条记录
        repo = WeatherRepository(db_session)
        for i in range(10):
            repo.create(WeatherRecord(
                city_id=sample_city.id,
                record_date=date(2026, 3, i + 1),
                temp_max=20 + i
            ))

        result = service.get_weather_by_city(
            sample_city.qweather_id,
            start_date=date(2026, 3, 3),
            end_date=date(2026, 3, 7)
        )
        assert result.total == 5

    def test_get_weather_trend(self, db_session, sample_city):
        """测试获取天气趋势"""
        service = WeatherService(db_session)

        # 创建趋势数据
        repo = WeatherRepository(db_session)
        from datetime import timedelta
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

        result = service.get_weather_trend(sample_city.qweather_id, days=7)
        assert result.city_name == sample_city.name
        assert len(result.dates) == 7
        assert "晴" in result.weather_stats

    def test_get_weather_trend_days_limit(self, db_session, sample_city):
        """测试趋势天数限制"""
        service = WeatherService(db_session)

        # 天数超过最大值
        result = service.get_weather_trend(sample_city.qweather_id, days=100)
        assert result.days == 90

        # 天数小于最小值
        result = service.get_weather_trend(sample_city.qweather_id, days=0)
        assert result.days == 1


class TestFetchService:
    """数据采集服务测试"""

    @pytest.mark.asyncio
    async def test_fetch_city(self, db_session, sample_city):
        """测试采集单个城市"""
        service = FetchService(db_session, use_mock=True)

        result = await service.fetch_city(sample_city.id)

        assert len(result.success) == 1
        assert result.success[0].city_id == sample_city.id
        await service.close()

    @pytest.mark.asyncio
    async def test_fetch_city_not_found(self, db_session):
        """测试采集不存在城市"""
        service = FetchService(db_session, use_mock=True)

        with pytest.raises(ValueError) as exc_info:
            await service.fetch_city(999)

        assert "999 不存在" in str(exc_info.value)
        await service.close()

    @pytest.mark.asyncio
    async def test_fetch_all_cities(self, db_session):
        """测试采集所有城市"""
        service = FetchService(db_session, use_mock=True)

        # 创建多个城市
        repo = CityRepository(db_session)
        repo.create(City(name="北京", province="北京", qweather_id="101010100"))
        repo.create(City(name="上海", province="上海", qweather_id="101020100"))

        result = await service.fetch_all_cities()

        assert len(result.success) == 2
        await service.close()

    @pytest.mark.asyncio
    async def test_fetch_creates_log(self, db_session, sample_city):
        """测试采集生成日志"""
        service = FetchService(db_session, use_mock=True)

        await service.fetch_city(sample_city.id)

        # 验证日志创建
        log_repo = FetchLogRepository(db_session)
        latest = log_repo.get_latest()

        assert latest is not None
        assert latest.status == "success"
        await service.close()


class TestStatsService:
    """统计服务测试"""

    def test_get_stats(self, db_session, sample_city, sample_weather):
        """测试获取统计"""
        service = StatsService(db_session)

        # 创建采集日志
        log_repo = FetchLogRepository(db_session)
        log_repo.create(FetchLog(
            fetch_date=datetime.now(),
            status="success",
            records_count=100
        ))

        stats = service.get_stats()

        assert stats.cities_count >= 1
        assert stats.records_count >= 1
        assert stats.fetch_success_rate >= 0
        assert stats.storage_used_mb >= 0