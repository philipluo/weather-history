#!/bin/bash
# scripts/init_cities.py
# 初始化城市数据脚本

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import SessionLocal, init_db
from app.repositories.city_repo import CityRepository
from app.models.city import City

# 主要城市数据
CITIES_DATA = [
    {"name": "北京", "province": "北京", "qweather_id": "101010100", "latitude": 39.9042, "longitude": 116.4074, "is_capital": True},
    {"name": "上海", "province": "上海", "qweather_id": "101020100", "latitude": 31.2304, "longitude": 121.4737, "is_capital": True},
    {"name": "天津", "province": "天津", "qweather_id": "101030100", "latitude": 39.0842, "longitude": 117.2010, "is_capital": True},
    {"name": "重庆", "province": "重庆", "qweather_id": "101040100", "latitude": 29.5647, "longitude": 106.5503, "is_capital": True},
    {"name": "哈尔滨", "province": "黑龙江", "qweather_id": "101050101", "latitude": 45.8038, "longitude": 126.5350, "is_capital": True},
    {"name": "长春", "province": "吉林", "qweather_id": "101060101", "latitude": 43.8171, "longitude": 125.3235, "is_capital": True},
    {"name": "沈阳", "province": "辽宁", "qweather_id": "101070101", "latitude": 41.8057, "longitude": 123.4315, "is_capital": True},
    {"name": "石家庄", "province": "河北", "qweather_id": "101090101", "latitude": 38.0428, "longitude": 114.5149, "is_capital": True},
    {"name": "太原", "province": "山西", "qweather_id": "101100101", "latitude": 37.8706, "longitude": 112.5489, "is_capital": True},
    {"name": "济南", "province": "山东", "qweather_id": "101120101", "latitude": 36.6512, "longitude": 117.1205, "is_capital": True},
    {"name": "郑州", "province": "河南", "qweather_id": "101180101", "latitude": 34.7466, "longitude": 113.6253, "is_capital": True},
    {"name": "合肥", "province": "安徽", "qweather_id": "101220101", "latitude": 31.8206, "longitude": 117.2272, "is_capital": True},
    {"name": "南京", "province": "江苏", "qweather_id": "101190101", "latitude": 32.0603, "longitude": 118.7969, "is_capital": True},
    {"name": "杭州", "province": "浙江", "qweather_id": "101210101", "latitude": 30.2741, "longitude": 120.1551, "is_capital": True},
    {"name": "福州", "province": "福建", "qweather_id": "101230101", "latitude": 26.0745, "longitude": 119.2965, "is_capital": True},
    {"name": "南昌", "province": "江西", "qweather_id": "101240101", "latitude": 28.6820, "longitude": 115.8579, "is_capital": True},
    {"name": "武汉", "province": "湖北", "qweather_id": "101200101", "latitude": 30.5928, "longitude": 114.3055, "is_capital": True},
    {"name": "长沙", "province": "湖南", "qweather_id": "101250101", "latitude": 28.2282, "longitude": 112.9388, "is_capital": True},
    {"name": "广州", "province": "广东", "qweather_id": "101280101", "latitude": 23.1291, "longitude": 113.2644, "is_capital": True},
    {"name": "南宁", "province": "广西", "qweather_id": "101300101", "latitude": 22.8170, "longitude": 108.3665, "is_capital": True},
    {"name": "海口", "province": "海南", "qweather_id": "101310101", "latitude": 20.0440, "longitude": 110.1999, "is_capital": True},
    {"name": "成都", "province": "四川", "qweather_id": "101270101", "latitude": 30.5728, "longitude": 104.0668, "is_capital": True},
    {"name": "贵阳", "province": "贵州", "qweather_id": "101260101", "latitude": 26.6470, "longitude": 106.6302, "is_capital": True},
    {"name": "昆明", "province": "云南", "qweather_id": "101290101", "latitude": 25.0389, "longitude": 102.7183, "is_capital": True},
    {"name": "拉萨", "province": "西藏", "qweather_id": "101140101", "latitude": 29.6500, "longitude": 91.1000, "is_capital": True},
    {"name": "西安", "province": "陕西", "qweather_id": "101110101", "latitude": 34.3416, "longitude": 108.9398, "is_capital": True},
    {"name": "兰州", "province": "甘肃", "qweather_id": "101160101", "latitude": 36.0611, "longitude": 103.8343, "is_capital": True},
    {"name": "西宁", "province": "青海", "qweather_id": "101150101", "latitude": 36.6171, "longitude": 101.7782, "is_capital": True},
    {"name": "银川", "province": "宁夏", "qweather_id": "101170101", "latitude": 38.4872, "longitude": 106.2309, "is_capital": True},
    {"name": "乌鲁木齐", "province": "新疆", "qweather_id": "101130101", "latitude": 43.8256, "longitude": 87.6168, "is_capital": True},
    {"name": "呼和浩特", "province": "内蒙古", "qweather_id": "101080101", "latitude": 40.8414, "longitude": 111.7519, "is_capital": True},
]


def init_cities():
    """初始化城市数据"""
    # 先初始化数据库表
    init_db()

    db = SessionLocal()
    try:
        repo = CityRepository(db)

        count = 0
        for city_data in CITIES_DATA:
            # 检查是否已存在
            existing = repo.get_by_qweather_id(city_data["qweather_id"])
            if existing:
                print(f"城市 {city_data['name']} 已存在，跳过")
                continue

            # 创建城市
            city = City(**city_data)
            repo.create(city)
            count += 1
            print(f"创建城市: {city_data['name']}")

        print(f"\n完成! 共创建 {count} 个城市")

    finally:
        db.close()


if __name__ == "__main__":
    print("开始初始化城市数据...")
    init_cities()