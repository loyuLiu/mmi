<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { getShareChangelogs, getShareCustomerSupports, getShareMeta, getShareSection, getShareTree, searchShare, unlockShare } from '@/api/publicShare'
import { useSiteConfigStore } from '@/stores/siteConfig'
import SearchBox from '@/components/SearchBox.vue'
import ManualReader from '@/components/ManualReader.vue'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'

const route = useRoute()
const { t, locale } = useI18n()
const token = computed(() => route.params.token)
const site = useSiteConfigStore()

const phase = ref('loading') // loading | password | content | error
const meta = ref(null)
const errorMsg = ref('')
const password = ref('')
const unlockedPassword = ref('')
const submitting = ref(false)

const tree = ref([])
const activeId = ref(null)
const activeSection = ref(null)
const loadingTree = ref(false)
const loadingContent = ref(false)
const tocOpen = ref(false)
const currentLang = ref(locale.value)

const isOriginalLang = computed(() => {
  return currentLang.value === (meta.value?.default_language || 'zh-hant')
})

// 更新日志
const changelogDrawer = ref(false)
const changelogs = ref([])
const loadingChangelogs = ref(false)

// 客服支援
const customerSupportDrawer = ref(false)
const customerSupports = ref([])
const loadingCustomerSupports = ref(false)

// 當前語言的翻譯內容
const translatedPlatformTitle = computed(() => {
  if (!meta.value) return ''
  const trans = meta.value.translations?.find(t => t.language_code === currentLang.value)
  return trans?.title || meta.value.title
})

const translatedPlatformDescription = computed(() => {
  if (!meta.value) return ''
  const trans = meta.value.translations?.find(t => t.language_code === currentLang.value)
  return trans?.description || meta.value.description
})

const translatedTitle = computed(() => {
  if (!activeSection.value) return ''
  const trans = activeSection.value.translations?.find(t => t.language_code === currentLang.value)
  return trans?.title || activeSection.value.title
})

const translatedContentHtml = computed(() => {
  if (!activeSection.value) return ''
  const trans = activeSection.value.translations?.find(t => t.language_code === currentLang.value)
  return trans?.content_html || activeSection.value.content_html
})

const translatedContentMarkdown = computed(() => {
  if (!activeSection.value) return ''
  const trans = activeSection.value.translations?.find(t => t.language_code === currentLang.value)
  return trans?.content_markdown || activeSection.value.content_markdown
})

function getTranslatedChangelogTitle(cl) {
  const trans = cl.translations?.find(t => t.language_code === currentLang.value)
  return trans?.title || cl.title
}

function getTranslatedChangelogContent(cl) {
  const trans = cl.translations?.find(t => t.language_code === currentLang.value)
  return trans?.content || cl.content
}

function getTranslatedCustomerSupportName(cs) {
  const trans = cs.translations?.find(t => t.language_code === currentLang.value)
  return trans?.contact_name || cs.contact_name
}

const availableLanguages = computed(() => {
  return meta.value?.languages || ['zh-hant']
})

const footerCopyright = computed(() => {
  if (meta.value?.footer_copyright) {
    return meta.value.footer_copyright
  }
  return site.footer_copyright || ''
})

function findPath(nodes, targetId, path = []) {
  for (const node of nodes) {
    const currentPath = [...path, { id: node.id, title: node.title }]
    if (node.id === targetId) return currentPath
    if (node.children?.length) {
      const result = findPath(node.children, targetId, currentPath)
      if (result) return result
    }
  }
  return null
}

function flattenTree(nodes, result = []) {
  for (const node of nodes) {
    result.push({ id: node.id, title: node.title })
    if (node.children?.length) flattenTree(node.children, result)
  }
  return result
}

const breadcrumb = computed(() => {
  if (!tree.value.length || !activeId.value) return []
  return findPath(tree.value, activeId.value) || []
})

const flatSections = computed(() => flattenTree(tree.value))

function getExpandedKeys(nodes, level = 0, maxLevel = 2) {
  const keys = []
  if (level >= maxLevel) return keys
  for (const node of nodes) {
    keys.push(node.id)
    if (node.children?.length) {
      keys.push(...getExpandedKeys(node.children, level + 1, maxLevel))
    }
  }
  return keys
}

const expandedKeys = computed(() => getExpandedKeys(tree.value))

const prevSection = computed(() => {
  const idx = flatSections.value.findIndex(s => s.id === activeId.value)
  return idx > 0 ? flatSections.value[idx - 1] : null
})

const nextSection = computed(() => {
  const idx = flatSections.value.findIndex(s => s.id === activeId.value)
  return idx >= 0 && idx < flatSections.value.length - 1 ? flatSections.value[idx + 1] : null
})

async function boot() {
  phase.value = 'loading'
  try {
    meta.value = await getShareMeta(token.value)
    currentLang.value = meta.value.default_language || locale.value
    locale.value = currentLang.value
    if (meta.value.need_password) {
      phase.value = 'password'
    } else {
      await enterContent('')
    }
    applyShareMeta()
  } catch (e) {
    errorMsg.value = e.response?.data?.detail || '分享鏈接不存在或已失效'
    phase.value = 'error'
  }
}

function applyShareMeta() {
  if (meta.value?.title) {
    document.title = meta.value.title
  }
  if (meta.value?.favicon_url) {
    let link = document.querySelector("link[rel~='icon']")
    if (!link) {
      link = document.createElement('link')
      link.rel = 'icon'
      document.head.appendChild(link)
    }
    link.href = meta.value.favicon_url
  }
}

async function submitPassword() {
  if (!password.value) return ElMessage.warning('請輸入密碼')
  submitting.value = true
  try {
    await unlockShare(token.value, password.value)
    unlockedPassword.value = password.value
    await enterContent(unlockedPassword.value)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '密碼錯誤')
  } finally {
    submitting.value = false
  }
}

async function enterContent(pwd) {
  await loadTree(pwd)
  phase.value = 'content'
}

async function loadTree(pwd) {
  loadingTree.value = true
  try {
    const data = await getShareTree(token.value, pwd, currentLang.value)
    tree.value = data.tree || []
    const first = findFirstWithContent(tree.value) || tree.value[0]
    if (first) await selectNode(first.id)
  } finally {
    loadingTree.value = false
  }
}

function switchLang(lang) {
  currentLang.value = lang
}

function findFirstWithContent(nodes) {
  for (const n of nodes) { if (n.has_content) return n; const c = findFirstWithContent(n.children); if (c) return c }
  return null
}

async function selectNode(id) {
  activeId.value = id
  tocOpen.value = false
  loadingContent.value = true
  try {
    activeSection.value = await getShareSection(token.value, id, unlockedPassword.value)
  } catch (e) {
    if (e.response?.status === 403) ElMessage.error('此章節不在分享範圍內')
  } finally {
    loadingContent.value = false
  }
}

function doSearch(q) {
  return searchShare(token.value, q, unlockedPassword.value, currentLang.value)
}

async function openChangelog() {
  changelogDrawer.value = true
  loadingChangelogs.value = true
  try {
    const data = await getShareChangelogs(token.value, unlockedPassword.value, currentLang.value)
    changelogs.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loadingChangelogs.value = false
  }
}

async function openCustomerSupport() {
  customerSupportDrawer.value = true
  loadingCustomerSupports.value = true
  try {
    const data = await getShareCustomerSupports(token.value, unlockedPassword.value, currentLang.value)
    customerSupports.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loadingCustomerSupports.value = false
  }
}

const exportingPdf = ref(false)

async function exportPdf() {
  if (exportingPdf.value) return
  exportingPdf.value = true
  try {
    const res = await fetch(`${import.meta.env.VITE_API_BASE || '/api'}/share/${token.value}/export-pdf/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Share-Password': unlockedPassword.value || '',
      },
      body: JSON.stringify({ language: currentLang.value }),
    })
    if (!res.ok) throw new Error('匯出失敗')

    // 解析后端返回的文件名
    let filename = `${meta.value?.title || 'document'}_${currentLang.value}.pdf`
    const disposition = res.headers.get('Content-Disposition')
    if (disposition) {
      const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/)
      if (utf8Match) {
        filename = decodeURIComponent(utf8Match[1])
      }
    }

    const blob = await res.blob()
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    link.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success(t('platform.exportPdfSuccess'))
  } catch (e) {
    ElMessage.error(t('platform.exportPdfFailed'))
  } finally {
    exportingPdf.value = false
  }
}

watch(currentLang, (newLang) => {
  locale.value = newLang
  if (meta.value && phase.value === 'content') {
    const pwd = unlockedPassword.value || ''
    loadTree(pwd)
  }
  if (meta.value?.translations) {
    const trans = meta.value.translations.find(t => t.language_code === newLang)
    if (trans?.title) document.title = trans.title
  }
})

onMounted(boot)
</script>

<template>
  <!-- 密碼 / 失效 / 載入 -->
  <div v-if="phase !== 'content'" class="gate">
    <el-card class="gate-card">
      <div v-if="phase !== 'password'" class="brand">{{ phase === 'error' ? '⚠️' : '⏳' }}</div>
      <h2 v-if="phase === 'error'">無法存取</h2>
      <h2 v-else-if="phase === 'loading'">載入中…</h2>

      <template v-if="phase === 'password'">
        <img v-if="meta?.platform_logo_url" :src="meta.platform_logo_url" class="gate-logo" :alt="translatedPlatformTitle" />
        <h2>{{ translatedPlatformTitle }}</h2>
        <p class="hint">此文檔受密碼保護，請輸入密碼以查看</p>
        <el-input v-model="password" type="password" show-password placeholder="存取密碼" @keyup.enter="submitPassword" />
        <el-button type="primary" class="unlock-btn" :loading="submitting" @click="submitPassword">解鎖</el-button>
      </template>
      <p v-else class="hint">{{ errorMsg }}</p>
    </el-card>
  </div>

  <!-- 內容 -->
  <div v-else class="reader">
    <div class="mobile-bar">
      <el-button size="small" @click="tocOpen = true">☰ 目錄</el-button>
      <span class="mb-title">{{ translatedPlatformTitle }}</span>
    </div>

    <div class="body">
      <aside class="toc" :class="{ open: tocOpen }">
        <div class="toc-head">
          <img v-if="meta?.platform_logo_url" :src="meta.platform_logo_url" class="toc-logo" :alt="translatedPlatformTitle" />
          <a v-if="meta?.website_url" :href="meta.website_url" target="_blank" class="toc-title-link">
            <span class="toc-title">{{ translatedPlatformTitle }}</span>
          </a>
          <span v-else class="toc-title">{{ translatedPlatformTitle }}</span>
          <el-button class="toc-close" link @click="tocOpen = false">✕</el-button>
        </div>
        <div v-loading="loadingTree" class="toc-body">
          <el-tree
            :data="tree"
            node-key="id"
            :highlight-current="true"
            :current-node-key="activeId"
            :expand-on-click-node="false"
            :default-expanded-keys="expandedKeys"
            @node-click="(n) => selectNode(n.id)"
          >
            <template #default="{ data: n }">
              <span>{{ n.title }}</span>
            </template>
          </el-tree>
        </div>
      </aside>
      <div v-if="tocOpen" class="toc-mask" @click="tocOpen = false" />

      <main class="main">
        <div class="main-head">
          <div class="head-search">
            <SearchBox :search="doSearch" @select="(r) => selectNode(r.id)" />
          </div>
          <div class="head-actions">
            <el-button
              v-if="meta?.allow_export_pdf"
              size="small"
              type="info"
              plain
              :loading="exportingPdf"
              @click="exportPdf"
            >
              📄 {{ $t('platform.exportPdf') }}
            </el-button>
            <el-button
              v-if="meta?.customer_support_count"
              size="small"
              type="success"
              plain
              @click="openCustomerSupport"
            >
              🎧 {{ $t('share.customerSupport') }}（{{ meta.customer_support_count }}）
            </el-button>
            <el-button
              v-if="meta?.changelog_count"
              size="small"
              type="primary"
              plain
              @click="openChangelog"
            >
              📋 {{ $t('share.changelog') }}（{{ meta.changelog_count }}）
            </el-button>
            <LanguageSwitcher
              :platform-languages="availableLanguages"
              v-model="currentLang"
              size="small"
            />
          </div>
        </div>
        <div v-loading="loadingContent" class="main-scroll">
          <ManualReader
            v-if="activeSection"
            :title="translatedTitle"
            :content-html="translatedContentHtml"
            :content-markdown="translatedContentMarkdown"
            :breadcrumb="breadcrumb"
            :prev-section="prevSection"
            :next-section="nextSection"
            @navigate="selectNode"
          />
          <el-empty v-else description="請從左側選擇章節" />
        </div>
      </main>
    </div>

    <!-- 更新日志抽屜 -->
    <el-drawer
      v-model="changelogDrawer"
      :title="`${$t('share.changelog')} — ${translatedPlatformTitle}`"
      :size="480"
      direction="rtl"
    >
      <div v-loading="loadingChangelogs">
        <div v-if="!changelogs.length && !loadingChangelogs" class="cl-empty">
          {{ $t('changelog.empty') }}
        </div>
        <el-timeline v-else>
          <el-timeline-item
            v-for="cl in changelogs"
            :key="cl.id"
            :timestamp="cl.created_at?.slice(0, 16).replace('T', ' ')"
            placement="top"
          >
            <el-card shadow="never">
              <div class="cl-title">{{ getTranslatedChangelogTitle(cl) }}</div>
              <div class="cl-meta">
                <span v-if="cl.created_by">{{ cl.created_by.replace(/（.*?）/, '') }}</span>
              </div>
              <div v-if="getTranslatedChangelogContent(cl)" class="cl-content">{{ getTranslatedChangelogContent(cl) }}</div>
            </el-card>
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>

    <!-- 客服支援抽屜 -->
    <el-drawer
      v-model="customerSupportDrawer"
      :title="`${$t('share.customerSupport')} — ${translatedPlatformTitle}`"
      :size="480"
      direction="rtl"
    >
      <div v-loading="loadingCustomerSupports">
        <div v-if="!customerSupports.length && !loadingCustomerSupports" class="cs-empty">
          {{ $t('customerSupport.empty') }}
        </div>
        <div v-else class="cs-list">
          <el-card v-for="cs in customerSupports" :key="cs.id" shadow="never" class="cs-card">
            <div class="cs-name">{{ getTranslatedCustomerSupportName(cs) }}</div>
            <div v-if="cs.phone" class="cs-info">
              <span class="cs-label">{{ $t('customerSupport.phone') }}：</span>
              <span>{{ cs.phone }}</span>
            </div>
            <div v-if="cs.email" class="cs-info">
              <span class="cs-label">{{ $t('customerSupport.email') }}：</span>
              <span>{{ cs.email }}</span>
            </div>
            <div v-if="cs.wechat_id" class="cs-info">
              <span class="cs-label">{{ $t('customerSupport.wechatId') }}：</span>
              <span>{{ cs.wechat_id }}</span>
            </div>
            <div v-if="cs.wechat_qrcode_url" class="cs-qrcode">
              <el-image
                :src="cs.wechat_qrcode_url"
                :preview-src-list="[cs.wechat_qrcode_url]"
                fit="contain"
                style="width:160px;height:160px;border-radius:8px;border:1px solid #e5e6eb;"
              />
            </div>
          </el-card>
        </div>
      </div>
    </el-drawer>

    <!-- 頁脚版權 -->
    <footer v-if="footerCopyright" class="share-footer">
      © {{ new Date().getFullYear() }} {{ footerCopyright }}
    </footer>
  </div>
</template>

<style scoped>
.gate {
  min-height: 100vh; display: flex; align-items: center; justify-content: center;
  background: #f5f6f7;
}
.gate-card { width: 400px; border-radius: 12px; text-align: center; padding: 12px; }
.brand { font-size: 40px; margin-bottom: 8px; }
.gate-card h2 { margin: 8px 0; }
.gate-logo { width: 64px; height: 64px; object-fit: contain; border-radius: 8px; margin-bottom: 8px; }
.hint { color: #86909c; margin: 8px 0 16px; }
.unlock-btn { width: 100%; margin-top: 12px; }

/* 閱讀佈局 */
.reader { display: flex; flex-direction: column; height: 100vh; padding: 8px; gap: 8px; }
.mobile-bar { display: none; align-items: center; gap: 12px; padding: 8px 12px; background: #fff; border-radius: 8px; }
.mb-title { font-weight: 600; }
.body { flex: 1; display: flex; gap: 12px; min-height: 0; }
.toc {
  width: 280px; flex-shrink: 0; background: #fff; border-radius: 8px;
  display: flex; flex-direction: column; overflow: hidden;
}
.toc-head { display: flex; align-items: center; gap: 8px; padding: 14px 16px 6px; border-bottom: 1px solid #f0f0f0; margin-bottom: 8px; }
.toc-title { font-weight: 600; flex: 1; }
.toc-title-link { text-decoration: none; color: inherit; display: flex; flex: 1; }
.toc-title-link:hover .toc-title { color: #165dff; }
.toc-logo { width: 28px; height: 28px; object-fit: contain; border-radius: 4px; flex-shrink: 0; }
.toc-close { display: none; }
.toc-search { padding: 0 12px 8px; }
.toc-body { flex: 1; overflow: auto; padding: 0 16px 12px 16px; }
.toc-body :deep(.el-tree-node__label) { color: #1f2329; }
.main { flex: 1; min-width: 0; background: #fff; border-radius: 8px; overflow: hidden; display: flex; flex-direction: column; }
.main-head {
  display: flex;
  align-items: center;
  padding: 12px 32px;
  background: #fff;
  border-bottom: 1px solid #f0f0f0;
  flex-shrink: 0;
  position: sticky;
  top: 0;
  z-index: 10;
}
.head-search { flex: 1; max-width: 400px; margin: 0 auto; }
.head-actions { display: flex; gap: 8px; margin-left: auto; }
.main-scroll { flex: 1; overflow: auto; padding: 28px 32px; }
.muted { color: #c0c4cc; }
.toc-mask { display: none; }

/* 更新日志抽屜 */
.cl-empty { color: #86909c; text-align: center; padding: 40px 0; }
.cl-title { font-weight: 600; font-size: 15px; }
.cl-meta { font-size: 12px; color: #86909c; margin-top: 4px; }
.cl-content { font-size: 14px; color: #4e5969; margin-top: 8px; line-height: 1.7; white-space: pre-wrap; }

/* 客服支援抽屜 */
.cs-empty { color: #86909c; text-align: center; padding: 40px 0; }
.cs-list { display: flex; flex-direction: column; gap: 12px; }
.cs-card { border-radius: 8px; }
.cs-card :deep(.el-card__body) { padding: 16px; }
.cs-name { font-weight: 600; font-size: 15px; margin-bottom: 8px; }
.cs-info { font-size: 14px; color: #4e5969; margin-top: 4px; }
.cs-label { color: #86909c; }
.cs-qrcode { margin-top: 12px; text-align: center; }

/* 頁脚 */
.share-footer {
  text-align: center;
  padding: 12px 24px;
  color: #86909c;
  font-size: 12px;
  border-top: 1px solid #e5e6eb;
  background: transparent;
  border-radius: 8px;
  margin-top: 8px;
}

@media (max-width: 900px) {
  .mobile-bar { display: flex; }
  .toc {
    position: fixed; top: 0; left: 0; bottom: 0;
    width: 86%; max-width: 320px; z-index: 200; border-radius: 0;
    transform: translateX(-100%); transition: transform 0.25s;
  }
  .toc.open { transform: translateX(0); box-shadow: 2px 0 16px rgba(0,0,0,.12); }
  .toc-close { display: inline-flex; }
  .toc-mask { display: block; position: fixed; inset: 0; z-index: 150; background: rgba(0,0,0,.35); }
  .main-scroll { padding: 18px 16px; }
  .main-head { padding: 12px 16px 0; }
}
</style>
