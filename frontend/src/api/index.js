import axios from 'axios'
import { ElMessage } from 'element-plus'

const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 20000,
})

// 请求：附带 JWT
service.interceptors.request.use((config) => {
  const token = localStorage.getItem('access')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应：统一错误处理 + 401 跳登录
service.interceptors.response.use(
  (response) => {
    // 对于 blob 响应，返回完整响应对象以便获取文件名等头部信息
    if (response.config.responseType === 'blob') {
      return response
    }
    return response.data
  },
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail

    if (status === 401) {
      localStorage.removeItem('access')
      localStorage.removeItem('refresh')
      if (!location.pathname.startsWith('/login')) {
        location.href = '/login'
      }
    } else if (detail) {
      ElMessage.error(typeof detail === 'string' ? detail : '請求失敗')
    }

    return Promise.reject(error)
  }
)

export default service
