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
      <div class="icon-circle">
        <img :src="getIconUrl(weather.icon_day)" class="weather-icon-compact" />
      </div>
      <div class="card-weather">{{ weather.text_day || '-' }}</div>
      <div class="card-temp">
        <span class="temp-max">{{ formatInt(weather.temp_max) }}°</span>
        <span class="temp-min">{{ formatInt(weather.temp_min) }}°</span>
      </div>
      <div v-if="weather.prediction_date" class="collection-hint">
        collected by {{ formatDate(weather.prediction_date) }} <span class="source-tag">{{ formatSource(weather.data_source) }}</span>
      </div>
    </div>

    <!-- 详情版 -->
    <div v-else class="card-detail-content">
      <div class="detail-header">
        <span class="detail-date">{{ formatDate(weather.record_date) }}</span>
        <span v-if="isToday" class="shadcn-badge shadcn-badge-primary">今天</span>
      </div>
      <div class="detail-icon-row">
        <div class="icon-circle-small">
          <img :src="getIconUrl(weather.icon_day)" class="weather-icon-detail" />
        </div>
        <span class="detail-weather-text">{{ weather.text_day || '-' }}</span>
      </div>
      <div class="detail-temp-row">
        <span class="temp-max">{{ formatInt(weather.temp_max) }}°C</span>
        <span class="temp-min">{{ formatInt(weather.temp_min) }}°C</span>
      </div>
      <div class="shadcn-divider"></div>
      <div class="detail-data-grid">
        <div class="detail-row"><span>湿度:</span><span>{{ formatInt(weather.humidity) }}%</span></div>
        <div class="detail-row"><span>降水:</span><span>{{ formatPrecip(weather.precip) }}mm</span></div>
        <div class="detail-row"><span>气压:</span><span>{{ formatInt(weather.pressure) }}mb</span></div>
        <div class="detail-row"><span>能见度:</span><span>{{ formatInt(weather.vis) }}km</span></div>
        <div class="detail-row"><span>云量:</span><span>{{ formatInt(weather.cloud) }}%</span></div>
        <div class="detail-row"><span>UV指数:</span><span>{{ weather.uv_index || '-' }}</span></div>
      </div>
      <div class="shadcn-divider"></div>
      <div class="detail-data-grid">
        <div class="detail-row"><span>{{ weather.wind_dir_day || '-' }} {{ weather.wind_scale_day || '-' }}</span><span>{{ formatInt(weather.wind_speed_day) }}km/h</span></div>
      </div>
      <div class="shadcn-divider"></div>
      <div class="detail-data-grid">
        <div class="detail-row"><span>日出:</span><span>{{ weather.sunrise || '-' }}</span></div>
        <div class="detail-row"><span>日落:</span><span>{{ weather.sunset || '-' }}</span></div>
        <div class="detail-row"><span>月相:</span><span>{{ weather.moon_phase || '-' }}</span></div>
      </div>
      <div v-if="weather.prediction_date" class="collection-hint">
        data collected by {{ formatDate(weather.prediction_date) }} <span class="source-tag">{{ formatSource(weather.data_source) }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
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

const getIconUrl = (icon) => {
  if (!icon) return '/QWeather-Icons-1.8.0/icons/999.svg'
  return `/QWeather-Icons-1.8.0/icons/${icon}.svg`
}

const formatPrecip = (value) => {
  if (value === null || value === undefined) return '-'
  return value.toFixed(1)
}

const formatInt = (value) => {
  if (value === null || value === undefined) return '-'
  return Math.round(value)
}

const formatSource = (source) => {
  if (!source) return ''
  if (source === 'qweather_api') return '和风'
  return source
}
</script>

<style scoped>
/* 卡片固定宽度 - 精简版和详情版完全一致 */
.weather-card-mini {
  width: 160px;
  min-width: 160px;
  max-width: 160px;
  flex-shrink: 0;
}

/* 精简版 */
.weather-card-mini.compact {
  height: 200px;
}

.weather-card-mini.compact .card-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-around;
  height: 100%;
  padding: 10px;
}

.weather-card-mini.compact .card-date {
  font-size: 1rem;
  font-weight: 700;
}

.weather-card-mini.compact .card-weather {
  font-size: 0.85rem;
  font-weight: 500;
}

.weather-card-mini.compact .card-temp {
  font-size: 1.1rem;
  font-weight: 700;
}

.weather-card-mini.compact .icon-circle {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: linear-gradient(135deg, #fed7aa 0%, #fdba74 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

.weather-card-mini.compact .temp-max {
  color: #ef4444;
}

.weather-card-mini.compact .temp-min {
  color: #3b82f6;
  margin-left: 4px;
}

.weather-icon-compact {
  width: 36px;
  height: 36px;
}

/* 详情版 */
.weather-card-mini.detail {
  height: auto;
}

.weather-card-mini.detail .card-detail-content {
  padding: 10px;
}

.weather-card-mini.detail .detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.weather-card-mini.detail .detail-date {
  font-weight: 700;
}

.weather-card-mini.detail .detail-icon-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.weather-card-mini.detail .icon-circle-small {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #fed7aa 0%, #fdba74 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

.weather-card-mini.detail .detail-weather-text {
  font-size: 0.8rem;
}

.weather-card-mini.detail .detail-temp-row {
  font-size: 1rem;
  font-weight: 700;
  margin-bottom: 8px;
}

.weather-card-mini.detail .temp-max {
  color: #ef4444;
}

.weather-card-mini.detail .temp-min {
  color: #3b82f6;
  margin-left: 6px;
  font-size: 0.85rem;
}

.weather-card-mini.detail .shadcn-divider {
  margin: 6px 0;
}

.weather-card-mini.detail .detail-data-grid {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.weather-card-mini.detail .detail-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
}

.weather-icon-detail {
  width: 28px;
  height: 28px;
}

.collection-hint {
  font-size: 0.65rem;
  color: #999;
  text-align: right;
  margin-top: 6px;
}

.source-tag {
  display: inline-block;
  padding: 1px 4px;
  background-color: #f3f4f6;
  border-radius: 3px;
  font-size: 0.6rem;
  color: #6b7280;
  margin-left: 2px;
}
</style>