<template>
  <div class="dashboard">
    <!-- Navigation Buttons -->
    <div class="nav-buttons">
      <el-button type="primary" @click="goTo('/predictions')">
        <el-icon class="mr-2"><Clock /></el-icon>
        预测历史
      </el-button>
      <el-button type="success" @click="goTo('/accuracy')">
        <el-icon class="mr-2"><DataAnalysis /></el-icon>
        准确度分析
      </el-button>
    </div>

    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-value">{{ stats.cities_count || 0 }}</div>
          <div class="stat-label">城市数量</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-value">{{ stats.records_count || 0 }}</div>
          <div class="stat-label">记录总数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-value">{{ (stats.fetch_success_rate * 100).toFixed(1) }}%</div>
          <div class="stat-label">采集成功率</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-value">{{ lastFetchTime }}</div>
          <div class="stat-label">最后采集</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="cities-card">
      <template #header>
        <span>城市列表</span>
      </template>
      <el-table :data="cities" v-loading="loading" @row-click="goToCity">
        <el-table-column prop="name" label="城市" />
        <el-table-column prop="province" label="省份" />
        <el-table-column prop="is_capital" label="省会">
          <template #default="{ row }">
            <el-tag v-if="row.is_capital" type="success" size="small">是</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="loadCities"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { Clock, DataAnalysis } from '@element-plus/icons-vue'
import { getCities } from '@/api/cities'
import api from '@/api/index'

const router = useRouter()
const loading = ref(false)
const cities = ref([])
const stats = ref({})
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const lastFetchTime = computed(() => {
  if (!stats.value.last_fetch_time) return '-'
  const date = new Date(stats.value.last_fetch_time)
  return date.toLocaleDateString('zh-CN')
})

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

const goToCity = (row) => {
  router.push(`/city/${row.id}`)
}

const goTo = (path) => {
  router.push(path)
}

onMounted(() => {
  loadCities()
  loadStats()
})
</script>

<style scoped>
.dashboard {
  max-width: 1200px;
  margin: 0 auto;
}

.nav-buttons {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.mr-2 {
  margin-right: 8px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
  padding: 10px;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #409eff;
}

.stat-label {
  color: #666;
  margin-top: 10px;
}

.cities-card {
  margin-top: 20px;
}
</style>