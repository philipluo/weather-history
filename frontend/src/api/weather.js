import api from './index'

export const getWeather = (cityId, params) =>
  api.get(`/weather/${cityId}`, { params })

export const getWeatherTrend = (cityId, days = 7, startDate = null, endDate = null) => {
  const params = { days }
  if (startDate) params.start_date = startDate
  if (endDate) params.end_date = endDate
  return api.get(`/weather/trends/${cityId}`, { params })
}