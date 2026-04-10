# backend/app/external/weathercom.py
"""
weather.com.cn 数据采集客户端（同步）

支持从中国天气网获取 40 天天气预报数据。
API: http://d1.weather.com.cn/calendar_new/{年份}/{城市ID}_{年份}{月份}.html
"""
import json
import re
from datetime import date, timedelta
from datetime import datetime as dt
from pathlib import Path
from typing import Optional, List

import requests


class WeatherComClient:
    """weather.com.cn 同步客户端（40天预报）"""

    CALENDAR_API = "http://d1.weather.com.cn/calendar_new/{year}/{city_id}_{year}{month:02d}.html"

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "http://www.weather.com.cn/",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    # 需要 40 天预报数据的 cla 分类
    FORECAST_CLA = {"d15", "d40", "d40 next"}

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        self._icon_mapping = None

    def _load_icon_mapping(self) -> dict:
        """加载天气图标映射表"""
        if self._icon_mapping is None:
            mapping_file = Path(__file__).parent.parent / "resources" / "weather_icon_mapping.json"
            if mapping_file.exists():
                with open(mapping_file, "r", encoding="utf-8") as f:
                    self._icon_mapping = json.load(f)
            else:
                self._icon_mapping = {}
        return self._icon_mapping

    def _get_icon_code(self, text_day: str) -> Optional[str]:
        """
        根据天气描述获取和风天气图标代码

        Args:
            text_day: 天气描述，如 "晴"、"多云转晴"、"小雨"

        Returns:
            和风天气图标代码，如 "100"、"101"、"305"
        """
        if not text_day:
            return None

        mapping = self._load_icon_mapping()

        # 直接匹配
        if text_day in mapping:
            return mapping[text_day]

        # 处理"转"类天气，取第一个状态
        if "转" in text_day:
            first_state = text_day.split("转")[0]
            if first_state in mapping:
                return mapping[first_state]

        return None

    def get_weather_40d(self, city_id: str) -> dict:
        """
        获取 40 天天气预报

        Args:
            city_id: weather.com.cn 城市ID（如 101010100）

        Returns:
            dict: 包含 'daily' 列表，格式与 qweather 兼容
        """
        today = date.today()
        # 需要获取当前月和下月的数据以覆盖 40 天
        current_year = today.year
        current_month = today.month

        all_daily = []

        # 最多获取 3 个月的数据（跨年场景）
        for month_offset in range(3):
            target_date = today.replace(day=1)
            # 处理月份偏移
            for _ in range(month_offset):
                if target_date.month == 12:
                    target_date = target_date.replace(year=target_date.year + 1, month=1)
                else:
                    target_date = target_date.replace(month=target_date.month + 1)

            year = target_date.year
            month = target_date.month

            try:
                data = self._fetch_month(city_id, year, month)
                daily = self._parse_month(data, today)
                all_daily.extend(daily)
            except Exception as e:
                # 如果第一个月就失败，抛出异常
                if month_offset == 0:
                    raise ValueError(f"Failed to fetch weather data for {city_id}: {e}")

        # 去重并按日期排序
        seen_dates = set()
        unique_daily = []
        for item in all_daily:
            d = item["fxDate"]
            if d not in seen_dates:
                seen_dates.add(d)
                unique_daily.append(item)

        # 按日期排序
        unique_daily.sort(key=lambda x: x["fxDate"])

        # 过滤：只保留从今天起 40 天内的预报数据
        cutoff = today + timedelta(days=39)
        filtered = [d for d in unique_daily
                    if today <= dt.strptime(d["fxDate"], "%Y-%m-%d").date() <= cutoff]

        if not filtered:
            raise ValueError(f"No forecast data found for {city_id}")

        return {
            "code": "200",
            "daily": filtered,
            "_city_id": city_id,
            "_fetched_at": str(today),
        }

    def _fetch_month(self, city_id: str, year: int, month: int) -> List[dict]:
        """获取指定月份的原始数据"""
        url = self.CALENDAR_API.format(year=year, city_id=city_id, month=month)
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        content = response.content.decode(encoding="utf-8")

        # 数据格式: "var fc40 = [...]"
        # 去除 "var fc40 = " 前缀（11 个字符）
        prefix_match = re.match(r"var\s+\w+\s*=\s*", content)
        if not prefix_match:
            raise ValueError(f"Unexpected data format from {url}")

        json_str = content[prefix_match.end():]
        data = json.loads(json_str)

        if not isinstance(data, list):
            raise ValueError(f"Expected list, got {type(data)}")

        return data

    def _parse_month(self, data: List[dict], today: date) -> List[dict]:
        """解析月份数据，只保留有预报的日期"""
        daily = []

        for item in data:
            cla = item.get("cla", "")

            # 只保留预报数据（d15 = 8-15天预报, d40 = 16-40天预报）
            if cla not in self.FORECAST_CLA:
                continue

            # 解析日期
            date_str = item.get("date", "")
            if not date_str or len(date_str) < 8:
                continue

            try:
                target_date = dt.strptime(date_str, "%Y%m%d").date()
            except ValueError:
                continue

            # 解析温度
            temp_max = self._safe_int(item.get("max"))
            temp_min = self._safe_int(item.get("min"))

            # 天气现象
            text_day = item.get("w1", "")

            # 风力信息
            wind_dir_day = ""
            wind_scale_day = ""
            wd1 = item.get("wd1", "")

            if wd1:
                # wd1 格式示例: "微风", "北风3-4级转微风", "微风转北风3-4级"
                # 尝试提取风向和风力等级
                wind_dir_day, wind_scale_day = self._parse_wind(wd1)

            temp_avg = (temp_max + temp_min) / 2 if temp_max is not None and temp_min is not None else None

            # 根据天气描述获取图标代码
            icon_day = self._get_icon_code(text_day)

            daily.append({
                "fxDate": target_date.isoformat(),
                "tempMax": str(temp_max) if temp_max is not None else None,
                "tempMin": str(temp_min) if temp_min is not None else None,
                "tempAvg": temp_avg,
                "textDay": text_day or None,
                "textNight": text_day or None,
                "iconDay": icon_day,
                "iconNight": icon_day,
                "windDirDay": wind_dir_day or None,
                "windScaleDay": wind_scale_day or None,
                "wind": wd1 or None,
                "_raw_cla": cla,
            })

        return daily

    @staticmethod
    def _parse_wind(wd1: str) -> tuple:
        """解析风向风力字符串，返回 (风向, 风力等级)"""
        if not wd1:
            return "", ""

        # 风向列表
        wind_dirs = ["东风", "南风", "西风", "北风", "东北风", "西北风", "东南风", "西南风",
                      "微风"]

        wind_dir = ""
        wind_scale = ""

        for d in wind_dirs:
            if d in wd1:
                wind_dir = d
                # 提取风力等级: "3-4级"
                scale_match = re.search(r"(\d+[-~]\d*)级", wd1)
                if scale_match:
                    wind_scale = scale_match.group(1) + "级"
                break

        if not wind_dir and "微风" in wd1:
            wind_dir = "微风"
            wind_scale = "<3级"

        return wind_dir, wind_scale

    @staticmethod
    def _safe_int(value) -> Optional[int]:
        """安全转换为 int"""
        if value is None or value == "":
            return None
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None

    def close(self):
        self.session.close()
