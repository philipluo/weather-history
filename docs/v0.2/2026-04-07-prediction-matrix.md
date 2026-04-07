# 预测矩阵功能需求文档

## 1. 背景

### 1.1 现状
系统每天采集天气预测数据，每次采集获取3天的预测（今天、明天、后天）。同一目标日期会被多次预测，例如：
- 4月6日采集：获得 4/6、4/7、4/8 的预测
- 4月7日采集：获得 4/7、4/8、4/9 的预测

对于同一个目标日期（如 4/8），两次采集的预测结果可能不一致。

### 1.2 问题
当前系统已有预测历史记录功能，但展示方式是"查看某个目标日期的所有预测"，不够直观，难以横向对比不同采集日期的预测变化。

## 2. 目标

提供一个"阶梯型矩阵"视图，以采集日期为行、预测日期为列，直观展示预测数据的演变过程。

## 3. 功能需求

### 3.1 阶梯型展示

**展示形式**：
```
采集日期 4/6:  [4/6] [4/7] [4/8]
采集日期 4/7:        [4/7] [4/8] [4/9]
采集日期 4/8:              [4/8] [4/9] [4/10]
```

**规则**：
- 每行代表一次采集
- 每行展示该次采集获得的3个预测（当天、明天、后天）
- 相邻行的预测日期对齐
- 形成向右下方的阶梯形状
- 采集日期从上到下按时间顺序排列（最早的在上，最新的在下）

### 3.2 预测卡片内容

每个预测格子显示：
- 目标日期（如 4/8）
- 天气图标
- 天气描述（晴、多云等）
- 最高温度 / 最低温度

### 3.3 数据范围控制

- 默认显示最近 7 次采集
- 用户可调整显示次数（5/7/10/20）
- 不允许横向滚动，自动限制显示次数避免溢出

### 3.4 入口位置

在城市详情页（CityDetail）天气卡片区域下方添加"查看预测矩阵 →"链接按钮，点击后跳转到独立的预测矩阵页面。

### 3.5 边界情况处理

**数据不足**：
- 某次采集不足3条：正常展示已有的预测卡片
- 没有任何采集数据：显示空状态提示"暂无预测数据"

**横向溢出**：
- 不允许横向滚动
- 自动计算最大可显示次数，避免溢出
- 建议默认值调整为 7 次采集

## 4. 界面设计

### 4.1 页面布局

```
┌──────────────────────────────────────────────────────────────┐
│  ← 返回    北京 - 预测矩阵                                    │
├──────────────────────────────────────────────────────────────┤
│  显示最近 [7▼] 次采集                                        │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────┐ ┌──────┐ ┌──────┐ ┌──────┐                      │
│  │采集 4/6│ │ 4/6  │ │ 4/7  │ │ 4/8  │                      │
│  │        │ │ ☀️   │ │ ⛅   │ │ 🌧️   │                      │
│  └────────┘ │ 20/8°│ │ 22/10°│ │ 18/12°│                      │
│             └──────┘ └──────┘ └──────┘                      │
│             ┌────────┐ ┌──────┐ ┌──────┐ ┌──────┐           │
│             │采集 4/7│ │ 4/7  │ │ 4/8  │ │ 4/9  │           │
│             │        │ │ ☀️   │ │ ☀️   │ │ ⛅   │           │
│             └────────┘ │ 21/9°│ │ 23/11°│ │ 20/10°│           │
│                        └──────┘ └──────┘ └──────┘           │
│                        ┌────────┐ ┌──────┐ ┌──────┐ ┌──────┐│
│                        │采集 4/8│ │ 4/8  │ │ 4/9  │ │ 4/10 ││
│                        │        │ │ ☁️   │ │ ⛅   │ │ ☀️   ││
│                        └────────┘ │ 19/10°│ │ 21/11°│ │ 24/12°││
│                                   └──────┘ └──────┘ └──────┘│
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

**布局说明**：
- 每行左侧有一个采集日期标签卡片（宽约80px）
- 预测卡片宽160px，间距12px
- 采集日期标签与预测卡片一起参与阶梯偏移

### 4.2 采集日期标签样式

```
┌────────┐
│采集 4/6│   ← 标题：小字号、灰色
│        │   ← 空白或可放图标
└────────┘
```

- 宽度：80px
- 高度：与预测卡片等高
- 样式：shadcn-card，背景略灰
- 内容：两行文字，第一行"采集"，第二行日期"4/6"

### 4.3 交互设计

1. **入口点击**：从城市详情页点击"查看预测矩阵 →"链接进入
2. **数量调整**：下拉选择显示次数（5/7/10/20）
3. **卡片悬停**：显示完整信息 tooltip
4. **返回导航**：点击返回按钮回到城市详情

### 4.4 空状态处理

当没有任何采集数据时：
```
┌────────────────────────────────────┐
│                                    │
│         📊 暂无预测数据            │
│                                    │
│    请先采集该城市的天气数据        │
│                                    │
└────────────────────────────────────┘
```

## 5. 技术实现

### 5.1 后端 API

**接口**：`GET /api/predictions/{city_id}/matrix`

**参数**：
- `city_id`: 城市ID（路径参数）
- `limit`: 显示次数，默认7，范围1-20

**返回数据结构**：
```json
{
  "city_id": 1,
  "city_name": "北京",
  "total_fetches": 3,
  "matrix": [
    {
      "prediction_date": "2026-04-06",
      "predictions": [
        {
          "target_date": "2026-04-06",
          "icon_day": "100",
          "text_day": "晴",
          "temp_max": 20,
          "temp_min": 8
        },
        {
          "target_date": "2026-04-07",
          "icon_day": "101",
          "text_day": "多云",
          "temp_max": 22,
          "temp_min": 10
        },
        {
          "target_date": "2026-04-08",
          "icon_day": "305",
          "text_day": "小雨",
          "temp_max": 18,
          "temp_min": 12
        }
      ]
    }
  ]
}
```

**数据排序**：
- `matrix` 数组按 `prediction_date` 升序排列（最早的采集在前）
- 每行的 `predictions` 按 `target_date` 升序排列

### 5.2 后端实现

**修改文件**：
- `backend/app/repositories/prediction_repo.py` - 新增 `get_matrix` 方法
- `backend/app/services/prediction_service.py` - 新增 `get_prediction_matrix` 方法
- `backend/app/api/predictions.py` - 新增 matrix 接口
- `backend/app/schemas/prediction.py` - 新增 `PredictionMatrixResponse` schema

**查询逻辑**：
```python
def get_matrix(self, city_id: int, limit: int = 7):
    # 1. 获取最近 limit 个不同的 prediction_date
    dates = db.query(PredictionRecord.prediction_date)
        .filter(PredictionRecord.city_id == city_id)
        .distinct()
        .order_by(PredictionRecord.prediction_date.asc())
        .limit(limit)
        .all()

    # 2. 对每个 prediction_date 获取其预测数据
    matrix = []
    for date in dates:
        predictions = db.query(PredictionRecord)
            .filter(
                PredictionRecord.city_id == city_id,
                PredictionRecord.prediction_date == date
            )
            .order_by(PredictionRecord.target_date.asc())
            .all()
        matrix.append({
            "prediction_date": date,
            "predictions": predictions
        })

    return matrix
```

### 5.3 前端实现

**新增文件**：
- `frontend/src/views/PredictionMatrix.vue` - 预测矩阵页面

**修改文件**：
- `frontend/src/views/CityDetail.vue` - 添加入口链接
- `frontend/src/router/index.js` - 添加路由
- `frontend/src/api/predictions.js` - 添加 API 调用

#### 阶梯布局实现方案

**偏移量计算**（含采集日期标签）：
```
行偏移量 = 行索引 × 预测卡片单元宽度
         = rowIndex × (卡片宽度 160px + 间距 12px)
         = rowIndex × 172px

注意：采集日期标签（80px）在行内，不参与偏移计算
```

**完整行宽度**：
```
行宽度 = 采集标签宽度 + 预测卡片数量 × (卡片宽度 + 间距)
       = 80px + 3 × 172px
       = 80px + 516px
       = 596px
```

**方案一：margin-left 偏移（推荐）**

```css
.matrix-row {
  display: flex;
  gap: 12px;
}

.matrix-row:nth-child(1) { margin-left: 0; }
.matrix-row:nth-child(2) { margin-left: 172px; }
.matrix-row:nth-child(3) { margin-left: 344px; }
```

**方案二：动态计算**

```vue
<div
  v-for="(row, rowIndex) in matrix"
  :key="row.prediction_date"
  class="matrix-row"
  :style="{ marginLeft: rowIndex * 172 + 'px' }"
>
  <!-- 采集日期标签 -->
  <div class="date-label">采集 {{ formatDate(row.prediction_date) }}</div>
  <!-- 预测卡片 -->
  <WeatherCardMini v-for="pred in row.predictions" :weather="pred" />
</div>
```

**数据与视图对应**（升序排列）：
- `matrix[0]` → 第0行（最早采集），偏移 0px
- `matrix[1]` → 第1行，偏移 172px
- `matrix[2]` → 第2行（最新采集），偏移 344px

#### 组件复用

复用 `WeatherCardMini.vue` 组件展示单个预测卡片，保持风格一致。

**关键技术点**：
- 使用 CSS Flexbox 或 Grid 实现阶梯布局
- 复用 `WeatherCardMini.vue` 组件展示单个预测
- 使用动态 `margin-left` 实现阶梯偏移

## 6. 验收标准

### 6.1 功能验收

- [ ] 可从城市详情页点击链接进入预测矩阵页面
- [ ] 阶梯布局正确，日期对齐
- [ ] 采集日期标签正确显示
- [ ] 预测卡片信息完整（日期、图标、温度）
- [ ] 可调整显示次数（5/7/10/20）
- [ ] 返回导航正常

### 6.2 数据验收

- [ ] API 返回正确的矩阵数据
- [ ] matrix 按 prediction_date 升序排列
- [ ] 每行的 predictions 按 target_date 升序排列
- [ ] 每次采集包含3个预测（或不足时正常展示）
- [ ] 空数据时显示空状态

### 6.3 UI 验收

- [ ] 布局美观，符合 shadcn/ui 风格
- [ ] 采集日期标签样式正确（80px宽）
- [ ] 预测卡片样式与城市详情页一致
- [ ] 阶梯偏移量计算正确
- [ ] 内容不超出屏幕宽度
- [ ] 加载状态、空状态处理

## 7. 实施计划

| 阶段 | 任务 | 预计工时 |
|------|------|----------|
| 1 | 后端 API 开发 | 1h |
| 2 | 前端页面开发 | 2h |
| 3 | 入口集成与路由配置 | 0.5h |
| 4 | 测试与调优 | 0.5h |

**总计**：约 4 小时