# backend/app/external/weathercom.py
"""
weather.com.cn 数据采集客户端（同步）
"""
import re
import json
from datetime import date, timedelta
from typing import Optional

import requests
from bs4 import BeautifulSoup


class WeatherComClient:
    """weather.com.cn 同步客户端"""

    BASE_URL = "https://www.weather.com.cn/weather/{city_id}.shtml"

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.weather.com.cn/",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def get_weather_7d(self, city_id: str) -> dict:
        """
        获取7天天气预报

        Args:
            city_id: weather.com.cn 城市ID（与 qweather_id 相同，如 101010100）

        Returns:
            dict: 包含 'daily' 列表，格式与 qweather 兼容
        """
        url = self.BASE_URL.format(city_id=city_id)
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        response.encoding = "utf-8"

        return self._parse(response.text, city_id)

    def _parse(self, html: str, city_id: str) -> dict:
        """解析 HTML，返回兼容格式的字典"""
        soup = BeautifulSoup(html, "html.parser")
        forecast_7d = soup.find("div", id="7d")

        if not forecast_7d:
            raise ValueError(f"No 7-day forecast found for {city_id}")

        days = forecast_7d.find_all("li")[:7]  # 只取前7天
        today = date.today()
        daily = []

        for i, li in enumerate(days):
            try:
                # 日期
                date_elem = li.find("h1")
                date_text = date_elem.get_text(strip=True) if date_elem else ""

                # 天气现象
                weather_elem = li.find("p", class_="wea")
                text_day = weather_elem.get_text(strip=True) if weather_elem else ""

                # 温度: <span>30</span>/<i>16℃</i> → span=高温, i=低温
                temp_elem = li.find("p", class_="tem")
                if temp_elem:
                    span = temp_elem.find("span")
                    i_tag = temp_elem.find("i")
                    temp_max = int(span.get_text(strip=True)) if span else None
                    temp_min_str = i_tag.get_text(strip=True) if i_tag else ""
                    temp_min = int(temp_min_str.replace("℃", "")) if temp_min_str else None
                else:
                    temp_max = temp_min = None

                # 风力
                wind_elem = li.find("p", class_="win")
                wind_text = wind_elem.get_text(strip=True) if wind_elem else ""

                target_date = today + timedelta(days=i)
                temp_avg = (temp_max + temp_min) / 2 if temp_max and temp_min else None

                daily.append({
                    "fxDate": target_date.isoformat(),
                    "tempMax": str(temp_max) if temp_max is not None else None,
                    "tempMin": str(temp_min) if temp_min is not None else None,
                    "tempAvg": temp_avg,
                    "textDay": text_day,
                    "textNight": text_day,
                    "wind": wind_text,
                    "_raw_date": date_text,
                })
            except Exception:
                continue

        return {
            "code": "200",
            "daily": daily,
            "_city_id": city_id,
            "_fetched_at": str(today),
        }

    def close(self):
        self.session.close()
