# 多数据源支持设计文档

**版本：** v0.3
**日期：** 2026-04-09
**状态：** 已实施（weathercom 已集成）

---

## 背景

系统当前仅使用和风天气 API 作为唯一数据源。未来计划引入第二数据源（如其他天气 API 或手动录入），需要：

1. 记录每条预测数据的来源
2. 处理不同数据源可能的数据冲突
3. 最小化对现有系统的影响

## 调用链路

### 数据源 A：和风天气 API（默认）

```
用户请求
    │
    ▼
POST /api/admin/fetch
(source 默认为 "qweather_api")
    │
    ▼
backend/app/api/admin.py → trigger_fetch()
    │
    ├── source="qweather_api" 校验
    │
    ▼
FetchService(db, source="qweather_api")
    │
    ├── QWeatherClient(settings.QWEATHER_API_KEY) 初始化
    ├── RateLimiter 限流
    │
    ▼
for city in cities:
    │
    ├── await rate_limiter.acquire()
    │
    ├── await client.get_weather_3d(location=city.qweather_id)
    │       │
    │       ▼
    │   backend/app/external/qweather.py → QWeatherClient.get_weather_3d()
    │       │
    │       ├── httpx.get("api.qweather.com/v7/weather/3d")
    │       └── 返回 dict
    │
    ├── 写入 weather_records（前端显示）
    │
    └── 写入 prediction_records（data_source='qweather_api'）
```

### 数据源 B：weather.com.cn

```
用户请求
    │
    ▼
POST /api/admin/fetch?source=weathercom
    │
    ▼
backend/app/api/admin.py → trigger_fetch()
    │
    ├── source="weathercom" 校验
    │
    ▼
FetchService(db, source="weathercom")
    │
    ├── WeatherComClient() 初始化
    ├── 无 RateLimiter 限流
    │
    ▼
for city in cities:
    │
    ├── asyncio.to_thread(client.get_weather_40d, city.qweather_id)
    │       │
    │       ▼
    │   backend/app/external/weathercom.py → WeatherComClient.get_weather_40d()
    │       │
    │       ├── requests.get("d1.weather.com.cn/calendar_new/{year}/{id}_{year}{month}.html")
    │       ├── JSON 解析 40天预报数据
    │       └── 返回 List[dict]
    │
    ├── 写入 weather_records（前端显示）
    │
    └── 写入 prediction_records（data_source='weathercom')
```

### 关键差异

| 特性 | qweather_api | weathercom |
|------|-------------|------------|
| 预报天数 | 3 天 | 40 天 |
| 客户端类型 | 异步（httpx） | 同步（requests） |
| 接入方式 | 直接 await | asyncio.to_thread() |
| 限流 | RateLimiter | 无需 |
| 代码位置 | `app/external/qweather.py` | `app/external/weathercom.py` |

## 现状分析

### 数据库表结构

`prediction_records` 表当前结构：

```sql
CREATE TABLE prediction_records (
    id INTEGER NOT NULL PRIMARY KEY,
    city_id INTEGER NOT NULL,
    target_date DATE NOT NULL,        -- 预测的目标日期
    prediction_date DATE NOT NULL,    -- 生成预测的日期
    weather_json JSON,
    temp_max FLOAT,
    temp_min FLOAT,
    temp_avg FLOAT,
    text_day VARCHAR,
    text_night VARCHAR,
    -- ... 其他天气字段 ...
    created_at DATETIME,
    CONSTRAINT uq_city_target_prediction
        UNIQUE (city_id, target_date, prediction_date),
    FOREIGN KEY(city_id) REFERENCES cities (id) ON DELETE CASCADE
);
```

**唯一约束：** `(city_id, target_date, prediction_date)`
- 同一城市、同一目标日期、同一预报日期 → 只能有一条记录

**当前数据量：** 380 条记录

### 现有抓取逻辑

- **和风天气 API** 是唯一数据源
- 每日自动抓取，存储到 `prediction_records` 表
- 当前使用 `create_or_skip` 方法（遇到冲突跳过）
- **需要修改**：改为 `upsert` 方法（遇到冲突覆盖）
- **代码位置：** `backend/app/repositories/prediction_repo.py` 第96-105行

## 需求分析

### 核心需求

1. **记录数据来源**：每条记录需要标识来自哪个数据源
2. **处理数据冲突**：不同数据源对同一"城市+目标日期+预报日期"的数据冲突
3. **最小化改动**：现有和风 API 抓取逻辑不变，前端不变

### 数据源类型

- `qweather_api` - 和风天气 API（默认、主要数据源）
- 未来可能的其他数据源（如 `source2_api`、`manual_input` 等）

## 方案对比

### 方案 A：INSERT OR REPLACE（✅ 推荐）

**设计思路：**
- 添加 `data_source VARCHAR` 字段
- 保持唯一约束不变：`(city_id, target_date, prediction_date)`
- 第二数据源使用 `INSERT OR REPLACE` 语句

**优点：**
- ✅ 实施简单，风险最小
- ✅ 不需要修改现有抓取代码
- ✅ SQLite 原生支持，性能好
- ✅ 后插入的数据覆盖先前的数据（符合预期）

**缺点：**
- ⚠️ 会完全覆盖先前数据
- ⚠️ 无法追溯数据来源变化历史

**适用场景：**
- 以和风 API 为主，其他数据源为补充
- 后插入的数据优先级更高

---

### 方案 B：修改唯一约束，包含 data_source

**设计思路：**
- 修改唯一约束为 `(city_id, target_date, prediction_date, data_source)`
- 允许同一"城市+目标日期+预报日期"有多个数据源的记录

**优点：**
- ✅ 保留多个数据源的记录
- ✅ 可追溯、可对比不同数据源

**缺点：**
- ❌ 需要删除重建约束（风险高）
- ❌ 后续查询需要指定 `data_source`
- ❌ 前端需要修改以支持多数据源展示

**适用场景：**
- 需要对比不同数据源的预测准确性
- 需要保留完整历史

---

### 方案 C：添加 insert_time 字段区分

**设计思路：**
- 添加 `insert_time` 字段记录插入时间
- 修改唯一约束或使用软删除逻辑

**优点：**
- ✅ 保留历史记录
- ✅ 可追溯

**缺点：**
- ❌ 增加复杂度
- ❌ 需要修改唯一约束
- ❌ 查询逻辑变复杂

**适用场景：**
- 需要完整的插入历史审计

---

## 最终方案：方案 A

### 决策理由

1. **最小成本**：仅添加字段，无需修改约束和代码
2. **符合需求**：以和风 API 为主，其他数据源补充，覆盖即可
3. **风险可控**：数据库变更简单，可快速回滚
4. **扩展性好**：未来可根据需求调整

### 多数据源运行时序分析

**简化方案：两个数据源都使用 INSERT OR REPLACE（或 upsert），后插入的覆盖先插入的。**

和风 API 抓取逻辑需要修改：将 `create_or_skip` 改为 `upsert`（类似 `weather_repo.upsert` 的实现）。

#### 统一行为

- **和风 API**：遇到唯一约束冲突 → **覆盖**
- **第二数据源**：遇到唯一约束冲突 → **覆盖**

#### 运行时序

```
T1: 数据源 A 运行 → 插入数据
T2: 数据源 B 运行 → 覆盖数据
T3: 数据源 A 再次运行 → 覆盖数据（更新）

结果：始终保留最新插入的数据 ✅ 简单统一
```

**优点：**
- 逻辑简单，无优先级判断
- 和风 API 同一天多次运行，后面的覆盖前面的 ✅
- 第二数据源手动插入也能覆盖现有数据 ✅

### 实施步骤

#### 1. 备份数据库

```bash
# 创建备份目录
mkdir -p backups/full/$(date +%Y%m%d)

# 备份数据库
cp data/weather.db backups/full/$(date +%Y%m%d)/weather_$(date +%Y%m%d_%H%M%S).db
```

#### 2. 添加字段

```sql
-- 添加 data_source 字段，默认值为 'qweather_api'
-- 现有的 380 条记录会自动填充默认值，无需额外 UPDATE
ALTER TABLE prediction_records
ADD COLUMN data_source VARCHAR DEFAULT 'qweather_api';
```

#### 3. 第二数据源插入方式

第二数据源数据将通过 **手动 SQL INSERT** 方式插入（adhoc），不通过程序：

```sql
-- 使用 INSERT OR REPLACE 覆盖现有数据
INSERT OR REPLACE INTO prediction_records
(city_id, target_date, prediction_date, temp_max, temp_min, temp_avg,
 text_day, text_night, icon_day, icon_night,
 wind_dir_day, wind_dir_night, wind_scale_day, wind_scale_night,
 wind_speed_day, wind_speed_night, humidity, precip, pressure,
 vis, cloud, uv_index, sunrise, sunset, moonrise, moonset,
 moon_phase, moon_phase_icon, weather_json, data_source)
VALUES
(1, '2026-04-10', '2026-04-09', 25.0, 15.0, 20.0,
 '晴', '晴', '100', '100',
 '北', '北', '3-4', '3-4',
 15.0, 10.0, 45.0, 0.0, 1015.0,
 10.0, 20, 5, '06:00', '18:30', '07:00', '19:00',
 'WAXING_GIBBOUS', '801', '{}', 'source2_api');
```

**注意：**
- 必须包含所有必要字段，否则未指定的字段会被设为 NULL
- `data_source` 字段标识数据来源（如 `source2_api`、`manual_input` 等）
- 插入后会覆盖相同 `(city_id, target_date, prediction_date)` 的现有数据

### 注意事项

1. **统一行为**：两个数据源都使用 INSERT OR REPLACE（upsert），后插入的覆盖先插入的
2. **字段完整性**：`INSERT OR REPLACE` 必须包含所有必要字段，否则未指定的字段会被设为 NULL
3. **主键处理**：如果指定了 `id` 字段，会保持原 id；如果不指定，会生成新 id
4. **查询过滤**：可通过 `WHERE data_source = 'qweather_api'` 过滤特定来源的数据

### 后端代码修改

#### 1. 修改 prediction_repo.py

在 `PredictionRepository` 类中添加 `upsert` 方法：

```python
def upsert(self, record: PredictionRecord) -> PredictionRecord:
    """创建或更新预测记录（INSERT OR REPLACE）"""
    existing = self.get_by_city_and_dates(
        record.city_id,
        record.target_date,
        record.prediction_date
    )
    if existing:
        # 更新现有记录（覆盖所有字段）
        existing.weather_json = record.weather_json
        existing.temp_max = record.temp_max
        existing.temp_min = record.temp_min
        existing.temp_avg = record.temp_avg
        existing.text_day = record.text_day
        existing.text_night = record.text_night
        existing.icon_day = record.icon_day
        existing.icon_night = record.icon_night
        existing.wind_dir_day = record.wind_dir_day
        existing.wind_dir_night = record.wind_dir_night
        existing.wind_scale_day = record.wind_scale_day
        existing.wind_scale_night = record.wind_scale_night
        existing.wind_speed_day = record.wind_speed_day
        existing.wind_speed_night = record.wind_speed_night
        existing.humidity = record.humidity
        existing.precip = record.precip
        existing.pressure = record.pressure
        existing.vis = record.vis
        existing.cloud = record.cloud
        existing.uv_index = record.uv_index
        existing.sunrise = record.sunrise
        existing.sunset = record.sunset
        existing.moonrise = record.moonrise
        existing.moonset = record.moonset
        existing.moon_phase = record.moon_phase
        existing.moon_phase_icon = record.moon_phase_icon
        existing.data_source = record.data_source  # 新字段
        self.db.commit()
        self.db.refresh(existing)
        return existing
    else:
        return self.create(record)
```

#### 2. 修改 fetch_service.py

在 `_fetch_single` 方法中（第162行），将：

```python
self.prediction_repo.create_or_skip(prediction)
```

改为：

```python
self.prediction_repo.upsert(prediction)
```

#### 3. 添加 data_source 默认值

在创建 `PredictionRecord` 时，添加 `data_source` 字段（第156-161行）：

```python
prediction = PredictionRecord(
    city_id=city.id,
    target_date=target_date,
    prediction_date=fetch_date,
    data_source='qweather_api',  # 新增字段
    **parsed_data
)
```

### 影响范围

#### 需要修改的部分

- ✅ **数据库**：添加 `data_source` 字段（ALTER TABLE）
- ✅ **后端代码**：修改 `prediction_repo.py`，添加 `upsert` 方法
- ✅ **后端代码**：修改 `fetch_service.py`，将 `create_or_skip` 改为 `upsert`
- ✅ **第二数据源程序**：新建独立脚本（或手动 SQL）

#### 不需要修改的部分

- ❌ **后端代码**：现有和风 API 抓取逻辑不变
- ❌ **前端代码**：不需要改动
- ❌ **API 接口**：不需要改动
- ❌ **数据库约束**：不需要修改唯一约束

## 数据来源标识规范

### 命名约定

| 数据源 | data_source 值 | 说明 |
|--------|----------------|------|
| 和风天气 API | `qweather_api` | 默认主数据源，3天预报 |
| weather.com.cn | `weathercom` | 中国天气网爬虫，40天预报 |
| 手动录入 | `manual_input` | 人工录入数据 |

### 查询示例

```sql
-- 查询所有来自和风 API 的记录
SELECT * FROM prediction_records
WHERE data_source = 'qweather_api';

-- 查询所有数据源类型
SELECT DISTINCT data_source FROM prediction_records;

-- 统计各数据源记录数
SELECT data_source, COUNT(*)
FROM prediction_records
GROUP BY data_source;
```

## 验收标准

### ⚠️ 安全提醒：测试时万万不能删除任何数据！！！

**所有测试操作必须：**
- 先备份数据库
- 使用 `INSERT OR REPLACE`（覆盖），不是 `DELETE` + `INSERT`
- 测试后验证数据完整性

- [ ] 数据库已备份
- [ ] `data_source` 字段成功添加，默认值为 `qweather_api`
- [ ] `prediction_repo.py` 已添加 `upsert` 方法
- [ ] `fetch_service.py` 已修改，使用 `upsert` 替代 `create_or_skip`
- [ ] 和风 API 抓取功能正常，多次运行可覆盖数据
- [ ] `INSERT OR REPLACE` SQL 测试通过，可正常覆盖数据
- [ ] 测试完成后数据完整，无数据丢失
- [ ] 设计文档已归档

## 回滚方案

如果出现问题，执行以下步骤回滚：

```bash
# 1. 恢复备份数据库
cp backups/full/$(date +%Y%m%d)/weather_YYYYMMDD_HHMMSS.db data/weather.db

# 2. 或者删除字段（SQLite 不支持 DROP COLUMN，需要重建表）
# 更安全的方式是恢复备份
```

## 后续优化建议

1. **数据源优先级**：如果需要区分主次数据源，可在应用层实现优先级逻辑
2. **数据质量监控**：记录各数据源的准确率，用于后续优化
3. **审计日志**：如需记录数据变更历史，可添加 `updated_at` 字段或审计表

---

**文档历史**
- 2026-04-09：初始版本，方案 A 设计完成
- 2026-04-09：更新方案，简化为统一使用 INSERT OR REPLACE，需要修改后端代码