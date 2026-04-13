# v0.5 实施计划

**版本目标**: 代码质量提升、测试覆盖完善、国际化支持

---

## 1. 代码改进

### 1.1 QWeather API 域名配置化

**当前问题**:
- `backend/app/external/qweather.py:12` 硬编码 API 域名
- 无法切换不同 QWeather API 端点

**修复方案**:
```python
# config.py 添加
QWEATHER_API_HOST = os.getenv("QWEATHER_API_HOST", "pv2yvyggep.re.qweatherapi.com")
QWEATHER_API_URL = f"https://{QWEATHER_API_HOST}/v7"

# qweather.py 使用
from app.config import settings
BASE_URL = settings.QWEATHER_API_URL
```

**文件变更**:
- `backend/app/config.py` - 添加配置项
- `backend/app/external/qweather.py` - 使用配置

---

### 1.2 数据库路径统一

**当前问题**:
- `backend/app/services/stats_service.py:53-59` 使用相对路径 `"./data/weather.db"`
- `backend/app/config.py` 使用 `PROJECT_ROOT` 计算绝对路径
- 不同工作目录可能导致路径不一致

**设计决策（结合 v0.6 Docker 化考虑）**:
- Docker 环境 WORKDIR 固定，数据挂载到 `/app/data`
- **绝对路径更可靠**，无需环境变量配置路径，减少复杂度
- 统一复用 `config.py` 的 `DATA_DIR` 或 `settings.DATABASE_URL`

**修复方案**:
```python
# stats_service.py
from app.config import DATA_DIR

def _calculate_storage_mb(self) -> float:
    db_path = DATA_DIR / "weather.db"
    if db_path.exists():
        size_bytes = db_path.stat().st_size
        return size_bytes / (1024 * 1024)
    return 0.0
```

**文件变更**:
- `backend/app/services/stats_service.py` - 使用 DATA_DIR 常量

---

### 1.3 前端 console.log 清理

**当前问题**:
- 生产代码中存在多处 `console.log`
- 错误信息未反馈给用户，仅输出到控制台

**修复方案**:
1. 创建统一的日志/通知工具
2. 错误信息使用 Element Plus Message 组件展示
3. 调试日志使用条件编译或环境变量控制

**涉及文件**:
- `frontend/src/views/CityDetail.vue` (5处)
- `frontend/src/views/PredictionMatrix.vue` (2处)
- `frontend/src/views/TrendAnalysis.vue` (1处)
- `frontend/src/views/Dashboard.vue` (3处)
- `frontend/src/api/index.js` (1处)

**新增文件**:
- `frontend/src/utils/logger.js` - 统一日志工具

---

### 1.4 API 导出一致性

**当前问题**:
- `backend/app/api/__init__.py` 未导出 `predictions_router`
- `backend/app/main.py` 直接导入 predictions 模块

**修复方案**:
```python
# backend/app/api/__init__.py
from app.api.predictions import router as predictions_router

__all__ = ["cities_router", "weather_router", "admin_router", "stats_router", "predictions_router"]
```

**文件变更**:
- `backend/app/api/__init__.py` - 添加 predictions_router 导出

---

## 2. 日志系统

### 2.1 后端日志配置

**当前问题**:
- `scheduler/jobs.py` 有 `logging.getLogger()` 但未配置输出
- 日志只输出到 stdout（uvicorn 默认），无持久化
- API 层、服务层无日志记录

**方案**: 配置统一日志系统

**设计决策（结合 v0.6 Docker 化考虑）**:
- Docker 容器日志不能放在镜像内，需 volume 挂载
- 使用环境变量 `LOG_DIR` 配置路径，提供默认值
- 与 `DATA_DIR` 处理方式一致

```python
# backend/app/config.py 添加
import os

LOG_DIR = Path(os.getenv("LOG_DIR", str(PROJECT_ROOT / "logs")))
LOG_DIR.mkdir(exist_ok=True)
```

```yaml
# docker-compose.yml
services:
  backend:
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs    # 日志目录挂载
    environment:
      - LOG_DIR=/app/logs
```

```python
# backend/app/logging_config.py
import logging
from logging.handlers import RotatingFileHandler
from app.config import LOG_DIR

def setup_logging():
    """配置应用日志"""
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # 文件日志（带轮转）
    file_handler = RotatingFileHandler(
        LOG_DIR / "app.log",
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)

    # 控制台日志
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.DEBUG)

    # 应用日志
    app_logger = logging.getLogger("app")
    app_logger.setLevel(logging.DEBUG)
    app_logger.addHandler(file_handler)
    app_logger.addHandler(console_handler)

    return app_logger
```

**记录内容**:
- API 请求日志（路径、方法、响应时间）
- 数据采集日志（成功/失败、耗时）
- 错误日志（异常堆栈）
- 定时任务执行日志

**需要添加日志的文件**:

| 文件 | 日志内容 |
|------|----------|
| `services/fetch_service.py` | 采集开始/结束、成功/失败、耗时、重试 |
| `services/prediction_service.py` | 预测数据分析操作 |
| `scheduler/jobs.py` | 定时任务执行状态（已有 logger，需完善） |
| `api/*.py` | 请求中间件（路径、方法、耗时） |
| `external/qweather.py` | API 调用、响应状态 |
| `external/weathercom.py` | 爬虫请求、解析状态 |

**新增文件**:
- `backend/app/logging_config.py`

**更新文件**:
- `backend/app/main.py` - 启动时初始化日志
- `backend/app/api/*.py` - 添加请求日志中间件
- `backend/app/services/*.py` - 关键操作记录日志

---

### 2.2 前端日志工具

**当前问题**:
- 只有 `console.error`，无统一日志管理
- 生产环境 console.log 不应存在

**方案**: 创建统一日志工具

```javascript
// frontend/src/utils/logger.js
const LOG_LEVEL = import.meta.env.PROD ? 'error' : 'debug'

const logger = {
  debug: (...args) => LOG_LEVEL === 'debug' && console.log('[DEBUG]', ...args),
  info: (...args) => console.info('[INFO]', ...args),
  warn: (...args) => console.warn('[WARN]', ...args),
  error: (...args) => {
    console.error('[ERROR]', ...args)
    // 生产环境可上报到服务端
  }
}

export default logger
```

**更新文件**:
- `frontend/src/api/index.js` - 使用 logger
- `frontend/src/views/*.vue` - console.log 改为 logger.debug

---

## 3. 测试覆盖

### 3.1 weathercom.py 单元测试

**目标**: 为天气网爬虫添加测试

**测试内容**:
- 请求构造测试
- 数据解析测试
- 异常处理测试
- Mock HTTP 响应

**新增文件**:
- `backend/tests/test_weathercom.py`

---

### 3.2 前端组件测试

**目标**: 添加关键 Vue 组件单元测试

**技术选型**: Vitest + Vue Test Utils

**测试组件**:
- `CityDetail.vue` - 城市详情页
- `Dashboard.vue` - 首页仪表盘
- `PredictionMatrix.vue` - 预测矩阵

**新增文件**:
- `frontend/vitest.config.js`
- `frontend/src/components/__tests__/`

---

### 3.3 E2E 测试框架

**目标**: 配置 Playwright 并添加基础场景

**测试场景**:
- 首页加载正常
- 城市搜索功能
- 城市详情页导航
- 数据表格展示

**新增文件**:
- `frontend/tests/e2e/*.spec.js`
- `frontend/playwright.config.js`

---

### 3.4 并发测试

**目标**: 测试并发抓取场景

**测试内容**:
- 多城市同时抓取
- 同城市重复抓取（幂等性）
- 数据库并发写入

**新增文件**:
- `backend/tests/test_concurrency.py`

---

## 4. 国际化 (i18n)

### 4.1 后端国际化

**范围**: API 错误响应消息

**方案**:
```python
# 错误消息字典
ERROR_MESSAGES = {
    "zh": {
        "city_not_found": "城市不存在",
        "invalid_date": "日期格式无效",
    },
    "en": {
        "city_not_found": "City not found",
        "invalid_date": "Invalid date format",
    }
}

# 通过 Accept-Language header 选择语言
```

**文件变更**:
- `backend/app/utils/i18n.py` - 新增国际化工具
- `backend/app/api/*.py` - 错误消息使用 i18n

---

### 4.2 前端国际化

**技术选型**: Vue I18n

**支持语言**: 中文 (zh)、英文 (en)

**方案**:
1. 安装 vue-i18n
2. 创建语言文件 `locales/zh.json`, `locales/en.json`
3. 配置 i18n 插件
4. 组件中使用 `$t('key')`

**新增文件**:
- `frontend/src/locales/zh.json`
- `frontend/src/locales/en.json`
- `frontend/src/i18n.js`

**文件变更**:
- `frontend/src/main.js` - 注册 i18n
- `frontend/src/views/*.vue` - 使用 i18n

---

### 4.3 语言切换 UI

**方案**: 在顶部导航栏添加语言切换按钮

**新增组件**:
- `frontend/src/components/LanguageSwitch.vue`

---

## 实施顺序

| 步骤 | 内容 | 预估工作量 |
|------|------|------------|
| 1 | 代码改进 (1.1-1.4) | 1天 |
| 2 | 后端日志系统配置 | 1天 |
| 3 | 前端日志工具 | 0.5天 |
| 4 | weathercom.py 测试 | 0.5天 |
| 5 | 前端组件测试框架配置 | 0.5天 |
| 6 | 前端组件测试编写 | 1天 |
| 7 | E2E 测试框架配置 | 0.5天 |
| 8 | E2E 测试编写 | 1天 |
| 9 | 并发测试 | 0.5天 |
| 10 | 后端国际化 | 1天 |
| 11 | 前端国际化 | 1天 |
| 12 | 语言切换 UI | 0.5天 |

**总预估**: 8-9 天

---

## 验收标准

- [ ] 所有代码改进项完成并通过测试
- [ ] 后端日志输出到文件（logs/app.log）
- [ ] 前端使用统一日志工具，无 console.log 残留
- [ ] 测试覆盖率 ≥ 80%（后端）
- [ ] 前端关键组件有单元测试
- [ ] E2E 基础场景测试通过
- [ ] 中英文切换功能正常