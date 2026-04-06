<template>
  <div class="prediction-accuracy">
    <!-- Header -->
    <div class="header">
      <div class="header-left">
        <button class="shadcn-btn shadcn-btn-ghost" @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          <span class="ml-2">返回</span>
        </button>
        <div class="divider-v"></div>
        <h1 class="page-title">预测准确度分析</h1>
      </div>
    </div>

    <!-- Filters -->
    <div class="shadcn-card filters-section">
      <div class="filters-content">
        <div class="filter-group">
          <label class="filter-label">选择城市</label>
          <el-select v-model="selectedCityId" placeholder="选择城市" filterable>
            <el-option
              v-for="city in cities"
              :key="city.id"
              :label="city.name"
              :value="city.id"
            />
          </el-select>
        </div>
        <div class="filter-group">
          <label class="filter-label">分析天数</label>
          <el-select v-model="analysisDays" placeholder="选择天数">
            <el-option label="最近 7 天" :value="7" />
            <el-option label="最近 30 天" :value="30" />
            <el-option label="最近 60 天" :value="60" />
            <el-option label="最近 90 天" :value="90" />
          </el-select>
        </div>
        <button class="shadcn-btn shadcn-btn-primary" @click="loadAccuracy">
          <el-icon class="mr-2"><Search /></el-icon>
          分析
        </button>
      </div>
    </div>

    <!-- Results -->
    <div class="shadcn-card results-section" v-loading="loading">
      <div v-if="accuracyData">
        <!-- Summary Stats -->
        <div class="summary-section">
          <h2 class="text-lg font-semibold mb-4">{{ accuracyData.city_name }} - 预测准确度分析</h2>
          <div class="stats-grid">
            <div class="stat-card shadcn-card">
              <div class="stat-icon temp-icon">
                <el-icon><Sunny /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-label">平均温度误差</div>
                <div class="stat-value">{{ formatError(accuracyData.avg_temp_error) }}°</div>
                <div class="stat-detail">最高 {{ formatError(accuracyData.avg_temp_max_error) }}° / 最低 {{ formatError(accuracyData.avg_temp_min_error) }}°</div>
              </div>
            </div>
            <div class="stat-card shadcn-card">
              <div class="stat-icon match-icon">
                <el-icon><CircleCheck /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-label">天气匹配率</div>
                <div class="stat-value">{{ formatPercent(accuracyData.weather_match_rate) }}%</div>
                <div class="stat-detail">{{ accuracyData.total_predictions }} 条预测记录</div>
              </div>
            </div>
            <div class="stat-card shadcn-card">
              <div class="stat-icon date-icon">
                <el-icon><Calendar /></el-icon>
              </div>
              <div class="stat-content">
                <div class="stat-label">分析周期</div>
                <div class="stat-value">{{ accuracyData.days }} 天</div>
                <div class="stat-detail">{{ accuracyData.start_date }} ~ {{ accuracyData.end_date }}</div>
              </div>
            </div>
          </div>
        </div>

        <div class="shadcn-divider"></div>

        <!-- Charts Section -->
        <div class="charts-section">
          <!-- Temperature Error by Lead Days -->
          <div class="chart-card shadcn-card">
            <div class="chart-header">
              <h3 class="font-semibold">温度误差 vs 提前天数</h3>
              <p class="text-sm text-gray-500 mt-1">按预测提前天数分组的平均温度误差</p>
            </div>
            <div class="chart-container" ref="tempChartRef"></div>
          </div>

          <!-- Weather Match Rate by Lead Days -->
          <div class="chart-card shadcn-card">
            <div class="chart-header">
              <h3 class="font-semibold">天气匹配率 vs 提前天数</h3>
              <p class="text-sm text-gray-500 mt-1">天气描述预测准确性随提前天数变化</p>
            </div>
            <div class="chart-container" ref="matchChartRef"></div>
          </div>
        </div>

        <div class="shadcn-divider"></div>

        <!-- Details Table -->
        <div class="details-section">
          <div class="details-header">
            <h3 class="font-semibold">详细对比记录</h3>
            <p class="text-sm text-gray-500 mt-1">每条预测与实际天气的对比详情</p>
          </div>
          <el-table :data="accuracyData.details" stripe max-height="400">
            <el-table-column prop="target_date" label="目标日期" width="120" />
            <el-table-column prop="prediction_date" label="预测日期" width="120" />
            <el-table-column prop="lead_days" label="提前天数" width="100">
              <template #default="{ row }">
                <span class="lead-badge" :class="getLeadClass(row.lead_days)">
                  {{ row.lead_days }} 天
                </span>
              </template>
            </el-table-column>
            <el-table-column label="预测温度" width="150">
              <template #default="{ row }">
                {{ row.predicted_temp_max }}° / {{ row.predicted_temp_min }}°
              </template>
            </el-table-column>
            <el-table-column label="实际温度" width="150">
              <template #default="{ row }">
                {{ row.actual_temp_max }}° / {{ row.actual_temp_min }}°
              </template>
            </el-table-column>
            <el-table-column label="温度误差" width="100">
              <template #default="{ row }">
                <span class="error-value">{{ formatError(row.temp_max_error) }}°</span>
              </template>
            </el-table-column>
            <el-table-column label="天气描述" min-width="200">
              <template #default="{ row }">
                <span>{{ row.predicted_text_day }}</span>
                <span class="match-indicator" :class="row.weather_match ? 'match' : 'mismatch'">
                  {{ row.weather_match ? ' = ' : ' ≠ ' }}
                </span>
                <span>{{ row.actual_text_day }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>

      <el-empty v-else-if="!loading" description="暂无分析数据">
        <template #description>
          <p>选择城市和分析天数后点击分析</p>
        </template>
      </el-empty>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Search, Sunny, CircleCheck, Calendar } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { getCities } from '@/api/cities'
import { getPredictionAccuracy } from '@/api/predictions'

const router = useRouter()
const loading = ref(false)
const cities = ref([])
const selectedCityId = ref(null)
const analysisDays = ref(30)
const accuracyData = ref(null)

// Chart refs
const tempChartRef = ref(null)
const matchChartRef = ref(null)
let tempChart = null
let matchChart = null

const goBack = () => {
  router.push('/')
}

const loadCities = async () => {
  try {
    const result = await getCities({ page: 1, page_size: 100 })
    cities.value = result.data || []
  } catch (error) {
    console.error('加载城市失败:', error)
  }
}

const loadAccuracy = async () => {
  if (!selectedCityId.value) {
    return
  }

  loading.value = true
  try {
    const result = await getPredictionAccuracy(selectedCityId.value, analysisDays.value)
    accuracyData.value = result

    // Render charts after data loaded
    await nextTick()
    renderCharts()
  } catch (error) {
    console.error('加载准确度分析失败:', error)
  } finally {
    loading.value = false
  }
}

const formatError = (value) => {
  if (value === null || value === undefined) return '-'
  return value.toFixed(1)
}

const formatPercent = (value) => {
  if (value === null || value === undefined) return '-'
  return (value * 100).toFixed(1)
}

const getLeadClass = (days) => {
  if (days === 1) return 'lead-1'
  if (days === 2) return 'lead-2'
  return 'lead-3'
}

const renderCharts = () => {
  if (!accuracyData.value) return

  // Temperature Error Chart
  if (tempChartRef.value) {
    if (tempChart) {
      tempChart.dispose()
    }
    tempChart = echarts.init(tempChartRef.value)

    const byLeadDays = accuracyData.value.by_lead_days
    const leadDaysList = Object.keys(byLeadDays).sort((a, b) => a - b)

    const tempMaxData = leadDaysList.map(key => byLeadDays[key].avg_temp_max_error)
    const tempMinData = leadDaysList.map(key => byLeadDays[key].avg_temp_min_error)

    tempChart.setOption({
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' }
      },
      legend: {
        data: ['最高温度误差', '最低温度误差']
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: leadDaysList.map(d => `提前 ${d} 天`),
        axisLabel: { color: '#666' }
      },
      yAxis: {
        type: 'value',
        name: '误差 (°)',
        axisLabel: { color: '#666' }
      },
      series: [
        {
          name: '最高温度误差',
          type: 'bar',
          data: tempMaxData,
          itemStyle: { color: '#ef4444' }
        },
        {
          name: '最低温度误差',
          type: 'bar',
          data: tempMinData,
          itemStyle: { color: '#3b82f6' }
        }
      ]
    })
  }

  // Weather Match Rate Chart
  if (matchChartRef.value) {
    if (matchChart) {
      matchChart.dispose()
    }
    matchChart = echarts.init(matchChartRef.value)

    const byLeadDays = accuracyData.value.by_lead_days
    const leadDaysList = Object.keys(byLeadDays).sort((a, b) => a - b)

    const matchRates = leadDaysList.map(key => (byLeadDays[key].weather_match_rate || 0) * 100)

    matchChart.setOption({
      tooltip: {
        trigger: 'axis',
        formatter: '{b}: {c}%'
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: leadDaysList.map(d => `提前 ${d} 天`),
        axisLabel: { color: '#666' }
      },
      yAxis: {
        type: 'value',
        name: '匹配率 (%)',
        min: 0,
        max: 100,
        axisLabel: { color: '#666' }
      },
      series: [
        {
          type: 'bar',
          data: matchRates,
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#22c55e' },
              { offset: 1, color: '#86efac' }
            ])
          },
          barWidth: '50%'
        }
      ]
    })
  }
}

// Resize charts on window resize
const handleResize = () => {
  if (tempChart) tempChart.resize()
  if (matchChart) matchChart.resize()
}

onMounted(() => {
  loadCities()
  window.addEventListener('resize', handleResize)
})

// Cleanup
watch(selectedCityId, () => {
  if (!selectedCityId.value) {
    accuracyData.value = null
    if (tempChart) tempChart.dispose()
    if (matchChart) matchChart.dispose()
  }
})
</script>

<style scoped>
.prediction-accuracy {
  max-width: 1200px;
  margin: 0 auto;
  padding: 16px;
}

/* Header */
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 0;
  border-bottom: 1px solid hsl(var(--border));
  margin-bottom: 24px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.divider-v {
  width: 1px;
  height: 24px;
  background-color: hsl(var(--border));
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
}

/* Filters */
.filters-section {
  padding: 20px;
  margin-bottom: 24px;
}

.filters-content {
  display: flex;
  align-items: flex-end;
  gap: 16px;
  flex-wrap: wrap;
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.filter-label {
  font-size: 14px;
  font-weight: 500;
  color: #666;
}

/* Results */
.results-section {
  padding: 24px;
  min-height: 400px;
}

/* Summary Stats */
.summary-section {
  margin-bottom: 24px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  rounded: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.temp-icon {
  background-color: #fee2e2;
  color: #ef4444;
}

.match-icon {
  background-color: #dcfce7;
  color: #22c55e;
}

.date-icon {
  background-color: #dbeafe;
  color: #3b82f6;
}

.stat-content {
  flex: 1;
}

.stat-label {
  font-size: 14px;
  color: #666;
  margin-bottom: 4px;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #333;
}

.stat-detail {
  font-size: 12px;
  color: #999;
  margin-top: 4px;
}

/* Charts Section */
.charts-section {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.chart-card {
  padding: 16px;
}

.chart-header {
  margin-bottom: 16px;
}

.chart-container {
  height: 250px;
}

/* Details Section */
.details-section {
  margin-top: 24px;
}

.details-header {
  margin-bottom: 16px;
}

/* Lead Days Badge */
.lead-badge {
  padding: 4px 8px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 500;
}

.lead-badge.lead-1 {
  background-color: #dcfce7;
  color: #166534;
}

.lead-badge.lead-2 {
  background-color: #fef3c7;
  color: #92400e;
}

.lead-badge.lead-3 {
  background-color: #fee2e2;
  color: #991b1b;
}

/* Error Value */
.error-value {
  color: #ef4444;
  font-weight: 500;
}

/* Match Indicator */
.match-indicator {
  margin: 0 8px;
  font-weight: 500;
}

.match-indicator.match {
  color: #22c55e;
}

.match-indicator.mismatch {
  color: #f59e0b;
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .charts-section {
    grid-template-columns: 1fr;
  }
}
</style>