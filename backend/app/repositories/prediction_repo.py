# backend/app/repositories/prediction_repo.py
from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.prediction import PredictionRecord


class PredictionRepository:
    """预测数据访问层"""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, record_id: int) -> Optional[PredictionRecord]:
        """根据ID获取预测记录"""
        return self.db.query(PredictionRecord).filter(PredictionRecord.id == record_id).first()

    def get_by_city_and_dates(
        self,
        city_id: int,
        target_date: date,
        prediction_date: date
    ) -> Optional[PredictionRecord]:
        """根据城市ID、目标日期和预测日期获取预测记录"""
        return self.db.query(PredictionRecord).filter(
            and_(
                PredictionRecord.city_id == city_id,
                PredictionRecord.target_date == target_date,
                PredictionRecord.prediction_date == prediction_date
            )
        ).first()

    def get_by_city_and_target(
        self,
        city_id: int,
        target_date: date
    ) -> List[PredictionRecord]:
        """获取某城市某日期的所有预测记录（按预测日期排序）"""
        return self.db.query(PredictionRecord).filter(
            and_(
                PredictionRecord.city_id == city_id,
                PredictionRecord.target_date == target_date
            )
        ).order_by(PredictionRecord.prediction_date.asc()).all()

    def get_latest_for_target(
        self,
        city_id: int,
        target_date: date
    ) -> Optional[PredictionRecord]:
        """获取某城市某日期的最新预测记录"""
        return self.db.query(PredictionRecord).filter(
            and_(
                PredictionRecord.city_id == city_id,
                PredictionRecord.target_date == target_date
            )
        ).order_by(PredictionRecord.prediction_date.desc()).first()

    def get_by_prediction_date(
        self,
        city_id: int,
        prediction_date: date
    ) -> List[PredictionRecord]:
        """获取某城市某采集日期的所有预测记录（3天数据）"""
        return self.db.query(PredictionRecord).filter(
            and_(
                PredictionRecord.city_id == city_id,
                PredictionRecord.prediction_date == prediction_date
            )
        ).order_by(PredictionRecord.target_date.asc()).all()

    def get_date_range(
        self,
        city_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[PredictionRecord]:
        """获取日期范围内的预测记录"""
        query = self.db.query(PredictionRecord).filter(PredictionRecord.city_id == city_id)

        if start_date:
            query = query.filter(PredictionRecord.target_date >= start_date)
        if end_date:
            query = query.filter(PredictionRecord.target_date <= end_date)

        return query.order_by(PredictionRecord.target_date.asc()).all()

    def create(self, record: PredictionRecord) -> PredictionRecord:
        """创建预测记录"""
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def create_or_skip(self, record: PredictionRecord) -> PredictionRecord:
        """创建预测记录（如果已存在则跳过）"""
        existing = self.get_by_city_and_dates(
            record.city_id,
            record.target_date,
            record.prediction_date
        )
        if existing:
            return existing
        return self.create(record)

    def upsert(self, record: PredictionRecord) -> PredictionRecord:
        """创建或更新预测记录（INSERT OR REPLACE）"""
        existing = self.get_by_city_and_dates(
            record.city_id,
            record.target_date,
            record.prediction_date
        )
        if existing:
            # 更新现有记录（覆盖所有字段）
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
        """删除预测记录"""
        record = self.get_by_id(record_id)
        if record:
            self.db.delete(record)
            self.db.commit()
            return True
        return False

    def count(self, city_id: Optional[int] = None) -> int:
        """获取记录数量"""
        query = self.db.query(PredictionRecord)
        if city_id:
            query = query.filter(PredictionRecord.city_id == city_id)
        return query.count()

    def count_all(self) -> int:
        """获取总记录数"""
        return self.db.query(PredictionRecord).count()

    def get_matrix(self, city_id: int, limit: int = 3, offset: int = 0) -> List[dict]:
        """获取预测矩阵数据（分页）

        Args:
            city_id: 城市ID
            limit: 每页显示数量，默认3
            offset: 偏移量（从最新日期开始），默认0

        Returns:
            [
                {
                    "prediction_date": date,
                    "predictions": [PredictionRecord, ...]
                },
                ...
            ]
        """
        from sqlalchemy import distinct

        # 1. 获取所有不同的 prediction_date，降序排列（最新的在前）
        all_dates_query = self.db.query(distinct(PredictionRecord.prediction_date)).filter(
            PredictionRecord.city_id == city_id
        ).order_by(PredictionRecord.prediction_date.desc())

        all_dates = [row[0] for row in all_dates_query.all()]

        # 2. 根据 offset 和 limit 切片
        start_idx = offset
        end_idx = offset + limit

        if start_idx >= len(all_dates):
            return []

        target_dates = all_dates[start_idx:end_idx]

        # 3. 升序排列返回（保持矩阵显示顺序：最早的在上）
        target_dates = sorted(target_dates)

        # 4. 对每个 prediction_date 获取其预测数据
        matrix = []
        for pred_date in target_dates:
            predictions = self.db.query(PredictionRecord).filter(
                and_(
                    PredictionRecord.city_id == city_id,
                    PredictionRecord.prediction_date == pred_date
                )
            ).order_by(PredictionRecord.target_date.asc()).all()

            matrix.append({
                "prediction_date": pred_date,
                "predictions": predictions
            })

        return matrix

    def get_matrix_pagination_info(self, city_id: int, limit: int, offset: int) -> dict:
        """获取矩阵分页元信息

        Args:
            city_id: 城市ID
            limit: 每页数量
            offset: 当前偏移量

        Returns:
            {
                "total_fetches": int,
                "current_offset": int,
                "limit": int,
                "has_more_older": bool,
                "has_more_newer": bool
            }
        """
        from sqlalchemy import distinct, func

        total = self.db.query(func.count(distinct(PredictionRecord.prediction_date))).filter(
            PredictionRecord.city_id == city_id
        ).scalar() or 0

        has_more_older = offset + limit < total
        has_more_newer = offset > 0

        return {
            "total_fetches": total,
            "current_offset": offset,
            "limit": limit,
            "has_more_older": has_more_older,
            "has_more_newer": has_more_newer
        }

    def count_prediction_dates(self, city_id: int) -> int:
        """获取某城市的采集次数（不同 prediction_date 的数量）"""
        from sqlalchemy import distinct, func

        return self.db.query(func.count(distinct(PredictionRecord.prediction_date))).filter(
            PredictionRecord.city_id == city_id
        ).scalar() or 0