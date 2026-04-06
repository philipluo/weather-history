<template>
  <i :class="iconClass" :style="{ fontSize: size + 'px', color: color }"></i>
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
  },
  color: {
    type: String,
    default: '#409eff'
  }
})

const iconClass = computed(() => {
  // qweather-icons 使用 qi-{code} 格式
  return `qi-${props.code || '999'}`
})
</script>

<style scoped>
i {
  display: inline-block;
  line-height: 1;
}
</style>