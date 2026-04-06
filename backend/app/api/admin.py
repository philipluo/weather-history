# backend/app/api/admin.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import uuid
from datetime import date

from app.api.deps import get_db_dep, verify_admin_key
from app.services.fetch_service import FetchService
from app.services.stats_service import StatsService
from app.schemas.fetch import FetchResponse, FetchStatsResponse, FetchStats

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/fetch", response_model=FetchResponse)
async def trigger_fetch(
    city_id: int = None,
    db: Session = Depends(get_db_dep),
    _: bool = Depends(verify_admin_key)
):
    """触发数据采集

    采集今天的天气预报数据（使用免费API）

    Args:
        city_id: 可选，指定城市ID。不传则采集所有城市
    """
    service = FetchService(db, use_mock=False)

    # 生成任务 ID
    task_id = f"fetch_{date.today().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}"

    try:
        if city_id:
            result = await service.fetch_city(city_id)
        else:
            result = await service.fetch_all_cities()

        await service.close()

        return FetchResponse(
            success=len(result.failed) == 0,
            message=f"采集完成: 成功 {len(result.success)}, 失败 {len(result.failed)}",
            task_id=task_id,
            stats=FetchStats(
                total_cities=len(result.success) + len(result.failed),
                total_dates=len(result.success),
                estimated_requests=result.total_requests
            )
        )
    except Exception as e:
        await service.close()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=FetchStatsResponse)
def get_stats(db: Session = Depends(get_db_dep)):
    """获取系统统计"""
    service = StatsService(db)
    return service.get_stats()