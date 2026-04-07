import api from './index'

export const getCities = (params) => api.get('/cities', { params })

export const searchCities = (keyword, province) =>
  api.get('/cities/search', { params: { keyword, province } })

export const getCity = (id) => api.get(`/cities/${id}`)

export const createCity = (data) => api.post('/cities', data)

export const deleteCity = (id) => api.delete(`/cities/${id}`)

export const toggleFavorite = (id) => api.post(`/cities/${id}/favorite`)