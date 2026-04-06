# backend/app/utils/rate_limiter.py
import asyncio
from datetime import datetime, timedelta
from collections import deque
from typing import Deque
from app.external.exceptions import RateLimitExceeded


class RateLimiter:
    """令牌桶限流器，适配和风天气 1000 次/天限制"""

    def __init__(self, max_requests: int = 950, period_hours: int = 24):
        self.max_requests = max_requests
        self.period = timedelta(hours=period_hours)
        self.requests: Deque[datetime] = deque()
        self.lock = asyncio.Lock()

    async def acquire(self) -> bool:
        """获取一个请求许可"""
        async with self.lock:
            now = datetime.now()

            # 清理过期记录
            while self.requests and now - self.requests[0] > self.period:
                self.requests.popleft()

            if len(self.requests) >= self.max_requests:
                # 计算等待时间
                wait_time = self.period - (now - self.requests[0])
                raise RateLimitExceeded(f"API 请求次数已达上限，请等待 {wait_time}")

            self.requests.append(now)
            return True

    @property
    def remaining(self) -> int:
        """返回剩余可用请求数"""
        now = datetime.now()
        while self.requests and now - self.requests[0] > self.period:
            self.requests.popleft()
        return self.max_requests - len(self.requests)

    @property
    def used(self) -> int:
        """返回已使用请求数"""
        return len(self.requests)

    def reset(self) -> None:
        """重置限流器"""
        self.requests.clear()


class MockRateLimiter(RateLimiter):
    """Mock 限流器用于测试"""

    async def acquire(self) -> bool:
        """始终返回成功"""
        return True

    @property
    def remaining(self) -> int:
        """返回剩余可用请求数"""
        return 1000