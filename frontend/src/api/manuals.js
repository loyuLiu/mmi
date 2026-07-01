import http from './index'

// ---------- 平臺文檔 ----------
export const listPlatforms = (params) => http.get('/manuals/platforms/', { params })
export const getPlatform = (id) => http.get(`/manuals/platforms/${id}/`)
export const createPlatform = (data) => http.post('/manuals/platforms/', data)
export const updatePlatform = (id, data) => http.patch(`/manuals/platforms/${id}/`, data)
export const deletePlatform = (id) => http.delete(`/manuals/platforms/${id}/`)
export const getPlatformTree = (id) => http.get(`/manuals/platforms/${id}/tree/`)
export const searchPlatform = (id, q) =>
  http.get(`/manuals/platforms/${id}/search/`, { params: { q } })
export const reorderSections = (id, items) =>
  http.post(`/manuals/platforms/${id}/reorder/`, { items })
export const getAccess = (id) => http.get(`/manuals/platforms/${id}/access/`)
export const putAccess = (id, grants) =>
  http.put(`/manuals/platforms/${id}/access/`, { grants })

// ---------- 章節 ----------
export const getSection = (id) => http.get(`/manuals/sections/${id}/`)
export const createSection = (data) => http.post('/manuals/sections/', data)
export const updateSection = (id, data) => http.patch(`/manuals/sections/${id}/`, data)
export const deleteSection = (id) => http.delete(`/manuals/sections/${id}/`)
export const moveSection = (id, data) => http.post(`/manuals/sections/${id}/move/`, data)

// ---------- 更新日志 ----------
export const listChangelogs = (params) => http.get('/manuals/changelogs/', { params })
export const getChangelog = (id) => http.get(`/manuals/changelogs/${id}/`)
export const createChangelog = (data) => http.post('/manuals/changelogs/', data)
export const updateChangelog = (id, data) => http.patch(`/manuals/changelogs/${id}/`, data)
export const deleteChangelog = (id) => http.delete(`/manuals/changelogs/${id}/`)

// ---------- 客服支援 ----------
export const listCustomerSupports = (params) => http.get('/manuals/customer-supports/', { params })
export const getCustomerSupport = (id) => http.get(`/manuals/customer-supports/${id}/`)
export const createCustomerSupport = (data) => http.post('/manuals/customer-supports/', data)
export const updateCustomerSupport = (id, data) => http.patch(`/manuals/customer-supports/${id}/`, data)
export const deleteCustomerSupport = (id) => http.delete(`/manuals/customer-supports/${id}/`)
