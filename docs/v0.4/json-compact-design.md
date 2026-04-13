# JSON 字段精简方案设计文档

> 创建时间：2026-04-11
> 目标：减少数据库体积 60-70%

---

## 1. 问题定位

### 1.1 数据流向

```
weathercom.py            fetch_service.py          database
get_weather_40d()  ───▶  _parse_weather_data()  ───▶  weather_json字段
     │                        │                        │
     ▼                        ▼                        ▼
返回完整响应            直接存储 response         36MB / 42MB
(包含冗余元数据)         (未清洗)                   (85%)
```

### 1.2 当前存储内容

**weathercom 40天预报完整响应：**

```json
{
  "code": "200",                    // 冗余：API状态码
  "_city_id": "101010100",          // 冗余：已有city_id字段
  "_fetched_at": "2026-04-11",      // 冗余：已有prediction_date字段
  "daily": [
    {
      "fxDate": "2026-04-11",
      "tempMax": "7",
      "tempMin": "-1",
      "tempAvg": 3.0,
      "textDay": "阴转多云",
      "textNight": "阴转多云",       // 冗余：与textDay相同
      "iconDay": "104",
      "iconNight": "104",           // 冗余：与iconDay相同
      "windDirDay": "北风",
      "windScaleDay": "3-4级",
      "wind": "西北风3-4级转微风",   // 冗余：windDirDay+windScaleDay已覆盖
      "_raw_cla": "d15"             // 冗余：内部标记，不应持久化
    },
    // d40 天数据还有大量 null 字段
    {
      "fxDate": "2026-04-26",
      "tempMax": "12",
      "tempMin": "5",
      "tempAvg": 8.5,
      "textDay": null,              // null：d40不提供天气描述
      "textNight": null,
      "iconDay": null,
      "iconNight": null,
      "windDirDay": null,
      "windScaleDay": null,
      "wind": null,
      "_raw_cla": "d40"
    }
  ]
}
```

**qweather 3天预报完整响应：**

```json
{
  "code": "200",
  "updateTime": "2026-04-11T10:00+0800",
  "fxLink": "https://...",
  "daily": [...],
  "refer": {
    "sources": ["QWeather"],
    "license": ["commercial"]
  }
}
```

### 1.3 体积浪费分析

| 冗余类型 | 来源 | 影响 |
|---------|------|------|
| 响应级元数据 | `code`, `_city_id`, `_fetched_at`, `updateTime`, `fxLink`, `refer` | 每条记录重复存储 |
| 内部标记 | `_raw_cla` (d15/d40) | 不应持久化到数据库 |
| null 字段 | d40 天的 `textDay`, `wind` 等 | JSON 序列化仍占字符 `"null"` |

> **注意**：以下字段虽有潜在冗余，但保留以支持未来扩展：
> - `textNight`/`iconNight`：weathercom 未来可能区分白天/晚上天气描述
> - `wind`：如 `"西北风3-4级转微风"` 比拆分字段更完整，包含风向转变情况

---

## 2. 精简方案

### 2.1 精简后的 JSON 结构

**weathercom 数据：**

```json
{
  "daily": [
    {
      "fxDate": "2026-04-11",
      "tempMax": 7,
      "tempMin": -1,
      "tempAvg": 3.0,
      "textDay": "阴转多云",
      "textNight": "阴转多云",    // 保留（未来可能区分）
      "iconDay": "104",
      "iconNight": "104",         // 保留（未来可能区分）
      "windDirDay": "北风",
      "windScaleDay": "3-4级",
      "wind": "西北风3-4级转微风"  // 保留（比拆分字段更完整）
    },
    // d40 数据去掉 null 字段
    {
      "fxDate": "2026-04-26",
      "tempMax": 12,
      "tempMin": 5,
      "tempAvg": 8.5
      // textDay=null, wind=null 等不写入
    }
  ]
}
```

**qweather 数据：**

```json
{
  "daily": [
    {
      "fxDate": "2026-04-11",
      "tempMax": 7,
      "tempMin": -1,
      "textDay": "晴",
      "textNight": "多云",
      "iconDay": "100",
      "iconNight": "101",
      "windDirDay": "北风",
      "windScaleDay": "3-4级",
      "humidity": 60,
      "precip": 0.0,
      "pressure": 1015,
      "uvIndex": 7
    }
  ]
}
```

### 2.2 精简规则

| 规则 | 说明 |
|-----|------|
| 移除响应级元数据 | `code`, `updateTime`, `fxLink`, `refer`, `_city_id`, `_fetched_at` |
| 移除内部标记 | `_raw_cla` |
| 移除 null 字段 | `textDay=null`, `wind=null` 等不写入 JSON |
| 保留扩展字段 | `textNight`, `iconNight`, `wind` 保留（见 1.3 说明） |
| 保留必要字段 | `daily` 数组 + 每天的核心气象数据 |

### 2.3 字段保留清单

**核心字段（必须保留）：**

| 字段 | 类型 | 用途 |
|-----|------|------|
| `daily` | array | 预报数据数组 |
| `fxDate` | string | 日期 |
| `tempMax` | number | 最高温度 |
| `tempMin` | number | 最低温度 |
| `tempAvg` | number | 平均温度 |

**可选字段（有值时保留）：**

| 字段 | 条件 | 来源 | 备注 |
|-----|------|------|------|
| `textDay` | 非空 | qweather/weathercom(d15) | |
| `textNight` | 非空 | qweather/weathercom | 保留以支持未来扩展 |
| `iconDay` | 非空 | qweather/weathercom | |
| `iconNight` | 非空 | qweather/weathercom | 保留以支持未来扩展 |
| `windDirDay` | 非空 | qweather/weathercom(d15) | |
| `windScaleDay` | 非空 | qweather/weathercom(d15) | |
| `wind` | 非空 | weathercom(d15) | 保留，含风向转变信息 |
| `humidity` | 非空 | qweather | |
| `precip` | 非空 | qweather | |
| `pressure` | 非空 | qweather | |
| `uvIndex` | 非空 | qweather | |

---

## 3. 实现方案

### 3.1 新增 JSON 清洗函数

**位置：** `backend/app/services/fetch_service.py`

```python
def _compact_weather_json(self, response: dict, source: str) -> dict:
    """
    精简 JSON 字段，去除冗余数据和 null 值
    
    Args:
        response: API 原始响应
        source: 数据来源 ("qweather_api" 或 "weathercom")
    
    Returns:
        精简后的 JSON，只保留 daily 数组的必要字段
    """
    daily_list = response.get("daily", [])
    
    compacted_daily = []
    for day in daily_list:
        compact_day = {
            "fxDate": day.get("fxDate"),
            "tempMax": self._safe_float(day.get("tempMax")),
            "tempMin": self._safe_float(day.get("tempMin")),
            "tempAvg": self._safe_float(day.get("tempAvg")),
        }
        
        # 可选字段（非空时保留）
        # 注意：textNight/iconNight/wind 即使可能与其他字段重复，也保留以支持扩展
        optional_fields = {
            "textDay": day.get("textDay"),
            "textNight": day.get("textNight"),
            "iconDay": day.get("iconDay"),
            "iconNight": day.get("iconNight"),
            "windDirDay": day.get("windDirDay"),
            "windScaleDay": day.get("windScaleDay"),
            "wind": day.get("wind"),  # 保留完整风况描述
            "humidity": self._safe_float(day.get("humidity")),
            "precip": self._safe_float(day.get("precip")),
            "pressure": self._safe_float(day.get("pressure")),
            "uvIndex": self._safe_int(day.get("uvIndex")),
        }
        
        for key, value in optional_fields.items():
            if value is not None and value != "":
                compact_day[key] = value
        
        compacted_daily.append(compact_day)
    
    return {"daily": compacted_daily}
```

### 3.2 修改 `_parse_weather_data` 方法

**当前代码（第 199-235 行）：**

```python
def _parse_weather_data(self, weather_data: dict, response: dict) -> dict:
    return {
        "weather_json": response,  # 直接存储原始响应
        ...
    }
```

**修改后：**

```python
def _parse_weather_data(self, weather_data: dict, response: dict) -> dict:
    # 精简 JSON 字段
    compacted_json = self._compact_weather_json(response, self.source)
    
    return {
        "weather_json": compacted_json,  # 存储精简后的 JSON
        ...
    }
```

### 3.3 兼容性分析

**读取方：**

| 模块 | 使用 weather_json | 影响 |
|-----|------------------|------|
| 前端 Vue 组件 | ❌ 不使用 | 无影响 |
| API 响应 | ❌ 不返回 | 无影响 |
| repository | ✅ 仅存储/更新 | 无影响（只传值） |
| 测试 | ✅ 验证存储 | 需更新测试数据 |

**结论：** 精简 JSON 不影响任何业务逻辑，因为现有系统：
1. 已提取核心字段到独立列（`temp_max`, `temp_min`, `text_day` 等）
2. `weather_json` 仅作为备份存储，未被查询或使用

---

## 4. 数据迁移方案

### 4.1 历史数据处理脚本

**位置：** `scripts/compact_json.py`

```python
"""
压缩现有数据库中的 JSON 字段

运行方式：
    python scripts/compact_json.py --table weather_records
    python scripts/compact_json.py --table prediction_records
"""
import sys
from pathlib import Path

# 添加 backend 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.database import SessionLocal
from app.models.weather import WeatherRecord
from app.models.prediction import PredictionRecord
from sqlalchemy import text


def compact_daily_json(daily_list: list) -> list:
    """压缩 daily 数组"""
    compacted = []
    for day in daily_list:
        compact_day = {
            "fxDate": day.get("fxDate"),
        }
        
        # 温度字段
        for temp_field in ["tempMax", "tempMin", "tempAvg"]:
            val = day.get(temp_field)
            if val is not None:
                try:
                    compact_day[temp_field] = float(val) if isinstance(val, str) else val
                except (TypeError, ValueError):
                    pass
        
        # 可选字段（非 null 且非空）
        # 注意：textNight/iconNight/wind 保留以支持扩展
        optional = ["textDay", "textNight", "iconDay", "iconNight",
                    "windDirDay", "windScaleDay", "wind",
                    "humidity", "precip", "pressure", "uvIndex"]
        
        for field in optional:
            val = day.get(field)
            if val is not None and val != "" and val != "null":
                compact_day[field] = val
        
        compacted.append(compact_day)
    
    return compacted


def process_table(table_name: str, batch_size: int = 1000):
    """处理指定表"""
    db = SessionLocal()
    
    try:
        if table_name == "weather_records":
            Model = WeatherRecord
        elif table_name == "prediction_records":
            Model = PredictionRecord
        else:
            raise ValueError(f"Unknown table: {table_name}")
        
        # 获取总数
        total = db.query(Model).count()
        print(f"Processing {table_name}: {total} records")
        
        processed = 0
        saved_bytes = 0
        
        # 分批处理
        for offset in range(0, total, batch_size):
            records = db.query(Model).offset(offset).limit(batch_size).all()
            
            for record in records:
                if not record.weather_json:
                    continue
                
                # 计算原始大小
                import json
                original_size = len(json.dumps(record.weather_json, ensure_ascii=False))
                
                # 压缩
                daily = record.weather_json.get("daily", [])
                if daily:
                    compacted = {"daily": compact_daily_json(daily)}
                    record.weather_json = compacted
                    
                    # 计算压缩后大小
                    new_size = len(json.dumps(compacted, ensure_ascii=False))
                    saved_bytes += original_size - new_size
            
            db.commit()
            processed += len(records)
            print(f"  Processed {processed}/{total} records")
        
        print(f"Done! Saved ~{saved_bytes / 1024 / 1024:.2f} MB")
    
    finally:
        db.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--table", choices=["weather_records", "prediction_records", "both"],
                        default="both", help="Table to process")
    parser.add_argument("--batch-size", type=int, default=1000)
    
    args = parser.parse_args()
    
    if args.table == "both":
        process_table("weather_records", args.batch_size)
        process_table("prediction_records", args.batch_size)
    else:
        process_table(args.table, args.batch_size)
```

### 4.2 迁移步骤

```bash
# 1. 备份数据库
sqlite3 data/weather.db ".dump" > data/weather_backup_$(date +%Y%m%d).sql

# 2. 运行压缩脚本
cd backend
python ../scripts/compact_json.py --table both

# 3. 验证数据完整性
sqlite3 data/weather.db "SELECT COUNT(*) FROM weather_records"
sqlite3 data/weather.db "SELECT COUNT(*) FROM prediction_records"

# 4. 检查 JSON 结构
sqlite3 data/weather.db "SELECT weather_json FROM prediction_records LIMIT 1"

# 5. 重新备份数据库（压缩版）
sqlite3 data/weather.db ".dump" | gzip > backups/weather_compact_$(date +%Y%m%d).sql.gz
```

---

## 5. 预估效果

### 5.1 体积对比

| 项目 | 当前 | 精简后 | 减少 |
|-----|------|-------|------|
| weathercom 单条 JSON | ~9.3 KB | ~4 KB | **55%** |
| qweather 单条 JSON | ~8.4 KB | ~3 KB | **65%** |
| 数据库总体积 | ~42 MB | ~16 MB | **62%** |
| 每日增量 | ~300 KB | ~120 KB | **60%** |

> 注：因保留 `textNight`、`iconNight`、`wind` 扩展字段，压缩率略低于原始方案（67% → 55-65%）。

### 5.2 精简示例

**原始 JSON（weathercom d15）：**

```json
{
  "code": "200",
  "_city_id": "101010100",
  "_fetched_at": "2026-04-11",
  "daily": [{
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
  }]
}
```

**精简后 JSON：**

```json
{
  "daily": [{
    "fxDate": "2026-04-11",
    "tempMax": 7,
    "tempMin": -1,
    "tempAvg": 3.0,
    "textDay": "阴转多云",
    "textNight": "阴转多云",
    "iconDay": "104",
    "iconNight": "104",
    "windDirDay": "北风",
    "windScaleDay": "3-4级",
    "wind": "西北风3-4级转微风"
  }]
}
```

---

## 6. 测试计划

### 6.1 单元测试

**测试文件：** `backend/tests/test_json_compact.py`

```python
import pytest
from app.services.fetch_service import FetchService


def test_compact_weathercom_json():
    """测试 weathercom JSON 精简"""
    service = FetchService(None, source="weathercom")
    
    raw_response = {
        "code": "200",
        "_city_id": "101010100",
        "_fetched_at": "2026-04-11",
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
            {
                "fxDate": "2026-04-26",
                "tempMax": "12",
                "tempMin": "5",
                "tempAvg": 8.5,
                "textDay": None,
                "wind": None,
                "_raw_cla": "d40"
            }
        ]
    }
    
    compacted = service._compact_weather_json(raw_response, "weathercom")
    
    # 验证响应级元数据已移除
    assert "code" not in compacted
    assert "_city_id" not in compacted
    assert "_fetched_at" not in compacted
    
    # 验证 daily 数组精简
    assert len(compacted["daily"]) == 2
    
    # 第一条：保留扩展字段
    day1 = compacted["daily"][0]
    assert day1["textDay"] == "阴转多云"
    assert day1["textNight"] == "阴转多云"  # 保留（未来可能区分）
    assert day1["iconNight"] == "104"       # 保留
    assert day1["wind"] == "西北风3-4级转微风"  # 保留完整风况
    assert "_raw_cla" not in day1
    
    # 第二条：null 字段已移除
    day2 = compacted["daily"][1]
    assert "textDay" not in day2  # null 已移除
    assert "wind" not in day2     # null 已移除
    assert "_raw_cla" not in day2


def test_compact_qweather_json():
    """测试 qweather JSON 精简"""
    service = FetchService(None, source="qweather_api")
    
    raw_response = {
        "code": "200",
        "updateTime": "2026-04-11T10:00+0800",
        "fxLink": "https://example.com",
        "daily": [{
            "fxDate": "2026-04-11",
            "tempMax": "7",
            "tempMin": "-1",
            "textDay": "晴",
            "textNight": "多云",
            "iconDay": "100",
            "iconNight": "101",
            "humidity": "60",
            "uvIndex": "7"
        }],
        "refer": {
            "sources": ["QWeather"],
            "license": ["commercial"]
        }
    }
    
    compacted = service._compact_weather_json(raw_response, "qweather_api")
    
    # 验证元数据已移除
    assert "code" not in compacted
    assert "updateTime" not in compacted
    assert "fxLink" not in compacted
    assert "refer" not in compacted
    
    # 验证可选字段保留
    day = compacted["daily"][0]
    assert day["textDay"] == "晴"
    assert day["textNight"] == "多云"
    assert day["iconDay"] == "100"
    assert day["iconNight"] == "101"
    assert day["humidity"] == 60.0
    assert day["uvIndex"] == 7
```

### 6.2 集成测试

```bash
# 运行单元测试
pytest backend/tests/test_json_compact.py -v

# 手动采集验证
curl -X POST "http://localhost:8000/api/admin/fetch?source=weathercom&city_id=1"

# 检查存储的 JSON
sqlite3 data/weather.db "SELECT weather_json FROM prediction_records WHERE data_source='weathercom' LIMIT 1"
```

---

## 7. 风险评估

### 7.1 低风险

| 风险 | 评估 | 缓解措施 |
|-----|------|---------|
| 破坏现有功能 | 低 | weather_json 未被业务代码读取 |
| 数据丢失 | 低 | 核心字段已提取到独立列 |
| 迁移失败 | 低 | 先备份，分批处理 |

### 7.2 需关注

| 关注点 | 说明 | 建议 |
|-------|------|------|
| 未来可能需要完整 JSON | 若需调试 API | 可在日志中保留原始响应 |
| 新数据源接入 | 不同数据源结构不同 | 清洗函数需适配 |

---

## 8. 实施计划

### 8.1 第一阶段：代码修改

| 步骤 | 文件 | 改动 |
|-----|------|------|
| 1 | `fetch_service.py` | 新增 `_compact_weather_json()` 方法 |
| 2 | `fetch_service.py` | 修改 `_parse_weather_data()` 调用清洗函数 |
| 3 | `test_json_compact.py` | 新增单元测试 |

### 8.2 第二阶段：数据迁移

| 步骤 | 操作 |
|-----|------|
| 1 | 备份当前数据库 |
| 2 | 运行 `compact_json.py` 脚本 |
| 3 | 验证数据完整性 |
| 4 | 重新备份数据库 |

### 8.3 时间预估

| 阶段 | 工作量 |
|-----|-------|
| 代码修改 + 测试 | 1-2 小时 |
| 数据迁移 | 10-30 分钟（取决于数据量） |

---

## 9. 附录

### 9.1 相关文件

| 文件 | 作用 |
|-----|------|
| `backend/app/services/fetch_service.py` | 数据采集服务（需修改） |
| `backend/app/external/weathercom.py` | weathercom 客户端 |
| `backend/app/external/qweather.py` | qweather 客户端 |
| `backend/app/models/weather.py` | WeatherRecord 模型 |
| `backend/app/models/prediction.py` | PredictionRecord 模型 |
| `scripts/compact_json.py` | 数据迁移脚本（新建） |

### 9.2 数据库体积分析原文

详见：`docs/数据库体积分析.md`