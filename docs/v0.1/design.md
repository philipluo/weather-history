# 历史天气记录系统 - 详细设计文档

**版本：** 1.0
**创建日期：** 2026-04-06
**作者：** Philip Luo

---

## 1. 系统架构设计

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                           Frontend Layer                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │  Dashboard  │  │ City Detail │  │   Trends    │  │   Admin     │ │
│  │   View     │  │    View     │  │   Analysis  │  │   Panel     │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │
│                         Vue 3 + Element Plus                         │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                           API Layer                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │   Weather   │  │   Cities    │  │   Trends    │  │   Admin     │ │
│  │   Router    │  │   Router    │  │   Router    │  │   Router    │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │
│                            FastAPI                                  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         Service Layer                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │   Weather   │  │   City      │  │   Fetch     │  │   Stats     │ │
│  │   Service   │  │   Service   │  │   Service   │  │   Service   │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          Data Layer                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                  │
│  │   Models    │  │ Repository  │  │  External   │                  │
│  │   (ORM)     │  │   Layer     │  │    API      │                  │
│  └─────────────┘  └─────────────┘  └─────────────┘                  │
│                            SQLite + SQLAlchemy                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 1.2 目录结构

```
weather-history/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI 应用入口
│   │   ├── config.py               # 配置管理
│   │   ├── database.py             # 数据库连接
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── city.py              # 城市模型
│   │   │   └── weather.py           # 天气记录模型
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── city.py              # 城市 Pydantic 模型
│   │   │   └── weather.py           # 天气 Pydantic 模型
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── city_repo.py         # 城市数据访问
│   │   │   └── weather_repo.py       # 天气数据访问
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── weather_service.py   # 天气查询服务
│   │   │   ├── city_service.py      # 城市管理服务
│   │   │   ├── fetch_service.py     # 数据采集服务
│   │   │   └── stats_service.py     # 统计服务
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py              # 依赖注入
│   │   │   ├── weather.py           # 天气 API 路由
│   │   │   ├── cities.py            # 城市 API 路由
│   │   │   └── admin.py             # 管理 API 路由
│   │   ├── external/
│   │   │   ├── __init__.py
│   │   │   └── qweather.py          # 和风天气 API 客户端
│   │   ├── scheduler/
│   │   │   ├── __init__.py
│   │   │   └── jobs.py              # 定时任务
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── rate_limiter.py      # 请求限流工具
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py               # pytest 配置
│   │   ├── test_weather.py
│   │   ├── test_cities.py
│   │   └── test_fetch.py
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── main.js
│   │   ├── App.vue
│   │   ├── api/
│   │   │   ├── index.js             # Axios 实例配置
│   │   │   ├── weather.js           # 天气 API
│   │   │   └── cities.js            # 城市 API
│   │   ├── components/
│   │   │   ├── common/
│   │   │   │   ├── Header.vue
│   │   │   │   ├── Footer.vue
│   │   │   │   └── Loading.vue
│   │   │   ├── weather/
│   │   │   │   ├── WeatherCard.vue
│   │   │   │   ├── WeatherList.vue
│   │   │   │   └── WeatherChart.vue
│   │   │   └── city/
│   │   │       ├── CitySearch.vue
│   │   │       └── CitySelector.vue
│   │   ├── views/
│   │   │   ├── Dashboard.vue        # 仪表盘
│   │   │   ├── CityDetail.vue       # 城市详情
│   │   │   ├── TrendAnalysis.vue    # 趋势分析
│   │   │   └── AdminPanel.vue       # 管理面板
│   │   ├── stores/
│   │   │   └── index.js             # Pinia 状态管理
│   │   ├── router/
│   │   │   └── index.js             # Vue Router 配置
│   │   └── utils/
│   │       ├── date.js             # 日期处理
│   │       └── chart.js            # 图表配置
│   ├── package.json
│   └── vite.config.js
├── data/
│   └── weather.db                   # SQLite 数据库文件
├── logs/
│   └── app.log                      # 应用日志
├── docs/
│   ├── requirements.md              # 需求文档
│   └── design.md                    # 设计文档（本文件）
├── scripts/
│   ├── init_cities.py              # 初始化城市数据
│   └── backup_db.py                # 数据库备份脚本
├── .env.example                    # 环境变量示例
├── CLAUDE.md
└── README.md
```

---

## 2. 数据库设计

### 2.1 ER 图

```
┌─────────────────────┐       ┌─────────────────────────┐
│       cities        │       │     weather_records     │
├─────────────────────┤       ├─────────────────────────┤
│ id (PK)             │◄──────│ id (PK)                 │
│ name                │   1:N │ city_id (FK)            │
│ province            │       │ record_date             │
│ qweather_id         │       │ weather_json (JSON)     │
│ latitude            │       │ temp_max                │
│ longitude           │       │ temp_min                │
│ is_capital          │       │ temp_avg                │
│ created_at          │       │ humidity_avg            │
└─────────────────────┘       │ weather_text            │
                              │ created_at              │
                              └─────────────────────────┘
```

### 2.2 表结构详细设计

#### 2.2.1 城市表 (cities)

```sql
CREATE TABLE cities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,                    -- 城市名称
    province TEXT NOT NULL,                 -- 所属省份
    qweather_id TEXT NOT NULL UNIQUE,       -- 和风天气城市ID
    latitude REAL,                          -- 纬度
    longitude REAL,                         -- 经度
    is_capital BOOLEAN DEFAULT FALSE,       -- 是否省会
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 索引
CREATE INDEX idx_cities_name ON cities(name);
CREATE INDEX idx_cities_province ON cities(province);
CREATE INDEX idx_cities_qweather_id ON cities(qweather_id);
```

#### 2.2.2 天气记录表 (weather_records)

```sql
CREATE TABLE weather_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city_id INTEGER NOT NULL,               -- 城市ID
    record_date DATE NOT NULL,               -- 记录日期
    weather_json JSON,                       -- 原始天气数据
    temp_max REAL,                          -- 最高温度
    temp_min REAL,                          -- 最低温度
    temp_avg REAL,                          -- 平均温度
    humidity_avg REAL,                      -- 平均湿度
    weather_text TEXT,                      -- 天气现象文字
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (city_id) REFERENCES cities(id) ON DELETE CASCADE,
    UNIQUE (city_id, record_date)           -- 同一城市同一天唯一
);

-- 索引
CREATE INDEX idx_weather_city_id ON weather_records(city_id);
CREATE INDEX idx_weather_record_date ON weather_records(record_date);
CREATE INDEX idx_weather_city_date ON weather_records(city_id, record_date);
```

#### 2.2.3 采集日志表 (fetch_logs)

```sql
CREATE TABLE fetch_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city_id INTEGER,                        -- 城市ID (NULL表示全量采集)
    fetch_date DATE NOT NULL,               -- 采集日期
    status TEXT NOT NULL,                   -- success/failed/partial
    records_count INTEGER DEFAULT 0,        -- 成功记录数
    error_message TEXT,                     -- 错误信息
    duration_ms INTEGER,                    -- 耗时(毫秒)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (city_id) REFERENCES cities(id) ON DELETE SET NULL
);

-- 索引
CREATE INDEX idx_fetch_logs_date ON fetch_logs(fetch_date);
CREATE INDEX idx_fetch_logs_status ON fetch_logs(status);
```

### 2.3 SQLAlchemy 模型定义

```python
# app/models/city.py
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.database import Base

class City(Base):
    __tablename__ = "cities"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    province = Column(String, nullable=False, index=True)
    qweather_id = Column(String, unique=True, nullable=False, index=True)
    latitude = Column(Float)
    longitude = Column(Float)
    is_capital = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    weather_records = relationship("WeatherRecord", back_populates="city", cascade="all, delete-orphan")
```

```python
# app/models/weather.py
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

class WeatherRecord(Base):
    __tablename__ = "weather_records"
    
    id = Column(Integer, primary_key=True, index=True)
    city_id = Column(Integer, ForeignKey("cities.id", ondelete="CASCADE"), nullable=False, index=True)
    record_date = Column(Date, nullable=False, index=True)
    weather_json = Column(JSON)
    temp_max = Column(Float)
    temp_min = Column(Float)
    temp_avg = Column(Float)
    humidity_avg = Column(Float)
    weather_text = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    city = relationship("City", back_populates="weather_records")
    
    __table_args__ = (
        UniqueConstraint('city_id', 'record_date', name='uq_city_date'),
    )
```

---

## 3. API 接口设计

### 3.1 接口列表

| 模块 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 城市 | GET | /api/cities | 获取城市列表 |
| 城市 | GET | /api/cities/search | 搜索城市 |
| 城市 | GET | /api/cities/{city_id} | 获取城市详情 |
| 天气 | GET | /api/weather/{city_id} | 查询历史天气 |
| 天气 | GET | /api/weather/trends/{city_id} | 获取天气趋势 |
| 管理 | POST | /api/admin/fetch | 触发数据采集 |
| 管理 | GET | /api/admin/stats | 获取系统统计 |
| 管理 | GET | /api/admin/logs | 获取采集日志 |

### 3.2 接口详细设计

#### 3.2.1 获取城市列表

**请求：**
```
GET /api/cities?page=1&page_size=20&province=北京
```

**参数：**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | int | 否 | 页码，默认 1 |
| page_size | int | 否 | 每页数量，默认 20 |
| province | string | 否 | 省份筛选 |

**响应：**
```json
{
  "total": 100,
  "page": 1,
  "page_size": 20,
  "data": [
    {
      "id": 1,
      "name": "北京",
      "province": "北京",
      "qweather_id": "101010100",
      "latitude": 39.9042,
      "longitude": 116.4074,
      "is_capital": true
    }
  ]
}
```

#### 3.2.2 搜索城市

**请求：**
```
GET /api/cities/search?keyword=北京
```

**参数：**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| keyword | string | 是 | 搜索关键词 |
| province | string | 否 | 省份筛选 |

**响应：**
```json
{
  "data": [
    {
      "id": 1,
      "name": "北京市",
      "province": "北京",
      "qweather_id": "101010100"
    }
  ]
}
```

#### 3.2.3 查询历史天气

**请求：**
```
GET /api/weather/{city_id}?start_date=2026-01-01&end_date=2026-04-06&page=1&page_size=30
```

**参数：**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| city_id | int | 是 | 城市ID |
| start_date | date | 否 | 开始日期 |
| end_date | date | 否 | 结束日期 |
| page | int | 否 | 页码 |
| page_size | int | 否 | 每页数量 |

**响应：**
```json
{
  "total": 95,
  "page": 1,
  "page_size": 30,
  "city": {
    "id": 1,
    "name": "北京",
    "province": "北京"
  },
  "data": [
    {
      "id": 1,
      "date": "2026-04-06",
      "temp_max": 22.5,
      "temp_min": 12.3,
      "temp_avg": 17.4,
      "humidity_avg": 65,
      "weather_text": "晴"
    }
  ]
}
```

#### 3.2.4 获取天气趋势

**请求：**
```
GET /api/weather/trends/{city_id}?days=30
```

**参数：**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| city_id | int | 是 | 城市ID |
| days | int | 否 | 天数，默认 7，最大 90 |

**响应：**
```json
{
  "city_id": 1,
  "city_name": "北京",
  "days": 30,
  "start_date": "2026-03-07",
  "end_date": "2026-04-06",
  "dates": ["2026-03-07", "2026-03-08", "..."],
  "temp_max": [18.5, 19.2, "..."],
  "temp_min": [8.3, 9.1, "..."],
  "temp_avg": [13.4, 14.2, "..."],
  "humidity_avg": [65, 68, "..."],
  "weather_stats": {
    "晴": 15,
    "多云": 10,
    "阴": 5
  }
}
```

#### 3.2.5 触发数据采集

**请求：**
```
POST /api/admin/fetch
Content-Type: application/json

{
  "city_id": 1,           // 可选，不传则采集所有城市
  "start_date": "2026-01-01",  // 可选，补录历史数据
  "end_date": "2026-04-06"
}
```

**响应：**
```json
{
  "success": true,
  "message": "采集任务已启动",
  "task_id": "fetch_20260406_001",
  "stats": {
    "total_cities": 1,
    "total_dates": 96,
    "estimated_requests": 96
  }
}
```

#### 3.2.6 获取系统统计

**请求：**
```
GET /api/admin/stats
```

**响应：**
```json
{
  "cities_count": 100,
  "records_count": 36500,
  "last_fetch_time": "2026-04-06T01:00:00Z",
  "fetch_success_rate": 0.98,
  "recent_fetches": [
    {
      "date": "2026-04-06",
      "success": 98,
      "failed": 2
    }
  ],
  "storage_used_mb": 15.5
}
```

---

## 4. 外部服务集成

### 4.1 和风天气 API 集成

#### 4.1.1 API 配置

```python
# app/external/qweather.py
import httpx
from app.config import settings

class QWeatherClient:
    BASE_URL = "https://devapi.qweather.com/v7"
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.QWEATHER_API_KEY
        self.client = httpx.AsyncClient(timeout=10.0)
    
    async def get_weather_now(self, location: str) -> dict:
        """获取实时天气"""
        url = f"{self.BASE_URL}/weather/now"
        params = {
            "location": location,
            "key": self.api_key
        }
        response = await self.client.get(url, params=params)
        return response.json()
    
    async def get_weather_history(self, location: str, date: str) -> dict:
        """获取历史天气"""
        url = f"{self.BASE_URL}/weather/history"
        params = {
            "location": location,
            "date": date,  # 格式: 20260406
            "key": self.api_key
        }
        response = await self.client.get(url, params=params)
        return response.json()
    
    async def close(self):
        await self.client.aclose()
```

#### 4.1.2 请求限流设计

```python
# app/utils/rate_limiter.py
import asyncio
from datetime import datetime, timedelta
from collections import deque

class RateLimiter:
    """令牌桶限流器，适配和风天气 1000 次/天限制"""
    
    def __init__(self, max_requests: int = 950, period_hours: int = 24):
        self.max_requests = max_requests
        self.period = timedelta(hours=period_hours)
        self.requests = deque()
        self.lock = asyncio.Lock()
    
    async def acquire(self):
        async with self.lock:
            now = datetime.now()
            
            # 清理过期记录
            while self.requests and now - self.requests[0] > self.period:
                self.requests.popleft()
            
            if len(self.requests) >= self.max_requests:
                # 计算等待时间
                wait_time = self.period - (now - self.requests[0])
                raise RateLimitExceeded(f"API 请求次数已达上限，请等待 {wait_time}")
            
            self.requests.append(now)
            return True
    
    @property
    def remaining(self) -> int:
        """返回剩余可用请求数"""
        now = datetime.now()
        while self.requests and now - self.requests[0] > self.period:
            self.requests.popleft()
        return self.max_requests - len(self.requests)
```

### 4.2 错误处理

```python
# app/external/exceptions.py

class QWeatherError(Exception):
    """和风天气 API 基础异常"""
    pass

class RateLimitExceeded(QWeatherError):
    """请求次数超限"""
    pass

class APIResponseError(QWeatherError):
    """API 响应错误"""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"API Error [{code}]: {message}")

class NetworkError(QWeatherError):
    """网络错误"""
    pass

# 错误码映射
ERROR_CODES = {
    "200": "请求成功",
    "204": "请求成功，但无数据",
    "400": "请求错误",
    "401": "认证错误",
    "402": "超过访问次数",
    "403": "无访问权限",
    "404": "查询的数据不存在",
    "429": "请求超过限制",
    "500": "服务器错误",
}
```

---

## 5. 数据采集服务设计

### 5.1 采集流程

```
┌──────────────────────────────────────────────────────────────────┐
│                        数据采集流程                               │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  触发采集任务    │
                    │ (定时/手动)      │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  获取城市列表    │
                    └────────┬────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  检查限流配额    │
                    └────────┬────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
              ▼               ▼               ▼
        ┌─────────┐     ┌─────────┐     ┌─────────┐
        │ 城市 1  │     │ 城市 2  │     │ 城市 N  │
        │ 采集    │     │ 采集    │     │ 采集    │
        └────┬────┘     └────┬────┘     └────┬────┘
              │               │               │
              │    ┌──────────┴──────────┐    │
              │    │  限流等待 (100ms)   │    │
              │    └──────────┬──────────┘    │
              │               │               │
              ▼               ▼               ▼
        ┌─────────┐     ┌─────────┐     ┌─────────┐
        │解析数据 │     │解析数据 │     │解析数据 │
        └────┬────┘     └────┬────┘     └────┬────┘
              │               │               │
              ▼               ▼               ▼
        ┌─────────┐     ┌─────────┐     ┌─────────┐
        │存储数据 │     │存储数据 │     │存储数据 │
        └────┬────┘     └────┬────┘     └────┬────┘
              │               │               │
              └───────────────┼───────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  记录采集日志    │
                    └─────────────────┘
```

### 5.2 采集服务实现

```python
# app/services/fetch_service.py
import asyncio
from datetime import datetime, date, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session

from app.external.qweather import QWeatherClient
from app.utils.rate_limiter import RateLimiter
from app.repositories.city_repo import CityRepository
from app.repositories.weather_repo import WeatherRepository
from app.models.weather import WeatherRecord, FetchLog

class FetchService:
    def __init__(
        self,
        db: Session,
        rate_limiter: RateLimiter,
        qweather_client: QWeatherClient
    ):
        self.db = db
        self.rate_limiter = rate_limiter
        self.client = qweather_client
        self.city_repo = CityRepository(db)
        self.weather_repo = WeatherRepository(db)
        self.max_retries = 3
        self.retry_delay = 5  # 秒
    
    async def fetch_all_cities(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> dict:
        """采集所有城市天气数据"""
        cities = self.city_repo.get_all()
        return await self._fetch_cities(cities, start_date, end_date)
    
    async def fetch_city(
        self,
        city_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> dict:
        """采集单个城市天气数据"""
        city = self.city_repo.get_by_id(city_id)
        if not city:
            raise ValueError(f"城市 ID {city_id} 不存在")
        return await self._fetch_cities([city], start_date, end_date)
    
    async def _fetch_cities(
        self,
        cities: List,
        start_date: Optional[date],
        end_date: Optional[date]
    ) -> dict:
        """批量采集城市数据"""
        if not start_date:
            start_date = date.today() - timedelta(days=1)
        if not end_date:
            end_date = date.today() - timedelta(days=1)
        
        results = {
            "success": [],
            "failed": [],
            "skipped": [],
            "total_requests": 0
        }
        
        dates = self._get_date_range(start_date, end_date)
        total_requests = len(cities) * len(dates)
        
        # 检查限流
        if self.rate_limiter.remaining < total_requests:
            raise RateLimitExceeded(
                f"请求配额不足，需要 {total_requests} 次，"
                f"剩余 {self.rate_limiter.remaining} 次"
            )
        
        for city in cities:
            for target_date in dates:
                try:
                    await self._fetch_single(city, target_date)
                    results["success"].append({
                        "city_id": city.id,
                        "city_name": city.name,
                        "date": str(target_date)
                    })
                except Exception as e:
                    results["failed"].append({
                        "city_id": city.id,
                        "city_name": city.name,
                        "date": str(target_date),
                        "error": str(e)
                    })
                
                results["total_requests"] += 1
                
                # 请求间隔，避免触发限流
                await asyncio.sleep(0.1)
        
        return results
    
    async def _fetch_single(self, city, target_date: date) -> WeatherRecord:
        """采集单个城市单天数据"""
        for attempt in range(self.max_retries):
            try:
                await self.rate_limiter.acquire()
                
                response = await self.client.get_weather_history(
                    location=city.qweather_id,
                    date=target_date.strftime("%Y%m%d")
                )
                
                if response.get("code") != "200":
                    raise APIResponseError(
                        response.get("code"),
                        response.get("message", "Unknown error")
                    )
                
                # 解析数据
                weather_data = response.get("daily", [{}])[0]
                record = WeatherRecord(
                    city_id=city.id,
                    record_date=target_date,
                    weather_json=response,
                    temp_max=float(weather_data.get("tempMax", 0)),
                    temp_min=float(weather_data.get("tempMin", 0)),
                    temp_avg=self._calc_avg_temp(
                        weather_data.get("tempMax"),
                        weather_data.get("tempMin")
                    ),
                    humidity_avg=float(weather_data.get("humidity", 0)),
                    weather_text=weather_data.get("text", "")
                )
                
                # 存储（使用 upsert 避免重复）
                return self.weather_repo.upsert(record)
                
            except RateLimitExceeded:
                raise
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(self.retry_delay * (attempt + 1))
    
    def _get_date_range(self, start: date, end: date) -> List[date]:
        """生成日期范围"""
        dates = []
        current = start
        while current <= end:
            dates.append(current)
            current += timedelta(days=1)
        return dates
    
    def _calc_avg_temp(self, temp_max, temp_min) -> float:
        """计算平均温度"""
        try:
            return (float(temp_max) + float(temp_min)) / 2
        except (TypeError, ValueError):
            return 0.0
```

### 5.3 定时任务设计

```python
# app/scheduler/jobs.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

from app.config import settings
from app.services.fetch_service import FetchService

scheduler = AsyncIOScheduler()

async def scheduled_fetch():
    """定时采集任务"""
    from app.database import SessionLocal
    
    db = SessionLocal()
    try:
        fetch_service = FetchService(db)
        result = await fetch_service.fetch_all_cities()
        
        # 记录日志
        log = FetchLog(
            city_id=None,  # 全量采集
            fetch_date=datetime.now().date(),
            status="success" if not result["failed"] else "partial",
            records_count=len(result["success"]),
            error_message=str(result["failed"]) if result["failed"] else None
        )
        db.add(log)
        db.commit()
        
    except Exception as e:
        log = FetchLog(
            city_id=None,
            fetch_date=datetime.now().date(),
            status="failed",
            error_message=str(e)
        )
        db.add(log)
        db.commit()
    finally:
        db.close()

def setup_scheduler():
    """配置定时任务"""
    # 每天凌晨 1 点执行采集
    scheduler.add_job(
        scheduled_fetch,
        CronTrigger(hour=1, minute=0),
        id="daily_fetch",
        name="每日天气数据采集",
        replace_existing=True
    )
    
    scheduler.start()
```

---

## 6. 前端设计

### 6.1 页面结构

```
┌─────────────────────────────────────────────────────────────────────┐
│                            Header                                    │
│  Logo    历史天气记录系统           [城市搜索]  [管理面板]            │
└─────────────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────────────┐
│                                                                      │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                      Dashboard                               │   │
│   │  ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐    │   │
│   │  │ 城市数量  │ │ 记录总数  │ │ 采集成功率 ││ 最后采集  │    │   │
│   │  │    100    │ │  36,500   │ │   98%     │ │ 04-06    │    │   │
│   │  └───────────┘ └───────────┘ └───────────┘ └───────────┘    │   │
│   │                                                              │   │
│   │  ┌──────────────────────────────────────────────────────┐   │   │
│   │  │           最近 7 天采集趋势图                          │   │   │
│   │  └──────────────────────────────────────────────────────┘   │   │
│   │                                                              │   │
│   │  ┌──────────────────────────────────────────────────────┐   │   │
│   │  │                    城市列表                            │   │   │
│   │  │  北京      上海      广州      深圳      成都      ...   │   │   │
│   │  └──────────────────────────────────────────────────────┘   │   │
│   └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 6.2 组件设计

#### 6.2.1 城市搜索组件

```vue
<!-- src/components/city/CitySearch.vue -->
<template>
  <el-autocomplete
    v-model="searchText"
    :fetch-suggestions="searchCities"
    placeholder="搜索城市..."
    @select="handleSelect"
    clearable
  >
    <template #default="{ item }">
      <div class="search-item">
        <span class="city-name">{{ item.name }}</span>
        <span class="province">{{ item.province }}</span>
      </div>
    </template>
  </el-autocomplete>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { searchCities } from '@/api/cities'

const searchText = ref('')
const router = useRouter()

const searchCities = async (queryString, cb) => {
  if (!queryString) {
    cb([])
    return
  }
  const results = await searchCities({ keyword: queryString })
  cb(results.data)
}

const handleSelect = (item) => {
  router.push(`/city/${item.id}`)
}
</script>
```

#### 6.2.2 天气趋势图表组件

```vue
<!-- src/components/weather/WeatherChart.vue -->
<template>
  <div class="weather-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  data: {
    type: Object,
    required: true
  },
  metrics: {
    type: Array,
    default: () => ['temp_max', 'temp_min', 'temp_avg']
  }
})

const chartRef = ref(null)
let chart = null

const metricConfig = {
  temp_max: { name: '最高温度', color: '#f56c6c' },
  temp_min: { name: '最低温度', color: '#409eff' },
  temp_avg: { name: '平均温度', color: '#67c23a' },
  humidity_avg: { name: '平均湿度', color: '#e6a23c' }
}

const initChart = () => {
  chart = echarts.init(chartRef.value)
  updateChart()
}

const updateChart = () => {
  const series = props.metrics.map(metric => ({
    name: metricConfig[metric].name,
    type: 'line',
    data: props.data[metric],
    smooth: true,
    itemStyle: { color: metricConfig[metric].color }
  }))

  chart.setOption({
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: props.metrics.map(m => metricConfig[m].name)
    },
    xAxis: {
      type: 'category',
      data: props.data.dates
    },
    yAxis: {
      type: 'value'
    },
    series
  })
}

watch(() => props.data, updateChart, { deep: true })

onMounted(() => {
  initChart()
})
</script>

<style scoped>
.weather-chart {
  width: 100%;
  height: 400px;
}
</style>
```

### 6.3 路由设计

```javascript
// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { title: '仪表盘' }
  },
  {
    path: '/city/:id',
    name: 'CityDetail',
    component: () => import('@/views/CityDetail.vue'),
    meta: { title: '城市详情' }
  },
  {
    path: '/trends',
    name: 'TrendAnalysis',
    component: () => import('@/views/TrendAnalysis.vue'),
    meta: { title: '趋势分析' }
  },
  {
    path: '/admin',
    name: 'AdminPanel',
    component: () => import('@/views/AdminPanel.vue'),
    meta: { title: '管理面板' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title} - 历史天气记录系统`
  next()
})

export default router
```

---

## 7. 安全设计

### 7.1 API Key 管理

```python
# app/config.py
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # 和风天气 API
    QWEATHER_API_KEY: str
    
    # 数据库
    DATABASE_URL: str = "sqlite:///./data/weather.db"
    
    # 限流配置
    RATE_LIMIT_MAX_REQUESTS: int = 950  # 留 50 次 buffer
    RATE_LIMIT_PERIOD_HOURS: int = 24
    
    # 管理员配置
    ADMIN_API_KEY: str = None  # 可选，用于管理接口认证
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
```

### 7.2 管理接口认证

```python
# app/api/deps.py
from fastapi import Header, HTTPException
from app.config import settings

async def verify_admin_key(x_api_key: str = Header(None)):
    """验证管理接口 API Key"""
    if settings.ADMIN_API_KEY and x_api_key != settings.ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return True
```

### 7.3 数据库安全

```python
# 数据库文件权限设置
import os
import stat

def init_database():
    db_path = "./data/weather.db"
    
    # 确保数据目录存在
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # 创建数据库...
    
    # 设置数据库文件权限为仅所有者可读写
    os.chmod(db_path, stat.S_IRUSR | stat.S_IWUSR)
```

---

## 8. 部署设计

### 8.1 系统要求

- **操作系统：** macOS 10.15+, Windows 10+, Linux (主流发行版)
- **Python：** 3.14.3+
- **Node.js：** 18+
- **磁盘空间：** 500MB+ (含数据库)

### 8.2 启动脚本

```bash
#!/bin/bash
# scripts/start.sh

# 后端
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 &

# 前端
cd ../frontend
npm install
npm run build
npm run preview -- --host 0.0.0.0 --port 3000 &
```

### 8.3 Systemd 服务配置

```ini
# /etc/systemd/system/weather-history.service
[Unit]
Description=Weather History API Server
After=network.target

[Service]
Type=simple
User=weather
WorkingDirectory=/opt/weather-history/backend
Environment="PATH=/opt/weather-history/backend/venv/bin"
ExecStart=/opt/weather-history/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 8.4 数据备份策略

```python
# scripts/backup_db.py
import sqlite3
import shutil
from datetime import datetime
from pathlib import Path

def backup_database():
    db_path = Path("./data/weather.db")
    backup_dir = Path("./backups")
    backup_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"weather_{timestamp}.db"
    
    # SQLite 在线备份
    source = sqlite3.connect(str(db_path))
    dest = sqlite3.connect(str(backup_path))
    source.backup(dest)
    
    source.close()
    dest.close()
    
    # 保留最近 30 天备份
    cleanup_old_backups(backup_dir, days=30)
    
    print(f"备份完成: {backup_path}")

def cleanup_old_backups(backup_dir: Path, days: int):
    """清理过期备份"""
    import time
    cutoff = time.time() - days * 86400
    for backup in backup_dir.glob("weather_*.db"):
        if backup.stat().st_mtime < cutoff:
            backup.unlink()
```

---

## 9. 测试策略

### 9.1 测试结构

```
tests/
├── conftest.py          # pytest 配置和 fixtures
├── test_models.py       # 模型测试
├── test_repositories.py # 数据访问层测试
├── test_services.py     # 服务层测试
├── test_api.py          # API 集成测试
└── test_external.py     # 外部服务测试
```

### 9.2 关键测试用例

```python
# tests/test_api.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_cities():
    """测试获取城市列表"""
    response = client.get("/api/cities")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "data" in data

def test_search_cities():
    """测试城市搜索"""
    response = client.get("/api/cities/search?keyword=北京")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) > 0

def test_get_weather():
    """测试查询天气"""
    # 先创建测试数据
    response = client.get("/api/weather/1?start_date=2026-01-01&end_date=2026-01-31")
    assert response.status_code == 200

def test_admin_fetch():
    """测试手动采集"""
    response = client.post("/api/admin/fetch", json={"city_id": 1})
    assert response.status_code in [200, 429]  # 429 表示限流
```

---

## 10. 监控与日志

### 10.1 日志配置

```python
# app/logging_config.py
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

def setup_logging():
    log_dir = Path("./logs")
    log_dir.mkdir(exist_ok=True)
    
    # 应用日志
    app_handler = RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding="utf-8"
    )
    app_handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    
    # 采集日志
    fetch_handler = RotatingFileHandler(
        log_dir / "fetch.log",
        maxBytes=10*1024*1024,
        backupCount=5,
        encoding="utf-8"
    )
    fetch_handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s"
    ))
    
    # 配置根日志
    logging.root.setLevel(logging.INFO)
    logging.root.addHandler(app_handler)
    
    # 配置采集日志
    fetch_logger = logging.getLogger("fetch")
    fetch_logger.addHandler(fetch_handler)
```

### 10.2 健康检查

```python
# app/api/health.py
from fastapi import APIRouter
from datetime import datetime
from app.database import engine
from sqlalchemy import text

router = APIRouter()

@router.get("/health")
async def health_check():
    """健康检查接口"""
    try:
        # 检查数据库连接
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "database": "connected"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }
```

---

**文档结束**