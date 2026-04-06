<template>
  <div class="city-detail">
    <el-page-header @back="goBack" :title="city?.name || '城市详情'">
      <template #content>
        <span class="city-title">{{ city?.name }} - 历史天气</span>
      </template>
    </el-page-header>

    <el-row :gutter="20" class="content-row">
      <el-col :span="16">
        <el-card class="chart-card">
          <template #header>
            <span>温度趋势</span>
          </template>
          <WeatherChart :data="trendData" v-if="trendData.dates?.length" />
          <el-empty v-else description="暂无数据" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="list-card">
          <template #header>
            <span>最近天气</span>
          </template>
          <div v-loading="loading">
            <WeatherCard
              v-for="weather in weatherList"
              :key="weather.id"
              :weather="weather"
            />
            <el-empty v-if="!weatherList.length && !loading" description="暂无数据" />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getCity } from '@/api/cities'
import { getWeather, getWeatherTrend } from '@/api/weather'
import WeatherChart from '@/components/weather/WeatherChart.vue'
import WeatherCard from '@/components/weather/WeatherCard.vue'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const city = ref(null)
const weatherList = ref([])
const trendData = ref({})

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
    const result = await getWeather(route.params.id, { page: 1, page_size: 7 })
    weatherList.value = result.data || []
  } catch (error) {
    console.error('加载天气失败:', error)
  } finally {
    loading.value = false
  }
}

const loadTrend = async () => {
  try {
    trendData.value = await getWeatherTrend(route.params.id, 14)
  } catch (error) {
    console.error('加载趋势失败:', error)
  }
}

onMounted(() => {
  loadCity()
  loadWeather()
  loadTrend()
})
</script>

<style scoped>
.city-detail {
  max-width: 1200px;
  margin: 0 auto;
}

.city-title {
  font-size: 18px;
}

.content-row {
  margin-top: 20px;
}

.chart-card, .list-card {
  min-height: 500px;
}

.list-card {
  max-height: 600px;
  overflow-y: auto;
}
</style>