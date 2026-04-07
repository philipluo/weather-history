# v0.2 重构方案：三天数据采集与预测历史追踪

## 目标

1. **三天数据采集**：每次调用 API 获取今天、明天、后天三天的预测数据，全部存储
2. **预测历史追踪**：保留所有历史预测记录，用于验证预报准确性
3. **UI 风格统一**：使用 shadcn/ui 风格，简洁优雅的卡片式设计

---

## UI 设计规范

### 整体风格

采用 shadcn/ui 设计语言，特点：
- **CSS 变量驱动**：便于主题定制
- **卡片式布局**：清晰的视觉层次
- **圆角 + 微阴影**：现代感设计
- **响应式设计**：适配不同屏幕

### 颜色系统

```css
:root {
  --background: 0 0% 100%;
  --foreground: 222.2 84% 4.9%;
  --card: 0 0% 100%;
  --card-foreground: 222.2 84% 4.9%;
  --primary: 222.2 47.4% 11.2%;
  --primary-foreground: 210 40% 98%;
  --secondary: 210 40% 96.1%;
  --secondary-foreground: 222.2 47.4% 11.2%;
  --muted: 210 40% 96.1%;
  --muted-foreground: 215.4 16.3% 46.9%;
  --border: 214.3 31.8% 91.4%;
  --radius: 0.5rem;
}
```

### 组件样式

**Card 卡片**：
```css
.card {
  background-color: hsl(var(--card));
  border: 1px solid hsl(var(--border));
  border-radius: var(--radius);
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
}
```

**Button 按钮**：
```css
.btn-primary { background: hsl(var(--primary)); color: hsl(var(--primary-foreground)); }
.btn-ghost { background: transparent; }
.btn-ghost:hover { background: hsl(var(--accent)); }
```

**Badge 标签**：
```css
.badge { border-radius: 9999px; padding: 0.125rem 0.625rem; font-size: 0.75rem; }
.badge-primary { background: hsl(var(--primary)); color: hsl(var(--primary-foreground)); }
```

### 天气图标颜色

```css
.weather-sunny { color: #f59e0b; }  /* 晴 - 橙色 */
.weather-cloudy { color: #94a3b8; } /* 多云 - 灰色 */
.weather-rainy { color: #3b82f6; }  /* 雨 - 蓝色 */
```

### 温度颜色

```css
.temp-max { color: #ef4444; } /* 最高温 - 红色 */
.temp-min { color: #3b82f6; } /* 最低温 - 蓝色 */
```

### Mockup 参考

完整的城市详情页面 mockup 见：`docs/mockups/city-detail-v0.2-mockup.html`

---

## 问题分析

当前系统只存储每次采集的"今天"数据（daily[0]），存在以下问题：

```
采集时间    API 返回           当前存储
4/5        4/5, 4/6, 4/7     → 4/5 (浪费 4/6, 4/7)
4/6        4/6, 4/7, 4/8     → 4/6 (覆盖之前的 4/6)
```

同一日期可能有多次预测（不同采集时间），当前 `uq_city_date` 约束会覆盖旧数据，丢失预测历史。

---

## 方案：分离预测表

采用**方案 C**：新建 `prediction_records` 表存储每次预测历史，`weather_records` 继续存储展示数据。

### 数据模型

#### 新增：prediction_records 表

存储每次预测的完整历史记录：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 主键 |
| city_id | INTEGER FK | 城市ID |
| target_date | DATE | 预测的目标日期 |
| prediction_date | DATE | 做出预测的日期（采集日期） |
| weather_json | JSON | 完整的 API 响应 |
| temp_max | FLOAT | 预测最高温度 |
| temp_min | FLOAT | 预测最低温度 |
| temp_avg | FLOAT | 平均温度 |
| humidity | FLOAT | 相对湿度(%) |
| precip | FLOAT | 降水量(mm) |
| pressure | FLOAT | 大气压强(mb) |
| vis | FLOAT | 能见度(km) |
| cloud | INTEGER | 云量(%) |
| uv_index | INTEGER | 紫外线指数 |
| text_day | STRING | 白天天气现象 |
| text_night | STRING | 夜间天气现象 |
| icon_day | STRING | 白天天气图标 |
| icon_night | STRING | 夜间天气图标 |
| wind_dir_day | STRING | 白天风向 |
| wind_dir_night | STRING | 夜间风向 |
| wind_scale_day | STRING | 白天风力等级 |
| wind_scale_night | STRING | 夜间风力等级 |
| wind_speed_day | FLOAT | 白天风速(km/h) |
| wind_speed_night | FLOAT | 夜间风速(km/h) |
| sunrise | STRING | 日出时间 |
| sunset | STRING | 日落时间 |
| moonrise | STRING | 月出时间 |
| moonset | STRING | 月落时间 |
| moon_phase | STRING | 月相名称 |
| moon_phase_icon | STRING | 月相图标 |
| created_at | DATETIME | 创建时间 |

**约束**：`UNIQUE(city_id, target_date, prediction_date)` — 同一城市、同一目标日期、同一采集时间只有一条记录

#### 修改：weather_records 表

新增字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| prediction_date | DATE | 数据来源的采集日期 |
| humidity | FLOAT | 相对湿度(%) |
| precip | FLOAT | 降水量(mm) |
| pressure | FLOAT | 大气压强(mb) |
| vis | FLOAT | 能见度(km) |
| cloud | INTEGER | 云量(%) |
| uv_index | INTEGER | 紫外线指数 |
| text_night | STRING | 夜间天气现象 |
| icon_night | STRING | 夜间天气图标 |
| wind_dir_day | STRING | 白天风向 |
| wind_dir_night | STRING | 夜间风向 |
| wind_scale_day | STRING | 白天风力等级 |
| wind_scale_night | STRING | 夜间风力等级 |
| wind_speed_day | FLOAT | 白天风速(km/h) |
| wind_speed_night | FLOAT | 夜间风速(km/h) |
| sunrise | STRING | 日出时间 |
| sunset | STRING | 日落时间 |
| moonrise | STRING | 月出时间 |
| moonset | STRING | 月落时间 |
| moon_phase | STRING | 月相名称 |
| moon_phase_icon | STRING | 月相图标 |

保留 `UNIQUE(city_id, record_date)` 约束，始终存储最新数据。

**前端展示**：在天气卡片上显示采集日期提示，如：
```
4/6 的天气数据
右下角暗色提示："data collected by 4/4"
```

---

## 数据流

```
API 3天响应 (daily[0,1,2])
        ↓
    解析三天数据
        ↓
    ┌───────────────────────────────┐
    │ 存入 prediction_records (3条)  │  — 每次都新增，保留历史
    │ target_date = 采集日 + i       │
    │ prediction_date = 采集日       │
    └───────────────────────────────┘
        ↓
    ┌───────────────────────────────┐
    │ 更新 weather_records (3条)     │  — 覆盖更新，存储最新
    │ record_date = target_date      │
    │ prediction_date = 采集日       │
    └───────────────────────────────┘
```

---

## 实现步骤

### Step 1：数据模型

新增 `backend/app/models/prediction.py`：

```python
class PredictionRecord(Base):
    __tablename__ = "prediction_records"

    id = Column(Integer, primary_key=True)
    city_id = Column(Integer, ForeignKey("cities.id"), nullable=False)
    target_date = Column(Date, nullable=False)
    prediction_date = Column(Date, nullable=False)
    weather_json = Column(JSON)

    # 温度
    temp_max = Column(Float)
    temp_min = Column(Float)
    temp_avg = Column(Float)

    # 天气现象
    text_day = Column(String)
    text_night = Column(String)
    icon_day = Column(String)
    icon_night = Column(String)

    # 风
    wind_dir_day = Column(String)
    wind_dir_night = Column(String)
    wind_scale_day = Column(String)
    wind_scale_night = Column(String)
    wind_speed_day = Column(Float)
    wind_speed_night = Column(Float)

    # 其他气象数据
    humidity = Column(Float)
    precip = Column(Float)
    pressure = Column(Float)
    vis = Column(Float)
    cloud = Column(Integer)
    uv_index = Column(Integer)

    # 日月
    sunrise = Column(String)
    sunset = Column(String)
    moonrise = Column(String)
    moonset = Column(String)
    moon_phase = Column(String)
    moon_phase_icon = Column(String)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("city_id", "target_date", "prediction_date"),
        Index("idx_city_target", "city_id", "target_date"),
    )
```

修改 `backend/app/models/weather.py`：新增上述字段（同 prediction_records，去掉 weather_json）。

### Step 2：Repository

新增 `backend/app/repositories/prediction_repo.py`：

```python
class PredictionRepository:
    def create(self, prediction: PredictionRecord) -> PredictionRecord
    def get_by_city_and_date(self, city_id, target_date) -> List[PredictionRecord]
    def get_latest_for_date(self, city_id, target_date) -> PredictionRecord
```

### Step 3：采集逻辑

修改 `backend/app/services/fetch_service.py`：

```python
async def _fetch_single(self, city, fetch_date: date):
    response = await self.client.get_weather_3d(city.qweather_id)
    daily_list = response.get("daily", [])

    for i, weather_data in enumerate(daily_list):
        target_date = fetch_date + timedelta(days=i)

        # 存入 prediction_records
        prediction = PredictionRecord(
            city_id=city.id,
            target_date=target_date,
            prediction_date=fetch_date,
            weather_json=response,
            temp_max=float(weather_data.get("tempMax", 0)),
            temp_min=float(weather_data.get("tempMin", 0)),
            temp_avg=self._calc_avg_temp(...),
            humidity=float(weather_data.get("humidity", 0)),
            precip=float(weather_data.get("precip", 0)),
            pressure=float(weather_data.get("pressure", 0)),
            vis=float(weather_data.get("vis", 0)),
            cloud=int(weather_data.get("cloud", 0)),
            uv_index=int(weather_data.get("uvIndex", 0)),
            text_day=weather_data.get("textDay", ""),
            text_night=weather_data.get("textNight", ""),
            icon_day=weather_data.get("iconDay", ""),
            icon_night=weather_data.get("iconNight", ""),
            wind_dir_day=weather_data.get("windDirDay", ""),
            wind_dir_night=weather_data.get("windDirNight", ""),
            wind_scale_day=weather_data.get("windScaleDay", ""),
            wind_scale_night=weather_data.get("windScaleNight", ""),
            wind_speed_day=float(weather_data.get("windSpeedDay", 0)),
            wind_speed_night=float(weather_data.get("windSpeedNight", 0)),
            sunrise=weather_data.get("sunrise", ""),
            sunset=weather_data.get("sunset", ""),
            moonrise=weather_data.get("moonrise", ""),
            moonset=weather_data.get("moonset", ""),
            moon_phase=weather_data.get("moonPhase", ""),
            moon_phase_icon=weather_data.get("moonPhaseIcon", ""),
        )
        self.prediction_repo.create(prediction)

        # 更新 weather_records（同样字段）
        weather = WeatherRecord(
            city_id=city.id,
            record_date=target_date,
            prediction_date=fetch_date,
            # ... 同上所有字段
        )
        self.weather_repo.upsert(weather)
```

### Step 4：预测分析 API

新增 `backend/app/api/predictions.py`：

| API | 说明 |
|-----|------|
| `GET /api/predictions/{city_id}` | 获取某城市某日期的所有预测记录 |
| `GET /api/predictions/{city_id}/accuracy` | 预测准确度分析 |

**准确度分析返回**：

```json
{
  "avg_temp_max_error": 2.5,
  "avg_temp_min_error": 1.8,
  "avg_humidity_error": 5.0,
  "weather_match_rate": 0.85,
  "by_lead_days": {
    "1": {"avg_temp_error": 1.2, "match_rate": 0.95},
    "2": {"avg_temp_error": 2.5, "match_rate": 0.80},
    "3": {"avg_temp_error": 3.8, "match_rate": 0.65}
  },
  "details": [
    {
      "target_date": "2026-04-07",
      "prediction_date": "2026-04-05",
      "lead_days": 2,
      "predicted_temp_max": 25,
      "actual_temp_max": 23,
      "error": 2.0
    }
  ]
}
```

### Step 5：前端页面

#### 重构：城市详情页面 (CityDetail.vue)

将页面分为上下两部分：

**上半部分：天气卡片横向滚动展示**

```
┌────────────────────────────────────────────────────────────────┐
│  <  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐  >  │
│     │4/1  │ │4/2  │ │4/3  │ │4/4  │ │4/5  │ │4/6  │ │4/7  │ │4/8  │ │4/9  │ │4/10 │     │
│     │☁ 多 │ │☀ 晴 │ │🌧 雨│ │☀ 晴 │ │☀ 晴 │ │☀ 晴 │ │☁ 多 │ │☁ 多 │ │☀ 晴 │ │☀ 晴 │     │
│     │15°  │ │18°  │ │12°  │ │20°  │ │22°  │ │18°  │ │16°  │ │20°  │ │22°  │ │24°  │     │
│     │ 8°  │ │10°  │ │ 8°  │ │12°  │ │14°  │ │ 4°  │ │ 5°  │ │11°  │ │13°  │ │15°  │     │
│     └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘     │
│                                                                                        │
│  过去5天 ←───────────────────── 当前日期(4/6) ──────────────────────→ 未来(最多到有数据) │
└────────────────────────────────────────────────────────────────────────┘
```

- 默认展示 10 个天气卡片（过去 5 天 + 今天 + 未来最多 4 天）
- 左箭头 `<`：向前移动日期范围（每次移动 5 天）
- 右箭头 `>`：向后移动日期范围（每次移动 5 天）
- 卡片横向排列，可滚动查看
- 当前日期卡片高亮显示
- **Toggle 开关**：默认显示精简版，点击切换为详情版

**精简版卡片示例**：
```
┌──────────┐
│   4/6    │
│   [☀]    │
│    晴    │
│  18° 4°  │
│ collected│
│  by 4/4  │
└──────────┘
```

**详情版卡片示例**：
```
┌─────────────────────┐
│       4/6           │
│       [☀] 晴        │
│   18°C    4°C       │
│─────────────────────│
│ 湿度: 15%           │
│ 降水: 0.0mm         │
│ 气压: 1015mb        │
│ 能见度: 25km        │
│ 云量: 1%            │
│ UV指数: 7           │
│─────────────────────│
│ 北风 1-3级          │
│ 风速: 16km/h        │
│─────────────────────│
│ 日出: 05:52         │
│ 日落: 18:43         │
│ 月相: 亏凸月        │
│─────────────────────│
│ data collected by 4/4│
└─────────────────────┘
```

Toggle 开关控制所有卡片同时切换精简/详情版。

**下半部分：温度趋势折线图**

```
┌────────────────────────────────────────────────────────────────┐
│                      温度趋势                                   │
│  ───────────────────────────────────────────────────────────  │
│  30°C ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│        ╱─╲                                                     │
│  20°C ─│  ╲─╱─╲─╱─╲──────────────────────────────────────────│
│       ╱    ╲   ╲   ╲                                           │
│  10°C ─│     ╲───╲───╲───────────────────────────────────────│
│                                                                │
│        4/1  4/2  4/3  4/4  4/5  4/6  4/7  4/8  4/9  4/10      │
│        ────最高温度(红)────最低温度(蓝)────                     │
└────────────────────────────────────────────────────────────────┘
```

- 折线图展示当前卡片日期范围内的温度趋势
- 红线：最高温度
- 蓝线：最低温度
- 图表随卡片范围变化同步更新

**组件结构**：

```vue
<template>
  <div class="city-detail">
    <el-page-header @back="goBack" :title="city?.name || '城市详情'">
      <template #content>
        <span class="city-title">{{ city?.name }} - 天气详情</span>
      </template>
      <template #extra>
        <!-- Toggle 开关 -->
        <el-switch
          v-model="showDetail"
          active-text="详情版"
          inactive-text="精简版"
        />
      </template>
    </el-page-header>

    <!-- 上半部分：天气卡片横向展示 -->
    <el-card class="cards-section">
      <div class="cards-container">
        <el-button class="nav-btn left" @click="shiftLeft" :disabled="!canShiftLeft">
          <el-icon><ArrowLeft /></el-icon>
        </el-button>

        <div class="cards-scroll">
          <WeatherCardMini
            v-for="weather in weatherList"
            :key="weather.record_date"
            :weather="weather"
            :is-today="isToday(weather.record_date)"
            :show-detail="showDetail"
          />
        </div>

        <el-button class="nav-btn right" @click="shiftRight" :disabled="!canShiftRight">
          <el-icon><ArrowRight /></el-icon>
        </el-button>
      </div>

      <div class="date-range-info">
        {{ startDate }} ~ {{ endDate }} (共 {{ weatherList.length }} 天)
      </div>
    </el-card>

    <!-- 下半部分：温度趋势图 -->
    <el-card class="chart-section">
      <template #header>
        <span>温度趋势</span>
      </template>
      <WeatherChart :data="trendData" v-if="trendData.dates?.length" />
      <el-empty v-else description="暂无数据" />
    </el-card>
  </div>
</template>

<script setup>
const showDetail = ref(false)  // Toggle 状态，默认精简版
</script>
```

**新增组件**：

`WeatherCardMini.vue` — 精简版/详情版天气卡片（用于横向展示）：

```vue
<template>
  <div class="weather-card-mini" :class="{ 'is-today': isToday, 'detail-mode': showDetail }">
    <!-- 精简版 -->
    <div class="compact-mode" v-if="!showDetail">
      <div class="date">{{ formatDate(weather.record_date) }}</div>
      <div class="icon">
        <i :class="'qi-' + weather.icon_day"></i>
      </div>
      <div class="text">{{ weather.text_day }}</div>
      <div class="temps">
        <span class="max">{{ weather.temp_max }}°</span>
        <span class="min">{{ weather.temp_min }}°</span>
      </div>
      <div class="collection-hint" v-if="weather.prediction_date">
        collected by {{ formatDate(weather.prediction_date) }}
      </div>
    </div>

    <!-- 详情版 -->
    <div class="detail-mode-content" v-else>
      <div class="header">
        <div class="date">{{ formatDate(weather.record_date) }}</div>
        <div class="weather-main">
          <i :class="'qi-' + weather.icon_day"></i>
          <span>{{ weather.text_day }}</span>
        </div>
      </div>
      <div class="temps-large">
        <span class="max">{{ weather.temp_max }}°C</span>
        <span class="min">{{ weather.temp_min }}°C</span>
      </div>
      <div class="divider"></div>
      <div class="weather-details">
        <div class="row"><span>湿度:</span> <span>{{ weather.humidity }}%</span></div>
        <div class="row"><span>降水:</span> <span>{{ weather.precip }}mm</span></div>
        <div class="row"><span>气压:</span> <span>{{ weather.pressure }}mb</span></div>
        <div class="row"><span>能见度:</span> <span>{{ weather.vis }}km</span></div>
        <div class="row"><span>云量:</span> <span>{{ weather.cloud }}%</span></div>
        <div class="row"><span>UV指数:</span> <span>{{ weather.uv_index }}</span></div>
      </div>
      <div class="divider"></div>
      <div class="wind-info">
        <span>{{ weather.wind_dir_day }} {{ weather.wind_scale_day }}</span>
        <span>{{ weather.wind_speed_day }}km/h</span>
      </div>
      <div class="divider"></div>
      <div class="sun-moon">
        <div class="row"><span>日出:</span> <span>{{ weather.sunrise }}</span></div>
        <div class="row"><span>日落:</span> <span>{{ weather.sunset }}</span></div>
        <div class="row"><span>月相:</span> <span>{{ weather.moon_phase }}</span></div>
      </div>
      <div class="collection-hint" v-if="weather.prediction_date">
        data collected by {{ formatDate(weather.prediction_date) }}
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  weather: { type: Object, required: true },
  isToday: { type: Boolean, default: false },
  showDetail: { type: Boolean, default: false }
})
</script>

<style scoped>
.weather-card-mini {
  width: 80px;  /* 精简版宽度 */
  transition: width 0.3s;
}

.weather-card-mini.detail-mode {
  width: 180px;  /* 详情版宽度 */
}

.is-today {
  border: 2px solid #409eff;
  background: #f0f9ff;
}
</style>
```

当 `showDetail` 为 true 时，卡片宽度自动扩展，显示所有气象数据。

**交互逻辑**：

```js
const visibleDays = 10        // 默认展示天数
const shiftStep = 5           // 每次移动天数
const centerDate = ref(date.today())  // 当前中心日期

// 计算日期范围
const dateRange = computed(() => {
  const start = centerDate.value - timedelta(days=5)
  const end = start + timedelta(days=visibleDays)
  return { start, end }
})

// 加载天气数据
const loadWeather = async () => {
  const result = await getWeather(route.params.id, {
    start_date: dateRange.value.start,
    end_date: dateRange.value.end
  })
  weatherList.value = result.data || []
}

// 左移
const shiftLeft = () => {
  centerDate.value = centerDate.value - timedelta(days=shiftStep)
  loadWeather()
}

// 右移
const shiftRight = () => {
  centerDate.value = centerDate.value + timedelta(days=shiftStep)
  loadWeather()
}
```

#### 修改：现有组件

`WeatherCard.vue` — 展示更多气象数据 + 采集日期提示（底部）：

```vue
<template>
  <el-card class="weather-card">
    <template #header>
      <div class="card-header">
        <span>{{ weather.record_date }}</span>
        <el-tag>
          <i :class="'qi-' + weather.icon_day" class="weather-icon"></i>
          {{ weather.text_day }}
        </el-tag>
      </div>
    </template>
    <div class="weather-info">
      <div class="temp-row">
        <span class="temp-max">{{ weather.temp_max }}°C</span>
        <span class="temp-min">{{ weather.temp_min }}°C</span>
      </div>
      <div class="info-row">
        <span>湿度: {{ weather.humidity }}%</span>
        <span>降水: {{ weather.precip }}mm</span>
        <span>气压: {{ weather.pressure }}mb</span>
      </div>
      <div class="info-row">
        <span>能见度: {{ weather.vis }}km</span>
        <span>云量: {{ weather.cloud }}%</span>
        <span>UV: {{ weather.uv_index }}</span>
      </div>
      <div class="wind-row">
        <span>{{ weather.wind_dir_day }} {{ weather.wind_scale_day }}</span>
        <span>{{ weather.wind_speed_day }}km/h</span>
      </div>
    </div>
    <!-- 采集日期提示（底部） -->
    <div class="collection-info" v-if="weather.prediction_date">
      <span class="hint">data collected by {{ weather.prediction_date }}</span>
    </div>
  </el-card>
</template>
```

示例效果：
```
┌─────────────────────────────────────┐
│  4/6                      [☀ 晴]    │
│  ───────────────────────────        │
│  18°C              4°C              │
│  湿度: 15%   降水: 0.0mm  气压: 1015mb │
│  能见度: 25km  云量: 1%    UV: 7      │
│  北风 1-3              16km/h       │
│                  data collected by 4/4 │
└─────────────────────────────────────┘
```

**新增页面**：

| 页面 | 文件 | 功能 |
|------|------|------|
| 预测历史 | `PredictionHistory.vue` | 展示某日期的所有预测记录 |
| 准确度分析 | `PredictionAccuracy.vue` | 图表展示预测误差、匹配率 |

---

## 文件清单

### 后端文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `backend/app/models/prediction.py` | 新增 | PredictionRecord 模型 |
| `backend/app/models/weather.py` | 修改 | 新增 20+ 字段 |
| `backend/app/repositories/prediction_repo.py` | 新增 | 预测数据 CRUD |
| `backend/app/services/fetch_service.py` | 修改 | 三天采集逻辑 + 新字段解析 |
| `backend/app/api/predictions.py` | 新增 | 预测历史和准确度 API |
| `backend/app/schemas/prediction.py` | 新增 | 预测数据 Schema |
| `backend/app/schemas/weather.py` | 修改 | 新增字段 Schema |
| `backend/tests/test_prediction_*.py` | 新增 | 单元测试 |

### 前端文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `frontend/src/styles/shadcn.css` | 新增 | shadcn/ui CSS 变量和组件样式 |
| `frontend/src/views/CityDetail.vue` | 重构 | 上下两部分布局 |
| `frontend/src/components/weather/WeatherCardMini.vue` | 新增 | 精简版/详情版天气卡片 |
| `frontend/src/components/ui/Toggle.vue` | 新增 | Toggle 开关组件 |
| `frontend/src/views/PredictionHistory.vue` | 新增 | 预测历史页面 |
| `frontend/src/views/PredictionAccuracy.vue` | 新增 | 准确度分析页面 |
| `frontend/src/api/predictions.js` | 新增 | 预测 API 调用 |
| `frontend/src/router/index.js` | 修改 | 新增路由 |
| `frontend/src/main.js` | 修改 | 引入 shadcn.css |

### 文档文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `docs/database-operations.md` | 更新 | 新表操作说明 |
| `docs/mockups/city-detail-v0.2-mockup.html` | 新增 | 城市详情页 mockup |

---

## 验证方式

### 数据库验证

```sql
-- 查看预测记录
SELECT target_date, prediction_date, temp_max
FROM prediction_records
WHERE city_id = 1
ORDER BY target_date, prediction_date;

-- 查看天气记录（应有 prediction_date）
SELECT record_date, prediction_date, temp_max
FROM weather_records
WHERE city_id = 1
ORDER BY record_date;
```

### API 验证

```bash
# 采集数据
curl -X POST http://localhost:8000/api/admin/fetch

# 查看预测历史
curl http://localhost:8000/api/predictions/1?target_date=2026-04-07

# 查看准确度
curl http://localhost:8000/api/predictions/1/accuracy?days=30
```

### 测试验证

```bash
pytest backend/tests/ -v
```

---

## 数据迁移

由于是新增表和字段，无需迁移现有数据。新表创建后直接使用。

```bash
# 重建数据库（开发环境）
rm backend/data/weather.db
python backend/scripts/init_db.py
```

---

## 实施顺序

### Phase 1：后端数据层（测试驱动）

1. 创建 `PredictionRecord` 模型
2. 编写 `prediction_repo.py` 和测试
3. 修改 `WeatherRecord` 模型，添加新字段
4. 运行数据库迁移

### Phase 2：采集逻辑

1. 修改 `fetch_service.py`，实现三天采集
2. 解析并存储所有新字段
3. 编写采集测试

### Phase 3：API 层

1. 创建 `predictions.py` API
2. 实现预测历史查询
3. 实现准确度分析 API
4. 编写 API 测试

### Phase 4：前端 UI

1. 创建 `shadcn.css` 样式文件
2. 重构 `CityDetail.vue` 页面
3. 创建 `WeatherCardMini.vue` 组件
4. 创建 `Toggle.vue` 组件
5. 实现温度趋势图同步

### Phase 5：新页面

1. 创建预测历史页面
2. 创建准确度分析页面
3. 添加路由配置

### Phase 6：测试与文档

1. 运行完整测试套件
2. 更新数据库操作文档
3. 手动验收测试