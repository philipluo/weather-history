# backend/app/api/predictions.py
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import date
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.services.prediction_service import PredictionService
from app.schemas.prediction import PredictionListResponse, PredictionAccuracyResponse, PredictionMatrixResponse

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


@router.get("/{qweather_id}", response_model=PredictionListResponse)
def get_predictions(
    qweather_id: str,
    target_date: date = Query(..., description="目标日期"),
    db: Session = Depends(get_db_dep)
):
    """获取某城市某日期的所有预测记录

    返回该日期的所有历史预测，按预测日期排序。
    例如：查询 4/7 的预测，可能返回：
    - 4/5 预测的 4/7 天气
    - 4/6 预测的 4/7 天气
    """
    service = PredictionService(db)
    try:
        return service.get_predictions_by_date(qweather_id, target_date)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{qweather_id}/accuracy", response_model=PredictionAccuracyResponse)
def get_prediction_accuracy(
    qweather_id: str,
    days: int = Query(30, ge=1, le=90, description="分析天数"),
    db: Session = Depends(get_db_dep)
):
    """分析预测准确度

    对比预测数据与实际采集的数据，计算：
    - 温度误差（最高/最低温度）
    - 天气描述匹配率
    - 按提前天数分组的统计（1天前、2天前、3天前）
    """
    service = PredictionService(db)
    try:
        return service.get_accuracy_analysis(qweather_id, days)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{qweather_id}/matrix", response_model=PredictionMatrixResponse)
def get_prediction_matrix(
    qweather_id: str,
    limit: int = Query(7, ge=1, le=20, description="显示次数"),
    db: Session = Depends(get_db_dep)
):
    """获取预测矩阵数据

    返回阶梯型矩阵数据，每次采集为一行，包含3天的预测。
    采集日期按升序排列（最早的在上）。

    用于前端展示阶梯型预测矩阵视图。
    """
    service = PredictionService(db)
    try:
        return service.get_prediction_matrix(qweather_id, limit)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))