# backend/app/services/prediction_service.py
from typing import Optional, List, Dict
from datetime import date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.repositories.prediction_repo import PredictionRepository
from app.repositories.weather_repo import WeatherRepository
from app.repositories.city_repo import CityRepository
from app.schemas.prediction import (
    PredictionListResponse,
    PredictionResponse,
    PredictionAccuracyResponse,
    PredictionAccuracyDetail,
    PredictionAccuracyByLeadDays,
    PredictionMatrixResponse,
    PredictionMatrixRow,
    PredictionMatrixItem
)


class PredictionService:
    """预测数据分析服务"""

    def __init__(self, db: Session):
        self.prediction_repo = PredictionRepository(db)
        self.weather_repo = WeatherRepository(db)
        self.city_repo = CityRepository(db)

    def get_predictions_by_date(
        self,
        qweather_id: str,
        target_date: date
    ) -> PredictionListResponse:
        """获取某城市某日期的所有预测记录"""
        city = self.city_repo.get_by_qweather_id(qweather_id)
        if not city:
            raise ValueError(f"城市 qweather_id {qweather_id} 不存在")

        predictions = self.prediction_repo.get_by_city_and_target(city.id, target_date)

        return PredictionListResponse(
            city_id=city.id,
            city_name=city.name,
            target_date=target_date,
            predictions=[PredictionResponse.model_validate(p) for p in predictions],
            total=len(predictions)
        )

    def get_accuracy_analysis(
        self,
        qweather_id: str,
        days: int = 30
    ) -> PredictionAccuracyResponse:
        """分析预测准确度

        对比预测数据与实际采集的数据
        """
        city = self.city_repo.get_by_qweather_id(qweather_id)
        if not city:
            raise ValueError(f"城市 qweather_id {qweather_id} 不存在")

        city_id = city.id

        # 限制天数范围
        if days < 1:
            days = 1
        elif days > 90:
            days = 90

        end_date = date.today() - timedelta(days=1)  # 昨天（有实际数据）
        start_date = end_date - timedelta(days=days - 1)

        # 获取预测记录和实际天气记录
        predictions = self.prediction_repo.get_date_range(
            city_id, start_date, end_date
        )

        # 按目标日期分组预测
        predictions_by_date: Dict[date, List] = {}
        for p in predictions:
            if p.target_date not in predictions_by_date:
                predictions_by_date[p.target_date] = []
            predictions_by_date[p.target_date].append(p)

        # 分析准确度
        details = []
        temp_max_errors = []
        temp_min_errors = []
        weather_matches = 0
        total_comparisons = 0

        # 按提前天数统计
        by_lead_days: Dict[int, Dict] = {}

        for target_date, preds in predictions_by_date.items():
            # 获取该日期的实际天气
            actual = self.weather_repo.get_by_city_and_date(city_id, target_date)
            if not actual:
                continue

            for pred in preds:
                lead_days = (target_date - pred.prediction_date).days
                if lead_days <= 0:
                    continue  # 跳过当天预测

                total_comparisons += 1

                # 初始化按提前天数的统计
                if lead_days not in by_lead_days:
                    by_lead_days[lead_days] = {
                        "temp_max_errors": [],
                        "temp_min_errors": [],
                        "weather_matches": 0,
                        "total": 0
                    }
                by_lead_days[lead_days]["total"] += 1

                # 计算温度误差
                temp_max_error = None
                if pred.temp_max is not None and actual.temp_max is not None:
                    temp_max_error = abs(pred.temp_max - actual.temp_max)
                    temp_max_errors.append(temp_max_error)
                    by_lead_days[lead_days]["temp_max_errors"].append(temp_max_error)

                temp_min_error = None
                if pred.temp_min is not None and actual.temp_min is not None:
                    temp_min_error = abs(pred.temp_min - actual.temp_min)
                    temp_min_errors.append(temp_min_error)
                    by_lead_days[lead_days]["temp_min_errors"].append(temp_min_error)

                # 检查天气描述是否匹配
                weather_match = None
                if pred.text_day and actual.text_day:
                    weather_match = pred.text_day == actual.text_day
                    if weather_match:
                        weather_matches += 1
                        by_lead_days[lead_days]["weather_matches"] += 1

                details.append(PredictionAccuracyDetail(
                    target_date=str(target_date),
                    prediction_date=str(pred.prediction_date),
                    lead_days=lead_days,
                    predicted_temp_max=pred.temp_max,
                    actual_temp_max=actual.temp_max,
                    temp_max_error=temp_max_error,
                    predicted_temp_min=pred.temp_min,
                    actual_temp_min=actual.temp_min,
                    temp_min_error=temp_min_error,
                    predicted_text_day=pred.text_day,
                    actual_text_day=actual.text_day,
                    weather_match=weather_match
                ))

        # 计算总体统计
        avg_temp_max_error = sum(temp_max_errors) / len(temp_max_errors) if temp_max_errors else None
        avg_temp_min_error = sum(temp_min_errors) / len(temp_min_errors) if temp_min_errors else None
        avg_temp_error = (
            (avg_temp_max_error + avg_temp_min_error) / 2
            if avg_temp_max_error is not None and avg_temp_min_error is not None
            else None
        )
        weather_match_rate = weather_matches / total_comparisons if total_comparisons > 0 else None

        # 构建按提前天数分组的响应
        by_lead_days_response = {}
        for lead_days, stats in by_lead_days.items():
            temp_max_errs = stats["temp_max_errors"]
            temp_min_errs = stats["temp_min_errors"]
            total = stats["total"]

            by_lead_days_response[str(lead_days)] = PredictionAccuracyByLeadDays(
                avg_temp_max_error=sum(temp_max_errs) / len(temp_max_errs) if temp_max_errs else None,
                avg_temp_min_error=sum(temp_min_errs) / len(temp_min_errs) if temp_min_errs else None,
                weather_match_rate=stats["weather_matches"] / total if total > 0 else None,
                total_predictions=total
            )

        return PredictionAccuracyResponse(
            city_id=city_id,
            city_name=city.name,
            days=days,
            start_date=str(start_date),
            end_date=str(end_date),
            avg_temp_max_error=avg_temp_max_error,
            avg_temp_min_error=avg_temp_min_error,
            avg_temp_error=avg_temp_error,
            weather_match_rate=weather_match_rate,
            total_predictions=total_comparisons,
            by_lead_days=by_lead_days_response,
            details=details
        )

    def get_prediction_matrix(
        self,
        qweather_id: str,
        limit: int = 3,
        offset: int = 0
    ) -> PredictionMatrixResponse:
        """获取预测矩阵数据（分页）

        Args:
            qweather_id: 和风天气城市ID
            limit: 每页显示数量，默认3，范围1-20
            offset: 偏移量，默认0

        Returns:
            PredictionMatrixResponse
        """
        # 验证城市存在
        city = self.city_repo.get_by_qweather_id(qweather_id)
        if not city:
            raise ValueError(f"城市 qweather_id {qweather_id} 不存在")

        city_id = city.id

        # 参数验证
        if limit < 1:
            limit = 1
        elif limit > 20:
            limit = 20
        if offset < 0:
            offset = 0

        # 获取矩阵数据
        matrix_data = self.prediction_repo.get_matrix(city_id, limit, offset)

        # 获取分页信息
        pagination_info = self.prediction_repo.get_matrix_pagination_info(city_id, limit, offset)

        # 构建响应
        matrix_rows = []
        for row_data in matrix_data:
            predictions = [
                PredictionMatrixItem.model_validate(p)
                for p in row_data["predictions"]
            ]
            matrix_rows.append(PredictionMatrixRow(
                prediction_date=row_data["prediction_date"],
                predictions=predictions
            ))

        return PredictionMatrixResponse(
            city_id=city_id,
            city_name=city.name,
            total_fetches=pagination_info["total_fetches"],
            current_offset=pagination_info["current_offset"],
            limit=pagination_info["limit"],
            has_more_older=pagination_info["has_more_older"],
            has_more_newer=pagination_info["has_more_newer"],
            matrix=matrix_rows
        )