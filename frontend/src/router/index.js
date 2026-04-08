import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '@/views/Dashboard.vue'
import CityDetail from '@/views/CityDetail.vue'
import TrendAnalysis from '@/views/TrendAnalysis.vue'
import PredictionHistory from '@/views/PredictionHistory.vue'
import PredictionAccuracy from '@/views/PredictionAccuracy.vue'
import PredictionMatrix from '@/views/PredictionMatrix.vue'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: Dashboard,
    meta: { title: '仪表盘' }
  },
  {
    path: '/city/:id',
    name: 'CityDetail',
    component: CityDetail,
    meta: { title: '城市详情' }
  },
  {
    path: '/trends',
    name: 'TrendAnalysis',
    component: TrendAnalysis,
    meta: { title: '趋势分析' }
  },
  {
    path: '/predictions',
    name: 'PredictionHistory',
    component: PredictionHistory,
    meta: { title: '预测历史' }
  },
  {
    path: '/accuracy',
    name: 'PredictionAccuracy',
    component: PredictionAccuracy,
    meta: { title: '准确度分析' }
  },
  {
    path: '/city/:id/matrix',
    name: 'PredictionMatrix',
    component: PredictionMatrix,
    meta: { title: '预测矩阵' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title} - 历史天气记录系统`
  next()
})

export default router