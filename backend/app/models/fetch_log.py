# backend/app/models/fetch_log.py
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from app.database import Base


class FetchLog(Base):
    __tablename__ = "fetch_logs"

    id = Column(Integer, primary_key=True, index=True)
    city_id = Column(Integer, ForeignKey("cities.id", ondelete="SET NULL"))
    fetch_date = Column(DateTime, nullable=False, index=True)
    status = Column(String, nullable=False, index=True)  # success/failed/partial
    records_count = Column(Integer, default=0)
    error_message = Column(String)
    duration_ms = Column(Integer)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))