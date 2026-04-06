# backend/app/repositories/city_repo.py
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.city import City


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
        """分页获取城市"""
        query = self.db.query(City)
        if province:
            query = query.filter(City.province == province)

        total = query.count()
        offset = (page - 1) * page_size
        cities = query.offset(offset).limit(page_size).all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "data": cities
        }