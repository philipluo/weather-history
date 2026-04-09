# backend/app/services/city_service.py
from typing import List, Optional
from sqlalchemy.orm import Session
from app.repositories.city_repo import CityRepository
from app.models.city import City
from app.schemas.city import CityCreate, CityResponse, CityListResponse, CitySearchResponse, CitySearchResult


class CityService:
    """城市管理服务"""

    def __init__(self, db: Session):
        self.repo = CityRepository(db)

    def get_all(self) -> List[City]:
        """获取所有城市"""
        return self.repo.get_all()

    def get_by_id(self, city_id: int) -> Optional[City]:
        """根据ID获取城市"""
        return self.repo.get_by_id(city_id)

    def get_by_qweather_id(self, qweather_id: str) -> Optional[City]:
        """根据和风天气ID获取城市"""
        return self.repo.get_by_qweather_id(qweather_id)

    def get_paginated(self, page: int = 1, page_size: int = 20, province: Optional[str] = None) -> CityListResponse:
        """分页获取城市"""
        result = self.repo.get_paginated(page, page_size, province)

        return CityListResponse(
            total=result["total"],
            page=result["page"],
            page_size=result["page_size"],
            data=[CityResponse.model_validate(c) for c in result["data"]]
        )

    def search(self, keyword: str, province: Optional[str] = None) -> CitySearchResponse:
        """搜索城市"""
        cities = self.repo.search(keyword, province)

        return CitySearchResponse(
            data=[CitySearchResult.model_validate(c) for c in cities]
        )

    def create(self, city_data: CityCreate) -> City:
        """创建城市"""
        city = City(
            name=city_data.name,
            province=city_data.province,
            qweather_id=city_data.qweather_id,
            latitude=city_data.latitude,
            longitude=city_data.longitude,
            is_capital=city_data.is_capital
        )
        return self.repo.create(city)

    def delete(self, city_id: int) -> bool:
        """删除城市"""
        return self.repo.delete(city_id)

    def delete_by_qweather_id(self, qweather_id: str) -> bool:
        """根据和风天气ID删除城市"""
        city = self.repo.get_by_qweather_id(qweather_id)
        if city:
            return self.repo.delete(city.id)
        return False

    def count(self) -> int:
        """获取城市数量"""
        return self.repo.count()

    def toggle_favorite(self, city_id: int) -> Optional[City]:
        """切换城市收藏状态"""
        return self.repo.toggle_favorite(city_id)

    def toggle_favorite_by_qweather_id(self, qweather_id: str) -> Optional[City]:
        """根据和风天气ID切换城市收藏状态"""
        city = self.repo.get_by_qweather_id(qweather_id)
        if city:
            return self.repo.toggle_favorite(city.id)
        return None