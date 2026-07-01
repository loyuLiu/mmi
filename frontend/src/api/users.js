import http from './index'

export const ROLE_OPTIONS = [
  { value: 'viewer', label: '讀者' },
  { value: 'editor', label: '編輯' },
  { value: 'super_admin', label: '超級管理員' },
]

export function roleLabel(role) {
  return ROLE_OPTIONS.find((r) => r.value === role)?.label || role
}

export const listUsers = (params) => http.get('/accounts/users/', { params })
export const getUser = (id) => http.get(`/accounts/users/${id}/`)
export const createUser = (data) => http.post('/accounts/users/', data)
export const updateUser = (id, data) =>
  http.patch(`/accounts/users/${id}/`, data)
export const deleteUser = (id) => http.delete(`/accounts/users/${id}/`)
export const resetPassword = (id, newPassword) =>
  http.post(`/accounts/users/${id}/reset-password/`, { new_password: newPassword })
