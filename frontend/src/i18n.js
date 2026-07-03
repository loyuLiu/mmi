import { createI18n } from 'vue-i18n'
import zhHant from './locales/zh-hant.json'
import zhHans from './locales/zh-hans.json'
import en from './locales/en.json'
import pt from './locales/pt.json'

const messages = {
  'zh-hant': zhHant,
  'zh-hans': zhHans,
  'en': en,
  'pt': pt,
}

function getDefaultLocale() {
  const saved = localStorage.getItem('locale')
  if (saved && messages[saved]) return saved
  return 'zh-hant'
}

const i18n = createI18n({
  legacy: false,
  locale: getDefaultLocale(),
  fallbackLocale: 'zh-hant',
  messages,
})

export default i18n
