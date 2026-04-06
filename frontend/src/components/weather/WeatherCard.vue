<template>
  <el-card class="weather-card">
    <template #header>
      <div class="card-header">
        <span>{{ weather.record_date }}</span>
        <el-tag>
          <i :class="'qi-' + (weather.weather_icon || '999')" class="weather-icon"></i>
          {{ weather.weather_text }}
        </el-tag>
      </div>
    </template>
    <div class="weather-info">
      <div class="temp-row">
        <span class="temp-max">{{ weather.temp_max }}°C</span>
        <span class="temp-min">{{ weather.temp_min }}°C</span>
      </div>
      <div class="info-row">
        <span>平均温度: {{ weather.temp_avg }}°C</span>
        <span>湿度: {{ weather.humidity_avg }}%</span>
      </div>
    </div>
  </el-card>
</template>

<script setup>
defineProps({
  weather: {
    type: Object,
    required: true
  }
})
</script>

<style scoped>
.weather-card {
  margin-bottom: 10px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.weather-icon {
  margin-right: 5px;
}

.temp-row {
  display: flex;
  gap: 20px;
  margin-bottom: 10px;
}

.temp-max {
  color: #f56c6c;
  font-size: 24px;
  font-weight: bold;
}

.temp-min {
  color: #409eff;
  font-size: 24px;
  font-weight: bold;
}

.info-row {
  display: flex;
  gap: 20px;
  color: #666;
}
</style>