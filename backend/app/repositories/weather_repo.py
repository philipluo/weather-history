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

        return query.order_by(WeatherRecord.record_date.asc()).all()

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
        records = query.order_by(WeatherRecord.record_date.asc()).offset(offset).limit(page_size).all()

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

    def get_trend(
        self,
        city_id: int,
        days: int = 7,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> dict:
        """获取天气趋势 - 根据日期范围获取记录"""
        query = self.db.query(WeatherRecord).filter(WeatherRecord.city_id == city_id)

        # 如果指定了日期范围，使用日期范围；否则取最近的 days 条记录
        if start_date:
            query = query.filter(WeatherRecord.record_date >= start_date)
        if end_date:
            query = query.filter(WeatherRecord.record_date <= end_date)

        if start_date or end_date:
            # 按日期升序排列
            records = query.order_by(WeatherRecord.record_date.asc()).all()
        else:
            # 获取最近的 days 条记录（按日期降序），然后再升序排列
            records = query.order_by(WeatherRecord.record_date.desc()).limit(days).all()
            records = sorted(records, key=lambda r: r.record_date)

        city = self.db.query(City).filter(City.id == city_id).first()

        # 统计天气现象
        weather_stats = {}
        for record in records:
            if record.text_day:
                weather_stats[record.text_day] = weather_stats.get(record.text_day, 0) + 1

        return {
            "city_id": city_id,
            "city_name": city.name if city else "",
            "days": len(records),
            "start_date": str(records[0].record_date) if records else "",
            "end_date": str(records[-1].record_date) if records else "",
            "dates": [str(r.record_date) for r in records],
            "temp_max": [r.temp_max for r in records],
            "temp_min": [r.temp_min for r in records],
            "temp_avg": [r.temp_avg for r in records],
            "humidity": [r.humidity for r in records],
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
            existing.prediction_date = record.prediction_date
            existing.weather_json = record.weather_json
            existing.temp_max = record.temp_max
            existing.temp_min = record.temp_min
            existing.temp_avg = record.temp_avg
            existing.text_day = record.text_day
            existing.text_night = record.text_night
            existing.icon_day = record.icon_day
            existing.icon_night = record.icon_night
            existing.wind_dir_day = record.wind_dir_day
            existing.wind_dir_night = record.wind_dir_night
            existing.wind_scale_day = record.wind_scale_day
            existing.wind_scale_night = record.wind_scale_night
            existing.wind_speed_day = record.wind_speed_day
            existing.wind_speed_night = record.wind_speed_night
            existing.humidity = record.humidity
            existing.precip = record.precip
            existing.pressure = record.pressure
            existing.vis = record.vis
            existing.cloud = record.cloud
            existing.uv_index = record.uv_index
            existing.sunrise = record.sunrise
            existing.sunset = record.sunset
            existing.moonrise = record.moonrise
            existing.moonset = record.moonset
            existing.moon_phase = record.moon_phase
            existing.moon_phase_icon = record.moon_phase_icon
            existing.data_source = record.data_source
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