# 预测矩阵分页导航功能设计文档

## 1. 背景

### 1.1 现状
预测矩阵功能已实现，默认显示最近7次采集的数据。随着系统持续运行，采集次数不断增加（目前已有数十次），矩阵行数越来越长，用户难以浏览和对比数据。

### 1.2 问题
- 矩阵行数过多时，页面垂直方向过长，不便查看
- 用户无法快速定位到特定时间段的数据
- 缺乏历史数据的浏览导航能力

## 2. 目标

实现分页导航功能：
1. **默认显示最近3个采集日**（只显示3行矩阵）
2. **隐形导航箭头**：矩阵顶部和底部各一个导航箭头，点击可浏览历史/更新数据
3. **边界处理**：到达边界时箭头自动隐藏

## 3. 功能需求

### 3.1 分页控制

**默认行为**：
- 每页固定显示 3 个采集日期
- 不提供用户选择每页数量的选项（简化 UI）

**分页方式**：
- 使用 offset 分页，offset 从最新日期开始计算
- `offset=0`：显示最新的3个采集日期
- `offset=3`：显示更早的3个采集日期（跳过最新的3个）

### 3.2 导航箭头设计

**隐形导航**：
- 不使用显性的分页控件（如"第1页/共5页"）
- 只在矩阵表格顶部和底部放置简洁的箭头图标

**向上箭头 (↑)**：
- 位置：矩阵表格最顶部，header行上方
- 功能：点击查看更早数据（offset 增加）
- 显示条件：`has_more_older = true`（存在更早数据）
- 隐藏条件：已到达最早数据

**向下箭头 (↓)**：
- 位置：矩阵表格最底部，最后一行下方
- 功能：点击查看更新数据（offset 减少）
- 显示条件：`has_more_newer = true`（存在更新数据）
- 隐藏条件：已到达最新数据（offset=0）

### 3.3 界面布局

```
+--------------------------------------------------+
| [返回] | 北京 - 预测矩阵  | 精简版/详情版 Toggle |
+--------------------------------------------------+
|              [ ↑ ]                               |  ← 仅在有更早数据时显示
+--------------------------------------------------+
| 采集日期 | 4/10 | 4/11 | 4/12 | ...              |  ← header行
+--------------------------------------------------+
| 采集 4/8 | [卡片] | [卡片] | [卡片] |            |  ← 数据行1
+--------------------------------------------------+
| 采集 4/9 |       | [卡片] | [卡片] | [卡片]      |  ← 数据行2
+--------------------------------------------------+
| 采集 4/10|             | [卡片] | [卡片] | [卡片]|  ← 数据行3
+--------------------------------------------------+
|              [ ↓ ]                               |  ← 仅在有更新数据时显示
+--------------------------------------------------+
```

### 3.4 箭头样式

**视觉设计**：
- 简洁的圆形图标按钮，居中显示
- 使用 Element Plus 的 ArrowUp/ArrowDown 图标
- 悬停时有轻微背景高亮效果（#f3f4f6）
- 尺寸适中（约40px），不占用过多空间

**交互状态**：
- 正常：灰色图标，透明背景
- 悬停：图标颜色加深，轻微背景色
- 加载中：禁用点击，可显示 spinner

### 3.5 边界情况处理

| 场景 | 处理 |
|------|------|
| 已是最新（offset=0） | 向下箭头隐藏 |
| 已是最早（无更早数据） | 向上箭头隐藏 |
| 总采集数 < 3 | 两个箭头都隐藏 |
| 数据为空 | 显示空状态，两个箭头都隐藏 |
| 加载中 | 禁用箭头点击 |

## 4. 技术实现

### 4.1 API 设计

**修改现有接口**：`GET /api/predictions/{qweather_id}/matrix`

**新增参数**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `limit` | int | 3 | 每页显示数量 |
| `offset` | int | 0 | 从最新日期开始的偏移量 |

**新增响应字段**：

```json
{
  "city_id": 1,
  "city_name": "北京",
  "total_fetches": 25,
  "current_offset": 0,
  "limit": 3,
  "has_more_older": true,
  "has_more_newer": false,
  "matrix": [...]
}
```

**字段说明**：
- `current_offset`：当前偏移量
- `limit`：每页数量
- `has_more_older`：是否存在更早数据（offset+limit < total）
- `has_more_newer`：是否存在更新数据（offset > 0）

### 4.2 后端实现

**修改文件**：

| 文件 | 改动 |
|------|------|
| `backend/app/repositories/prediction_repo.py` | 修改 `get_matrix()` 添加 offset 参数，新增 `get_matrix_pagination_info()` 方法 |
| `backend/app/schemas/prediction.py` | `PredictionMatrixResponse` 新增分页字段 |
| `backend/app/api/predictions.py` | 路由添加 offset 参数，默认 limit 改为 3 |

**Repository 查询逻辑**：

```python
def get_matrix(self, city_id: int, limit: int = 3, offset: int = 0) -> List[dict]:
    """获取预测矩阵数据（分页）"""
    from sqlalchemy import distinct

    # 1. 获取所有不同的 prediction_date，降序排列（最新的在前）
    all_dates_query = self.db.query(distinct(PredictionRecord.prediction_date)).filter(
        PredictionRecord.city_id == city_id
    ).order_by(PredictionRecord.prediction_date.desc())

    all_dates = [row[0] for row in all_dates_query.all()]

    # 2. 根据 offset 和 limit 切片
    start_idx = offset
    end_idx = offset + limit

    if start_idx >= len(all_dates):
        return []

    target_dates = all_dates[start_idx:end_idx]

    # 3. 升序排列返回（保持矩阵显示顺序：最早的在上）
    target_dates = sorted(target_dates)

    # 4. 获取每个日期的预测数据
    matrix = []
    for pred_date in target_dates:
        predictions = self.db.query(PredictionRecord).filter(
            PredictionRecord.city_id == city_id,
            PredictionRecord.prediction_date == pred_date
        ).order_by(PredictionRecord.target_date.asc()).all()

        matrix.append({
            "prediction_date": pred_date,
            "predictions": predictions
        })

    return matrix

def get_matrix_pagination_info(self, city_id: int, limit: int, offset: int) -> dict:
    """获取分页元信息"""
    from sqlalchemy import distinct, func

    total = self.db.query(func.count(distinct(PredictionRecord.prediction_date))).filter(
        PredictionRecord.city_id == city_id
    ).scalar() or 0

    has_more_older = offset + limit < total
    has_more_newer = offset > 0

    return {
        "total_fetches": total,
        "current_offset": offset,
        "limit": limit,
        "has_more_older": has_more_older,
        "has_more_newer": has_more_newer
    }
```

### 4.3 前端实现

**修改文件**：

| 文件 | 改动 |
|------|------|
| `frontend/src/api/predictions.js` | `getPredictionMatrix()` 添加 offset 参数 |
| `frontend/src/views/PredictionMatrix.vue` | 删除 el-select 控件，添加导航箭头 UI |

**状态管理**：

```javascript
const offset = ref(0)          // 当前偏移量
const limit = ref(3)           // 固定每页数量
const matrixData = ref(null)   // API 返回数据
```

**导航方法**：

```javascript
// 查看更早数据
const goOlder = () => {
  if (!matrixData.value?.has_more_older || loading.value) return
  offset.value += limit.value
  loadMatrix()
}

// 查看更新数据
const goNewer = () => {
  if (!matrixData.value?.has_more_newer || loading.value) return
  offset.value = Math.max(0, offset.value - limit.value)
  loadMatrix()
}
```

**箭头组件**：

```vue
<!-- 顶部向上箭头 -->
<div v-if="matrixData?.has_more_older" class="nav-arrow top">
  <button class="shadcn-btn shadcn-btn-ghost" @click="goOlder" :disabled="loading">
    <el-icon><ArrowUp /></el-icon>
  </button>
</div>

<!-- 底部向下箭头 -->
<div v-if="matrixData?.has_more_newer" class="nav-arrow bottom">
  <button class="shadcn-btn shadcn-btn-ghost" @click="goNewer" :disabled="loading">
    <el-icon><ArrowDown /></el-icon>
  </button>
</div>
```

## 5. 验收标准

### 5.1 功能验收

- [ ] 默认显示最近3个采集日期（3行）
- [ ] 顶部向上箭头在有更早数据时显示
- [ ] 底部向下箭头在有更新数据时显示
- [ ] 点击向上箭头正确加载更早数据
- [ ] 点击向下箭头正确加载更新数据
- [ ] 到达边界时对应箭头消失

### 5.2 API 验收

- [ ] `/api/predictions/{id}/matrix?limit=3&offset=0` 返回最新3条
- [ ] `/api/predictions/{id}/matrix?limit=3&offset=3` 返回更早3条
- [ ] `has_more_older` 和 `has_more_newer` 计算正确
- [ ] 空数据时返回空 matrix 和正确的分页信息

### 5.3 UI 验收

- [ ] 箭头居中显示，样式简洁
- [ ] 悬停时有轻微高亮效果
- [ ] 加载中状态正确处理
- [ ] 无分页控件时界面整洁

## 6. 实施计划

| 阶段 | 任务 |
|------|------|
| 1 | 后端 Repository 改造（offset分页 + 分页元信息） |
| 2 | 后端 Schema 和 API 改造 |
| 3 | 前端 API 调用改造 |
| 4 | 前端 UI 改造（删除选择器，添加箭头） |
| 5 | 测试验证 |