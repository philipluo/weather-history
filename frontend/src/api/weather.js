import api from './index'

export const getWeather = (cityId, params) =>
  api.get(`/weather/${cityId}`, { params })

export const getWeatherTrend = (cityId, days = 7) =>
  api.get(`/weather/trends/${cityId}`, { params: { days } })