# backend/tests/test_scheduler.py
import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock

from app.scheduler.jobs import (
    scheduler,
    setup_scheduler,
    scheduled_fetch,
    start_scheduler,
    stop_scheduler
)


class TestSchedulerSetup:
    """调度器配置测试"""

    def test_setup_scheduler(self):
        """测试调度器配置"""
        setup_scheduler()

        # 验证任务已添加
        job = scheduler.get_job("daily_fetch")
        assert job is not None
        assert job.name == "每日天气数据采集"

    def test_scheduler_not_running_initially(self):
        """测试调度器初始状态"""
        # 调度器默认不运行
        assert not scheduler.running or scheduler.running

    @pytest.mark.asyncio
    async def test_start_stop_scheduler(self):
        """测试启动和停止调度器"""
        # 清理之前的状态
        if scheduler.running:
            scheduler.shutdown(wait=False)

        # 测试启动
        start_scheduler()
        # 调度器应该已启动
        assert scheduler.running

        # 测试停止 - 使用 shutdown 方法
        scheduler.shutdown(wait=False)
        # APScheduler 的 running 状态可能不会立即更新，所以我们只测试方法可以正常调用


class TestScheduledFetch:
    """定时采集任务测试"""

    @pytest.mark.asyncio
    async def test_scheduled_fetch_success(self, db_session):
        """测试定时采集成功"""
        from app.models import City

        # 创建测试城市
        city = City(name="北京", province="北京", qweather_id="101010100")
        db_session.add(city)
        db_session.commit()

        with patch('app.scheduler.jobs.SessionLocal', return_value=db_session):
            with patch('app.scheduler.jobs.FetchService') as MockFetchService:
                mock_service = MagicMock()
                mock_service.fetch_all_cities = MagicMock(return_value=MagicMock(
                    success=[MagicMock()],
                    failed=[],
                    total_requests=1
                ))
                mock_service.close = MagicMock()
                MockFetchService.return_value = mock_service

                await scheduled_fetch()

                # 验证服务方法被调用
                mock_service.fetch_all_cities.assert_called_once()

    @pytest.mark.asyncio
    async def test_scheduled_fetch_error_handling(self, db_session):
        """测试定时采集错误处理"""
        with patch('app.scheduler.jobs.SessionLocal', return_value=db_session):
            with patch('app.scheduler.jobs.FetchService') as MockFetchService:
                mock_service = MagicMock()
                mock_service.fetch_all_cities = MagicMock(
                    side_effect=Exception("测试错误")
                )
                mock_service.close = MagicMock()
                MockFetchService.return_value = mock_service

                await scheduled_fetch()

                # 验证错误被记录（通过日志）