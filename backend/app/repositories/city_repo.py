# backend/app/repositories/city_repo.py
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, func, select
from app.models.city import City
from app.models.weather import WeatherRecord


class CityRepository:
    """城市数据访问层"""

    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> List[City]:
        """获取所有城市"""
        return self.db.query(City).all()

    def get_by_id(self, city_id: int) -> Optional[City]:
        """根据ID获取城市"""
        return self.db.query(City).filter(City.id == city_id).first()

    def get_by_qweather_id(self, qweather_id: str) -> Optional[City]:
        """根据和风天气ID获取城市"""
        return self.db.query(City).filter(City.qweather_id == qweather_id).first()

    def get_by_province(self, province: str) -> List[City]:
        """根据省份获取城市"""
        return self.db.query(City).filter(City.province == province).all()

    def search(self, keyword: str, province: Optional[str] = None) -> List[City]:
        """搜索城市"""
        query = self.db.query(City)
        if keyword:
            query = query.filter(or_(
                City.name.contains(keyword),
                City.province.contains(keyword)
            ))
        if province:
            query = query.filter(City.province == province)
        return query.all()

    def create(self, city: City) -> City:
        """创建城市"""
        self.db.add(city)
        self.db.commit()
        self.db.refresh(city)
        return city

    def update(self, city: City) -> City:
        """更新城市"""
        self.db.commit()
        self.db.refresh(city)
        return city

    def delete(self, city_id: int) -> bool:
        """删除城市"""
        city = self.get_by_id(city_id)
        if city:
            self.db.delete(city)
            self.db.commit()
            return True
        return False

    def count(self) -> int:
        """获取城市数量"""
        return self.db.query(City).count()

    def get_paginated(self, page: int = 1, page_size: int = 20, province: Optional[str] = None) -> dict:
        """分页获取城市，包含记录数和最新日期，收藏的城市排前面"""
        query = self.db.query(City)
        if province:
            query = query.filter(City.province == province)

        # 排序：收藏的城市排前面
        query = query.order_by(City.is_favorite.desc(), City.id.asc())

        total = query.count()
        offset = (page - 1) * page_size
        cities = query.offset(offset).limit(page_size).all()

        # 获取每个城市的记录数和最新日期
        result = []
        for city in cities:
            record_count = self.db.query(func.count(WeatherRecord.id)).filter(
                WeatherRecord.city_id == city.id
            ).scalar() or 0

            latest_record = self.db.query(WeatherRecord.record_date).filter(
                WeatherRecord.city_id == city.id
            ).order_by(WeatherRecord.record_date.desc()).first()

            city_dict = {
                "id": city.id,
                "name": city.name,
                "province": city.province,
                "qweather_id": city.qweather_id,
                "latitude": city.latitude,
                "longitude": city.longitude,
                "is_capital": city.is_capital,
                "is_favorite": city.is_favorite,
                "created_at": city.created_at,
                "record_count": record_count,
                "latest_date": str(latest_record[0]) if latest_record else None
            }
            result.append(city_dict)

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "data": result
        }

    def toggle_favorite(self, city_id: int) -> Optional[City]:
        """切换城市收藏状态"""
        city = self.get_by_id(city_id)
        if city:
            city.is_favorite = not city.is_favorite
            self.db.commit()
            self.db.refresh(city)
            return city
        return None