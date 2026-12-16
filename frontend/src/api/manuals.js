import http from './index'

// ---------- 平臺文檔 ----------
export const listPlatforms = (params) => http.get('/manuals/platforms/', { params })
export const getPlatform = (id) => http.get(`/manuals/platforms/${id}/`)
export const createPlatform = (data) => http.post('/manuals/platforms/', data)
export const updatePlatform = (id, data) => http.patch(`/manuals/platforms/${id}/`, data)
export const deletePlatform = (id) => http.delete(`/manuals/platforms/${id}/`)
export const getPlatformTree = (id, params = {}) => http.get(`/manuals/platforms/${id}/tree/`, { params })
export const searchPlatform = (id, q, lang) => {
  const params = { q }
  if (lang) params.lang = lang
  return http.get(`/manuals/platforms/${id}/search/`, { params })
}
export const reorderSections = (id, items) =>
  http.post(`/manuals/platforms/${id}/reorder/`, { items })
export const getAccess = (id) => http.get(`/manuals/platforms/${id}/access/`)
export const putAccess = (id, grants) =>
  http.put(`/manuals/platforms/${id}/access/`, { grants })
export const exportPdf = (id, data) =>
  http.post(`/manuals/platforms/${id}/export-pdf/`, data, { responseType: 'blob' })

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

// ---------- 翻譯 ----------
export const listTranslations = (params) => http.get('/manuals/translations/', { params })
export const getTranslation = (id) => http.get(`/manuals/translations/${id}/`)
export const createTranslation = (data) => http.post('/manuals/translations/', data)
export const updateTranslation = (id, data) => http.patch(`/manuals/translations/${id}/`, data)
export const deleteTranslation = (id) => http.delete(`/manuals/translations/${id}/`)
// 新增或更新翻譯（根據是否有 id）
export const upsertTranslation = async (data) => {
  // 移除 undefined 和 null 的 id
  const cleanData = { ...data }
  if (!cleanData.id) {
    delete cleanData.id
  }
  
  if (cleanData.id) {
    return updateTranslation(cleanData.id, cleanData)
  }
  return createTranslation(cleanData)
}

// ---------- 文檔翻譯 ----------
export const listPlatformTranslations = (params) => http.get('/manuals/platform-translations/', { params })
export const getPlatformTranslation = (id) => http.get(`/manuals/platform-translations/${id}/`)
export const createPlatformTranslation = (data) => http.post('/manuals/platform-translations/', data)
export const updatePlatformTranslation = (id, data) => http.patch(`/manuals/platform-translations/${id}/`, data)
export const deletePlatformTranslation = (id) => http.delete(`/manuals/platform-translations/${id}/`)
export const upsertPlatformTranslation = async (data) => {
  const cleanData = { ...data }
  if (!cleanData.id) {
    delete cleanData.id
  }
  
  if (cleanData.id) {
    return updatePlatformTranslation(cleanData.id, cleanData)
  }
  return createPlatformTranslation(cleanData)
}

// ---------- 更新日志翻譯 ----------
export const listChangelogTranslations = (params) => http.get('/manuals/changelog-translations/', { params })
export const getChangelogTranslation = (id) => http.get(`/manuals/changelog-translations/${id}/`)
export const createChangelogTranslation = (data) => http.post('/manuals/changelog-translations/', data)
export const updateChangelogTranslation = (id, data) => http.patch(`/manuals/changelog-translations/${id}/`, data)
export const deleteChangelogTranslation = (id) => http.delete(`/manuals/changelog-translations/${id}/`)
export const upsertChangelogTranslation = async (data) => {
  const cleanData = { ...data }
  if (!cleanData.id) {
    delete cleanData.id
  }
  
  if (cleanData.id) {
    return updateChangelogTranslation(cleanData.id, cleanData)
  }
  return createChangelogTranslation(cleanData)
}

// ---------- 客服支援翻譯 ----------
export const listCustomerSupportTranslations = (params) => http.get('/manuals/customer-support-translations/', { params })
export const getCustomerSupportTranslation = (id) => http.get(`/manuals/customer-support-translations/${id}/`)
export const createCustomerSupportTranslation = (data) => http.post('/manuals/customer-support-translations/', data)
export const updateCustomerSupportTranslation = (id, data) => http.patch(`/manuals/customer-support-translations/${id}/`, data)
export const deleteCustomerSupportTranslation = (id) => http.delete(`/manuals/customer-support-translations/${id}/`)
export const upsertCustomerSupportTranslation = async (data) => {
  const cleanData = { ...data }
  if (!cleanData.id) {
    delete cleanData.id
  }
  
  if (cleanData.id) {
    return updateCustomerSupportTranslation(cleanData.id, cleanData)
  }
  return createCustomerSupportTranslation(cleanData)
}
