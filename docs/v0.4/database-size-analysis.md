# 数据库体积分析报告

> 分析时间：2026-04-11
> 分析目标：`data/weather.db` 存储体积增长原因

---

## 核心结论

JSON 字段占用了 85% 的数据库空间（~36 MB / 42 MB），是体积增长的主因。

| 存储组成 | 估算大小 | 占比 |
|----------|----------|------|
| `weather_json` 字段 | ~36 MB | **85%** |
| 索引 + overhead | ~6 MB | 14% |
| 标量数据字段 | ~1.4 MB | 3% |
| **总计** | **~42 MB** | 100% |

---

## 数据来源分布

| 表 | 数据来源 | 记录数 | 平均 JSON 大小 |
|----|----------|--------|----------------|
| weather_records | qweather_api | 1,485 条 | 8.4 KB/条 |
| prediction_records | weathercom | 2,574 条 | **9.3 KB/条** |
| prediction_records | qweather_api | 584 条 | 1.9 KB/条 |

---

## 备份体积增长趋势

| 日期 | 备份大小 | 说明 |
|------|----------|------|
| 04-06 | 509 KB | 基线 |
| 04-08 | 2.0 KB | 增量 |
| 04-09 | 1.8 MB | +2 天采集 |
| 04-10 | **27 MB** | weathercom 40天预报开始入库 |
| 04-11 | **39.3 MB** | 数据持续累积 |

**关键节点**：4月10日起，`prediction_records` 开始大量写入 weathercom 的 40 天预报数据。

估算每天新增：33 城市 × 9.3 KB ≈ **300 KB / 天**

---

## daily 数组结构分析

### 40 天预报 JSON 结构

每条记录存储完整的 API 原始返回：

```json
{
  "code": "200",
  "updateTime": "2026-04-11 10:00:00",
  "fxLink": "https://...",
  "daily": [
    {
      "fxDate": "2026-04-11",
      "tempMax": "7",
      "tempMin": "-1",
      "tempAvg": 3.0,
      "textDay": "阴转多云",
      "textNight": "阴转多云",
      "iconDay": "104",
      "iconNight": "104",
      "windDirDay": "北风",
      "windScaleDay": "3-4级",
      "wind": "西北风3-4级转微风",
      "_raw_cla": "d15"
    },
    // ... 共 40 项
  ],
  "refer": {
    "sources": ["weather.com.cn"],
    "license": ["commercial"]
  }
}
```

### daily 数组长度分布

| daily 长度 | weather_records | prediction_records | 说明 |
|------------|-----------------|-------------------|------|
| 3 天 | 264 条 | 489 条 | qweather_api 3天预报 |
| 7 天 | — | 132 条 | qweather_api 7天预报 |
| 40 天 | — | 2,442 条 | weathercom 40天预报 |

### d15 vs d40 数据差异

| 字段 | d15 (8-15天) | d40 (16-40天) |
|------|-------------|---------------|
| fxDate | ✅ 有 | ✅ 有 |
| tempMax | ✅ 有 | ✅ 有 |
| tempMin | ✅ 有 | ✅ 有 |
| textDay | ✅ 有 | ❌ null |
| wind | ✅ 有 | ❌ null |

**问题**：d40 天数据大量 null 字段，但仍占用 JSON 字符空间。

---

## 体积浪费原因

### 1. 冗余元数据
每次采集都存储完整 JSON，包括：
- `code`, `updateTime`, `fxLink`（每条必有的 API 元数据）
- `refer.sources`, `refer.license`（来源许可信息，全表重复）
- `_raw_cla`（内部标记，不应持久化）

### 2. null 字段膨胀
d40 天数据中 `textDay`, `wind` 等字段全部为 `null`，但 JSON 序列化时仍占字符。

### 3. 原始 API 返回直接存储
未对数据进行清洗和精简，直接存储 API 原始响应。

---

## 优化建议

### 方案一：精简 JSON 字段（推荐）

只存储 `daily` 数组中的必要字段：

```json
{
  "daily": [
    {"fxDate": "2026-04-11", "tempMax": 7, "tempMin": -1, "tempAvg": 3.0,
     "textDay": "阴转多云", "wind": "西北风3-4级转微风"},
    // ... 去掉 code, updateTime, fxLink, refer, _raw_cla
  ]
}
```

**预估效果**：JSON 体积减少 **60-70%**

### 方案二：SQLite 原生压缩

启用 `zstd` 压缩扩展（SQLite 3.32+）：

```sql
CREATE TABLE weather_records (
  ...
  weather_json TEXT COMPRESSED
);
```

**预估效果**：压缩后体积减少 **70-80%**

### 方案三：归档旧数据

将 30 天前的历史数据移至归档表：

```sql
CREATE TABLE weather_records_archive AS SELECT * FROM weather_records
  WHERE date(fetch_date) < date('now', '-30 days');
DELETE FROM weather_records WHERE date(fetch_date) < date('now', '-30 days');
```

### 方案四：增量备份

改为导出 SQLite 二进制格式，而非全量 SQL 文本：

```bash
sqlite3 weather.db ".dump" | gzip > backup.sql.gz
```

**预估效果**：备份文件体积减少 **50%+**

---

## 总结

当前数据库体积增长主要来自：
1. **weathercom 40天预报**大量入库（每条 9.3 KB）
2. **原始 API JSON 直接存储**，包含大量冗余元数据

建议优先实施**方案一（精简 JSON）**，可显著减少存储体积，同时保持数据完整性。
