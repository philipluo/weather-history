# 运维文档

## 目录

1. [环境要求](#环境要求)
2. [项目启动](#项目启动)
3. [数据采集](#数据采集)
4. [数据流程说明](#数据流程说明)
5. [定时任务](#定时任务)
6. [数据库备份与恢复](#数据库备份与恢复)
7. [常见问题](#常见问题)

---

## 环境要求

| 软件 | 版本 |
|------|------|
| Python | 3.14+ |
| Node.js | 18+ |
| SQLite | 3.x |

---

## 项目启动

### 方式一：使用启动脚本

```bash
cd /Users/philipluo/projects/weather-history
./scripts/start.sh
```

启动后访问：
- 前端界面：http://localhost:3000
- 后端 API：http://localhost:8000
- API 文档：http://localhost:8000/docs

### 方式二：手动启动

**启动后端**：

```bash
cd /Users/philipluo/projects/weather-history/backend

# 创建虚拟环境（首次）
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖（首次或更新后）
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**启动前端**：

```bash
cd /Users/philipluo/projects/weather-history/frontend

# 安装依赖（首次或更新后）
npm install

# 启动开发服务器
npm run dev
```

### 后台运行

使用 nohup 后台运行后端：

```bash
cd /Users/philipluo/projects/weather-history/backend
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > ../logs/backend.log 2>&1 &
```

---

## 数据采集

### 自动采集

系统配置了定时任务，**每天凌晨 1 点自动采集**所有城市的天气数据。

无需手动操作，系统会自动：
1. 调用和风天气 API 获取数据
2. 解析并存储到本地 SQLite 数据库
3. 记录采集日志

### 手动采集

#### 指定数据源

系统支持两个数据源：

| 数据源 | 说明 | 预报天数 |
|--------|------|----------|
| `qweather_api` | 和风天气 API（默认） | 3 天 |
| `weathercom` | weather.com.cn 爬虫（40天预报） | 40 天 |

#### 采集所有城市（和风 API，默认）

```bash
curl -X POST "http://localhost:8000/api/admin/fetch"
# 等价于
curl -X POST "http://localhost:8000/api/admin/fetch?source=qweather_api"
```

#### 采集所有城市（weather.com.cn）

```bash
curl -X POST "http://localhost:8000/api/admin/fetch?source=weathercom"
```

#### 采集单个城市

```bash
# 和风 API，采集北京（city_id=1）
curl -X POST "http://localhost:8000/api/admin/fetch?city_id=1&source=qweather_api"

# weather.com.cn，采集成都（city_id=1）
curl -X POST "http://localhost:8000/api/admin/fetch?city_id=1&source=weathercom"
```

#### 查看采集结果

```bash
curl -s "http://localhost:8000/api/admin/stats" | python3 -m json.tool
```

响应示例：
```json
{
  "cities_count": 31,
  "records_count": 31,
  "last_fetch_time": "2026-04-06T06:44:01.701852",
  "fetch_success_rate": 1.0
}
```

---

## 数据流程说明

### 数据流向图

```
                         ┌─────────────────────────────┐
                         │  /api/admin/fetch           │
                         │  source = "qweather_api"    │
                         └──────────────┬──────────────┘
                                        │
                         ┌──────────────▼──────────────┐
                         │       FetchService          │
                         │  (source 参数路由)          │
                         └──────────────┬──────────────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    │                   │                   │
         ┌──────────▼──────────┐ ┌──────▼──────┐ ┌──────────▼──────────┐
         │   和风天气 API      │ │  weathercom │ │  future: 其他数据源  │
         │   (httpx 异步)      │ │   爬虫      │ │                     │
         │   3天预报          │ │ (requests)  │ │                     │
         └──────────┬──────────┘ └──────┬──────┘ └─────────────────────┘
                    │                   │
                    │    ┌──────────────┘
                    │    │
                    ▼    ▼
         ┌─────────────────────────────┐
         │      SQLite 数据库          │
         │                             │
         │  - cities                   │
         │  - weather_records         │
         │  - prediction_records      │
         │    (data_source 标识来源)   │
         │  - fetch_logs               │
         └─────────────────────────────┘
```

### 详细流程

1. **请求阶段**
   - FetchService 调用 QWeatherClient
   - 向和风天气 API 发送 HTTP GET 请求
   - 请求路径：`/v7/weather/3d?location={城市ID}&key={API_KEY}`

2. **响应解析**
   - API 返回 JSON 格式的 3 天天气预报数据
   - 提取当天的数据：
     - `tempMax`：最高温度
     - `tempMin`：最低温度
     - `iconDay`：天气图标代码
     - `textDay`：天气现象文字
     - `humidity`：湿度

3. **数据存储**
   - 使用 `upsert` 操作（存在则更新，不存在则插入）
   - 唯一约束：`(city_id, record_date)`
   - 存储位置：`backend/data/weather.db`

4. **日志记录**
   - 每次采集记录到 `fetch_logs` 表
   - 包含：状态、成功数量、错误信息、耗时

### 数据存储位置

| 文件 | 说明 |
|------|------|
| `backend/data/weather.db` | 主数据库 |
| `logs/app.log` | 应用日志 |

### 数据库表结构

**cities 表** - 城市信息：
```
id, name, province, qweather_id, latitude, longitude, is_capital, created_at
```

**weather_records 表** - 天气记录：
```
id, city_id, record_date, temp_max, temp_min, temp_avg, 
humidity_avg, weather_text, weather_icon, weather_json, created_at
```

**fetch_logs 表** - 采集日志：
```
id, city_id, fetch_date, status, records_count, error_message, duration_ms, created_at
```

---

## 定时任务

### 配置

定时任务使用 APScheduler 实现，默认每天凌晨 1 点执行。

配置位置：`backend/app/scheduler/jobs.py`

```python
# 修改采集时间（默认凌晨 1 点）
scheduler.add_job(
    scheduled_fetch,
    CronTrigger(hour=1, minute=0),  # 修改 hour 和 minute
    id="daily_fetch",
    name="每日天气数据采集",
)
```

### 启用定时任务

定时任务随后端启动自动运行，无需额外操作。

### 手动触发

```bash
curl -X POST "http://localhost:8000/api/admin/fetch"
```

---

## 数据库备份与恢复

### 备份数据库

#### 方式一：使用备份脚本

```bash
cd /Users/philipluo/projects/weather-history
python scripts/backup_db.py
```

备份文件存储在 `backups/` 目录，格式：`weather_YYYYMMDD_HHMMSS.db`

#### 方式二：手动备份

```bash
# 直接复制数据库文件
cp backend/data/weather.db backups/weather_$(date +%Y%m%d).db

# 或使用 SQLite 在线备份
sqlite3 backend/data/weather.db ".backup 'backups/weather_$(date +%Y%m%d).db'"
```

### 恢复数据库

#### 方式一：直接替换

```bash
# 停止后端服务
pkill -f "uvicorn app.main:app"

# 替换数据库文件
cp backups/weather_20260406.db backend/data/weather.db

# 重启后端服务
```

#### 方式二：SQLite 导入

```bash
# 停止服务后
sqlite3 backend/data/weather.db ".restore 'backups/weather_20260406.db'"
```

### 自动备份

可以配置 cron 定时备份：

```bash
# 编辑 crontab
crontab -e

# 添加每天凌晨 2 点备份
0 2 * * * cd /Users/philipluo/projects/weather-history && python scripts/backup_db.py
```

---

## 常见问题

### Q1: 如何查看当前数据库中的数据？

```bash
# 查看城市数量
sqlite3 backend/data/weather.db "SELECT COUNT(*) FROM cities;"

# 查看天气记录
sqlite3 backend/data/weather.db "SELECT c.name, w.record_date, w.temp_max, w.temp_min, w.weather_text FROM weather_records w JOIN cities c ON w.city_id = c.id ORDER BY w.record_date DESC LIMIT 10;"

# 查看采集日志
sqlite3 backend/data/weather.db "SELECT * FROM fetch_logs ORDER BY id DESC LIMIT 5;"
```

### Q2: API 请求失败怎么办？

检查以下几点：
1. API Key 是否正确配置在 `.env` 文件
2. API Host 是否正确（使用专属域名）
3. 检查是否超出每日请求限制（免费版 1000 次/天）

```bash
# 测试 API 连接
curl -s --compressed "https://pv2yvyggep.re.qweatherapi.com/v7/weather/now?location=101010100&key=YOUR_KEY"
```

### Q3: 如何添加新城市？

```bash
# 通过 API 添加
curl -X POST "http://localhost:8000/api/cities" \
  -H "Content-Type: application/json" \
  -d '{"name": "苏州", "province": "江苏", "qweather_id": "101190401"}'
```

### Q4: 如何重新初始化数据？

```bash
# 删除数据库并重新初始化
rm backend/data/weather.db
python scripts/import_cities.py
curl -X POST "http://localhost:8000/api/admin/fetch"
```

### Q5: 如何查看系统日志？

```bash
# 查看应用日志
tail -f logs/app.log

# 查看采集日志（数据库）
sqlite3 backend/data/weather.db "SELECT * FROM fetch_logs ORDER BY created_at DESC LIMIT 10;"
```

### Q6: 后端服务如何查看是否运行？

```bash
# 检查进程
ps aux | grep uvicorn

# 检查端口
lsof -i :8000

# 健康检查
curl http://localhost:8000/health
```

---

## 监控建议

### 健康检查

```bash
# 添加到 crontab，每 5 分钟检查一次
*/5 * * * * curl -s http://localhost:8000/health || echo "服务异常" | mail -s "天气系统告警" your@email.com
```

### 磁盘空间

```bash
# 查看数据库大小
du -h backend/data/weather.db

# 查看备份目录大小
du -sh backups/
```

---

## 联系方式

如有问题，请联系开发者或查看项目文档。