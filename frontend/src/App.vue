<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="logo">历史天气记录系统</div>
      <CitySearch class="search-box" />
      <div class="nav-links">
        <router-link to="/">仪表盘</router-link>
        <router-link to="/trends">趋势分析</router-link>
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
}

.app-header {
  display: flex;
  align-items: center;
  padding: 0 20px;
  background: #409eff;
  color: white;
}

.logo {
  font-size: 20px;
  font-weight: bold;
}

.search-box {
  margin-left: 40px;
  width: 300px;
}

.nav-links {
  margin-left: auto;
}

.nav-links a {
  color: white;
  margin-left: 20px;
  text-decoration: none;
}

.nav-links a:hover {
  text-decoration: underline;
}

.app-main {
  padding: 20px;
  background: #f5f5f5;
}
</style>