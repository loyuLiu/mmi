import http from './index'

// ---------- 管理端（需登入，編輯以上） ----------
export const listShares = (params) => http.get('/shares/', { params })
export const createShare = (data) => http.post('/shares/', data)
export const updateShare = (token, data) => http.patch(`/shares/${token}/`, data)
export const deleteShare = (token) => http.delete(`/shares/${token}/`)
