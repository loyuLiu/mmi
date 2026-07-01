import { defineStore } from 'pinia'
import { getSiteConfig } from '@/api/siteConfig'

export const useSiteConfigStore = defineStore('siteConfig', {
  state: () => ({
    site_name: '',
    site_title: '',
    logo_url: '',
    favicon_url: '',
    footer_copyright: '',
    loaded: false,
  }),
  getters: {
    hasLogo: (s) => !!s.logo_url,
  },
  actions: {
    async load() {
      // 啟動時載入（僅一次，避免與路由守衛重複拉取）
      if (this.loaded) return
      await this.refresh()
    },
    async refresh() {
      // 強制重新拉取並套用（站點設定儲存後呼叫）
      try {
        const d = await getSiteConfig()
        this.site_name = d.site_name
        this.site_title = d.site_title
        this.logo_url = d.logo_url
        this.favicon_url = d.favicon_url
        this.footer_copyright = d.footer_copyright || ''
        this.applyFavicon()
        this.loaded = true
      } catch (e) {
        /* 載入失敗使用預設 */
      }
    },
    applyFavicon() {
      const url = this.favicon_url
      if (!url) return
      let link = document.querySelector("link[rel~='icon']")
      if (!link) {
        link = document.createElement('link')
        link.rel = 'icon'
        document.head.appendChild(link)
      }
      // 加時間戳避免瀏覽器快取舊 favicon
      const sep = url.indexOf('?') >= 0 ? '&' : '?'
      link.href = `${url}${sep}t=${Date.now()}`
    },
  },
})
