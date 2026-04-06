<template>
  <div class="shadcn-toggle" :class="{ active: modelValue }" @click="toggle"></div>
</template>

<script setup>
const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue'])

const toggle = () => {
  emit('update:modelValue', !props.modelValue)
}
</script>

<style scoped>
/* 样式已在 shadcn.css 中定义 */
</style>