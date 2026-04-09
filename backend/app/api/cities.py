# backend/app/api/cities.py
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.services.city_service import CityService
from app.schemas.city import CityCreate, CityResponse, CityListResponse, CitySearchResponse

router = APIRouter(prefix="/api/cities", tags=["cities"])


@router.get("", response_model=CityListResponse)
def get_cities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    province: Optional[str] = Query(None),
    db: Session = Depends(get_db_dep)
):
    """获取城市列表"""
    service = CityService(db)
    return service.get_paginated(page, page_size, province)


@router.get("/search", response_model=CitySearchResponse)
def search_cities(
    keyword: str = Query(..., min_length=1),
    province: Optional[str] = Query(None),
    db: Session = Depends(get_db_dep)
):
    """搜索城市"""
    service = CityService(db)
    return service.search(keyword, province)


@router.get("/{qweather_id}", response_model=CityResponse)
def get_city(qweather_id: str, db: Session = Depends(get_db_dep)):
    """获取城市详情"""
    service = CityService(db)
    city = service.get_by_qweather_id(qweather_id)
    if not city:
        raise HTTPException(status_code=404, detail=f"城市 qweather_id {qweather_id} 不存在")
    return CityResponse.model_validate(city)


@router.post("", response_model=CityResponse)
def create_city(city_data: CityCreate, db: Session = Depends(get_db_dep)):
    """创建城市"""
    service = CityService(db)
    city = service.create(city_data)
    return CityResponse.model_validate(city)


@router.delete("/{qweather_id}")
def delete_city(qweather_id: str, db: Session = Depends(get_db_dep)):
    """删除城市"""
    service = CityService(db)
    success = service.delete_by_qweather_id(qweather_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"城市 qweather_id {qweather_id} 不存在")
    return {"success": True, "message": f"城市 qweather_id {qweather_id} 已删除"}


@router.post("/{qweather_id}/favorite")
def toggle_favorite(qweather_id: str, db: Session = Depends(get_db_dep)):
    """切换城市收藏状态"""
    service = CityService(db)
    city = service.toggle_favorite_by_qweather_id(qweather_id)
    if not city:
        raise HTTPException(status_code=404, detail=f"城市 qweather_id {qweather_id} 不存在")
    return {"success": True, "is_favorite": city.is_favorite}