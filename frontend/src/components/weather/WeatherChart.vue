<template>
  <div class="weather-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, watch, onUnmounted } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  data: {
    type: Object,
    required: true
  },
  metrics: {
    type: Array,
    default: () => ['temp_max', 'temp_min', 'temp_avg']
  }
})

const chartRef = ref(null)
let chart = null

const metricConfig = {
  temp_max: { name: '最高温度', color: '#f56c6c', unit: '°C' },
  temp_min: { name: '最低温度', color: '#409eff', unit: '°C' },
  temp_avg: { name: '平均温度', color: '#67c23a', unit: '°C' },
  humidity_avg: { name: '平均湿度', color: '#e6a23c', unit: '%' }
}

const initChart = () => {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  updateChart()
}

const updateChart = () => {
  if (!chart || !props.data) return

  const series = props.metrics.map(metric => ({
    name: metricConfig[metric]?.name || metric,
    type: 'line',
    data: props.data[metric] || [],
    smooth: true,
    itemStyle: { color: metricConfig[metric]?.color || '#999' }
  }))

  const yAxisUnit = props.metrics.length > 0
    ? metricConfig[props.metrics[0]]?.unit || ''
    : ''

  chart.setOption({
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: props.metrics.map(m => metricConfig[m]?.name || m)
    },
    xAxis: {
      type: 'category',
      data: props.data.dates || [],
      axisLabel: {
        rotate: 45
      }
    },
    yAxis: {
      type: 'value',
      name: yAxisUnit
    },
    series,
    grid: {
      bottom: 80
    }
  })
}

watch(() => props.data, updateChart, { deep: true })

onMounted(() => {
  initChart()
  window.addEventListener('resize', () => chart?.resize())
})

onUnmounted(() => {
  chart?.dispose()
  window.removeEventListener('resize', () => chart?.resize())
})
</script>

<style scoped>
.weather-chart {
  width: 100%;
  height: 400px;
}
</style>