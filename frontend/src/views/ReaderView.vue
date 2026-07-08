<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getPlatform, getPlatformTree, getSection, listChangelogs, listCustomerSupports, searchPlatform } from '@/api/manuals'
import { useSiteConfigStore } from '@/stores/siteConfig'
import SearchBox from '@/components/SearchBox.vue'
import ManualReader from '@/components/ManualReader.vue'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'

const route = useRoute()
const { locale } = useI18n()
const site = useSiteConfigStore()
const platformKey = computed(() => route.params.slug)

const platform = ref(null)
const tree = ref([])
const activeId = ref(null)
const activeSection = ref(null)
const loadingTree = ref(false)
const loadingContent = ref(false)
const tocOpen = ref(false)
const currentLang = ref(locale.value)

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
  if (!platform.value) return ''
  const trans = platform.value.translations?.find(t => t.language_code === currentLang.value)
  return trans?.title || platform.value.title
})

const translatedPlatformDescription = computed(() => {
  if (!platform.value) return ''
  const trans = platform.value.translations?.find(t => t.language_code === currentLang.value)
  return trans?.description || platform.value.description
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

const isOriginalLang = computed(() => {
  return currentLang.value === (platform.value?.default_language || 'zh-hant')
})

const footerCopyright = computed(() => {
  if (platform.value?.footer_copyright) {
    return platform.value.footer_copyright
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

const prevSection = computed(() => {
  const idx = flatSections.value.findIndex(s => s.id === activeId.value)
  return idx > 0 ? flatSections.value[idx - 1] : null
})

const nextSection = computed(() => {
  const idx = flatSections.value.findIndex(s => s.id === activeId.value)
  return idx >= 0 && idx < flatSections.value.length - 1 ? flatSections.value[idx + 1] : null
})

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

async function loadPlatform() {
  platform.value = await getPlatform(platformKey.value)
  currentLang.value = platform.value.default_language || 'zh-hant'
  await loadTree(true)
}

async function loadTree(selectFirst = false, lang = null) {
  loadingTree.value = true
  try {
    const params = {}
    if (lang) params.lang = lang
    tree.value = await getPlatformTree(platformKey.value, params)
    if (selectFirst) {
      const first = findFirstWithContent(tree.value)
      if (first) await selectNode(first.id)
    }
  } finally {
    loadingTree.value = false
  }
}

function findFirstWithContent(nodes) {
  for (const n of nodes) {
    if (n.has_content) return n
    const c = findFirstWithContent(n.children)
    if (c) return c
  }
  return null
}

async function selectNode(id) {
  activeId.value = id
  tocOpen.value = false
  loadingContent.value = true
  try {
    activeSection.value = await getSection(id)
  } finally {
    loadingContent.value = false
  }
}

function doSearch(q) {
  const lang = isOriginalLang.value ? null : currentLang.value
  return searchPlatform(platformKey.value, q, lang)
}

async function openChangelog() {
  changelogDrawer.value = true
  loadingChangelogs.value = true
  try {
    const lang = isOriginalLang.value ? null : currentLang.value
    const data = await listChangelogs({ platform: platform.value.id, lang })
    changelogs.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loadingChangelogs.value = false
  }
}

async function openCustomerSupport() {
  customerSupportDrawer.value = true
  loadingCustomerSupports.value = true
  try {
    const lang = isOriginalLang.value ? null : currentLang.value
    const data = await listCustomerSupports({ platform: platform.value.id, lang })
    customerSupports.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loadingCustomerSupports.value = false
  }
}

watch(() => route.params.slug, (v) => { if (v) loadPlatform() })
watch(currentLang, (newLang) => {
  if (platform.value) {
    loadTree(false, isOriginalLang.value ? null : newLang)
  }
})
onMounted(loadPlatform)
</script>

<template>
  <div class="reader">
    <!-- 行動端頂部 -->
    <div class="mobile-bar">
      <el-button size="small" @click="tocOpen = true">☰ 目錄</el-button>
      <span class="mb-title">{{ translatedPlatformTitle }}</span>
    </div>

    <div class="body">
      <!-- 左：章節樹 -->
      <aside class="toc" :class="{ open: tocOpen }">
        <div class="toc-head">
          <img v-if="platform?.logo_url" :src="platform.logo_url" class="toc-logo" :alt="translatedPlatformTitle" />
          <a v-if="platform?.website_url" :href="platform.website_url" target="_blank" class="toc-title-link">
            <span class="toc-title">{{ translatedPlatformTitle || '載入中…' }}</span>
          </a>
          <span v-else class="toc-title">{{ translatedPlatformTitle || '載入中…' }}</span>
          <el-button class="toc-close" link @click="tocOpen = false">✕</el-button>
        </div>
        <div v-loading="loadingTree" class="toc-body">
          <el-tree
            v-if="tree.length"
            :data="tree"
            node-key="id"
            :highlight-current="true"
            :current-node-key="activeId"
            :expand-on-click-node="false"
            :default-expanded-keys="expandedKeys"
            @node-click="(n) => selectNode(n.id)"
          >
            <template #default="{ data: n }">
              <span class="tnode">{{ n.title }}</span>
            </template>
          </el-tree>
          <el-empty v-else :image-size="50" description="（尚無章節）" />
        </div>
      </aside>
      <div v-if="tocOpen" class="toc-mask" @click="tocOpen = false" />

      <!-- 中：正文 -->
      <main class="main">
        <div class="main-head">
          <div class="head-search">
            <SearchBox :search="doSearch" @select="(r) => selectNode(r.id)" />
          </div>
          <div class="head-actions">
            <el-button
              v-if="platform?.customer_support_count"
              size="small"
              type="success"
              plain
              @click="openCustomerSupport"
            >
              🎧 {{ $t('share.customerSupport') }}（{{ platform.customer_support_count }}）
            </el-button>
            <el-button
              v-if="platform?.changelog_count"
              size="small"
              type="primary"
              plain
              @click="openChangelog"
            >
              📋 {{ $t('share.changelog') }}（{{ platform.changelog_count }}）
            </el-button>
            <LanguageSwitcher
              :platform-languages="platform?.languages || []"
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
                <span v-if="cl.created_by">{{ cl.created_by }}</span>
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
    <footer v-if="footerCopyright" class="reader-footer">
      © {{ new Date().getFullYear() }} {{ footerCopyright }}
    </footer>
  </div>
</template>

<style scoped>
.reader {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 110px);
}
.mobile-bar {
  display: none;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  background: #fff;
  border-radius: 8px;
  margin-bottom: 8px;
}
.mb-title { font-weight: 600; }

.body {
  flex: 1;
  display: flex;
  gap: 16px;
  min-height: 0;
}

/* 左 TOC */
.toc {
  width: 280px;
  flex-shrink: 0;
  background: #fff;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.toc-head {
  display: flex; align-items: center; gap: 8px;
  padding: 14px 16px 6px;
  border-bottom: 1px solid #f0f0f0;
  margin-bottom: 8px;
}
.toc-title { font-weight: 600; }
.toc-title-link { text-decoration: none; color: inherit; }
.toc-title-link:hover .toc-title { color: #165dff; }
.toc-logo { width: 28px; height: 28px; object-fit: contain; border-radius: 4px; flex-shrink: 0; }
.toc-close { display: none; }
.toc-search { padding: 0 12px 8px; }
.toc-body { flex: 1; overflow: auto; padding: 0 16px 12px 16px; }
.toc-body :deep(.el-tree-node__label) { color: #1f2329; }
.tnode { font-size: 14px; }

/* 中 正文 */
.main {
  flex: 1;
  min-width: 0;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.main-scroll {
  flex: 1;
  overflow: auto;
  padding: 28px 32px;
}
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
.reader-footer {
  text-align: center;
  padding: 12px 24px;
  color: #86909c;
  font-size: 12px;
  border-top: 1px solid #e5e6eb;
  background: transparent;
  border-radius: 8px;
  margin-top: 8px;
}

/* 行動端 */
.toc-mask { display: none; }

@media (max-width: 900px) {
  .mobile-bar { display: flex; }
  .toc {
    position: fixed;
    top: 0; left: 0; bottom: 0;
    width: 86%; max-width: 320px;
    z-index: 200;
    border-radius: 0;
    transform: translateX(-100%);
    transition: transform 0.25s;
  }
  .toc.open { transform: translateX(0); box-shadow: 2px 0 16px rgba(0,0,0,.12); }
  .toc-close { display: inline-flex; }
  .toc-mask {
    display: block;
    position: fixed; inset: 0; z-index: 150;
    background: rgba(0,0,0,.35);
  }
  .main-scroll { padding: 18px 16px; }
}
</style>
