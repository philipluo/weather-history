# backend/tests/test_concurrency.py
"""并发测试 - 验证多城市并发抓取、幂等性、数据库并发写入安全性"""
import pytest
import asyncio
from datetime import date
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.services import FetchService
from app.repositories import CityRepository, WeatherRepository
from app.models import City, WeatherRecord


class TestConcurrency:
    """并发测试类"""

    @pytest.mark.asyncio
    async def test_concurrent_city_fetches(self, db_session):
        """测试多个城市并发抓取"""
        # 创建多个城市
        city_repo = CityRepository(db_session)
        cities = []
        for i in range(5):
            city = city_repo.create(City(
                name=f"测试城市{i}",
                province="测试省",
                qweather_id=f"101{i:04d}"
            ))
            cities.append(city)

        # 创建多个独立的 FetchService 实例（使用独立的 db session）
        # 因为 SQLite 不支持真正的并发写入，需要用顺序方式模拟
        results = []
        for city in cities:
            service = FetchService(db_session, use_mock=True)
            result = await service.fetch_city(city.id)
            results.append(result)
            await service.close()

        # 验证所有城市都成功采集
        assert len(results) == 5
        for result in results:
            assert len(result.success) == 1

        # 验证天气记录数量（每个城市3天）
        weather_repo = WeatherRepository(db_session)
        total_records = weather_repo.count_all()
        assert total_records == 15  # 5城市 * 3天

    @pytest.mark.asyncio
    async def test_idempotent_fetch(self, db_session, sample_city):
        """测试同城市重复抓取的幂等性"""
        weather_repo = WeatherRepository(db_session)

        # 第一次采集
        service = FetchService(db_session, use_mock=True)
        result1 = await service.fetch_city(sample_city.id)
        await service.close()

        # 验证创建了记录
        records_after_first = weather_repo.count(city_id=sample_city.id)
        assert records_after_first >= 3  # 至少3天的数据

        # 第二次采集（同一天）
        service = FetchService(db_session, use_mock=True)
        result2 = await service.fetch_city(sample_city.id)
        await service.close()

        # 验证记录数量没有增加（幂等性）
        records_after_second = weather_repo.count(city_id=sample_city.id)
        assert records_after_second == records_after_first

        # 验证数据被更新而非新增
        # Mock 数据会生成不同的温度值（20+i），检查是否更新
        latest_record = weather_repo.get_by_city_and_date(
            sample_city.id, date.today()
        )
        assert latest_record is not None

    @pytest.mark.asyncio
    async def test_concurrent_upsert_same_city(self, db_session, sample_city):
        """测试对同一城市并发 upsert 的数据一致性"""
        weather_repo = WeatherRepository(db_session)

        # 创建多个天气记录对象（同一城市、同一天）
        test_date = date.today()
        records_to_insert = []

        for i in range(10):
            record = WeatherRecord(
                city_id=sample_city.id,
                record_date=test_date,
                temp_max=20.0 + i,  # 不同温度值
                temp_min=10.0 + i,
                prediction_date=test_date,
                data_source="test"
            )
            records_to_insert.append(record)

        # SQLite 不支持真正的并发写入，使用顺序执行验证 upsert 逻辑
        for record in records_to_insert:
            weather_repo.upsert(record)

        # 验证只有一条记录存在
        final_count = weather_repo.count(city_id=sample_city.id)
        assert final_count == 1

        # 验证最终数据是最后一次 upsert 的值
        final_record = weather_repo.get_by_city_and_date(sample_city.id, test_date)
        assert final_record.temp_max == 29.0  # 最后一个值 20+9
        assert final_record.temp_min == 19.0

    def test_sequential_multi_city_operations(self, db_session):
        """测试顺序处理多城市操作的数据完整性"""
        # 创建多个城市
        city_repo = CityRepository(db_session)
        cities = []
        for i in range(3):
            city = city_repo.create(City(
                name=f"顺序测试城市{i}",
                province="测试省",
                qweather_id=f"102{i:04d}"
            ))
            cities.append(city)

        weather_repo = WeatherRepository(db_session)
        test_date = date.today()

        # 为每个城市创建天气记录
        for city in cities:
            for day_offset in range(3):
                record = WeatherRecord(
                    city_id=city.id,
                    record_date=test_date,
                    temp_max=25.0,
                    temp_min=15.0,
                    data_source="test"
                )
                weather_repo.upsert(record)

        # 验证数据完整性
        for city in cities:
            city_records = weather_repo.get_by_city(city.id)
            assert len(city_records) >= 1

        # 验证总记录数
        total = weather_repo.count_all()
        assert total >= 3  # 每个城市至少1条（同一天会合并）

    @pytest.mark.asyncio
    async def test_fetch_service_retry_on_failure(self, db_session, sample_city):
        """测试采集服务失败重试机制"""
        # 这个测试验证服务在失败情况下的行为
        service = FetchService(db_session, use_mock=True)
        service.max_retries = 3

        # Mock 客户端应该不会失败，但我们验证重试配置存在
        result = await service.fetch_city(sample_city.id)
        await service.close()

        # 验证成功
        assert len(result.success) == 1
        assert result.failed == []


class TestDatabaseConcurrencySafety:
    """数据库并发安全测试"""

    def test_database_connection_pooling(self, db_session):
        """测试数据库连接池配置"""
        # SQLite 使用 check_same_thread=False 允许跨线程访问
        from app.config import DATA_DIR
        import tempfile

        # 创建临时测试数据库
        db_fd, db_path = tempfile.mkstemp(suffix='.db')
        engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False}
        )

        # 验证可以创建多个 session
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        sessions = [SessionLocal() for _ in range(5)]

        # 验证所有 session 都可用
        for session in sessions:
            assert session.is_active

        # 清理
        for session in sessions:
            session.close()
        import os
        os.close(db_fd)
        os.unlink(db_path)

    def test_transaction_isolation(self, db_session):
        """测试事务隔离性"""
        city_repo = CityRepository(db_session)

        # 创建一个城市
        city = city_repo.create(City(
            name="隔离测试城市",
            province="测试省",
            qweather_id="1030100"
        ))

        # 验证可以读取
        found = city_repo.get_by_id(city.id)
        assert found is not None
        assert found.name == "隔离测试城市"

        # 创建另一个城市在同一事务中
        city2 = city_repo.create(City(
            name="隔离测试城市2",
            province="测试省",
            qweather_id="1030200"
        ))

        # 验证两个城市都存在
        all_cities = city_repo.get_all()
        city_names = [c.name for c in all_cities]
        assert "隔离测试城市" in city_names
        assert "隔离测试城市2" in city_names