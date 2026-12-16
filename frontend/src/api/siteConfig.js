import http from './index'

export const getSiteConfig = () => http.get('/site-config/')
// 注意：不要手動設定 Content-Type，axios 會為 FormData 自動加上含 boundary 的標頭
export const updateSiteConfig = (formData) => http.put('/site-config/', formData)
export const testLDAP = (data) => http.post('/site-config/test-ldap/', data)
