<template>
  <div class="prediction-matrix">
    <!-- Header -->
    <div class="header">
      <div class="header-left">
        <button class="shadcn-btn shadcn-btn-ghost" @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          <span class="ml-2">返回</span>
        </button>
        <div class="divider-v"></div>
        <h1 class="page-title">{{ cityName }} - 预测矩阵</h1>
      </div>
      <div class="header-right">
        <span class="text-sm font-medium">{{ showDetail ? '详情版' : '精简版' }}</span>
        <Toggle v-model="showDetail" />
        <span class="text-sm font-medium">{{ showDetail ? '详情版' : '精简版' }}</span>
      </div>
    </div>

    <!-- Stats hint -->
    <div class="stats-hint" v-if="matrixData">
      共 {{ matrixData.total_fetches }} 次采集
    </div>

    <!-- Matrix Container -->
    <div class="matrix-container shadcn-card" v-loading="loading">
      <div v-if="matrixData && matrixData.matrix.length > 0" class="matrix-content">
        <!-- 顶部导航箭头（查看更早数据） -->
        <div v-if="matrixData.has_more_older" class="nav-arrow top">
          <button
            class="shadcn-btn shadcn-btn-ghost nav-btn"
            @click="goOlder"
            :disabled="loading"
          >
            <el-icon><ArrowUp /></el-icon>
          </button>
        </div>

        <!-- 日期 Header 行 -->
        <div class="matrix-header">
          <div class="header-spacer"></div>
          <div
            v-for="date in allTargetDates"
            :key="date"
            class="header-date"
          >
            {{ formatDate(date) }}
          </div>
        </div>

        <!-- 数据行 -->
        <div
          v-for="row in matrixRows"
          :key="row.prediction_date"
          class="matrix-row"
        >
          <!-- 采集日期标签 -->
          <div class="date-label shadcn-card" :class="{ 'detail-mode': showDetail }">
            <div class="label-text">采集</div>
            <div class="label-date">{{ formatDate(row.prediction_date) }}</div>
          </div>

          <!-- 预测卡片（按列位置放置） -->
          <template v-for="(cell, colIndex) in row.cells" :key="colIndex">
            <div v-if="cell" class="cell-wrapper">
              <div
                class="prediction-card shadcn-card"
                :class="{ compact: !showDetail, detail: showDetail }"
              >
                <!-- 精简版 -->
                <div v-if="!showDetail" class="card-content">
                  <div class="card-date">{{ formatDate(cell.target_date) }}</div>
                  <div class="icon-circle">
                    <img :src="getIconUrl(cell.icon_day)" class="weather-icon-compact" />
                  </div>
                  <div class="card-weather">{{ cell.text_day || '-' }}</div>
                  <div class="card-temp">
                    <span class="temp-max">{{ formatTemp(cell.temp_max) }}°</span>
                    <span class="temp-min">{{ formatTemp(cell.temp_min) }}°</span>
                  </div>
                </div>

                <!-- 详情版 -->
                <div v-else class="card-detail-content">
                  <div class="detail-header">
                    <span class="detail-date">{{ formatDate(cell.target_date) }}</span>
                  </div>
                  <div class="detail-icon-row">
                    <div class="icon-circle-small">
                      <img :src="getIconUrl(cell.icon_day)" class="weather-icon-detail" />
                    </div>
                    <span class="detail-weather-text">{{ cell.text_day || '-' }}</span>
                  </div>
                  <div class="detail-temp-row">
                    <span class="temp-max">{{ formatTemp(cell.temp_max) }}°C</span>
                    <span class="temp-min">{{ formatTemp(cell.temp_min) }}°C</span>
                  </div>
                  <div class="shadcn-divider"></div>
                  <div class="detail-data-grid">
                    <div class="detail-row"><span>湿度:</span><span>{{ formatInt(cell.humidity) }}%</span></div>
                    <div class="detail-row"><span>降水:</span><span>{{ formatPrecip(cell.precip) }}mm</span></div>
                    <div class="detail-row"><span>气压:</span><span>{{ formatInt(cell.pressure) }}mb</span></div>
                    <div class="detail-row"><span>能见度:</span><span>{{ formatInt(cell.vis) }}km</span></div>
                  </div>
                  <div class="shadcn-divider"></div>
                  <div class="detail-data-grid">
                    <div class="detail-row"><span>{{ cell.wind_dir_day || '-' }} {{ cell.wind_scale_day || '-' }}</span><span>{{ formatInt(cell.wind_speed_day) }}km/h</span></div>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="cell-empty"></div>
          </template>
        </div>

        <!-- 底部导航箭头（查看更新数据） -->
        <div v-if="matrixData.has_more_newer" class="nav-arrow bottom">
          <button
            class="shadcn-btn shadcn-btn-ghost nav-btn"
            @click="goNewer"
            :disabled="loading"
          >
            <el-icon><ArrowDown /></el-icon>
          </button>
        </div>
      </div>

      <!-- Empty State -->
      <div v-else-if="!loading" class="empty-state">
        <div class="empty-icon">📊</div>
        <div class="empty-text">暂无预测数据</div>
        <div class="empty-hint">请先采集该城市的天气数据</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ArrowLeft, ArrowUp, ArrowDown } from '@element-plus/icons-vue'
import { getPredictionMatrix } from '@/api/predictions'
import { getCity } from '@/api/cities'
import Toggle from '@/components/ui/Toggle.vue'
import logger from '@/utils/logger'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const matrixData = ref(null)
const cityInfo = ref(null)
const limit = ref(3)
const offset = ref(0)
const showDetail = ref(false)

const cityName = computed(() => cityInfo.value?.name || '')

const qweatherId = computed(() => route.params.id)

// 计算所有 target_date（去重并排序）
const allTargetDates = computed(() => {
  if (!matrixData.value?.matrix) return []

  const dateSet = new Set()
  matrixData.value.matrix.forEach(row => {
    row.predictions.forEach(pred => {
      dateSet.add(pred.target_date)
    })
  })

  return Array.from(dateSet).sort()
})

// 构建矩阵行数据，每行包含所有列位置的卡片
const matrixRows = computed(() => {
  if (!matrixData.value?.matrix) return []

  return matrixData.value.matrix.map(row => {
    // 为每个 target_date 创建对应的单元格
    const cells = allTargetDates.value.map(targetDate => {
      const pred = row.predictions.find(p => p.target_date === targetDate)
      return pred || null
    })

    return {
      prediction_date: row.prediction_date,
      cells
    }
  })
})

const goBack = () => {
  router.push(`/city/${qweatherId.value}`)
}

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

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}/${date.getDate()}`
}

const formatTemp = (temp) => {
  if (temp === null || temp === undefined) return '-'
  return Math.round(temp)
}

const formatInt = (value) => {
  if (value === null || value === undefined) return '-'
  return Math.round(value)
}

const formatPrecip = (value) => {
  if (value === null || value === undefined) return '-'
  return value.toFixed(1)
}

const getIconUrl = (icon) => {
  if (!icon) return '/QWeather-Icons-1.8.0/icons/999.svg'
  return `/QWeather-Icons-1.8.0/icons/${icon}.svg`
}

const loadCity = async () => {
  try {
    cityInfo.value = await getCity(qweatherId.value)
  } catch (error) {
    logger.error('加载城市信息失败:', error.message)
  }
}

const loadMatrix = async () => {
  loading.value = true
  try {
    matrixData.value = await getPredictionMatrix(qweatherId.value, limit.value, offset.value)
  } catch (error) {
    logger.error('加载预测矩阵失败:', error.message)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadCity()
  loadMatrix()
})
</script>

<style scoped>
.prediction-matrix {
  max-width: 1400px;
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

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.ml-2 {
  margin-left: 8px;
}

/* Controls */
.stats-hint {
  font-size: 14px;
  color: #6b7280;
  margin-bottom: 16px;
}

/* Navigation Arrows */
.nav-arrow {
  display: flex;
  justify-content: center;
  padding: 8px 0;
}

.nav-arrow.top {
  margin-bottom: 12px;
}

.nav-arrow.bottom {
  margin-top: 12px;
}

.nav-btn {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  transition: background-color 0.2s;
}

.nav-btn:hover:not(:disabled) {
  background-color: #f3f4f6;
}

.nav-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Matrix Container */
.matrix-container {
  padding: 24px;
  min-height: 400px;
}

.matrix-content {
  overflow-x: auto;
}

/* Matrix Header */
.matrix-header {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
  padding-left: 0;
}

.header-spacer {
  width: 80px;
  min-width: 80px;
}

.header-date {
  width: 160px;
  min-width: 160px;
  text-align: center;
  font-size: 14px;
  font-weight: 600;
  color: #374151;
  padding: 8px 0;
}

/* Matrix Row */
.matrix-row {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
  align-items: stretch;
}

/* Date Label - 不设固定高度，让flex拉伸 */
.date-label {
  width: 80px;
  min-width: 80px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 8px;
  background-color: #f9fafb;
}

.label-text {
  font-size: 12px;
  color: #6b7280;
  margin-bottom: 4px;
}

.label-date {
  font-size: 16px;
  font-weight: 600;
  color: #1f2937;
}

/* Cell Wrapper - 填充行高 */
.cell-wrapper {
  width: 160px;
  min-width: 160px;
  display: flex;
  align-items: stretch;
}

.cell-empty {
  width: 160px;
  min-width: 160px;
  min-height: 200px;
}

/* Prediction Card */
.prediction-card {
  width: 100%;
  height: 100%;
  min-height: 200px;
}

/* Compact mode */
.prediction-card.compact .card-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-around;
  height: 100%;
  padding: 10px;
}

.prediction-card.compact .card-date {
  font-size: 1rem;
  font-weight: 700;
}

.prediction-card.compact .card-weather {
  font-size: 0.85rem;
  font-weight: 500;
}

.prediction-card.compact .card-temp {
  font-size: 1.1rem;
  font-weight: 700;
}

.prediction-card.compact .icon-circle {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: linear-gradient(135deg, #fed7aa 0%, #fdba74 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

.prediction-card.compact .temp-max {
  color: #ef4444;
}

.prediction-card.compact .temp-min {
  color: #3b82f6;
  margin-left: 4px;
}

.weather-icon-compact {
  width: 36px;
  height: 36px;
}

/* Detail mode */
.prediction-card.detail .card-detail-content {
  padding: 10px;
}

.prediction-card.detail .detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.prediction-card.detail .detail-date {
  font-weight: 700;
}

.prediction-card.detail .detail-icon-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.prediction-card.detail .icon-circle-small {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #fed7aa 0%, #fdba74 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

.prediction-card.detail .detail-weather-text {
  font-size: 0.8rem;
}

.prediction-card.detail .detail-temp-row {
  font-size: 1rem;
  font-weight: 700;
  margin-bottom: 8px;
}

.prediction-card.detail .temp-max {
  color: #ef4444;
}

.prediction-card.detail .temp-min {
  color: #3b82f6;
  margin-left: 6px;
  font-size: 0.85rem;
}

.prediction-card.detail .shadcn-divider {
  margin: 6px 0;
  height: 1px;
  background-color: #e5e7eb;
}

.prediction-card.detail .detail-data-grid {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.prediction-card.detail .detail-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
}

.weather-icon-detail {
  width: 28px;
  height: 28px;
}

/* Empty State */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-text {
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
  margin-bottom: 8px;
}

.empty-hint {
  font-size: 14px;
  color: #6b7280;
}

/* Responsive */
@media (max-width: 768px) {
  .controls-section {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
}
</style>