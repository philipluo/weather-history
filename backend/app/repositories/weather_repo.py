# backend/app/repositories/weather_repo.py
from typing import List, Optional, Dict
from datetime import date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from app.models.weather import WeatherRecord
from app.models.city import City


class WeatherRepository:
    """天气数据访问层"""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, record_id: int) -> Optional[WeatherRecord]:
        """根据ID获取天气记录"""
        return self.db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()

    def get_by_city_and_date(self, city_id: int, record_date: date) -> Optional[WeatherRecord]:
        """根据城市ID和日期获取天气记录"""
        return self.db.query(WeatherRecord).filter(
            and_(
                WeatherRecord.city_id == city_id,
                WeatherRecord.record_date == record_date
            )
        ).first()

    def get_by_city(
        self,
        city_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[WeatherRecord]:
        """获取城市天气记录"""
        query = self.db.query(WeatherRecord).filter(WeatherRecord.city_id == city_id)

        if start_date:
            query = query.filter(WeatherRecord.record_date >= start_date)
        if end_date:
            query = query.filter(WeatherRecord.record_date <= end_date)

        return query.order_by(WeatherRecord.record_date.desc()).all()

    def get_paginated(
        self,
        city_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        page: int = 1,
        page_size: int = 30
    ) -> dict:
        """分页获取天气记录"""
        query = self.db.query(WeatherRecord).filter(WeatherRecord.city_id == city_id)

        if start_date:
            query = query.filter(WeatherRecord.record_date >= start_date)
        if end_date:
            query = query.filter(WeatherRecord.record_date <= end_date)

        total = query.count()
        offset = (page - 1) * page_size
        records = query.order_by(WeatherRecord.record_date.desc()).offset(offset).limit(page_size).all()

        # 获取城市信息
        city = self.db.query(City).filter(City.id == city_id).first()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "city": {
                "id": city.id,
                "name": city.name,
                "province": city.province
            } if city else None,
            "data": records
        }

    def get_trend(self, city_id: int, days: int = 7) -> dict:
        """获取天气趋势"""
        end_date = date.today() - timedelta(days=1)
        start_date = end_date - timedelta(days=days - 1)

        records = self.db.query(WeatherRecord).filter(
            and_(
                WeatherRecord.city_id == city_id,
                WeatherRecord.record_date >= start_date,
                WeatherRecord.record_date <= end_date
            )
        ).order_by(WeatherRecord.record_date.asc()).all()

        city = self.db.query(City).filter(City.id == city_id).first()

        # 统计天气现象
        weather_stats = {}
        for record in records:
            if record.weather_text:
                weather_stats[record.weather_text] = weather_stats.get(record.weather_text, 0) + 1

        return {
            "city_id": city_id,
            "city_name": city.name if city else "",
            "days": days,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "dates": [str(r.record_date) for r in records],
            "temp_max": [r.temp_max for r in records],
            "temp_min": [r.temp_min for r in records],
            "temp_avg": [r.temp_avg for r in records],
            "humidity_avg": [r.humidity_avg for r in records],
            "weather_stats": weather_stats
        }

    def create(self, record: WeatherRecord) -> WeatherRecord:
        """创建天气记录"""
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def upsert(self, record: WeatherRecord) -> WeatherRecord:
        """创建或更新天气记录"""
        existing = self.get_by_city_and_date(record.city_id, record.record_date)
        if existing:
            # 更新现有记录
            existing.weather_json = record.weather_json
            existing.temp_max = record.temp_max
            existing.temp_min = record.temp_min
            existing.temp_avg = record.temp_avg
            existing.humidity_avg = record.humidity_avg
            existing.weather_text = record.weather_text
            self.db.commit()
            self.db.refresh(existing)
            return existing
        else:
            return self.create(record)

    def delete(self, record_id: int) -> bool:
        """删除天气记录"""
        record = self.get_by_id(record_id)
        if record:
            self.db.delete(record)
            self.db.commit()
            return True
        return False

    def count(self, city_id: Optional[int] = None) -> int:
        """获取记录数量"""
        query = self.db.query(WeatherRecord)
        if city_id:
            query = query.filter(WeatherRecord.city_id == city_id)
        return query.count()

    def count_all(self) -> int:
        """获取总记录数"""
        return self.db.query(WeatherRecord).count()