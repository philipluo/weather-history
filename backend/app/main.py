# backend/app/main.py
import time
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from app.api import weather_router, cities_router, admin_router, health_router
from app.api.predictions import router as predictions_router
from app.database import init_db
from app.logging_config import setup_logging, get_logger

# 初始化日志系统
setup_logging()
logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    logger.info("应用启动，初始化数据库...")
    init_db()
    logger.info("数据库初始化完成")
    yield
    logger.info("应用关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="历史天气记录系统",
    description="自动采集、存储和可视化展示中国主要城市的历史天气数据",
    version="1.0.0",
    lifespan=lifespan
)


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    """处理数据库唯一约束错误"""
    logger.warning(f"数据库约束错误: {exc}")
    return JSONResponse(
        status_code=400,
        content={"detail": "数据已存在，无法重复创建"}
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


# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录请求日志"""
    start_time = time.time()

    # 记录请求
    logger.debug(f"请求: {request.method} {request.url.path}")

    # 执行请求
    response = await call_next(request)

    # 计算耗时
    duration_ms = (time.time() - start_time) * 1000

    # 记录响应
    log_level = logging.WARNING if response.status_code >= 400 else logging.INFO
    logger.log(
        log_level,
        f"响应: {request.method} {request.url.path} - "
        f"状态码 {response.status_code} - 耗时 {duration_ms:.2f}ms"
    )

    return response


@app.get("/")
def root():
    """根路径"""
    return {
        "message": "历史天气记录系统 API",
        "version": "1.0.0",
        "docs": "/docs"
    }