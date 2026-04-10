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
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, InfoFilled, Refresh, Loading } from '@element-plus/icons-vue'
import { getCity } from '@/api/cities'
import { getWeather, getWeatherTrend } from '@/api/weather'
import WeatherChart from '@/components/weather/WeatherChart.vue'
import WeatherCardMini from '@/components/weather/WeatherCardMini.vue'
import Toggle from '@/components/ui/Toggle.vue'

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
    console.error('加载城市失败:', error)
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
    console.error('加载天气失败:', error)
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
    console.error('加载趋势失败:', error)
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
    console.error('加载历史数据失败:', error)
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
    console.error('加载更新数据失败:', error)
  } finally {
    isLoadingFuture.value = false
  }
}

// 滚动事件处理
const handleScroll = () => {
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
}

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
  overflow-x: auto;
  overflow-y: hidden;
  scroll-behavior: smooth;
  -webkit-overflow-scrolling: touch; /* iOS 平滑滚动 */
  padding: 8px 0;
  margin-top: 8px;
}

/* 自定义滚动条样式 */
.cards-container::-webkit-scrollbar {
  height: 8px;
}

.cards-container::-webkit-scrollbar-track {
  background: hsl(var(--muted));
  border-radius: 4px;
}

.cards-container::-webkit-scrollbar-thumb {
  background: hsl(var(--border));
  border-radius: 4px;
}

.cards-container::-webkit-scrollbar-thumb:hover {
  background: hsl(var(--border-hover));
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
  color: hsl(var(--muted-foreground));
  font-size: 12px;
  gap: 8px;
  background: hsl(var(--muted));
  border-radius: 8px;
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