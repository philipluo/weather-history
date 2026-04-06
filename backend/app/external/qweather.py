# backend/app/external/qweather.py
import httpx
from typing import Optional, Dict, Any
from app.config import settings
from app.external.exceptions import APIResponseError, NetworkError, ERROR_CODES


class QWeatherClient:
    """和风天气 API 客户端"""

    # 使用用户专属 API Host
    BASE_URL = "https://pv2yvyggep.re.qweatherapi.com/v7"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.QWEATHER_API_KEY
        # 启用压缩支持
        self.client = httpx.AsyncClient(timeout=10.0, follow_redirects=True)

    async def get_weather_now(self, location: str) -> Dict[str, Any]:
        """获取实时天气（免费）"""
        url = f"{self.BASE_URL}/weather/now"
        params = {
            "location": location,
            "key": self.api_key
        }
        try:
            response = await self.client.get(url, params=params)
            data = response.json()
            self._check_response(data)
            return data
        except httpx.HTTPError as e:
            raise NetworkError(f"网络请求失败: {str(e)}")

    async def get_weather_3d(self, location: str) -> Dict[str, Any]:
        """获取3天天气预报（免费）

        返回包含今天在内3天的天气预报，有最高/最低温度
        """
        url = f"{self.BASE_URL}/weather/3d"
        params = {
            "location": location,
            "key": self.api_key
        }
        try:
            response = await self.client.get(url, params=params)
            data = response.json()
            self._check_response(data)
            return data
        except httpx.HTTPError as e:
            raise NetworkError(f"网络请求失败: {str(e)}")

    async def get_weather_history(self, location: str, date: str) -> Dict[str, Any]:
        """获取历史天气（付费）

        Args:
            location: 和风天气城市ID
            date: 日期，格式为 YYYYMMDD

        Returns:
            API 返回的 JSON 数据
        """
        url = f"{self.BASE_URL}/weather/history"
        params = {
            "location": location,
            "date": date,
            "key": self.api_key
        }
        try:
            response = await self.client.get(url, params=params)
            data = response.json()
            self._check_response(data)
            return data
        except httpx.HTTPError as e:
            raise NetworkError(f"网络请求失败: {str(e)}")

    async def get_city_lookup(self, location: str) -> Dict[str, Any]:
        """城市查询"""
        url = "https://geoapi.qweather.com/v2/city/lookup"
        params = {
            "location": location,
            "key": self.api_key
        }
        try:
            response = await self.client.get(url, params=params)
            data = response.json()
            self._check_response(data)
            return data
        except httpx.HTTPError as e:
            raise NetworkError(f"网络请求失败: {str(e)}")

    def _check_response(self, data: Dict[str, Any]) -> None:
        """检查 API 响应"""
        code = data.get("code", "")
        if code != "200" and code != "204":
            message = ERROR_CODES.get(code, data.get("message", "Unknown error"))
            raise APIResponseError(code, message)

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


class MockQWeatherClient(QWeatherClient):
    """Mock 客户端用于测试"""

    async def get_weather_3d(self, location: str) -> Dict[str, Any]:
        """返回模拟的3天天气预报数据"""
        from datetime import date, timedelta
        today = date.today()
        daily = []
        for i in range(3):
            d = today + timedelta(days=i)
            daily.append({
                "fxDate": str(d),
                "sunrise": "05:52",
                "sunset": "18:43",
                "moonrise": "23:18",
                "moonset": "07:37",
                "moonPhase": "亏凸月",
                "moonPhaseIcon": "805",
                "tempMax": str(20 + i),
                "tempMin": str(10 + i),
                "iconDay": "100" if i % 2 == 0 else "101",
                "textDay": "晴" if i % 2 == 0 else "多云",
                "iconNight": "150",
                "textNight": "晴",
                "wind360Day": "0",
                "windDirDay": "北风",
                "windScaleDay": "1-3",
                "windSpeedDay": "16",
                "wind360Night": "0",
                "windDirNight": "北风",
                "windScaleNight": "1-3",
                "windSpeedNight": "3",
                "humidity": str(60 + i),
                "precip": "0.0",
                "pressure": "1015",
                "vis": "25",
                "cloud": str(i),
                "uvIndex": "7"
            })
        return {
            "code": "200",
            "daily": daily
        }

    async def get_weather_now(self, location: str) -> Dict[str, Any]:
        """返回模拟的实时天气数据"""
        return {
            "code": "200",
            "now": {
                "temp": "22",
                "humidity": "65",
                "text": "晴"
            }
        }