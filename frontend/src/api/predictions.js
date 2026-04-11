import api from './index'

// 获取某城市某日期的所有预测记录
export const getPredictionsByDate = (cityId, targetDate) =>
  api.get(`/predictions/${cityId}`, { params: { target_date: targetDate } })

// 获取预测准确度分析
export const getPredictionAccuracy = (cityId, days = 30) =>
  api.get(`/predictions/${cityId}/accuracy`, { params: { days } })

// 获取预测矩阵数据（分页）
export const getPredictionMatrix = (cityId, limit = 3, offset = 0) =>
  api.get(`/predictions/${cityId}/matrix`, { params: { limit, offset } })