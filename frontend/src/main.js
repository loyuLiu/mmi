import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhTw from 'element-plus/es/locale/lang/zh-tw'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import en from 'element-plus/es/locale/lang/en'
import pt from 'element-plus/es/locale/lang/pt'

import App from './App.vue'
import router from './router'
import i18n from './i18n'
import { useSiteConfigStore } from './stores/siteConfig'
import './styles/main.css'

const elementLocales = {
  'zh-hant': zhTw,
  'zh-hans': zhCn,
  'en': en,
  'pt': pt,
}

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)
app.use(i18n)
app.use(ElementPlus, { locale: elementLocales[i18n.global.locale.value] || zhTw })

// 啟動時載入站點設定（logo / favicon / 標題）
useSiteConfigStore().load()

app.mount('#app')
