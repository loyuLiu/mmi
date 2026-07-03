import axios from 'axios'

// 公共分享鏈接專用實例：免登入，關閉全域錯誤提示（由頁面自行處理 403/410）
const shareHttp = axios.create({
  baseURL: import.meta.env.VITE_API_BASE?.replace(/\/api$/, '/api') || '/api',
  timeout: 20000,
})

export const getShareMeta = (token) => shareHttp.get(`/share/${token}/`).then((r) => r.data)

export const unlockShare = (token, password) =>
  shareHttp.post(`/share/${token}/unlock/`, { password }).then((r) => r.data)

export const getShareTree = (token, password, lang) => {
  const headers = password ? { 'X-Share-Password': password } : {}
  const params = lang ? { lang } : {}
  return shareHttp
    .get(`/share/${token}/tree/`, { headers, params })
    .then((r) => r.data)
}

export const getShareSection = (token, sectionId, password) =>
  shareHttp
    .get(`/share/${token}/sections/${sectionId}/`, password ? { headers: { 'X-Share-Password': password } } : {})
    .then((r) => r.data)

export const searchShare = (token, q, password, lang) => {
  const headers = password ? { 'X-Share-Password': password } : {}
  const params = { q }
  if (lang) params.lang = lang
  return shareHttp
    .get(`/share/${token}/search/`, { headers, params })
    .then((r) => r.data)
}

export const getShareChangelogs = (token, password, lang) => {
  const headers = password ? { 'X-Share-Password': password } : {}
  const params = lang ? { lang } : {}
  return shareHttp
    .get(`/share/${token}/changelogs/`, { headers, params })
    .then((r) => r.data)
}

export const getShareCustomerSupports = (token, password, lang) => {
  const headers = password ? { 'X-Share-Password': password } : {}
  const params = lang ? { lang } : {}
  return shareHttp
    .get(`/share/${token}/customer-supports/`, { headers, params })
    .then((r) => r.data)
}
