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

    <!-- Controls -->
    <div class="controls-section">
      <div class="control-group">
        <label class="control-label">显示最近</label>
        <el-select v-model="limit" placeholder="选择次数" @change="loadMatrix">
          <el-option label="5 次" :value="5" />
          <el-option label="7 次" :value="7" />
          <el-option label="10 次" :value="10" />
          <el-option label="20 次" :value="20" />
        </el-select>
        <span class="control-hint">次采集</span>
      </div>
      <div class="stats-hint" v-if="matrixData">
        共 {{ matrixData.total_fetches }} 次采集
      </div>
    </div>

    <!-- Matrix Container -->
    <div class="matrix-container shadcn-card" v-loading="loading">
      <div v-if="matrixData && matrixData.matrix.length > 0" class="matrix-content">
        <div
          v-for="(row, rowIndex) in matrixData.matrix"
          :key="row.prediction_date"
          class="matrix-row"
          :style="{ marginLeft: rowIndex * offsetUnit + 'px' }"
        >
          <!-- 采集日期标签 -->
          <div class="date-label shadcn-card" :class="{ 'detail-mode': showDetail }">
            <div class="label-text">采集</div>
            <div class="label-date">{{ formatDate(row.prediction_date) }}</div>
          </div>

          <!-- 预测卡片 -->
          <div
            v-for="pred in row.predictions"
            :key="pred.target_date"
            class="prediction-card shadcn-card"
            :class="{ compact: !showDetail, detail: showDetail }"
          >
            <!-- 精简版 -->
            <div v-if="!showDetail" class="card-content">
              <div class="card-date">{{ formatDate(pred.target_date) }}</div>
              <div class="icon-circle">
                <img :src="getIconUrl(pred.icon_day)" class="weather-icon-compact" />
              </div>
              <div class="card-weather">{{ pred.text_day || '-' }}</div>
              <div class="card-temp">
                <span class="temp-max">{{ formatTemp(pred.temp_max) }}°</span>
                <span class="temp-min">{{ formatTemp(pred.temp_min) }}°</span>
              </div>
            </div>

            <!-- 详情版 -->
            <div v-else class="card-detail-content">
              <div class="detail-header">
                <span class="detail-date">{{ formatDate(pred.target_date) }}</span>
              </div>
              <div class="detail-icon-row">
                <div class="icon-circle-small">
                  <img :src="getIconUrl(pred.icon_day)" class="weather-icon-detail" />
                </div>
                <span class="detail-weather-text">{{ pred.text_day || '-' }}</span>
              </div>
              <div class="detail-temp-row">
                <span class="temp-max">{{ formatTemp(pred.temp_max) }}°C</span>
                <span class="temp-min">{{ formatTemp(pred.temp_min) }}°C</span>
              </div>
              <div class="shadcn-divider"></div>
              <div class="detail-data-grid">
                <div class="detail-row"><span>湿度:</span><span>{{ formatInt(pred.humidity) }}%</span></div>
                <div class="detail-row"><span>降水:</span><span>{{ formatPrecip(pred.precip) }}mm</span></div>
                <div class="detail-row"><span>气压:</span><span>{{ formatInt(pred.pressure) }}mb</span></div>
                <div class="detail-row"><span>能见度:</span><span>{{ formatInt(pred.vis) }}km</span></div>
              </div>
              <div class="shadcn-divider"></div>
              <div class="detail-data-grid">
                <div class="detail-row"><span>{{ pred.wind_dir_day || '-' }} {{ pred.wind_scale_day || '-' }}</span><span>{{ formatInt(pred.wind_speed_day) }}km/h</span></div>
              </div>
            </div>
          </div>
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
import { ArrowLeft } from '@element-plus/icons-vue'
import { getPredictionMatrix } from '@/api/predictions'
import { getCity } from '@/api/cities'
import Toggle from '@/components/ui/Toggle.vue'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const matrixData = ref(null)
const cityInfo = ref(null)
const limit = ref(7)
const showDetail = ref(false)

const cityName = computed(() => cityInfo.value?.name || '')

const cityId = computed(() => parseInt(route.params.id))

// 偏移量单位：卡片宽度 + gap
const offsetUnit = computed(() => showDetail.value ? 172 : 172)

const goBack = () => {
  router.push(`/city/${cityId.value}`)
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
    cityInfo.value = await getCity(cityId.value)
  } catch (error) {
    console.error('加载城市信息失败:', error)
  }
}

const loadMatrix = async () => {
  loading.value = true
  try {
    matrixData.value = await getPredictionMatrix(cityId.value, limit.value)
  } catch (error) {
    console.error('加载预测矩阵失败:', error)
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
.controls-section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.control-group {
  display: flex;
  align-items: center;
  gap: 12px;
}

.control-label {
  font-size: 14px;
  color: #6b7280;
}

.control-hint {
  font-size: 14px;
  color: #6b7280;
}

.stats-hint {
  font-size: 14px;
  color: #6b7280;
}

/* Matrix Container */
.matrix-container {
  padding: 24px;
  min-height: 400px;
}

.matrix-content {
  overflow-x: auto;
}

/* Matrix Row */
.matrix-row {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
  transition: margin-left 0.3s ease;
}

/* Date Label */
.date-label {
  width: 80px;
  min-width: 80px;
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 8px;
  background-color: #f9fafb;
}

.date-label.detail-mode {
  height: auto;
  min-height: 280px;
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

/* Prediction Card - match WeatherCardMini styles */
.prediction-card {
  width: 160px;
  min-width: 160px;
  max-width: 160px;
  flex-shrink: 0;
}

/* Compact mode */
.prediction-card.compact {
  height: 200px;
}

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
.prediction-card.detail {
  height: auto;
}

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

  .matrix-row {
    flex-wrap: wrap;
  }
}
</style>