#!/usr/bin/env python3
"""
从和风天气城市列表导入省会城市
"""
import csv
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import SessionLocal, init_db
from app.repositories.city_repo import CityRepository
from app.models.city import City

# 省会城市映射：城市名 -> 省份名
CAPITAL_MAPPING = {
    # 直辖市
    "北京": "北京",
    "上海": "上海",
    "天津": "天津",
    "重庆": "重庆",
    # 省会
    "哈尔滨": "黑龙江",
    "长春": "吉林",
    "沈阳": "辽宁",
    "石家庄": "河北",
    "太原": "山西",
    "济南": "山东",
    "郑州": "河南",
    "合肥": "安徽",
    "南京": "江苏",
    "杭州": "浙江",
    "福州": "福建",
    "南昌": "江西",
    "武汉": "湖北",
    "长沙": "湖南",
    "广州": "广东",
    "南宁": "广西",
    "海口": "海南",
    "成都": "四川",
    "贵阳": "贵州",
    "昆明": "云南",
    "拉萨": "西藏",
    "西安": "陕西",
    "兰州": "甘肃",
    "西宁": "青海",
    "银川": "宁夏",
    "乌鲁木齐": "新疆",
    "呼和浩特": "内蒙古",
}


def import_capitals():
    """从CSV导入省会城市"""
    csv_path = os.path.join(os.path.dirname(__file__), '..', 'China-City-List-latest.csv')

    # 初始化数据库
    init_db()
    db = SessionLocal()
    repo = CityRepository(db)

    count = 0
    imported = set()

    with open(csv_path, 'r', encoding='utf-8') as f:
        # 跳过第一行（版本号）
        next(f)
        reader = csv.DictReader(f)
        for row in reader:
            city_name = row['Location_Name_ZH']
            province_name = row['Adm1_Name_ZH'].replace('市', '').replace('省', '').replace('自治区', '')

            # 检查是否是省会城市
            if city_name not in CAPITAL_MAPPING:
                continue

            # 验证省份匹配（避免同名城市）
            expected_province = CAPITAL_MAPPING[city_name]
            if expected_province not in province_name and province_name not in expected_province:
                continue

            # 避免重复导入
            if city_name in imported:
                continue

            # 检查是否已存在
            existing = repo.get_by_qweather_id(row['Location_ID'])
            if existing:
                print(f"城市 {city_name} 已存在，跳过")
                imported.add(city_name)
                continue

            # 创建城市
            city = City(
                name=city_name,
                province=expected_province,
                qweather_id=row['Location_ID'],
                latitude=float(row['Latitude']) if row['Latitude'] else None,
                longitude=float(row['Longitude']) if row['Longitude'] else None,
                is_capital=True
            )
            repo.create(city)
            count += 1
            imported.add(city_name)
            print(f"导入: {city_name} ({expected_province})")

    db.close()
    print(f"\n完成! 共导入 {count} 个省会城市")


if __name__ == "__main__":
    import_capitals()