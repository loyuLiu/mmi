const PROVIDERS = {
  mymemory: {
    name: 'MyMemory',
    needsKey: false,
    fields: [],
  },
  google: {
    name: 'Google Translate',
    needsKey: false,
    fields: [],
  },
  tencent: {
    name: '腾讯翻译',
    needsKey: true,
    fields: [
      { key: 'secretId', label: 'SecretId' },
      { key: 'secretKey', label: 'SecretKey' },
    ],
  },
  baidu: {
    name: '百度翻译',
    needsKey: true,
    fields: [
      { key: 'appId', label: 'App ID' },
      { key: 'apiKey', label: 'API Key' },
      { key: 'secretKey', label: 'Secret Key' },
    ],
  },
  volc: {
    name: '火山翻译',
    needsKey: true,
    fields: [
      { key: 'accessKey', label: 'Access Key' },
      { key: 'secretKey', label: 'Secret Key' },
    ],
  },
  aliyun: {
    name: '阿里云翻译',
    needsKey: true,
    fields: [
      { key: 'accessKeyId', label: 'AccessKey ID' },
      { key: 'accessKeySecret', label: 'AccessKey Secret' },
    ],
  },
}

const LANG_MAP = {
  'zh-hant': 'zh-TW',
  'zh-hans': 'zh',
  'en': 'en',
  'pt': 'pt',
}

const ALIYUN_LANG_MAP = {
  'zh-hant': 'zh-tw',
  'zh-hans': 'zh',
  'en': 'en',
  'pt': 'pt',
}

function getProviderList() {
  return Object.entries(PROVIDERS).map(([id, p]) => ({ id, ...p }))
}

function getConfig() {
  try {
    return JSON.parse(localStorage.getItem('translationConfig') || '{}')
  } catch {
    return {}
  }
}

function saveConfig(config) {
  localStorage.setItem('translationConfig', JSON.stringify(config))
}

function getActiveProvider() {
  return getConfig().activeProvider || 'mymemory'
}

function setActiveProvider(provider) {
  const config = getConfig()
  config.activeProvider = provider
  saveConfig(config)
}

function getProviderKeys(provider) {
  return getConfig()[provider] || {}
}

function setProviderKeys(provider, keys) {
  const config = getConfig()
  config[provider] = { ...(config[provider] || {}), ...keys }
  saveConfig(config)
}

// 測試狀態存儲
function getTestStatus(provider) {
  return getConfig()[`${provider}_test`] || null
}

function setTestStatus(provider, status) {
  const config = getConfig()
  config[`${provider}_test`] = status // 'ok' | 'fail' | null
  saveConfig(config)
}

// ---- 翻譯實現 ----

async function translateMyMemory(text, sourceLang, targetLang) {
  const res = await fetch(
    `https://api.mymemory.translated.net/get?q=${encodeURIComponent(text)}&langpair=${sourceLang}|${targetLang}`
  )
  const data = await res.json()
  const result = data.responseData?.translatedText || text
  if (result.includes('MYMEMORY WARNING')) {
    throw new Error('LIMIT')
  }
  return result
}

async function translateGoogle(text, sourceLang, targetLang) {
  return await _proxyTranslate('google', text, sourceLang, targetLang, {})
}

async function translateTencent(text, sourceLang, targetLang) {
  const keys = getProviderKeys('tencent')
  if (!keys.secretId || !keys.secretKey) throw new Error('NO_KEY')
  return await _proxyTranslate('tencent', text, sourceLang, targetLang, keys)
}

async function translateBaidu(text, sourceLang, targetLang) {
  const keys = getProviderKeys('baidu')
  if (!keys.appId || !keys.secretKey) throw new Error('NO_KEY')
  return await _proxyTranslate('baidu', text, sourceLang, targetLang, keys)
}

async function translateVolc(text, sourceLang, targetLang) {
  const keys = getProviderKeys('volc')
  if (!keys.accessKey || !keys.secretKey) throw new Error('NO_KEY')
  return await _proxyTranslate('volc', text, sourceLang, targetLang, keys)
}

async function _proxyTranslate(provider, text, sourceLang, targetLang, keys) {
  const token = localStorage.getItem('access') || ''
  const baseUrl = import.meta.env.VITE_API_BASE || '/api'
  const res = await fetch(`${baseUrl}/site-config/translate/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({
      provider,
      text,
      source_lang: sourceLang,
      target_lang: targetLang,
      keys,
    }),
  })
  const data = await res.json()
  if (data.error) throw new Error(data.error)
  return data.translated || text
}

// ---- 阿里云翻譯（HMAC-SHA1 簽名）----

async function hmacSha1(key, message) {
  const encoder = new TextEncoder()
  const cryptoKey = await crypto.subtle.importKey(
    'raw', encoder.encode(key), { name: 'HMAC', hash: 'SHA-1' }, false, ['sign']
  )
  const sig = await crypto.subtle.sign('HMAC', cryptoKey, encoder.encode(message))
  return btoa(String.fromCharCode(...new Uint8Array(sig)))
}

// 阿里云簽名專用編碼（RFC 3986）
function signEncode(str) {
  return encodeURIComponent(str)
    .replace(/\+/g, '%2B')
    .replace(/\*/g, '%2A')
    .replace(/%7E/g, '~')
}

// 表單 body 編碼（空格用 +）
function bodyEncode(str) {
  return encodeURIComponent(str)
    .replace(/\+/g, '%2B')
    .replace(/\*/g, '%2A')
    .replace(/%7E/g, '~')
    .replace(/%20/g, '+')
}

function getTimestamp() {
  const d = new Date()
  const pad = n => String(n).padStart(2, '0')
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}T${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}Z`
}

async function translateAliyun(text, sourceLang, targetLang) {
  const keys = getProviderKeys('aliyun')
  if (!keys.accessKeyId || !keys.accessKeySecret) throw new Error('NO_KEY')

  const tl = ALIYUN_LANG_MAP[targetLang] || targetLang

  async function doTranslate(srcLang) {
    const params = {
      Format: 'JSON',
      Version: '2018-10-12',
      AccessKeyId: keys.accessKeyId,
      SignatureMethod: 'HMAC-SHA1',
      Timestamp: getTimestamp(),
      SignatureVersion: '1.0',
      SignatureNonce: String(Date.now()) + Math.random().toString(36).slice(2, 8),
      Action: 'TranslateGeneral',
      FormatType: 'text',
      SourceText: text,
      SourceLanguage: srcLang,
      TargetLanguage: tl,
      Scene: 'general',
    }

    const sortedKeys = Object.keys(params).sort()
    const signQuery = sortedKeys.map(k => `${signEncode(k)}=${signEncode(params[k])}`).join('&')
    const stringToSign = `POST&${signEncode('/')}&${signEncode(signQuery)}`
    const signature = await hmacSha1(`${keys.accessKeySecret}&`, stringToSign)

    const bodyQuery = sortedKeys.map(k => `${bodyEncode(k)}=${bodyEncode(params[k])}`).join('&')
    const body = `${bodyQuery}&Signature=${signEncode(signature)}`

    const res = await fetch('https://mt.cn-hangzhou.aliyuncs.com/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' },
      body,
    })
    const data = await res.json()
    console.log('[aliyun] response:', JSON.stringify(data).slice(0, 200))

    if (data.Code && data.Code !== '200') {
      const err = new Error(`[${data.Code}] ${data.Message || 'Unknown error'}`)
      err.code = data.Code
      throw err
    }

    const result = data.Data?.Translated || data.Data?.TranslatedText || ''
    if (!result) throw new Error('翻譯結果為空')
    return result
  }

  try {
    return await doTranslate('auto')
  } catch (e) {
    if (e.code === '10005' || e.message?.includes('10005')) {
      console.warn('[aliyun] auto detect failed, retrying with zh')
      return await doTranslate('zh')
    }
    throw e
  }
}

// ---- 主翻譯函數 ----

const TRANSLATORS = {
  mymemory: translateMyMemory,
  google: translateGoogle,
  tencent: translateTencent,
  baidu: translateBaidu,
  volc: translateVolc,
  aliyun: translateAliyun,
}

async function translate(text, targetLang, options = {}) {
  const provider = options.provider || getActiveProvider()
  const sourceLang = LANG_MAP[options.sourceLang] || options.sourceLang || 'zh-TW'
  const target = LANG_MAP[targetLang] || targetLang

  const fn = TRANSLATORS[provider]
  if (!fn) throw new Error(`Unknown provider: ${provider}`)

  return fn(text, sourceLang, target)
}

async function translateLong(text, targetLang, options = {}) {
  if (!text || text.length === 0) return ''
  const provider = options.provider || getActiveProvider()
  const MAX_LEN = provider === 'mymemory' ? 480 : provider === 'aliyun' ? 2000 : 4000

  if (text.length <= MAX_LEN) {
    return translate(text, targetLang, options)
  }

  const paragraphs = text.split(/\n{2,}/)
  const chunks = []
  let current = ''
  for (const p of paragraphs) {
    if (current.length + p.length + 2 > MAX_LEN) {
      if (current) chunks.push(current)
      if (p.length > MAX_LEN) {
        for (let i = 0; i < p.length; i += MAX_LEN) {
          chunks.push(p.slice(i, i + MAX_LEN))
        }
        current = ''
      } else {
        current = p
      }
    } else {
      current = current ? current + '\n\n' + p : p
    }
  }
  if (current) chunks.push(current)

  const results = []
  for (const chunk of chunks) {
    results.push(await translate(chunk, targetLang, options))
  }
  return results.join('\n\n')
}

export {
  PROVIDERS,
  getProviderList,
  getConfig,
  saveConfig,
  getActiveProvider,
  setActiveProvider,
  getProviderKeys,
  setProviderKeys,
  getTestStatus,
  setTestStatus,
  translate,
  translateLong,
}
