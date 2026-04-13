<template>
  <div class="trend-analysis">
    <el-card>
      <template #header>
        <span>趋势分析</span>
      </template>

      <el-form :inline="true" class="filter-form">
        <el-form-item label="时间范围">
          <el-select v-model="days" @change="loadTrend">
            <el-option label="7天" :value="7" />
            <el-option label="14天" :value="14" />
            <el-option label="30天" :value="30" />
          </el-select>
        </el-form-item>
        <el-form-item label="指标">
          <el-checkbox-group v-model="metrics">
            <el-checkbox label="temp_max">最高温度</el-checkbox>
            <el-checkbox label="temp_min">最低温度</el-checkbox>
            <el-checkbox label="temp_avg">平均温度</el-checkbox>
            <el-checkbox label="humidity_avg">平均湿度</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>

      <el-alert type="info" :closable="false" class="tip">
        请从上方搜索框选择城市查看趋势分析
      </el-alert>

      <div v-if="trendData.dates?.length" class="chart-container">
        <WeatherChart :data="trendData" :metrics="metrics" />

        <el-card class="stats-card">
          <template #header>
            <span>天气统计</span>
          </template>
          <div class="weather-stats">
            <el-tag
              v-for="(count, text) in trendData.weather_stats"
              :key="text"
              class="stat-tag"
            >
              {{ text }}: {{ count }}天
            </el-tag>
          </div>
        </el-card>
      </div>

      <el-empty v-else description="请选择城市查看趋势" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getWeatherTrend } from '@/api/weather'
import WeatherChart from '@/components/weather/WeatherChart.vue'
import logger from '@/utils/logger'

const route = useRoute()
const days = ref(14)
const metrics = ref(['temp_max', 'temp_min'])
const trendData = ref({})

const loadTrend = async () => {
  const cityId = route.query.city_id
  if (!cityId) return

  try {
    trendData.value = await getWeatherTrend(cityId, days.value)
  } catch (error) {
    logger.error('加载趋势失败:', error.message)
  }
}

watch(() => route.query.city_id, loadTrend, { immediate: true })
</script>

<style scoped>
.trend-analysis {
  max-width: 1200px;
  margin: 0 auto;
}

.filter-form {
  margin-bottom: 20px;
}

.tip {
  margin-bottom: 20px;
}

.chart-container {
  margin-top: 20px;
}

.stats-card {
  margin-top: 20px;
}

.weather-stats {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.stat-tag {
  font-size: 14px;
}
</style>