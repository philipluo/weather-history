<template>
  <img :src="iconUrl" :style="{ width: size + 'px', height: size + 'px' }" />
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  code: {
    type: String,
    default: '999'  // 默认未知天气
  },
  size: {
    type: Number,
    default: 32
  }
})

const iconUrl = computed(() => {
  return `/QWeather-Icons-1.8.0/icons/${props.code || '999'}.svg`
})
</script>

<style scoped>
img {
  display: inline-block;
}
</style>