#!/usr/bin/env python
"""导入省会城市数据"""
import csv
import sys
sys.path.insert(0, '/Users/philipluo/projects/weather-history/backend')

from app.database import SessionLocal
from app.models import City
from datetime import datetime

# 省会城市列表（手动维护）
CAPITALS = {
    "北京": ("北京", "101010100"),
    "天津": ("天津", "101030100"),
    "石家庄": ("河北", "101090101"),
    "太原": ("山西", "101100101"),
    "呼和浩特": ("内蒙古", "101080101"),
    "沈阳": ("辽宁", "101070101"),
    "长春": ("吉林", "101060101"),
    "哈尔滨": ("黑龙江", "101050101"),
    "上海": ("上海", "101020100"),
    "南京": ("江苏", "101190101"),
    "杭州": ("浙江", "101210101"),
    "合肥": ("安徽", "101220101"),
    "福州": ("福建", "101230101"),
    "南昌": ("江西", "101240101"),
    "济南": ("山东", "101120101"),
    "郑州": ("河南", "101180101"),
    "武汉": ("湖北", "101200101"),
    "长沙": ("湖南", "101250101"),
    "广州": ("广东", "101280101"),
    "南宁": ("广西", "101300101"),
    "海口": ("海南", "101310101"),
    "重庆": ("重庆", "101040100"),
    "成都": ("四川", "101270101"),
    "贵阳": ("贵州", "101260101"),
    "昆明": ("云南", "101290101"),
    "拉萨": ("西藏", "101140101"),
    "西安": ("陕西", "101110101"),
    "兰州": ("甘肃", "101160101"),
    "西宁": ("青海", "101150101"),
    "银川": ("宁夏", "101170101"),
    "乌鲁木齐": ("新疆", "101130101"),
}

def import_capitals():
    db = SessionLocal()
    try:
        count = 0
        for name, (province, qweather_id) in CAPITALS.items():
            # 检查是否已存在
            existing = db.query(City).filter(City.qweather_id == qweather_id).first()
            if existing:
                continue

            city = City(
                name=name,
                province=province,
                qweather_id=qweather_id,
                is_capital=True
            )
            db.add(city)
            count += 1

        db.commit()
        print(f"导入了 {count} 个省会城市")
        print(f"数据库中共有 {db.query(City).count()} 个城市")
    except Exception as e:
        db.rollback()
        print(f"导入失败: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    import_capitals()