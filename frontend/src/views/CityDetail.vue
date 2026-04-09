<template>
  <div class="city-detail">
    <!-- Header -->
    <div class="header">
      <div class="header-left">
        <button class="shadcn-btn shadcn-btn-ghost" @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          <span class="ml-2">返回</span>
        </button>
        <div class="divider-v"></div>
        <h1 class="city-title">{{ city?.name }} - 天气详情</h1>
      </div>
      <div class="header-right">
        <span class="text-sm font-medium">{{ showDetail ? '详情版' : '精简版' }}</span>
        <Toggle v-model="showDetail" />
        <span class="text-sm font-medium">{{ showDetail ? '详情版' : '精简版' }}</span>
      </div>
    </div>

    <!-- 上半部分：天气卡片横向展示 -->
    <div class="shadcn-card cards-section">
      <div class="cards-header">
        <h2 class="text-lg font-semibold">天气卡片</h2>
        <div class="text-sm text-gray-500">
          {{ dateRange.start }} ~ {{ dateRange.end }} (共 {{ weatherList.length }} 天)
        </div>
      </div>

      <!-- Cards Container -->
      <div class="cards-container">
        <!-- Left Arrow -->
        <div class="shadcn-nav-arrow" @click="shiftLeft" :class="{ disabled: !canShiftLeft }">
          <el-icon><ArrowLeft /></el-icon>
        </div>

        <!-- Cards Scroll Area -->
        <div class="cards-scroll-container" ref="scrollContainer">
          <div class="cards-scroll" :class="{ 'detail-mode': showDetail }">
            <WeatherCardMini
              v-for="weather in weatherList"
              :key="weather.id"
              :weather="weather"
              :is-today="isToday(weather.record_date)"
              :show-detail="showDetail"
            />
          </div>
        </div>

        <!-- Right Arrow -->
        <div class="shadcn-nav-arrow" @click="shiftRight" :class="{ disabled: !canShiftRight }">
          <el-icon><ArrowRight /></el-icon>
        </div>
      </div>

      <!-- Matrix Link -->
      <div class="matrix-link-wrapper">
        <router-link :to="`/city/${qweatherId}/matrix`" class="matrix-link">
          查看预测矩阵 →
        </router-link>
      </div>
    </div>

    <!-- 下半部分：温度趋势折线图 -->
    <div class="shadcn-card chart-section">
      <div class="chart-header">
        <div>
          <h2 class="text-lg font-semibold">温度趋势</h2>
          <p class="text-sm text-gray-500 mt-1">当前卡片日期范围内的温度变化</p>
        </div>
      </div>
      <div class="chart-content">
        <WeatherChart :data="trendData" v-if="trendData.dates?.length" />
        <el-empty v-else description="暂无数据" />
      </div>
    </div>

    <!-- Footer Info -->
    <div class="shadcn-card footer-section">
      <div class="footer-content">
        <div class="footer-left">
          <el-icon class="text-gray-400"><InfoFilled /></el-icon>
          <div>
            <p class="text-sm font-medium">数据来源：和风天气 API</p>
            <p class="text-xs text-gray-500 mt-1">最后更新：{{ lastUpdate }}</p>
          </div>
        </div>
        <button class="shadcn-btn shadcn-btn-primary" @click="refreshData">
          <el-icon class="mr-2"><Refresh /></el-icon>
          刷新数据
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, ArrowRight, InfoFilled, Refresh } from '@element-plus/icons-vue'
import { getCity } from '@/api/cities'
import { getWeather, getWeatherTrend } from '@/api/weather'
import WeatherChart from '@/components/weather/WeatherChart.vue'
import WeatherCardMini from '@/components/weather/WeatherCardMini.vue'
import Toggle from '@/components/ui/Toggle.vue'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const city = ref(null)
const weatherList = ref([])
const trendData = ref({})
const showDetail = ref(false)

// 和风天气城市ID
const qweatherId = computed(() => route.params.id)

// 日期范围控制
const visibleDays = 10
const shiftStep = 5
const today = new Date()
today.setHours(0, 0, 0, 0)

// 中心日期（用于计算范围）
const centerDate = ref(new Date(today))

// 计算日期范围
const dateRange = computed(() => {
  const start = new Date(centerDate.value)
  start.setDate(start.getDate() - 5)
  const end = new Date(start)
  end.setDate(end.getDate() + visibleDays - 1)
  return {
    start: formatDate(start),
    end: formatDate(end)
  }
})

// 过去天数
const pastDays = computed(() => {
  const start = new Date(centerDate.value)
  start.setDate(start.getDate() - 5)
  const diff = Math.floor((today - start) / (1000 * 60 * 60 * 24))
  return Math.max(0, diff)
})

// 导航控制
const canShiftLeft = computed(() => {
  const start = new Date(centerDate.value)
  start.setDate(start.getDate() - 5 - shiftStep)
  return start >= new Date('2020-01-01') // 限制最早日期
})

const canShiftRight = computed(() => {
  const end = new Date(centerDate.value)
  end.setDate(end.getDate() + 4 + shiftStep)
  return end <= new Date(today.getTime() + 10 * 24 * 60 * 60 * 1000) // 限制最晚日期
})

// 格式化日期
const formatDate = (date) => {
  if (typeof date === 'string') return date
  const d = new Date(date)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

// 判断是否今天
const isToday = (dateStr) => {
  return formatDate(dateStr) === formatDate(today)
}

// 最后更新时间
const lastUpdate = computed(() => {
  if (weatherList.value.length > 0) {
    const latest = weatherList.value.find(w => w.record_date === formatDate(today))
    if (latest?.prediction_date) {
      return `${latest.prediction_date} 采集`
    }
  }
  return '暂无数据'
})

const goBack = () => {
  router.push('/')
}

const loadCity = async () => {
  try {
    city.value = await getCity(route.params.id)
  } catch (error) {
    console.error('加载城市失败:', error)
  }
}

const loadWeather = async () => {
  loading.value = true
  try {
    // 计算日期范围
    const start = new Date(centerDate.value)
    start.setDate(start.getDate() - 5)
    const end = new Date(start)
    end.setDate(end.getDate() + visibleDays - 1)

    const result = await getWeather(route.params.id, {
      start_date: formatDate(start),
      end_date: formatDate(end),
      page: 1,
      page_size: visibleDays
    })
    weatherList.value = result.data || []
  } catch (error) {
    console.error('加载天气失败:', error)
  } finally {
    loading.value = false
  }
}

const loadTrend = async () => {
  try {
    trendData.value = await getWeatherTrend(route.params.id, visibleDays)
  } catch (error) {
    console.error('加载趋势失败:', error)
  }
}

const shiftLeft = () => {
  if (!canShiftLeft.value) return
  centerDate.value = new Date(centerDate.value)
  centerDate.value.setDate(centerDate.value.getDate() - shiftStep)
  loadWeather()
}

const shiftRight = () => {
  if (!canShiftRight.value) return
  centerDate.value = new Date(centerDate.value)
  centerDate.value.setDate(centerDate.value.getDate() + shiftStep)
  loadWeather()
}

const refreshData = async () => {
  await loadWeather()
  await loadTrend()
}

onMounted(() => {
  loadCity()
  loadWeather()
  loadTrend()
})
</script>

<style scoped>
.city-detail {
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

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.divider-v {
  width: 1px;
  height: 24px;
  background-color: hsl(var(--border));
}

.city-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
}

/* Cards Section */
.cards-section {
  padding: 24px;
  margin-bottom: 24px;
}

.cards-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.cards-container {
  display: flex;
  align-items: center;
  gap: 16px;
}

.cards-scroll-container {
  flex: 1;
  overflow-x: auto;
  overflow-y: hidden;
  /* 确保内容不被箭头遮挡 */
  margin: 0 8px;
}

.cards-scroll {
  display: flex;
  gap: 12px;
  transition: gap 0.3s ease;
  padding: 8px 0;
}

.cards-scroll.detail-mode {
  gap: 16px;
}

.matrix-link-wrapper {
  margin-top: 16px;
  text-align: center;
}

.matrix-link {
  display: inline-flex;
  align-items: center;
  padding: 8px 16px;
  font-size: 14px;
  font-weight: 500;
  color: #2563eb;
  text-decoration: none;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.matrix-link:hover {
  background-color: #dbeafe;
}

.cards-footer {
  margin-top: 16px;
  text-align: center;
  font-size: 14px;
  color: #666;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

/* Chart Section */
.chart-section {
  margin-bottom: 24px;
}

.chart-header {
  padding: 16px 24px;
  border-bottom: 1px solid hsl(var(--border));
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.chart-content {
  padding: 24px;
  min-height: 300px;
}

/* Footer Section */
.footer-section {
  padding: 16px 24px;
}

.footer-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.footer-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
</style>