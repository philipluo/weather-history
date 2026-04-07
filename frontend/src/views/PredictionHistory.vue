<template>
  <div class="prediction-history">
    <!-- Header -->
    <div class="header">
      <div class="header-left">
        <button class="shadcn-btn shadcn-btn-ghost" @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          <span class="ml-2">返回</span>
        </button>
        <div class="divider-v"></div>
        <h1 class="page-title">预测历史</h1>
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
          <label class="filter-label">目标日期</label>
          <el-date-picker
            v-model="targetDate"
            type="date"
            placeholder="选择日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
          />
        </div>
        <button class="shadcn-btn shadcn-btn-primary" @click="loadPredictions">
          <el-icon class="mr-2"><Search /></el-icon>
          查询
        </button>
      </div>
    </div>

    <!-- Results -->
    <div class="shadcn-card results-section" v-loading="loading">
      <div v-if="predictions.length > 0">
        <div class="results-header">
          <div>
            <h2 class="text-lg font-semibold">{{ cityName }} - {{ targetDate }} 预测历史</h2>
            <p class="text-sm text-gray-500 mt-1">共 {{ predictions.length }} 条预测记录</p>
          </div>
        </div>

        <!-- Timeline -->
        <div class="predictions-timeline">
          <div
            v-for="(pred, index) in predictions"
            :key="pred.id"
            class="prediction-item shadcn-card"
          >
            <div class="prediction-header">
              <div class="prediction-badge" :class="getLeadDaysClass(pred.lead_days)">
                提前 {{ pred.lead_days }} 天预测
              </div>
              <div class="prediction-date">预测日期: {{ pred.prediction_date }}</div>
            </div>

            <div class="prediction-content">
              <div class="prediction-main">
                <div class="w-12 h-12 rounded-full bg-orange-100 flex items-center justify-center">
                  <img :src="getIconUrl(pred.icon_day)" class="weather-icon" />
                </div>
                <div class="prediction-weather">
                  <div class="text-sm font-medium">{{ pred.text_day || '-' }}</div>
                  <div class="prediction-temp">
                    <span class="temp-max">{{ pred.temp_max }}°</span>
                    <span class="temp-min">{{ pred.temp_min }}°</span>
                  </div>
                </div>
              </div>

              <div class="prediction-details">
                <div class="detail-row">
                  <span>湿度:</span>
                  <span>{{ pred.humidity || '-' }}%</span>
                </div>
                <div class="detail-row">
                  <span>降水:</span>
                  <span>{{ pred.precip || '-' }}mm</span>
                </div>
                <div class="detail-row">
                  <span>风力:</span>
                  <span>{{ pred.wind_dir_day }} {{ pred.wind_scale_day }}</span>
                </div>
              </div>

              <!-- Comparison with actual -->
              <div v-if="actualWeather" class="prediction-comparison">
                <div class="shadcn-divider"></div>
                <div class="comparison-title">与实际对比</div>
                <div class="comparison-grid">
                  <div class="comparison-item">
                    <div class="comparison-label">预测温度</div>
                    <div class="comparison-value">{{ pred.temp_max }}° / {{ pred.temp_min }}°</div>
                  </div>
                  <div class="comparison-item">
                    <div class="comparison-label">实际温度</div>
                    <div class="comparison-value">{{ actualWeather.temp_max }}° / {{ actualWeather.temp_min }}°</div>
                  </div>
                  <div class="comparison-item">
                    <div class="comparison-label">温度误差</div>
                    <div class="comparison-value error">
                      +{{ Math.abs(pred.temp_max - actualWeather.temp_max).toFixed(1) }}°
                    </div>
                  </div>
                  <div class="comparison-item">
                    <div class="comparison-label">天气匹配</div>
                    <div class="comparison-value" :class="pred.text_day === actualWeather.text_day ? 'match' : 'mismatch'">
                      {{ pred.text_day === actualWeather.text_day ? '✓ 匹配' : '✗ 不匹配' }}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <el-empty v-else-if="!loading" description="暂无预测记录">
        <template #description>
          <p>选择城市和日期后点击查询</p>
        </template>
      </el-empty>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Search } from '@element-plus/icons-vue'
import { getCities } from '@/api/cities'
import { getWeather } from '@/api/weather'
import { getPredictionsByDate } from '@/api/predictions'

const router = useRouter()
const loading = ref(false)
const cities = ref([])
const selectedCityId = ref(null)
const targetDate = ref(new Date().toISOString().split('T')[0])
const predictions = ref([])
const actualWeather = ref(null)

const cityName = computed(() => {
  const city = cities.value.find(c => c.id === selectedCityId.value)
  return city?.name || ''
})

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

const loadPredictions = async () => {
  if (!selectedCityId.value || !targetDate.value) {
    return
  }

  loading.value = true
  try {
    const result = await getPredictionsByDate(selectedCityId.value, targetDate.value)
    predictions.value = result.predictions || []

    // 计算提前天数
    const target = new Date(targetDate.value)
    predictions.value = predictions.value.map(p => ({
      ...p,
      lead_days: Math.floor((target - new Date(p.prediction_date)) / (1000 * 60 * 60 * 24))
    }))

    // 获取实际天气
    const weatherResult = await getWeather(selectedCityId.value, {
      start_date: targetDate.value,
      end_date: targetDate.value
    })
    actualWeather.value = weatherResult.data?.[0] || null
  } catch (error) {
    console.error('加载预测失败:', error)
  } finally {
    loading.value = false
  }
}

const getLeadDaysClass = (days) => {
  if (days === 1) return 'lead-1'
  if (days === 2) return 'lead-2'
  return 'lead-3'
}

const getIconUrl = (icon) => {
  if (!icon) return '/QWeather-Icons-1.8.0/icons/999.svg'
  return `/QWeather-Icons-1.8.0/icons/${icon}.svg`
}

onMounted(() => {
  loadCities()
})
</script>

<style scoped>
.prediction-history {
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

.results-header {
  margin-bottom: 24px;
}

/* Predictions Timeline */
.predictions-timeline {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.prediction-item {
  padding: 16px;
  border-left: 4px solid #3b82f6;
}

.prediction-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.prediction-badge {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.prediction-badge.lead-1 {
  background-color: #dcfce7;
  color: #166534;
}

.prediction-badge.lead-2 {
  background-color: #fef3c7;
  color: #92400e;
}

.prediction-badge.lead-3 {
  background-color: #fee2e2;
  color: #991b1b;
}

.prediction-date {
  font-size: 12px;
  color: #666;
}

.prediction-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.prediction-main {
  display: flex;
  align-items: center;
  gap: 12px;
}

.prediction-weather {
  display: flex;
  flex-direction: column;
}

.prediction-temp {
  display: flex;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
}

.prediction-details {
  display: flex;
  gap: 24px;
  font-size: 14px;
  color: #666;
}

.detail-row {
  display: flex;
  gap: 8px;
}

/* Comparison */
.prediction-comparison {
  margin-top: 8px;
}

.comparison-title {
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 8px;
}

.comparison-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.comparison-item {
  text-align: center;
}

.comparison-label {
  font-size: 12px;
  color: #999;
  margin-bottom: 4px;
}

.comparison-value {
  font-size: 14px;
  font-weight: 500;
}

.comparison-value.error {
  color: #ef4444;
}

.comparison-value.match {
  color: #22c55e;
}

.comparison-value.mismatch {
  color: #f59e0b;
}

@media (max-width: 768px) {
  .comparison-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

/* Weather Icon */
.weather-icon {
  width: 28px;
  height: 28px;
}
</style>