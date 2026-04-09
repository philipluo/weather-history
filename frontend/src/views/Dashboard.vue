<template>
  <div class="dashboard">
    <!-- Page Title -->
    <div class="page-header">
      <h1 class="page-title">仪表盘</h1>
      <p class="page-desc">查看系统整体状态和数据概览</p>
    </div>

    <!-- Stats Cards -->
    <div class="stats-grid">
      <!-- 城市数量 -->
      <div class="stat-card shadcn-card">
        <div class="stat-icon blue">
          <el-icon><Location /></el-icon>
        </div>
        <div class="stat-value">{{ stats.cities_count || 0 }}</div>
        <div class="stat-label">城市数量</div>
      </div>

      <!-- 记录总数 -->
      <div class="stat-card shadcn-card">
        <div class="stat-icon green">
          <el-icon><Document /></el-icon>
        </div>
        <div class="stat-value">{{ formatNumber(stats.records_count) }}</div>
        <div class="stat-label">记录总数</div>
      </div>

      <!-- 采集成功率 -->
      <div class="stat-card shadcn-card">
        <div class="stat-icon orange">
          <el-icon><CircleCheck /></el-icon>
        </div>
        <div class="stat-value">{{ formatPercent(stats.fetch_success_rate) }}%</div>
        <div class="stat-label">采集成功率</div>
      </div>

      <!-- 最后采集 -->
      <div class="stat-card shadcn-card">
        <div class="stat-icon purple">
          <el-icon><Clock /></el-icon>
        </div>
        <div class="stat-value text-lg">{{ lastFetchTime }}</div>
        <div class="stat-label">最后采集</div>
      </div>
    </div>

    <!-- Cities Table -->
    <div class="cities-card shadcn-card">
      <div class="cities-header">
        <div>
          <h2 class="card-title">城市列表</h2>
          <p class="card-desc">共 {{ total }} 个城市，点击查看详情</p>
        </div>
        <div class="header-actions">
          <button class="shadcn-btn shadcn-btn-primary" @click="goTo('/predictions')">
            <el-icon class="mr-2"><Clock /></el-icon>
            预测历史
          </button>
          <button class="shadcn-btn shadcn-btn-secondary" @click="goTo('/accuracy')">
            <el-icon class="mr-2"><DataAnalysis /></el-icon>
            准确度分析
          </button>
        </div>
      </div>

      <div class="table-container" v-loading="loading">
        <table class="shadcn-table">
          <thead>
            <tr>
              <th style="width: 40px;"></th>
              <th>城市</th>
              <th>省份</th>
              <th>省会</th>
              <th>记录数</th>
              <th>最新数据</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="city in cities"
              :key="city.id"
              class="city-row"
              @click="goToCity(city)"
            >
              <td>
                <button
                  class="favorite-btn"
                  :class="{ active: city.is_favorite }"
                  @click.stop="handleToggleFavorite(city)"
                  :title="city.is_favorite ? '取消收藏' : '添加收藏'"
                >
                  <el-icon><Star /></el-icon>
                </button>
              </td>
              <td>
                <div class="city-name">
                  <div class="city-icon" :class="getCityColor(city.id)">
                    <el-icon><Location /></el-icon>
                  </div>
                  <span>{{ city.name }}</span>
                </div>
              </td>
              <td>{{ city.province }}</td>
              <td>
                <span v-if="city.is_capital" class="shadcn-badge shadcn-badge-success">是</span>
                <span v-else class="shadcn-badge shadcn-badge-secondary">否</span>
              </td>
              <td>{{ city.record_count || '-' }}</td>
              <td class="text-muted">{{ formatDateShort(city.latest_date) }}</td>
              <td>
                <button class="shadcn-btn shadcn-btn-ghost text-blue" @click.stop="goToCity(city)">
                  <el-icon><View /></el-icon>
                  查看
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      <div class="pagination-wrapper">
        <div class="pagination">
          <button class="page-btn" :disabled="page === 1" @click="prevPage">
            <el-icon><ArrowLeft /></el-icon>
          </button>
          <button
            v-for="p in displayedPages"
            :key="p"
            class="page-btn"
            :class="{ active: p === page }"
            @click="goToPage(p)"
          >
            {{ p }}
          </button>
          <button class="page-btn" :disabled="page >= totalPages" @click="nextPage">
            <el-icon><ArrowRight /></el-icon>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { Location, Document, CircleCheck, Clock, DataAnalysis, View, ArrowLeft, ArrowRight, Star } from '@element-plus/icons-vue'
import { getCities, toggleFavorite } from '@/api/cities'
import api from '@/api/index'

const router = useRouter()
const loading = ref(false)
const cities = ref([])
const stats = ref({})
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const totalPages = computed(() => Math.ceil(total.value / pageSize.value))

const displayedPages = computed(() => {
  const pages = []
  const total = totalPages.value
  const current = page.value

  if (total <= 7) {
    for (let i = 1; i <= total; i++) pages.push(i)
  } else {
    if (current <= 3) {
      for (let i = 1; i <= 4; i++) pages.push(i)
      pages.push('...')
      pages.push(total)
    } else if (current >= total - 2) {
      pages.push(1)
      pages.push('...')
      for (let i = total - 3; i <= total; i++) pages.push(i)
    } else {
      pages.push(1)
      pages.push('...')
      pages.push(current - 1, current, current + 1)
      pages.push('...')
      pages.push(total)
    }
  }

  return pages
})

const lastFetchTime = computed(() => {
  if (!stats.value.last_fetch_time) return '-'
  const date = new Date(stats.value.last_fetch_time)
  return `${date.getMonth() + 1}-${String(date.getDate()).padStart(2, '0')}`
})

const formatNumber = (num) => {
  if (!num) return '0'
  return num.toLocaleString()
}

const formatPercent = (rate) => {
  if (!rate) return '0.0'
  return (rate * 100).toFixed(1)
}

const formatDateShort = (dateStr) => {
  if (!dateStr) return '-'
  const parts = dateStr.split('-')
  return `${parts[1]}-${parts[2]}`
}

const getCityColor = (id) => {
  const colors = ['blue', 'green', 'orange', 'purple', 'red', 'cyan', 'pink', 'yellow']
  return colors[id % colors.length]
}

const handleToggleFavorite = async (city) => {
  try {
    await toggleFavorite(city.qweather_id)
    // 更新本地状态并重新排序
    city.is_favorite = !city.is_favorite
    // 重新加载列表以正确排序
    await loadCities()
  } catch (error) {
    console.error('切换收藏失败:', error)
  }
}

const loadCities = async () => {
  loading.value = true
  try {
    const result = await getCities({ page: page.value, page_size: pageSize.value })
    cities.value = result.data || []
    total.value = result.total || 0
  } catch (error) {
    console.error('加载城市失败:', error)
  } finally {
    loading.value = false
  }
}

const loadStats = async () => {
  try {
    stats.value = await api.get('/admin/stats')
  } catch (error) {
    console.error('加载统计失败:', error)
  }
}

const goToCity = (city) => {
  router.push(`/city/${city.qweather_id}`)
}

const goTo = (path) => {
  router.push(path)
}

const prevPage = () => {
  if (page.value > 1) {
    page.value--
    loadCities()
  }
}

const nextPage = () => {
  if (page.value < totalPages.value) {
    page.value++
    loadCities()
  }
}

const goToPage = (p) => {
  if (p !== '...' && p !== page.value) {
    page.value = p
    loadCities()
  }
}

onMounted(() => {
  loadCities()
  loadStats()
})
</script>

<style scoped>
.dashboard {
  max-width: 1400px;
  margin: 0 auto;
  padding: 16px;
}

/* Page Header */
.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 1.5rem;
  font-weight: 600;
  color: #1f2937;
}

.page-desc {
  font-size: 0.875rem;
  color: #6b7280;
  margin-top: 4px;
}

/* Stats Grid */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  padding: 20px;
  text-align: center;
  transition: all 0.2s ease;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 12px;
  font-size: 1.25rem;
}

.stat-icon.blue {
  background-color: #dbeafe;
  color: #2563eb;
}

.stat-icon.green {
  background-color: #dcfce7;
  color: #16a34a;
}

.stat-icon.orange {
  background-color: #ffedd5;
  color: #ea580c;
}

.stat-icon.purple {
  background-color: #f3e8ff;
  color: #9333ea;
}

.stat-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: #1f2937;
  line-height: 1;
}

.stat-value.text-lg {
  font-size: 1.25rem;
}

.stat-label {
  font-size: 0.875rem;
  color: #6b7280;
  margin-top: 8px;
}

/* Cities Card */
.cities-card {
  padding: 0;
}

.cities-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  border-bottom: 1px solid hsl(var(--border));
}

.card-title {
  font-size: 1.125rem;
  font-weight: 600;
}

.card-desc {
  font-size: 0.875rem;
  color: #6b7280;
  margin-top: 4px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.mr-2 {
  margin-right: 8px;
}

/* Table */
.table-container {
  overflow-x: auto;
}

.shadcn-table {
  width: 100%;
  border-collapse: collapse;
}

.shadcn-table th {
  text-align: left;
  padding: 12px 16px;
  font-size: 0.75rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #6b7280;
  background-color: #f9fafb;
  border-bottom: 1px solid hsl(var(--border));
}

.shadcn-table td {
  padding: 12px 16px;
  border-bottom: 1px solid hsl(var(--border));
}

.city-row {
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.city-row:hover {
  background-color: #f9fafb;
}

.city-name {
  display: flex;
  align-items: center;
  gap: 12px;
  font-weight: 500;
}

.city-icon {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.city-icon.blue { background-color: #dbeafe; color: #2563eb; }
.city-icon.green { background-color: #dcfce7; color: #16a34a; }
.city-icon.orange { background-color: #ffedd5; color: #ea580c; }
.city-icon.purple { background-color: #f3e8ff; color: #9333ea; }
.city-icon.red { background-color: #fee2e2; color: #dc2626; }
.city-icon.cyan { background-color: #cffafe; color: #0891b2; }
.city-icon.pink { background-color: #fce7f3; color: #db2777; }
.city-icon.yellow { background-color: #fef9c3; color: #ca8a04; }

.text-muted {
  color: #9ca3af;
}

.text-blue {
  color: #2563eb;
}

/* Pagination */
.pagination-wrapper {
  padding: 16px;
  border-top: 1px solid hsl(var(--border));
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.page-btn {
  min-width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  border: 1px solid hsl(var(--border));
  background-color: white;
  cursor: pointer;
  font-size: 0.875rem;
  transition: all 0.15s ease;
}

.page-btn:hover:not(:disabled) {
  background-color: #f9fafb;
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-btn.active {
  background-color: #1f2937;
  color: white;
  border-color: #1f2937;
}

/* Favorite Button */
.favorite-btn {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  border: none;
  background-color: transparent;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #d1d5db;
  transition: all 0.15s ease;
}

.favorite-btn:hover {
  background-color: #fef3c7;
  color: #f59e0b;
}

.favorite-btn.active {
  color: #f59e0b;
}

.favorite-btn.active:hover {
  color: #d97706;
}

@media (max-width: 1024px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .cities-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .header-actions {
    width: 100%;
  }

  .header-actions button {
    flex: 1;
  }
}
</style>