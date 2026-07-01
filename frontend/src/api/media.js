import http from './index'

export const TYPE_OPTIONS = [
  { value: '', label: '全部' },
  { value: 'image', label: '圖片' },
  { value: 'video', label: '影片' },
  { value: 'file', label: '附件' },
]

export function typeLabel(t) {
  return TYPE_OPTIONS.find((x) => x.value === t)?.label || t
}

export function fmtSize(bytes) {
  if (!bytes) return '0 B'
  const u = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return `${(bytes / Math.pow(1024, i)).toFixed(i ? 1 : 0)} ${u[i]}`
}

export const listMedia = (params) => http.get('/media/', { params })
// 不要手動設定 Content-Type；axios 會為 FormData 自動加上含 boundary 的標頭
export const uploadMedia = (formData) => http.post('/media/', formData)
export const deleteMedia = (id) => http.delete(`/media/${id}/`)
export const renameMedia = (id, original_name) => http.patch(`/media/${id}/`, { original_name })
export const moveMedia = (id, folder) => http.patch(`/media/${id}/`, { folder })
export const batchDeleteMedia = (ids) => http.post('/media/batch-delete/', { ids })
export const batchMoveMedia = (ids, folder) => http.post('/media/batch-move/', { ids, folder })

// ---------- 文件夾 ----------
export const listFolders = (params) => http.get('/media/folders/', { params })
export const createFolder = (data) => http.post('/media/folders/', data)
export const renameFolder = (id, name) => http.patch(`/media/folders/${id}/`, { name })
export const deleteFolder = (id) => http.delete(`/media/folders/${id}/`)
