# backend/app/schemas/prediction.py
from datetime import datetime, date
from pydantic import BaseModel, ConfigDict
from typing import List, Optional, Dict, Any


class PredictionBase(BaseModel):
    """预测记录基础字段"""
    target_date: date
    prediction_date: date
    temp_max: Optional[float] = None
    temp_min: Optional[float] = None
    temp_avg: Optional[float] = None
    # 天气现象
    text_day: Optional[str] = None
    text_night: Optional[str] = None
    icon_day: Optional[str] = None
    icon_night: Optional[str] = None
    # 风
    wind_dir_day: Optional[str] = None
    wind_dir_night: Optional[str] = None
    wind_scale_day: Optional[str] = None
    wind_scale_night: Optional[str] = None
    wind_speed_day: Optional[float] = None
    wind_speed_night: Optional[float] = None
    # 其他气象数据
    humidity: Optional[float] = None
    precip: Optional[float] = None
    pressure: Optional[float] = None
    vis: Optional[float] = None
    cloud: Optional[int] = None
    uv_index: Optional[int] = None


class PredictionResponse(PredictionBase):
    """预测记录响应"""
    id: int
    city_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PredictionListResponse(BaseModel):
    """预测记录列表响应"""
    city_id: int
    city_name: str
    target_date: date
    predictions: List[PredictionResponse]
    total: int


class PredictionAccuracyDetail(BaseModel):
    """预测准确度详情"""
    target_date: str
    prediction_date: str
    lead_days: int  # 提前预测的天数
    predicted_temp_max: Optional[float] = None
    actual_temp_max: Optional[float] = None
    temp_max_error: Optional[float] = None
    predicted_temp_min: Optional[float] = None
    actual_temp_min: Optional[float] = None
    temp_min_error: Optional[float] = None
    predicted_text_day: Optional[str] = None
    actual_text_day: Optional[str] = None
    weather_match: Optional[bool] = None


class PredictionAccuracyByLeadDays(BaseModel):
    """按提前天数分组的准确度统计"""
    avg_temp_max_error: Optional[float] = None
    avg_temp_min_error: Optional[float] = None
    weather_match_rate: Optional[float] = None
    total_predictions: int = 0


class PredictionAccuracyResponse(BaseModel):
    """预测准确度分析响应"""
    city_id: int
    city_name: str
    days: int
    start_date: str
    end_date: str
    # 总体统计
    avg_temp_max_error: Optional[float] = None
    avg_temp_min_error: Optional[float] = None
    avg_temp_error: Optional[float] = None  # 平均温度误差
    weather_match_rate: Optional[float] = None
    total_predictions: int = 0
    # 按提前天数分组
    by_lead_days: Dict[str, PredictionAccuracyByLeadDays] = {}
    # 详细数据
    details: List[PredictionAccuracyDetail] = []


class PredictionMatrixItem(BaseModel):
    """预测矩阵中的单个预测卡片"""
    target_date: date
    icon_day: Optional[str] = None
    text_day: Optional[str] = None
    temp_max: Optional[float] = None
    temp_min: Optional[float] = None
    # 详情版额外字段
    humidity: Optional[float] = None
    precip: Optional[float] = None
    pressure: Optional[float] = None
    vis: Optional[float] = None
    wind_dir_day: Optional[str] = None
    wind_scale_day: Optional[str] = None
    wind_speed_day: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class PredictionMatrixRow(BaseModel):
    """预测矩阵的一行（一次采集）"""
    prediction_date: date
    predictions: List[PredictionMatrixItem]


class PredictionMatrixResponse(BaseModel):
    """预测矩阵响应"""
    city_id: int
    city_name: str
    total_fetches: int
    # 分页信息
    current_offset: int = 0
    limit: int = 3
    has_more_older: bool = False  # 是否还有更早的数据
    has_more_newer: bool = False  # 是否还有更新的数据
    matrix: List[PredictionMatrixRow]