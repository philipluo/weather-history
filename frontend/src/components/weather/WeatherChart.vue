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
  }
})

const chartRef = ref(null)
let chart = null

// PrimeVue 风格颜色
const colors = {
  temp_max: '#e91414',  // 红色 - 最高温度
  temp_min: '#0b8bdb'   // 蓝色 - 最低温度
}

const initChart = () => {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  updateChart()
}

const updateChart = () => {
  if (!chart || !props.data) return

  const series = [
    {
      name: '最高温度',
      type: 'line',
      data: props.data.temp_max || [],
      smooth: true,
      symbol: 'circle',
      symbolSize: 8,
      lineStyle: {
        width: 3,
        color: colors.temp_max
      },
      itemStyle: {
        color: colors.temp_max
      },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(233, 20, 20, 0.3)' },
          { offset: 1, color: 'rgba(233, 20, 20, 0.05)' }
        ])
      }
    },
    {
      name: '最低温度',
      type: 'line',
      data: props.data.temp_min || [],
      smooth: true,
      symbol: 'circle',
      symbolSize: 8,
      lineStyle: {
        width: 3,
        color: colors.temp_min
      },
      itemStyle: {
        color: colors.temp_min
      },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(11, 139, 219, 0.3)' },
          { offset: 1, color: 'rgba(11, 139, 219, 0.05)' }
        ])
      }
    }
  ]

  chart.setOption({
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#ddd',
      borderWidth: 1,
      textStyle: {
        color: '#333'
      },
      formatter: (params) => {
        const date = params[0].axisValue
        let html = `<div style="font-weight:600;margin-bottom:8px">${date}</div>`
        params.forEach(p => {
          html += `<div style="display:flex;justify-content:space-between;gap:20px">
            <span>${p.seriesName}</span>
            <span style="font-weight:600">${p.value}°C</span>
          </div>`
        })
        return html
      }
    },
    legend: {
      data: ['最高温度', '最低温度'],
      top: 10,
      textStyle: {
        color: '#666'
      }
    },
    xAxis: {
      type: 'category',
      data: (props.data.dates || []).map(d => {
        // 格式化为 mm/dd
        if (!d) return ''
        const parts = d.split('-')
        return `${parts[1]}/${parts[2]}`
      }),
      axisLine: {
        lineStyle: { color: '#ddd' }
      },
      axisLabel: {
        color: '#666',
        rotate: 0
      },
      axisTick: {
        show: false
      }
    },
    yAxis: {
      type: 'value',
      name: '温度 (°C)',
      nameTextStyle: {
        color: '#666'
      },
      axisLine: {
        show: false
      },
      axisLabel: {
        color: '#666',
        formatter: '{value}°'
      },
      splitLine: {
        lineStyle: {
          color: '#eee',
          type: 'dashed'
        }
      }
    },
    series,
    grid: {
      top: 50,
      left: 60,
      right: 30,
      bottom: 60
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
  height: 300px;
}
</style>