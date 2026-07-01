import axios from 'axios'

// 公共分享鏈接專用實例：免登入，關閉全域錯誤提示（由頁面自行處理 403/410）
const shareHttp = axios.create({
  baseURL: import.meta.env.VITE_API_BASE?.replace(/\/api$/, '/api') || '/api',
  timeout: 20000,
})

export const getShareMeta = (token) => shareHttp.get(`/share/${token}/`).then((r) => r.data)

export const unlockShare = (token, password) =>
  shareHttp.post(`/share/${token}/unlock/`, { password }).then((r) => r.data)

export const getShareTree = (token, password) =>
  shareHttp
    .get(`/share/${token}/tree/`, password ? { headers: { 'X-Share-Password': password } } : {})
    .then((r) => r.data)

export const getShareSection = (token, sectionId, password) =>
  shareHttp
    .get(`/share/${token}/sections/${sectionId}/`, password ? { headers: { 'X-Share-Password': password } } : {})
    .then((r) => r.data)

export const searchShare = (token, q, password) =>
  shareHttp
    .get(`/share/${token}/search/`, {
      params: { q },
      headers: password ? { 'X-Share-Password': password } : {},
    })
    .then((r) => r.data)

export const getShareChangelogs = (token, password) =>
  shareHttp
    .get(`/share/${token}/changelogs/`, password ? { headers: { 'X-Share-Password': password } } : {})
    .then((r) => r.data)

export const getShareCustomerSupports = (token, password) =>
  shareHttp
    .get(`/share/${token}/customer-supports/`, password ? { headers: { 'X-Share-Password': password } } : {})
    .then((r) => r.data)
