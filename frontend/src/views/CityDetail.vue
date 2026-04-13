<template>
  <div class="city-detail">
    <!-- Header - 温暖渐变风格 -->
    <div class="header-warm">
      <div class="header-content">
        <div class="header-left">
          <button class="back-btn-warm" @click="goBack">
            <el-icon><ArrowLeft /></el-icon>
          </button>
          <div class="title-group">
            <h1 class="city-title-warm">{{ city?.name }}</h1>
            <span class="title-subtitle">天气日记</span>
          </div>
        </div>
        <div class="header-right">
          <span class="toggle-label">{{ showDetail ? '详情' : '精简' }}</span>
          <Toggle v-model="showDetail" />
        </div>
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
      <div class="cards-container" ref="scrollContainer" @scroll="handleScroll">
        <div class="cards-scroll" :class="{ 'detail-mode': showDetail }">
          <!-- 左侧占位，用于无限滚动 -->
          <div v-if="isLoadingPast && hasMorePast" class="loading-placeholder">
            <el-icon class="is-loading"><Loading /></el-icon>
            <span>加载中...</span>
          </div>

          <WeatherCardMini
            v-for="weather in weatherList"
            :key="weather.id"
            :weather="weather"
            :is-today="isToday(weather.record_date)"
            :show-detail="showDetail"
          />

          <!-- 右侧占位，用于无限滚动 -->
          <div v-if="isLoadingFuture && hasMoreFuture" class="loading-placeholder">
            <el-icon class="is-loading"><Loading /></el-icon>
            <span>加载中...</span>
          </div>
        </div>
      </div>

      <!-- 预测矩阵入口 -->
      <div class="matrix-link-wrapper">
        <router-link :to="`/city/${qweatherId}/matrix`" class="matrix-link">
          <el-icon class="mr-2"><DataLine /></el-icon>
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
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, InfoFilled, Refresh, Loading, DataLine } from '@element-plus/icons-vue'
import { debounce } from 'lodash-es'
import { getCity } from '@/api/cities'
import { getWeather, getWeatherTrend } from '@/api/weather'
import WeatherChart from '@/components/weather/WeatherChart.vue'
import WeatherCardMini from '@/components/weather/WeatherCardMini.vue'
import Toggle from '@/components/ui/Toggle.vue'
import logger from '@/utils/logger'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const isLoadingPast = ref(false)
const isLoadingFuture = ref(false)
const city = ref(null)
const weatherList = ref([])
const trendData = ref({})
const showDetail = ref(false)
const scrollContainer = ref(null)

// 和风天气城市ID
const qweatherId = computed(() => route.params.id)

// 无限滚动参数
const today = new Date()
today.setHours(0, 0, 0, 0)
const earliestDate = new Date('2020-01-01')
const loadThreshold = 150 // 距离边缘多少像素时触发加载
const batchSize = 10 // 每次加载的天数

// 当前数据覆盖的日期范围
const currentStartDate = ref(null)
const currentEndDate = ref(null)

// 是否还有更多数据可加载
const hasMorePast = computed(() => {
  if (!currentStartDate.value) return false
  return new Date(currentStartDate.value) > earliestDate
})

const hasMoreFuture = computed(() => {
  if (!currentEndDate.value) return false
  return new Date(currentEndDate.value) < today
})

// 计算日期范围显示
const dateRange = computed(() => {
  if (!currentStartDate.value || !currentEndDate.value) {
    return { start: '-', end: '-' }
  }
  return {
    start: currentStartDate.value,
    end: currentEndDate.value
  }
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
    logger.error('加载城市失败:', error.message)
  }
}

// 初始加载天气数据（加载所有可用数据）
const loadWeather = async () => {
  loading.value = true
  try {
    // 不限制日期范围，加载所有数据
    const result = await getWeather(route.params.id, {
      page: 1,
      page_size: 100  // 一次性加载最多100条
    })
    weatherList.value = result.data || []

    // 记录当前日期范围
    if (weatherList.value.length > 0) {
      const dates = weatherList.value.map(w => w.record_date).sort()
      currentStartDate.value = dates[0]
      currentEndDate.value = dates[dates.length - 1]

      // 加载趋势数据
      loadTrend()

      // 滚动到今天的位置
      scrollToToday()
    }
  } catch (error) {
    logger.error('加载天气失败:', error.message)
  } finally {
    loading.value = false
  }
}

// 滚动到今天的位置
const scrollToToday = async () => {
  await nextTick()
  if (!scrollContainer.value || !weatherList.value.length) return

  const todayStr = formatDate(today)
  const todayIndex = weatherList.value.findIndex(w => w.record_date === todayStr)

  if (todayIndex >= 0) {
    // 计算卡片宽度
    const cardWidth = showDetail.value ? 180 : 120
    const gap = showDetail.value ? 16 : 12
    const padding = 16

    // 计算今天的卡片位置
    const todayPosition = padding + todayIndex * (cardWidth + gap)

    // 将今天居中显示
    const containerWidth = scrollContainer.value.clientWidth
    const scrollTo = todayPosition - containerWidth / 2 + cardWidth / 2

    scrollContainer.value.scrollLeft = Math.max(0, scrollTo)
  }
}

// 加载趋势数据（使用当前卡片范围）
const loadTrend = async () => {
  if (!currentStartDate.value || !currentEndDate.value) return
  try {
    const days = Math.ceil((new Date(currentEndDate.value) - new Date(currentStartDate.value)) / (1000 * 60 * 60 * 24)) + 1
    trendData.value = await getWeatherTrend(
      route.params.id,
      days,
      currentStartDate.value,
      currentEndDate.value
    )
  } catch (error) {
    logger.error('加载趋势失败:', error.message)
  }
}

// 加载更早的历史数据
const loadMorePast = async () => {
  if (!hasMorePast.value || isLoadingPast.value) return
  isLoadingPast.value = true

  try {
    const newEnd = new Date(currentStartDate.value)
    newEnd.setDate(newEnd.getDate() - 1)
    const newStart = new Date(newEnd)
    newStart.setDate(newStart.getDate() - batchSize + 1)

    // 防止超出范围
    if (newStart < earliestDate) {
      newStart.setTime(earliestDate.getTime())
    }

    const result = await getWeather(route.params.id, {
      start_date: formatDate(newStart),
      end_date: formatDate(newEnd),
      page: 1,
      page_size: batchSize
    })

    const newData = result.data || []
    if (newData.length > 0) {
      // 插入到数组前面
      weatherList.value = [...newData.sort((a, b) => a.record_date.localeCompare(b.record_date)), ...weatherList.value]
      currentStartDate.value = newData[0].record_date

      // 保持滚动位置（防止跳动）
      await nextTick()
      if (scrollContainer.value) {
        // 计算新增内容的宽度，调整滚动位置
        const cardWidth = showDetail.value ? 180 : 120
        const gap = showDetail.value ? 16 : 12
        const addedWidth = newData.length * (cardWidth + gap)
        scrollContainer.value.scrollLeft += addedWidth
      }

      // 更新趋势图
      loadTrend()
    }
  } catch (error) {
    logger.error('加载历史数据失败:', error.message)
  } finally {
    isLoadingPast.value = false
  }
}

// 加载更新的数据
const loadMoreFuture = async () => {
  if (!hasMoreFuture.value || isLoadingFuture.value) return
  isLoadingFuture.value = true

  try {
    const newStart = new Date(currentEndDate.value)
    newStart.setDate(newStart.getDate() + 1)
    const newEnd = new Date(newStart)
    newEnd.setDate(newEnd.getDate() + batchSize - 1)

    // 防止超出范围
    if (newEnd > today) {
      newEnd.setTime(today.getTime())
    }

    const result = await getWeather(route.params.id, {
      start_date: formatDate(newStart),
      end_date: formatDate(newEnd),
      page: 1,
      page_size: batchSize
    })

    const newData = result.data || []
    if (newData.length > 0) {
      // 插入到数组后面
      weatherList.value = [...weatherList.value, ...newData.sort((a, b) => a.record_date.localeCompare(b.record_date))]
      currentEndDate.value = newData[newData.length - 1].record_date

      // 更新趋势图
      loadTrend()
    }
  } catch (error) {
    logger.error('加载更新数据失败:', error.message)
  } finally {
    isLoadingFuture.value = false
  }
}

// 滚动事件处理（150ms 防抖）
const handleScroll = debounce(() => {
  if (!scrollContainer.value) return

  const { scrollLeft, scrollWidth, clientWidth } = scrollContainer.value

  // 滚动到左边边缘，加载更早数据
  if (scrollLeft < loadThreshold && hasMorePast.value && !isLoadingPast.value) {
    loadMorePast()
  }

  // 滚动到右边边缘，加载更新数据
  if (scrollWidth - scrollLeft - clientWidth < loadThreshold && hasMoreFuture.value && !isLoadingFuture.value) {
    loadMoreFuture()
  }
}, 150)

const refreshData = async () => {
  await loadWeather()
  await loadTrend()
}

onMounted(() => {
  loadCity()
  loadWeather()
})
</script>

<style scoped>
.city-detail {
  max-width: 1400px;
  margin: 0 auto;
  padding: 16px;
}

/* ========================================
   Header - 蓝色渐变风格 (Blue Gradient)
   ======================================== */

.header-warm {
  background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 50%, #bfdbfe 100%);
  border-radius: 16px;
  padding: 24px 28px;
  margin-bottom: 24px;
  box-shadow:
    0 4px 24px rgba(59, 130, 246, 0.15),
    0 1px 3px rgba(0, 0, 0, 0.08);
  position: relative;
  overflow: hidden;
}

/* 微妙的光晕效果 */
.header-warm::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -20%;
  width: 300px;
  height: 300px;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.4) 0%, transparent 70%);
  pointer-events: none;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: relative;
  z-index: 1;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

/* 玻璃态返回按钮 */
.back-btn-warm {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.25s ease;
  color: #1e40af;
  font-size: 18px;
}

.back-btn-warm:hover {
  background: rgba(255, 255, 255, 1);
  box-shadow: 0 0 24px rgba(59, 130, 246, 0.4);
  transform: translateY(-1px);
}

.back-btn-warm:active {
  transform: translateY(0);
}

/* 标题组 */
.title-group {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.city-title-warm {
  font-size: 28px;
  font-weight: 700;
  color: #1e3a8a;
  letter-spacing: 0.02em;
  margin: 0;
  line-height: 1.2;
}

.title-subtitle {
  font-size: 14px;
  font-weight: 500;
  color: #3b82f6;
  opacity: 0.85;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toggle-label {
  font-size: 13px;
  font-weight: 500;
  color: #1e40af;
}

/* ========================================
   Cards Section
   ======================================== */

.cards-section {
  padding: 24px;
  margin-bottom: 24px;
  border-radius: 12px;
}

.cards-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.cards-header h2 {
  color: #1f2937;
}

.cards-header .text-gray-500 {
  color: #6b7280;
}

.cards-container {
  overflow-x: auto;
  overflow-y: hidden;
  scroll-behavior: smooth;
  -webkit-overflow-scrolling: touch;
  padding: 8px 0;
  margin-top: 8px;
}

/* 自定义滚动条 - 蓝色调 */
.cards-container::-webkit-scrollbar {
  height: 8px;
}

.cards-container::-webkit-scrollbar-track {
  background: #eff6ff;
  border-radius: 4px;
}

.cards-container::-webkit-scrollbar-thumb {
  background: linear-gradient(135deg, #93c5fd, #3b82f6);
  border-radius: 4px;
}

.cards-container::-webkit-scrollbar-thumb:hover {
  background: linear-gradient(135deg, #3b82f6, #2563eb);
}

.cards-scroll {
  display: flex;
  gap: 12px;
  padding: 8px 16px;
  transition: gap 0.3s ease;
}

.cards-scroll.detail-mode {
  gap: 16px;
}

/* 加载占位符 */
.loading-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-width: 100px;
  padding: 16px;
  color: #1e40af;
  font-size: 12px;
  gap: 8px;
  background: linear-gradient(135deg, #eff6ff, #dbeafe);
  border-radius: 12px;
}

/* Matrix Link - 蓝色风格 */
.matrix-link-wrapper {
  margin-top: 16px;
  text-align: center;
}

.matrix-link {
  display: inline-flex;
  align-items: center;
  padding: 10px 20px;
  font-size: 14px;
  font-weight: 500;
  color: #1e40af;
  text-decoration: none;
  border-radius: 8px;
  background: linear-gradient(135deg, #eff6ff, #dbeafe);
  transition: all 0.2s ease;
  border: 1px solid rgba(59, 130, 246, 0.2);
}

.matrix-link:hover {
  background: linear-gradient(135deg, #dbeafe, #bfdbfe);
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2);
  transform: translateY(-1px);
}

.mr-2 {
  margin-right: 8px;
}

/* ========================================
   Chart Section
   ======================================== */

.chart-section {
  margin-bottom: 24px;
  border-radius: 12px;
}

.chart-header {
  padding: 16px 24px;
  border-bottom: 1px solid hsl(var(--border));
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.chart-header h2 {
  color: #1f2937;
}

.chart-content {
  padding: 24px;
  min-height: 300px;
}

/* ========================================
   Footer Section - 蓝色风格
   ======================================== */

.footer-section {
  padding: 16px 24px;
  border-radius: 12px;
  background: linear-gradient(135deg, #eff6ff 0%, rgba(239, 246, 255, 0.5) 100%);
  border: 1px solid rgba(59, 130, 246, 0.15);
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

.footer-left .text-gray-400 {
  color: #3b82f6;
}

.footer-left .text-sm {
  color: #1e40af;
}

.footer-left .text-xs {
  color: #3b82f6;
}

/* 刷新按钮 - 蓝色风格 */
.footer-content .shadcn-btn-primary {
  background: linear-gradient(135deg, #3b82f6, #2563eb);
  color: white;
  border-radius: 8px;
  font-weight: 500;
}

.footer-content .shadcn-btn-primary:hover {
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.4);
}
</style>