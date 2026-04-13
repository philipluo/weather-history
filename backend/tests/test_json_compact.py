# backend/tests/test_json_compact.py
"""测试 JSON 精简功能"""
import pytest
from unittest.mock import MagicMock
from app.services.fetch_service import FetchService


def test_compact_weathercom_json():
    """测试 weathercom JSON 精简"""
    service = FetchService(MagicMock(), source="weathercom", use_mock=True)

    raw_response = {
        "code": "200",
        "_city_id": "101010100",
        "_fetched_at": "2026-04-11",
        "daily": [
            {
                "fxDate": "2026-04-11",
                "tempMax": "7",
                "tempMin": "-1",
                "tempAvg": 3.0,
                "textDay": "阴转多云",
                "textNight": "阴转多云",
                "iconDay": "104",
                "iconNight": "104",
                "windDirDay": "北风",
                "windScaleDay": "3-4级",
                "wind": "西北风3-4级转微风",
                "_raw_cla": "d15"
            },
            {
                "fxDate": "2026-04-26",
                "tempMax": "12",
                "tempMin": "5",
                "tempAvg": 8.5,
                "textDay": None,
                "wind": None,
                "_raw_cla": "d40"
            }
        ]
    }

    compacted = service._compact_weather_json(raw_response, "weathercom")

    # 验证响应级元数据已移除
    assert "code" not in compacted
    assert "_city_id" not in compacted
    assert "_fetched_at" not in compacted

    # 验证 daily 数组精简
    assert len(compacted["daily"]) == 2

    # 第一条：保留扩展字段
    day1 = compacted["daily"][0]
    assert day1["textDay"] == "阴转多云"
    assert day1["textNight"] == "阴转多云"  # 保留（未来可能区分）
    assert day1["iconNight"] == "104"       # 保留
    assert day1["wind"] == "西北风3-4级转微风"  # 保留完整风况
    assert "_raw_cla" not in day1

    # 第二条：null 字段已移除
    day2 = compacted["daily"][1]
    assert "textDay" not in day2  # null 已移除
    assert "wind" not in day2     # null 已移除
    assert "_raw_cla" not in day2


def test_compact_qweather_json():
    """测试 qweather JSON 精简"""
    service = FetchService(MagicMock(), source="qweather_api", use_mock=True)

    raw_response = {
        "code": "200",
        "updateTime": "2026-04-11T10:00+0800",
        "fxLink": "https://example.com",
        "daily": [{
            "fxDate": "2026-04-11",
            "tempMax": "7",
            "tempMin": "-1",
            "textDay": "晴",
            "textNight": "多云",
            "iconDay": "100",
            "iconNight": "101",
            "humidity": "60",
            "uvIndex": "7"
        }],
        "refer": {
            "sources": ["QWeather"],
            "license": ["commercial"]
        }
    }

    compacted = service._compact_weather_json(raw_response, "qweather_api")

    # 验证元数据已移除
    assert "code" not in compacted
    assert "updateTime" not in compacted
    assert "fxLink" not in compacted
    assert "refer" not in compacted

    # 验证可选字段保留
    day = compacted["daily"][0]
    assert day["textDay"] == "晴"
    assert day["textNight"] == "多云"
    assert day["iconDay"] == "100"
    assert day["iconNight"] == "101"
    assert day["humidity"] == 60.0
    assert day["uvIndex"] == 7


def test_compact_preserves_empty_string_vs_null():
    """测试空字符串与 null 的区分处理"""
    service = FetchService(MagicMock(), source="qweather_api", use_mock=True)

    raw_response = {
        "daily": [{
            "fxDate": "2026-04-11",
            "tempMax": "10",
            "tempMin": "5",
            "textDay": "",  # 空字符串应被移除
            "textNight": "晴",  # 非空应保留
        }]
    }

    compacted = service._compact_weather_json(raw_response, "qweather_api")
    day = compacted["daily"][0]

    # 空字符串移除
    assert "textDay" not in day
    # 非空保留
    assert day["textNight"] == "晴"


def test_parse_weather_data_calls_compact():
    """测试 _parse_weather_data 调用精简函数"""
    service = FetchService(MagicMock(), source="weathercom", use_mock=True)

    weather_data = {
        "fxDate": "2026-04-11",
        "tempMax": "7",
        "tempMin": "-1",
        "textDay": "晴",
    }

    response = {
        "code": "200",
        "_city_id": "101010100",
        "daily": [weather_data]
    }

    parsed = service._parse_weather_data(weather_data, response)

    # weather_json 应为精简后的结果
    assert "code" not in parsed["weather_json"]
    assert "_city_id" not in parsed["weather_json"]
    assert parsed["weather_json"]["daily"][0]["textDay"] == "晴"