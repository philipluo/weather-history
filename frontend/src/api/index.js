import axios from 'axios'
import logger from '@/utils/logger'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 请求拦截器
api.interceptors.request.use(
  config => config,
  error => Promise.reject(error)
)

// 响应拦截器
api.interceptors.response.use(
  response => response.data,
  error => {
    logger.error('API Error:', error.response?.data?.detail || error.message)
    return Promise.reject(error)
  }
)

export default api