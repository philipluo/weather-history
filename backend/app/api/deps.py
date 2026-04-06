# backend/app/api/deps.py
from typing import Generator
from sqlalchemy.orm import Session
from fastapi import Depends, Header, HTTPException
from app.database import SessionLocal, get_db
from app.config import settings


def get_db_dep() -> Generator[Session, None, None]:
    """获取数据库会话依赖"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_admin_key(x_api_key: str = Header(None)) -> bool:
    """验证管理接口 API Key"""
    if settings.ADMIN_API_KEY and x_api_key != settings.ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return True