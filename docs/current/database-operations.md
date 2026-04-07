# 数据库操作手册

## 数据库信息

- **数据库类型**: SQLite
- **数据库文件**: `backend/data/weather.db`
- **连接命令**: `sqlite3 backend/data/weather.db`

---

## 表结构

### 1. cities 表（城市信息）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| name | TEXT | 城市名称 |
| province | TEXT | 所属省份 |
| qweather_id | TEXT | 和风天气城市ID（唯一） |
| latitude | REAL | 纬度 |
| longitude | REAL | 经度 |
| is_capital | BOOLEAN | 是否省会 |
| created_at | TIMESTAMP | 创建时间 |

### 2. weather_records 表（天气记录）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| city_id | INTEGER | 城市ID（外键） |
| record_date | DATE | 记录日期 |
| weather_json | JSON | 原始天气数据 |
| temp_max | REAL | 最高温度 |
| temp_min | REAL | 最低温度 |
| temp_avg | REAL | 平均温度 |
| humidity_avg | REAL | 平均湿度 |
| weather_text | TEXT | 天气现象文字 |
| weather_icon | TEXT | 天气图标代码 |
| created_at | TIMESTAMP | 创建时间 |

### 3. fetch_logs 表（采集日志）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| city_id | INTEGER | 城市ID（可为空） |
| fetch_date | TIMESTAMP | 采集时间 |
| status | TEXT | 状态（success/failed/partial） |
| records_count | INTEGER | 成功记录数 |
| error_message | TEXT | 错误信息 |
| duration_ms | INTEGER | 耗时（毫秒） |
| created_at | TIMESTAMP | 创建时间 |

---

## 查询操作

### 连接数据库

```bash
sqlite3 backend/data/weather.db
```

进入 SQLite 命令行后，提示符变为 `sqlite>`。

---

## cities 表操作

### 查询所有城市

```sql
SELECT * FROM cities;
```

### 查询城市数量

```sql
SELECT COUNT(*) FROM cities;
```

### 按省份查询城市

```sql
SELECT * FROM cities WHERE province = '广东';
```

### 查询省会城市

```sql
SELECT * FROM cities WHERE is_capital = 1;
```

### 按名称搜索城市

```sql
SELECT * FROM cities WHERE name LIKE '%京%';
```

### 查询城市详情（含天气记录数）

```sql
SELECT 
    c.id,
    c.name,
    c.province,
    COUNT(w.id) as record_count
FROM cities c
LEFT JOIN weather_records w ON c.id = w.city_id
GROUP BY c.id
ORDER BY record_count DESC;
```

### 插入新城市

```sql
INSERT INTO cities (name, province, qweather_id, latitude, longitude, is_capital)
VALUES ('苏州', '江苏', '101190401', 31.2989, 120.5853, 0);
```

### 更新城市信息

```sql
UPDATE cities SET latitude = 31.3000 WHERE id = 1;
```

### 删除城市（会级联删除相关天气记录）

```sql
DELETE FROM cities WHERE id = 32;
```

---

## weather_records 表操作

### 查询所有天气记录

```sql
SELECT * FROM weather_records;
```

### 查询天气记录数量

```sql
SELECT COUNT(*) FROM weather_records;
```

### 查询指定城市的天气记录

```sql
SELECT * FROM weather_records WHERE city_id = 1;
```

### 查询指定日期范围的天气

```sql
SELECT * FROM weather_records 
WHERE record_date BETWEEN '2026-04-01' AND '2026-04-06';
```

### 查询城市天气详情（关联城市名）

```sql
SELECT 
    c.name,
    c.province,
    w.record_date,
    w.temp_max,
    w.temp_min,
    w.temp_avg,
    w.humidity_avg,
    w.weather_text,
    w.weather_icon
FROM weather_records w
JOIN cities c ON w.city_id = c.id
ORDER BY w.record_date DESC;
```

### 查询今日天气（所有城市）

```sql
SELECT 
    c.name,
    w.temp_max,
    w.temp_min,
    w.weather_text
FROM weather_records w
JOIN cities c ON w.city_id = c.id
WHERE w.record_date = date('now');
```

### 查询最高温度 TOP 10

```sql
SELECT 
    c.name,
    w.record_date,
    w.temp_max,
    w.weather_text
FROM weather_records w
JOIN cities c ON w.city_id = c.id
ORDER BY w.temp_max DESC
LIMIT 10;
```

### 查询最低温度 TOP 10

```sql
SELECT 
    c.name,
    w.record_date,
    w.temp_min,
    w.weather_text
FROM weather_records w
JOIN cities c ON w.city_id = c.id
ORDER BY w.temp_min ASC
LIMIT 10;
```

### 按天气现象统计

```sql
SELECT 
    weather_text,
    COUNT(*) as count
FROM weather_records
GROUP BY weather_text
ORDER BY count DESC;
```

### 查询某城市的天气趋势（最近 N 天）

```sql
SELECT 
    record_date,
    temp_max,
    temp_min,
    temp_avg,
    weather_text
FROM weather_records
WHERE city_id = 1
ORDER BY record_date DESC
LIMIT 7;
```

### 删除指定日期之前的记录

```sql
DELETE FROM weather_records WHERE record_date < '2026-01-01';
```

### 删除指定城市的所有记录

```sql
DELETE FROM weather_records WHERE city_id = 1;
```

### 查看原始 JSON 数据

```sql
SELECT 
    c.name,
    w.record_date,
    w.weather_json
FROM weather_records w
JOIN cities c ON w.city_id = c.id
LIMIT 1;
```

---

## fetch_logs 表操作

### 查询所有采集日志

```sql
SELECT * FROM fetch_logs ORDER BY created_at DESC;
```

### 查询最近 10 条采集日志

```sql
SELECT 
    id,
    fetch_date,
    status,
    records_count,
    duration_ms
FROM fetch_logs
ORDER BY created_at DESC
LIMIT 10;
```

### 查询失败的采集记录

```sql
SELECT * FROM fetch_logs WHERE status != 'success';
```

### 按日期统计采集成功率

```sql
SELECT 
    date(fetch_date) as date,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success,
    SUM(CASE WHEN status != 'success' THEN 1 ELSE 0 END) as failed,
    ROUND(
        SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 
        2
    ) as success_rate
FROM fetch_logs
GROUP BY date(fetch_date)
ORDER BY date DESC;
```

### 查询平均采集耗时

```sql
SELECT 
    AVG(duration_ms) as avg_duration_ms,
    MIN(duration_ms) as min_duration_ms,
    MAX(duration_ms) as max_duration_ms
FROM fetch_logs;
```

### 删除 30 天前的日志

```sql
DELETE FROM fetch_logs 
WHERE created_at < datetime('now', '-30 days');
```

---

## 统计查询

### 各城市数据完整性统计

```sql
SELECT 
    c.name,
    c.province,
    COUNT(w.id) as record_count,
    MIN(w.record_date) as first_record,
    MAX(w.record_date) as last_record
FROM cities c
LEFT JOIN weather_records w ON c.id = w.city_id
GROUP BY c.id
ORDER BY record_count DESC;
```

### 每日采集记录数统计

```sql
SELECT 
    record_date,
    COUNT(*) as city_count
FROM weather_records
GROUP BY record_date
ORDER BY record_date DESC;
```

### 平均温度统计（按省份）

```sql
SELECT 
    c.province,
    AVG(w.temp_avg) as avg_temp,
    COUNT(*) as record_count
FROM weather_records w
JOIN cities c ON w.city_id = c.id
GROUP BY c.province
ORDER BY avg_temp DESC;
```

### 数据库大小统计

```sql
SELECT 
    (SELECT COUNT(*) FROM cities) as cities_count,
    (SELECT COUNT(*) FROM weather_records) as records_count,
    (SELECT COUNT(*) FROM fetch_logs) as logs_count;
```

---

## 维护操作

### 清空所有天气记录

```sql
DELETE FROM weather_records;
```

### 重置自增 ID

```sql
-- 清空表后重置
DELETE FROM sqlite_sequence WHERE name = 'weather_records';
```

### 优化数据库

```sql
VACUUM;
```

### 检查数据库完整性

```sql
PRAGMA integrity_check;
```

### 查看表结构

```sql
.schema cities
.schema weather_records
.schema fetch_logs
```

### 查看所有索引

```sql
.indexes
```

### 导出数据为 SQL

```bash
# 在命令行执行
sqlite3 backend/data/weather.db .dump > backup.sql
```

### 从 SQL 导入

```bash
# 在命令行执行
sqlite3 backend/data/weather.db < backup.sql
```

### 导出查询结果为 CSV

```sql
-- 在 sqlite 命令行中
.headers on
.mode csv
.output weather_export.csv
SELECT c.name, w.record_date, w.temp_max, w.temp_min, w.weather_text
FROM weather_records w
JOIN cities c ON w.city_id = c.id;
.output stdout
```

---

## 常用命令行操作

### 进入数据库

```bash
sqlite3 backend/data/weather.db
```

### 单行执行 SQL

```bash
sqlite3 backend/data/weather.db "SELECT COUNT(*) FROM cities;"
```

### 查看所有表

```bash
sqlite3 backend/data/weather.db ".tables"
```

### 查看数据库文件大小

```bash
ls -lh backend/data/weather.db
```

### 备份数据库

```bash
# 方式一：复制文件
cp backend/data/weather.db backups/weather_$(date +%Y%m%d).db

# 方式二：SQLite 备份
sqlite3 backend/data/weather.db ".backup 'backups/weather.db'"
```

### 恢复数据库

```bash
# 停止服务后
cp backups/weather_20260406.db backend/data/weather.db
```

---

## 退出 SQLite

```sql
.exit
-- 或
.quit
```