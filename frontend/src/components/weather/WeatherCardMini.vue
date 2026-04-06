<template>
  <div
    class="weather-card-mini shadcn-card"
    :class="{
      compact: !showDetail,
      detail: showDetail,
      'is-today': isToday
    }"
  >
    <!-- 精简版 -->
    <div v-if="!showDetail" class="card-content">
      <div class="card-date">{{ formatDate(weather.record_date) }}</div>
      <div v-if="isToday" class="shadcn-badge shadcn-badge-primary" style="margin-bottom: 4px;">今天</div>
      <div class="w-12 h-12 rounded-full bg-orange-100 flex items-center justify-center card-icon">
        <i :class="'qi-' + weather.icon_day" class="text-xl" :style="getWeatherColor(weather.icon_day)"></i>
      </div>
      <div class="card-weather text-sm">{{ weather.text_day || '-' }}</div>
      <div class="card-temp font-semibold">
        <span class="temp-max">{{ weather.temp_max }}°</span>
        <span class="temp-min ml-1">{{ weather.temp_min }}°</span>
      </div>
      <div v-if="weather.prediction_date" class="collection-hint">
        collected by {{ formatDate(weather.prediction_date) }}
      </div>
    </div>

    <!-- 详情版 -->
    <div v-else class="text-sm">
      <div class="flex items-center justify-between mb-2">
        <span class="font-semibold">{{ formatDate(weather.record_date) }}</span>
        <span v-if="isToday" class="shadcn-badge shadcn-badge-primary">今天</span>
      </div>
      <div class="flex items-center gap-2 mb-3">
        <div class="w-10 h-10 rounded-full bg-orange-100 flex items-center justify-center">
          <i :class="'qi-' + weather.icon_day" class="text-xl" :style="getWeatherColor(weather.icon_day)"></i>
        </div>
        <span class="text-xs">{{ weather.text_day || '-' }}</span>
      </div>
      <div class="text-lg font-semibold mb-3">
        <span class="temp-max">{{ weather.temp_max }}°C</span>
        <span class="temp-min text-sm ml-2">{{ weather.temp_min }}°C</span>
      </div>
      <div class="shadcn-divider"></div>
      <div class="space-y-2 text-xs">
        <div class="flex justify-between">
          <span>湿度:</span>
          <span>{{ weather.humidity || '-' }}%</span>
        </div>
        <div class="flex justify-between">
          <span>降水:</span>
          <span>{{ weather.precip || '-' }}mm</span>
        </div>
        <div class="flex justify-between">
          <span>气压:</span>
          <span>{{ weather.pressure || '-' }}mb</span>
        </div>
        <div class="flex justify-between">
          <span>能见度:</span>
          <span>{{ weather.vis || '-' }}km</span>
        </div>
        <div class="flex justify-between">
          <span>云量:</span>
          <span>{{ weather.cloud || '-' }}%</span>
        </div>
        <div class="flex justify-between">
          <span>UV指数:</span>
          <span>{{ weather.uv_index || '-' }}</span>
        </div>
      </div>
      <div class="shadcn-divider"></div>
      <div class="space-y-2 text-xs">
        <div class="flex justify-between">
          <span>{{ weather.wind_dir_day || '-' }} {{ weather.wind_scale_day || '-' }}</span>
          <span>{{ weather.wind_speed_day || '-' }}km/h</span>
        </div>
      </div>
      <div class="shadcn-divider"></div>
      <div class="space-y-2 text-xs">
        <div class="flex justify-between">
          <span>日出:</span>
          <span>{{ weather.sunrise || '-' }}</span>
        </div>
        <div class="flex justify-between">
          <span>日落:</span>
          <span>{{ weather.sunset || '-' }}</span>
        </div>
        <div class="flex justify-between">
          <span>月相:</span>
          <span>{{ weather.moon_phase || '-' }}</span>
        </div>
      </div>
      <div v-if="weather.prediction_date" class="collection-hint mt-2 text-right">
        data collected by {{ formatDate(weather.prediction_date) }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  weather: {
    type: Object,
    required: true
  },
  isToday: {
    type: Boolean,
    default: false
  },
  showDetail: {
    type: Boolean,
    default: false
  }
})

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}/${date.getDate()}`
}

const getWeatherColor = (icon) => {
  if (!icon) return ''
  const iconNum = parseInt(icon)
  // 晴天 100-103
  if (iconNum >= 100 && iconNum <= 103) {
    return 'color: var(--weather-sunny)'
  }
  // 雨 300-399
  if (iconNum >= 300 && iconNum <= 399) {
    return 'color: var(--weather-rainy)'
  }
  // 多云、阴天等
  return 'color: var(--weather-cloudy)'
}
</script>

<style scoped>
.weather-card-mini {
  transition: all 0.3s ease;
}

.weather-card-mini.compact {
  height: 180px;
  display: flex;
  flex-direction: column;
}

.weather-card-mini.compact .card-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-around;
  height: 100%;
}

.weather-card-mini.compact .card-date {
  font-size: 0.875rem;
  font-weight: 600;
}

.weather-card-mini.compact .card-weather {
  font-size: 0.75rem;
}

.weather-card-mini.compact .card-temp {
  font-size: 0.875rem;
}

.weather-card-mini.detail {
  height: auto;
}
</style>