# v0.6 实施计划

**版本目标**: CI/CD 配置、容器化部署、生产环境准备

---

## 1. 容器化

### 1.1 后端 Dockerfile

**目标**: 后端服务容器化

**方案**: 多阶段构建优化镜像大小

```dockerfile
# Dockerfile.backend
FROM python:3.14-slim as builder
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --user -r requirements.txt

FROM python:3.14-slim
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY backend/ ./backend/
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONPATH=/app/backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**新增文件**:
- `Dockerfile.backend`

---

### 1.2 前端 Dockerfile

**目标**: 前端静态文件容器化

**方案**: Nginx 服务静态文件

```dockerfile
# Dockerfile.frontend
FROM node:20-alpine as builder
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

**新增文件**:
- `Dockerfile.frontend`
- `frontend/nginx.conf`

---

### 1.3 docker-compose

**目标**: 本地一键启动完整环境

**方案**:
```yaml
# docker-compose.yml
services:
  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    environment:
      - QWEATHER_API_KEY=${QWEATHER_API_KEY}
      - ADMIN_API_KEY=${ADMIN_API_KEY}

  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    ports:
      - "80:80"
    depends_on:
      - backend
```

**新增文件**:
- `docker-compose.yml`
- `docker-compose.dev.yml` (开发环境配置)

---

## 2. CI/CD

### 2.1 GitHub Actions 配置

**目标**: 自动化测试流水线

**触发条件**:
- Push to main/develop
- Pull request

**流水线步骤**:
1. 代码检查 (ruff + ESLint)
2. 后端测试运行
3. 前端测试运行
4. 测试覆盖率报告
5. 构建 Docker 镜像（可选）

**新增文件**:
- `.github/workflows/test.yml`
- `.github/workflows/build.yml`

---

### 2.2 自动化 Lint

**后端**: ruff 配置已有，集成到 CI

**前端**: ESLint 配置

**新增文件**:
- `frontend/.eslintrc.js`

---

### 2.3 测试覆盖率报告

**方案**: pytest-cov 生成覆盖率报告

**配置**:
```yaml
# pytest.ini 或 pyproject.toml
[tool.pytest.ini_options]
addopts = "--cov=app --cov-report=html --cov-report=term"
```

**更新文件**:
- `backend/pyproject.toml`

---

### 2.4 发布流程

**目标**: 自动化版本发布

**流程**:
1. 创建 tag (如 v0.5)
2. 自动更新 CHANGELOG.md
3. 构建 release 镜像
4. 发布到 GitHub Releases（可选）

**新增文件**:
- `.github/workflows/release.yml`

---

## 3. 配置管理

### 3.1 CORS 配置

**当前问题**: `allow_origins=["*"]`

**方案**: 环境变量配置允许域名

```python
# config.py
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost").split(",")

# main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
)
```

**更新文件**:
- `backend/app/config.py`
- `backend/app/main.py`

---

### 3.2 Admin API Key 强制配置

**当前问题**: 未配置时所有 admin 请求通过

**方案**:
```python
# deps.py
def verify_admin_key(x_api_key: str = Header(None)) -> bool:
    if not settings.ADMIN_API_KEY:
        raise HTTPException(503, "Admin API 未配置，服务暂时不可用")
    if x_api_key != settings.ADMIN_API_KEY:
        raise HTTPException(401, "API Key 无效")
    return True
```

**更新文件**:
- `backend/app/api/deps.py`

---

### 3.3 健康检查增强

**当前**: 仅检查数据库连接

**增强内容**:
- 数据库连接状态
- 数据文件大小
- QWeather API 状态（可选）
- 最近数据采集时间

**更新文件**:
- `backend/app/api/stats.py` 或新增 health endpoint

---

### 3.4 环境变量文档

**新增文件**:
- `.env.example` - 环境变量模板

**内容**:
```bash
# QWeather API
QWEATHER_API_KEY=your_api_key_here
QWEATHER_API_HOST=pv2yvyggep.re.qweatherapi.com

# Admin API
ADMIN_API_KEY=your_admin_key_here

# CORS
ALLOWED_ORIGINS=http://localhost,http://localhost:5173

# Database
DATABASE_PATH=./data/weather.db
```

---

## 4. 文档

### 4.1 CHANGELOG.md

**目标**: 版本变更记录

**格式**: Keep a Changelog 标准

**新增文件**:
- `CHANGELOG.md`

---

### 4.2 CONTRIBUTING.md

**目标**: 贡献指南

**内容**:
- 代码风格规范
- 提交消息格式
- PR 流程
- 测试要求

**新增文件**:
- `CONTRIBUTING.md`

---

### 4.3 部署文档

**目标**: Docker/生产环境部署说明

**内容**:
- Docker 部署步骤
- 环境变量配置
- 数据持久化
- 常见问题排查

**新增文件**:
- `docs/deployment.md`

---

## 5. 本地打包方案

**目标**: 最简单方式打出可运行包

### 方案 A: PyInstaller 打包

**后端打包**:
```bash
pyinstaller --onefile --add-data "data:data" backend/app/main.py
```

**优点**: 单文件可执行
**缺点**: Python 项目打包复杂，兼容性问题多

### 方案 B: Docker 镜像（推荐）

**步骤**:
```bash
# 构建
docker build -f Dockerfile.backend -t weather-history:latest .

# 运行
docker run -d \
  -p 8000:8000 \
  -v ./data:/app/data \
  -e QWEATHER_API_KEY=xxx \
  weather-history:latest
```

**优点**: 环境一致、部署简单

### 方案 C: 虚拟环境 + 启动脚本

**步骤**:
```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 启动脚本
./start.sh
```

**新增文件**:
- `scripts/start.sh`
- `scripts/install.sh`

---

## 实施顺序

| 步骤 | 内容 | 预估工作量 |
|------|------|------------|
| 1 | Dockerfile.backend | 0.5天 |
| 2 | Dockerfile.frontend + nginx.conf | 0.5天 |
| 3 | docker-compose.yml | 0.5天 |
| 4 | GitHub Actions test.yml | 0.5天 |
| 5 | ESLint 配置 | 0.5天 |
| 6 | 测试覆盖率配置 | 0.5天 |
| 7 | CORS 配置改进 | 0.5天 |
| 8 | Admin API Key 强制 | 0.5天 |
| 9 | 健康检查增强 | 0.5天 |
| 10 | .env.example | 0.5天 |
| 11 | CHANGELOG.md | 0.5天 |
| 12 | CONTRIBUTING.md | 0.5天 |
| 13 | 部署文档 | 0.5天 |
| 14 | 本地启动脚本 | 0.5天 |

**总预估**: 7 天

---

## 验收标准

- [ ] docker-compose up 一键启动完整环境
- [ ] GitHub Actions CI 流水线运行成功
- [ ] 测试覆盖率报告自动生成
- [ ] CORS 配置从环境变量读取
- [ ] Admin API 未配置 Key 时返回 503
- [ ] CHANGELOG.md 存在并格式正确
- [ ] CONTRIBUTING.md 存在
- [ ] 部署文档完整