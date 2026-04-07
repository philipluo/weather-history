# backend/app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import weather_router, cities_router, admin_router, health_router
from app.api.predictions import router as predictions_router
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    # 启动时初始化数据库
    init_db()
    yield


# 创建 FastAPI 应用
app = FastAPI(
    title="历史天气记录系统",
    description="自动采集、存储和可视化展示中国主要城市的历史天气数据",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应配置具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(health_router)
app.include_router(cities_router)
app.include_router(weather_router)
app.include_router(admin_router)
app.include_router(predictions_router)


@app.get("/")
def root():
    """根路径"""
    return {
        "message": "历史天气记录系统 API",
        "version": "1.0.0",
        "docs": "/docs"
    }