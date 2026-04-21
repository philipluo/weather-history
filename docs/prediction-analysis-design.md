# 预测偏差分析独立项目设计

## Context

用户观察到苏州 4/26 的预测在不同日期变化很大（温度范围 10°C ~ 27°C），希望分析预测偏差规律。

项目定位：
- **独立项目**：与主 weather-history 项目并行开发
- **完整版功能**：单日期偏差 + 多日期统计 + 收敛性分析 + 城市对比

与主项目关系：
- 数据来源：读取主项目 SQLite 数据库（`data/weather.db`）
- 无需修改主项目代码
- 可导出分析结果供主项目参考

## 需求分析

### 核心问题
> 对于同一目标日期，不同预测日期做出的预测差异有多大？预测是否随时间收敛？

### 分析维度

1. **预测波动范围** - 基础指标
   - 同一 target_date 的多个预测值的标准差
   - 最高温/最低温的极差（最大预测值 - 最小预测值）

2. **预测收敛性** - 核心分析
   - 随着 prediction_date 接近 target_date，预测值是否趋于稳定？
   - 计算相邻预测日期的变化幅度
   - 收敛比率（早期变化 vs 晚期变化）

3. **提前天数与波动关系** - 统计验证
   - 提前 1 天、2 天、... N 天预测的稳定性差异
   - 验证假设：提前天数越长，预测波动越大

4. **城市对比** - 地域差异
   - 不同城市的预测稳定性对比
   - 是否某些城市的预测更稳定？

5. **季节性分析** - 时间差异
   - 不同月份/季节预测波动差异
   - 冬季 vs 夏季预测稳定性

## 项目结构

```
prediction-analysis/
├── config.py               # 配置（数据库路径、参数）
├── main.py                 # CLI 入口
├── connector.py            # 数据库连接
├── analysis/
│   ├── __init__.py
│   ├── deviation.py        # 预测偏差分析（核心）
│   ├── convergence.py      # 收敛性分析
│   ├── comparison.py       # 城市对比分析
│   └── seasonal.py         # 季节性分析
│   └── stats.py            # 统计汇总
├── visualization/
│   ├── __init__.py
│   ├── plots.py            # 基础图表（收敛曲线、误差分布）
│   ├── heatmap.py          # 热力图（城市×日期）
│   └── dashboard.py        # 综合仪表盘
├── notebooks/              # Jupyter notebooks 交互分析
│   ├── 01_basic_deviation.ipynb
│   ├── 02_convergence_analysis.ipynb
│   └── 03_city_comparison.ipynb
├── reports/
│   ├── templates/          # 报告模板（可选）
│   └── generator.py        # PDF 报告生成（可选）
├── tests/
│   ├── test_deviation.py
│   └── test_connector.py
├── requirements.txt
└── README.md
```

## 核心模块设计

### 1. connector.py - 数据连接

```python
class DatabaseConnector:
    """连接主项目数据库，获取预测数据"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or DEFAULT_DB_PATH

    def get_predictions_for_target(
        self, city_id: int, target_date: date
    ) -> List[PredictionRecord]:
        """获取某城市某日期的所有预测记录"""

    def get_predictions_for_city_range(
        self, city_id: int, start_date: date, end_date: date
    ) -> List[PredictionRecord]:
        """获取某城市日期范围内的所有预测"""

    def get_all_cities(self) -> List[City]:
        """获取所有城市列表"""
```

### 2. analysis/deviation.py - 偏差分析

```python
class DeviationAnalyzer:
    """预测偏差分析"""

    def analyze_single_target(
        self, city_id: int, target_date: date
    ) -> DeviationResult:
        """分析单个目标日期的预测偏差"""

    def calculate_metrics(self, predictions: List) -> DeviationMetrics:
        """计算偏差指标"""
        # 返回：极差、标准差、平均变化幅度、收敛比率
```

**DeviationResult 结构：**
```python
@dataclass
class DeviationMetrics:
    # 基础统计
    total_predictions: int
    temp_max_min: float          # 最高温最小值
    temp_max_max: float          # 最高温最大值
    temp_max_range: float        # 最高温极差
    temp_max_std_dev: float      # 最高温标准差
    temp_min_min: float
    temp_min_max: float
    temp_min_range: float
    temp_min_std_dev: float

    # 收敛性指标
    early_stage_avg_change: float  # 早期预测变化幅度
    late_stage_avg_change: float   # 晚期预测变化幅度
    convergence_ratio: float       # 收敛比率 (late/early)

    # 预测序列
    prediction_sequence: List[PredictionPoint]


@dataclass
class PredictionPoint:
    prediction_date: date
    lead_days: int              # 提前天数
    temp_max: float
    temp_min: float
    change_from_previous: float  # 与上一个预测的变化
```

### 3. analysis/convergence.py - 收敛性分析

```python
class ConvergenceAnalyzer:
    """预测收敛性分析"""

    def analyze_convergence_pattern(
        self, city_id: int, target_date: date
    ) -> ConvergencePattern:
        """分析收敛模式"""
        # 判断预测是收敛、发散还是震荡

    def calculate_convergence_trend(
        self, predictions: List
    ) -> ConvergenceTrend:
        """计算收敛趋势"""
```

**收敛模式类型：**
- `CONVERGING`: 预测值逐步稳定，变化幅度减小
- `OSCILLATING`: 预测值上下波动，无明显收敛
- `DIVERGING`: 预测值差异增大，越近越不稳定

### 4. analysis/comparison.py - 城市对比

```python
class ComparisonAnalyzer:
    """多城市对比分析"""

    def compare_cities_single_date(
        self, city_ids: List[int], target_date: date
    ) -> ComparisonResult:
        """多城市同一日期对比"""

    def get_city_stability_ranking(
        self, city_ids: List[int], days: int = 30
    ) -> List[CityStabilityScore]:
        """获取城市稳定性排名"""
```

### 5. analysis/stats.py - 统计汇总

```python
class StatsAnalyzer:
    """多日期统计汇总"""

    def analyze_date_range(
        self, city_id: int, start_date: date, end_date: date
    ) -> RangeStats:
        """日期范围内的偏差统计"""

    def get_lead_days_correlation(
        self, predictions: List
    ) -> CorrelationResult:
        """提前天数与偏差的相关性"""
```

## 可视化设计

### 1. 收敛曲线图 (convergence_plot)

**用途**: 展示同一 target_date 不同预测日期的温度变化

**设计**:
- X轴: prediction_date
- Y轴: 温度值
- 双线: temp_max (红色), temp_min (蓝色)
- 虚线标注: 最终预测值（最新 prediction_date）
- 填充区域: 显示预测范围变化

**示例代码** (matplotlib):
```python
def plot_convergence_curve(predictions, target_date, city_name):
    dates = [p.prediction_date for p in predictions]
    temp_max = [p.temp_max for p in predictions]
    temp_min = [p.temp_min for p in predictions]

    plt.figure(figsize=(10, 6))
    plt.plot(dates, temp_max, 'r-', label='最高温', marker='o')
    plt.plot(dates, temp_min, 'b-', label='最低温', marker='o')
    plt.fill_between(dates, temp_min, temp_max, alpha=0.2)
    plt.title(f'{city_name} {target_date} 预测收敛曲线')
    ...
```

### 2. 城市对比热力图 (comparison_heatmap)

**用途**: 多城市多日期的偏差矩阵

**设计**:
- X轴: target_date
- Y轴: city_name
- 颜色值: 温度极差（越大颜色越深）

### 3. 提前天数-偏差散点图 (lead_days_scatter)

**用途**: 验证提前天数与偏差的关系

**设计**:
- X轴: lead_days
- Y轴: 温度变化幅度
- 趋势线: 线性回归

### 4. 综合仪表盘 (dashboard)

使用 Streamlit 构建交互式仪表盘：
- 城市选择器
- 日期范围选择
- 实时更新图表
- 统计摘要卡片

## CLI 使用示例

```bash
# 分析单个目标日期
python main.py analyze --city 苏州 --date 2026-04-26

# 城市对比
python main.py compare --cities 苏州,北京,上海 --date 2026-04-26

# 多日期统计
python main.py stats --city 苏州 --days 30

# 生成报告
python main.py report --city 苏州 --output report.pdf
```

## 技术栈

| 类别 | 工具 | 用途 |
|------|------|------|
| 数据处理 | pandas, numpy | 数据清洗、计算 |
| 统计分析 | scipy, statsmodels | 相关性、回归 |
| 可视化 | matplotlib, seaborn | 静态图表 |
| 交互分析 | Jupyter Notebook | 探索性分析 |
| 仪表盘 | Streamlit | 交互式界面 |
| 数据库 | sqlite3 | 连接主项目数据库 |

## 依赖列表

```
# requirements.txt
pandas>=2.0
numpy>=1.24
scipy>=1.10
matplotlib>=3.7
seaborn>=0.12
jupyter>=1.0
streamlit>=1.28
pytest>=7.4
```

## 实施步骤

### Phase 1: 基础框架 (Week 1)
1. 创建项目目录结构
2. 实现 `connector.py` 数据连接
3. 实现 `deviation.py` 单日期偏差分析
4. 编写基础测试

### Phase 2: 核心分析 (Week 2)
1. 实现 `convergence.py` 收敛性分析
2. 实现 `stats.py` 多日期统计
3. 实现 `comparison.py` 城市对比
4. 完善 CLI 命令

### Phase 3: 可视化 (Week 3)
1. 实现 `plots.py` 基础图表
2. 实现 `heatmap.py` 热力图
3. 编写 Jupyter notebooks 示例

### Phase 4: 仪表盘 (Week 4)
1. 实现 Streamlit 交互界面
2. 整合所有分析功能
3. 编写 README 和使用文档

## 验证方法

1. **数据验证**
   - 查询苏州 4/26 的预测数据，验证偏差计算正确
   - 手动计算标准差、极差与程序结果对比

2. **收敛性验证**
   - 测试已知的收敛/发散/震荡模式数据
   - 验证收敛比率计算逻辑

3. **可视化验证**
   - 图表渲染正确，无异常值
   - 热力图颜色映射准确

4. **性能验证**
   - 大量数据时查询效率
   - 内存使用合理

## 后续扩展

- 集成到主项目的前端（可选，后续版本）
- 添加更多统计指标（天气类型准确度）
- 支持导出 CSV/Excel 分析结果
- 自动化报告生成