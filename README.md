# 历史天气记录系统

自动采集、存储和可视化展示中国主要城市的历史天气数据。

## 功能特性

- 自动采集全国主要城市历史天气数据
- 支持城市搜索和天气查询
- 温度趋势图表展示
- 定时任务自动采集
- 支持历史数据补录

## 技术栈

- **后端:** Python 3.14 + FastAPI
- **数据库:** SQLite
- **前端:** Vue 3 + Element Plus + ECharts
- **数据源:** 和风天气 API

## 快速开始

### 1. 环境准备

- Python 3.14+
- Node.js 18+

### 2. 配置

复制环境变量配置文件:

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的和风天气 API Key:

```
QWEATHER_API_KEY=your_api_key_here
```

### 3. 安装依赖

后端:
```bash
cd backend
pip install -r requirements.txt
```

前端:
```bash
cd frontend
npm install
```

### 4. 初始化数据

```bash
python scripts/init_cities.py
```

### 5. 启动服务

使用启动脚本:
```bash
./scripts/start.sh
```

或手动启动:

后端:
```bash
cd backend
uvicorn app.main:app --reload
```

前端:
```bash
cd frontend
npm run dev
```

### 6. 访问系统

- 前端界面: http://localhost:3000
- API 文档: http://localhost:8000/docs

## API 接口

### 公开接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/cities | 获取城市列表 |
| GET | /api/cities/search | 搜索城市 |
| GET | /api/weather/{city_id} | 查询历史天气 |
| GET | /api/weather/trends/{city_id} | 获取天气趋势 |

### 管理接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/admin/fetch | 触发数据采集 |
| GET | /api/admin/stats | 获取系统统计 |

## 项目结构

```
weather-history/
├── backend/           # 后端代码
│   ├── app/
│   │   ├── api/       # API 路由
│   │   ├── models/    # 数据模型
│   │   ├── services/  # 业务逻辑
│   │   ├── repositories/ # 数据访问
│   │   ├── external/  # 外部服务
│   │   └── utils/     # 工具函数
│   └── tests/         # 测试
├── frontend/          # 前端代码
│   └── src/
│       ├── api/       # API 客户端
│       ├── components/ # Vue 组件
│       ├── views/     # 页面视图
│       └── router/    # 路由配置
├── data/              # 数据库文件
├── scripts/           # 工具脚本
└── docs/              # 文档
```

## 开发

### 运行测试

```bash
cd backend
pytest
```

### 数据备份

```bash
python scripts/backup_db.py
```

## 注意事项

- 和风天气免费版 API 每日限制 1000 次请求
- 系统默认每天凌晨 1 点自动采集数据
- SQLite 数据库文件位于 `data/weather.db`

## License

MIT