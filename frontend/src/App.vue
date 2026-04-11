<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="header-inner">
        <div class="logo">历史天气记录系统</div>
        <CitySearch class="search-box" />
        <div class="nav-links">
          <router-link to="/">仪表盘</router-link>
          <router-link to="/trends">趋势分析</router-link>
        </div>
      </div>
    </el-header>
    <el-main class="app-main">
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup>
import CitySearch from '@/components/city/CitySearch.vue'
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.app-container {
  min-height: 100vh;
  max-width: 1400px;
  margin: 0 auto;
}

/* ========================================
   Header - 蓝色渐变风格，与 CityDetail 统一
   ======================================== */

.app-header {
  background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 50%, #bfdbfe 100%);
  border-radius: 16px;
  margin: 16px;
  box-shadow:
    0 4px 24px rgba(59, 130, 246, 0.15),
    0 1px 3px rgba(0, 0, 0, 0.08);
  height: auto;
  padding: 20px 24px;
}

.header-inner {
  display: flex;
  align-items: center;
}

.logo {
  font-size: 20px;
  font-weight: 700;
  color: #1e3a8a;
  letter-spacing: -0.01em;
}

.search-box {
  margin-left: 32px;
  width: 280px;
}

/* 搜索框 - 与渐变背景协调 */
.search-box :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.85);
  border-radius: 8px;
  box-shadow: none;
  border: 1px solid rgba(59, 130, 246, 0.2);
}

.search-box :deep(.el-input__wrapper:hover) {
  background: rgba(255, 255, 255, 1);
  border-color: rgba(59, 130, 246, 0.3);
}

.search-box :deep(.el-input__wrapper.is-focus) {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.search-box :deep(.el-input__inner) {
  color: #1e3a8a;
}

.search-box :deep(.el-input__inner::placeholder) {
  color: #6b7280;
}

.nav-links {
  margin-left: auto;
  display: flex;
  gap: 8px;
}

.nav-links a {
  color: #1e40af;
  padding: 8px 16px;
  text-decoration: none;
  border-radius: 6px;
  font-weight: 500;
  transition: all 0.15s ease;
}

.nav-links a:hover {
  background: rgba(59, 130, 246, 0.15);
  text-decoration: none;
}

.nav-links a.router-link-active {
  background: rgba(59, 130, 246, 0.2);
  color: #1e3a8a;
}

/* ========================================
   Main - 浅灰背景
   ======================================== */

.app-main {
  padding: 16px;
  background: #f9fafb;
}
</style>