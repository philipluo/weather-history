# backend/tests/test_external.py
import pytest
from datetime import datetime, timedelta
import asyncio
from app.external.qweather import QWeatherClient, MockQWeatherClient
from app.external.exceptions import (
    QWeatherError,
    RateLimitExceeded,
    APIResponseError,
    NetworkError,
    ERROR_CODES
)
from app.utils.rate_limiter import RateLimiter, MockRateLimiter


class TestQWeatherClient:
    """和风天气客户端测试"""

    @pytest.mark.asyncio
    async def test_mock_client_get_weather_3d(self):
        """测试 Mock 客户端获取3天天气预报"""
        client = MockQWeatherClient(api_key="test_key")
        result = await client.get_weather_3d("101010100")

        assert result["code"] == "200"
        assert len(result["daily"]) == 3
        assert "tempMax" in result["daily"][0]
        await client.close()

    @pytest.mark.asyncio
    async def test_mock_client_get_weather_now(self):
        """测试 Mock 客户端获取实时天气"""
        client = MockQWeatherClient(api_key="test_key")
        result = await client.get_weather_now("101010100")

        assert result["code"] == "200"
        assert result["now"]["temp"] == "22"
        await client.close()

    @pytest.mark.asyncio
    async def test_client_context_manager(self):
        """测试客户端上下文管理器"""
        async with MockQWeatherClient(api_key="test_key") as client:
            result = await client.get_weather_now("101010100")
            assert result["code"] == "200"


class TestExceptions:
    """异常测试"""

    def test_api_response_error(self):
        """测试 API 响应异常"""
        error = APIResponseError("401", "认证错误")
        assert error.code == "401"
        assert error.message == "认证错误"
        assert "401" in str(error)

    def test_rate_limit_exceeded(self):
        """测试限流异常"""
        error = RateLimitExceeded("请求次数已达上限")
        assert isinstance(error, QWeatherError)

    def test_network_error(self):
        """测试网络异常"""
        error = NetworkError("连接超时")
        assert isinstance(error, QWeatherError)

    def test_error_codes_mapping(self):
        """测试错误码映射"""
        assert ERROR_CODES["200"] == "请求成功"
        assert ERROR_CODES["401"] == "认证错误"
        assert ERROR_CODES["429"] == "请求超过限制"


class TestRateLimiter:
    """限流器测试"""

    @pytest.mark.asyncio
    async def test_acquire_success(self):
        """测试成功获取许可"""
        limiter = RateLimiter(max_requests=10, period_hours=24)
        result = await limiter.acquire()
        assert result is True
        assert limiter.used == 1

    @pytest.mark.asyncio
    async def test_acquire_limit_exceeded(self):
        """测试超限"""
        limiter = RateLimiter(max_requests=2, period_hours=24)

        # 成功获取两次
        await limiter.acquire()
        await limiter.acquire()

        # 第三次应该失败
        with pytest.raises(RateLimitExceeded):
            await limiter.acquire()

    @pytest.mark.asyncio
    async def test_remaining_property(self):
        """测试剩余请求数"""
        limiter = RateLimiter(max_requests=10, period_hours=24)

        assert limiter.remaining == 10

        await limiter.acquire()
        assert limiter.remaining == 9

        await limiter.acquire()
        assert limiter.remaining == 8

    @pytest.mark.asyncio
    async def test_reset(self):
        """测试重置"""
        limiter = RateLimiter(max_requests=10, period_hours=24)

        await limiter.acquire()
        await limiter.acquire()
        assert limiter.used == 2

        limiter.reset()
        assert limiter.used == 0
        assert limiter.remaining == 10

    @pytest.mark.asyncio
    async def test_period_cleanup(self):
        """测试过期清理"""
        limiter = RateLimiter(max_requests=10, period_hours=24)

        # 添加一个过期记录
        limiter.requests.append(datetime.now() - timedelta(hours=25))

        # 清理应该自动发生
        remaining = limiter.remaining
        assert remaining == 10

    @pytest.mark.asyncio
    async def test_mock_rate_limiter(self):
        """测试 Mock 限流器"""
        limiter = MockRateLimiter()

        # Mock 限流器总是成功
        result = await limiter.acquire()
        assert result is True

        # Mock 限流器剩余数量很大
        assert limiter.remaining == 1000


class TestRateLimiterConcurrency:
    """限流器并发测试"""

    @pytest.mark.asyncio
    async def test_concurrent_acquire(self):
        """测试并发获取许可"""
        limiter = RateLimiter(max_requests=100, period_hours=24)

        # 并发获取 50 个许可
        tasks = [limiter.acquire() for _ in range(50)]
        results = await asyncio.gather(*tasks)

        assert all(results)
        assert limiter.used == 50
        assert limiter.remaining == 50