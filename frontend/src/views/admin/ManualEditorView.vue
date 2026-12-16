<script setup>
import { computed, onBeforeUnmount, onMounted, ref, nextTick, watch, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Setting } from '@element-plus/icons-vue'
import Editor from '@tinymce/tinymce-vue'
import 'tinymce/tinymce'
import 'tinymce/icons/default'
import 'tinymce/themes/silver'
import 'tinymce/models/dom'
import 'tinymce/plugins/advlist'
import 'tinymce/plugins/autolink'
import 'tinymce/plugins/lists'
import 'tinymce/plugins/link'
import 'tinymce/plugins/image'
import 'tinymce/plugins/charmap'
import 'tinymce/plugins/preview'
import 'tinymce/plugins/anchor'
import 'tinymce/plugins/searchreplace'
import 'tinymce/plugins/visualblocks'
import 'tinymce/plugins/code'
import 'tinymce/plugins/fullscreen'
import 'tinymce/plugins/insertdatetime'
import 'tinymce/plugins/media'
import 'tinymce/plugins/table'
import 'tinymce/plugins/wordcount'
import {
  createSection,
  createTranslation,
  deleteSection,
  getPlatform,
  getPlatformTree,
  getSection,
  moveSection,
  reorderSections,
  updateSection,
  listTranslations,
  updateTranslation,
} from '@/api/manuals'
import { translateLong, getActiveProvider, PROVIDERS, getTestStatus } from '@/utils/translationService'
import MediaPicker from '@/components/MediaPicker.vue'
import TranslationSettingsDialog from '@/components/TranslationSettingsDialog.vue'

const route = useRoute()
const { t } = useI18n()
const platformKey = computed(() => route.params.slug)

const platform = ref(null)
const tree = ref([])
const treeRef = ref(null)
const activeId = ref(null)
const active = ref(null)
const loadingTree = ref(false)
const loadingContent = ref(false)
const saving = ref(false)
const dirty = ref(false)

// 翻譯相關
const currentLang = ref('zh-hant')
const translations = ref([])
const currentTranslation = ref(null)
const reTranslating = ref(false)
const translationSettingsVisible = ref(false)
const activeProviderName = ref(PROVIDERS[getActiveProvider()]?.name || 'MyMemory')
const providerTestStatus = ref(getTestStatus(getActiveProvider()))
const isAutoTranslated = ref(false) // 當前內容是否來自自動翻譯

watch(translationSettingsVisible, (val) => {
  if (!val) {
    activeProviderName.value = PROVIDERS[getActiveProvider()]?.name || 'MyMemory'
    providerTestStatus.value = getTestStatus(getActiveProvider())
  }
})

const LANG_LABELS = {
  'zh-hant': '繁體中文',
  'zh-hans': '简体中文',
  'en': 'English',
  'pt': 'Português',
}

const availableLanguages = computed(() => platform.value?.languages || ['zh-hant'])

const isOriginalLang = computed(() => currentLang.value === (platform.value?.default_language || 'zh-hant'))

// 是否有當前語言的翻譯
const hasCurrentTranslation = computed(() => {
  return translations.value.some(t => t.language_code === currentLang.value)
})

// 當前語言應顯示的內容（有翻譯用翻譯，無翻譯用原文）
const currentTranslationData = computed(() => {
  return translations.value.find(t => t.language_code === currentLang.value) || null
})

// 當前顯示的標題（直接管理，不依賴 computed）
const displayTitle = ref('')

function updateDisplayTitle() {
  const trans = currentTranslationData.value
  displayTitle.value = trans?.title || active.value?.title || ''
}

// 監聽翻譯數據和當前語言變化
watch([translations, currentLang, active], () => {
  updateDisplayTitle()
}, { deep: true })

function onTitleInput(val) {
  displayTitle.value = val
  isAutoTranslated.value = false
  const trans = currentTranslationData.value
  if (trans) {
    trans.title = val
    currentTranslation.value = trans
  } else {
    active.value.title = val
  }
  scheduleSave()
}

const translatedPlatformTitle = ref('')

function updatePlatformTitle() {
  if (!platform.value) {
    translatedPlatformTitle.value = t('common.loading')
    return
  }
  const trans = platform.value.translations?.find(t => t.language_code === currentLang.value)
  translatedPlatformTitle.value = trans?.title || platform.value.title
}

watchEffect(() => {
  // 觿发依赖收集
  const _ = currentLang.value
  const _p = platform.value
  updatePlatformTitle()
})

const leftWidth = ref(300)
let isResizing = false

function startResize(e) {
  isResizing = true
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
  const startX = e.clientX
  const startWidth = leftWidth.value

  function onMouseMove(ev) {
    if (!isResizing) return
    const newWidth = startWidth + (ev.clientX - startX)
    if (newWidth >= 200 && newWidth <= 600) {
      leftWidth.value = newWidth
    }
  }

  function onMouseUp() {
    isResizing = false
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
    document.removeEventListener('mousemove', onMouseMove)
    document.removeEventListener('mouseup', onMouseUp)
  }

  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
}

const editorContent = ref('')
let saveTimer = null

async function handleImageUpload(blobInfo, progress) {
  const file = blobInfo.blob()
  const fd = new FormData()
  fd.append('file', file, blobInfo.filename())
  
  try {
    const res = await fetch(`${import.meta.env.VITE_API_BASE || '/api'}/media/vditor-upload/`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token()}` },
      body: fd,
    })
    const result = await res.json()
    const succMap = result?.data?.succMap || {}
    const url = Object.values(succMap)[0]
    if (url) {
      return url
    }
    throw new Error(t('editor.uploadFailed'))
  } catch (e) {
    console.error(t('editor.uploadFailed'), e)
    ElMessage.error(t('editor.uploadFailed'))
    return null
  }
}

async function uploadFile(file) {
  const fd = new FormData()
  fd.append('file', file, file.name)
  
  const res = await fetch(`${import.meta.env.VITE_API_BASE || '/api'}/media/vditor-upload/`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token()}` },
    body: fd,
  })
  const result = await res.json()
  const succMap = result?.data?.succMap || {}
  return Object.values(succMap)[0] || null
}

const editorInit = {
  height: '100%',
  menubar: false,
  skin_url: '/skins/tinymce/ui/oxide',
  content_css: '/skins/tinymce/content/default/content.min.css',
  license_key: 'gpl',
  plugins: [
    'advlist', 'autolink', 'lists', 'link', 'image', 'charmap', 'preview',
    'anchor', 'searchreplace', 'visualblocks', 'code', 'fullscreen',
    'insertdatetime', 'media', 'table', 'wordcount'
  ],
  toolbar: 'undo redo | blocks | bold italic forecolor | alignleft aligncenter alignright alignjustify | bullist numoutdent indent | removeformat | image media table link | mmiLangSwitch | code fullscreen',
  content_style: 'body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; font-size: 16px; }',
  images_upload_handler: handleImageUpload,
  file_picker_callback: (callback, value, meta) => {
    if (meta.filetype === 'image' || meta.filetype === 'media') {
      const input = document.createElement('input')
      input.setAttribute('type', 'file')
      input.setAttribute('accept', meta.filetype === 'image' ? 'image/*' : 'video/*,audio/*')
      
      input.onchange = async () => {
        const file = input.files[0]
        if (!file) return
        try {
          const url = await uploadFile(file)
          if (url) callback(url)
          else ElMessage.error(t('editor.uploadFailed'))
        } catch (e) {
          console.error(t('editor.uploadFailed'), e)
          ElMessage.error(t('editor.uploadFailed'))
        }
      }
      input.click()
    }
  },
  setup: (editor) => {
    editor.ui.registry.addMenuButton('mmiLangSwitch', {
      text: t('editor.language'),
      icon: 'translate',
      fetch: (callback) => {
        const items = availableLanguages.value.map(lang => ({
          type: 'menuitem',
          text: LANG_LABELS[lang] || lang,
          onAction: () => switchLanguage(lang)
        }))
        callback(items)
      }
    })
    editor.on('Change KeyUp', () => {
      if (isProgrammaticUpdate.value) return
      const ed = editorRef.value?.getEditor?.()
      if (ed && !ed.isDirty()) return
      dirty.value = true
      isAutoTranslated.value = false
      scheduleSave()
    })
  }
}

const isProgrammaticUpdate = ref(false)

// 媒體庫選擇
const mediaPickerVisible = ref(false)
const editorRef = ref(null)

function token() {
  return localStorage.getItem('access') || ''
}

// ============ 載入 ============
async function loadAll() {
  platform.value = await getPlatform(platformKey.value)
  currentLang.value = platform.value.default_language || 'zh-hant'
  await loadTree(true, currentLang.value)
}

async function loadTree(selectFirst = false, lang = null) {
  loadingTree.value = true
  try {
    const params = {}
    if (lang) params.lang = lang
    tree.value = await getPlatformTree(platformKey.value, params)
    if (selectFirst) {
      const first = findFirst(tree.value)
      if (first) await selectNode(first.id)
    }
    // 默认展开所有节点
    await nextTick()
    expandAllNodes()
  } finally {
    loadingTree.value = false
  }
}

function expandAllNodes() {
  if (!treeRef.value) return
  const nodes = treeRef.value.store.nodesMap
  for (const key in nodes) {
    nodes[key].expand()
  }
}

function findFirst(nodes) {
  for (const n of nodes) return n
  return null
}

async function selectNode(id) {
  if (dirty.value) await save(true)
  activeId.value = id
  loadingContent.value = true
  try {
    active.value = await getSection(id)
    await loadTranslations()
    const trans = currentTranslationData.value
    currentTranslation.value = trans
    isProgrammaticUpdate.value = true
    editorContent.value = trans?.content_markdown || active.value?.content_markdown || ''
    isAutoTranslated.value = trans ? !trans.is_manual : false
    dirty.value = false
    updateDisplayTitle()
    await nextTick()
    setTimeout(() => { isProgrammaticUpdate.value = false }, 500)
  } finally {
    loadingContent.value = false
  }
}

async function loadTranslations() {
  if (!active.value) return
  const data = await listTranslations({ section: active.value.id })
  translations.value = Array.isArray(data) ? data : data.results || []
  currentTranslation.value = translations.value.find(t => t.language_code === currentLang.value) || null
}

async function switchLanguage(lang) {
  if (dirty.value) await save(true)

  currentLang.value = lang

  // 更新平臺標題
  updatePlatformTitle()

  // 重新載入當前章節的翻譯（確保翻譯數據完整）
  if (active.value) {
    await loadTranslations()
  }

  const trans = currentTranslationData.value
  isProgrammaticUpdate.value = true
  editorContent.value = trans?.content_markdown || active.value?.content_markdown || ''
  currentTranslation.value = trans
  // 根據翻譯的 is_manual 狀態重置標記
  isAutoTranslated.value = trans ? !trans.is_manual : false
  dirty.value = false
  updateDisplayTitle()

  await loadTree(false, lang)

  // 確保 TinyMCE 內容更新完成後再允許觸發 Change 事件
  await nextTick()
  try {
    const ed = editorRef.value?.getEditor?.()
    if (ed && ed.initialized) {
      ed.setDirty(false)
      ed.undoManager.clear()
    }
  } catch (e) {}
  setTimeout(() => { isProgrammaticUpdate.value = false }, 500)

  if (!trans && active.value) {
    await autoTranslate(lang)
  }
}

async function reTranslate() {
  if (!active.value || isOriginalLang.value) return
  await autoTranslate(currentLang.value)
}

async function autoTranslate(targetLang) {
  if (!active.value) return

  const originalTitle = active.value.title || ''
  const originalContent = active.value.content_markdown || ''

  if (!originalContent) {
    editorContent.value = ''
    return
  }

  loadingContent.value = true
  reTranslating.value = true
  try {
    const [translatedTitle, translatedContent] = await Promise.all([
      translateLong(originalTitle, targetLang, { sourceLang: 'zh-hant' }),
      translateLong(originalContent, targetLang, { sourceLang: 'zh-hant' }),
    ])

    console.log('[autoTranslate] result:', { title: translatedTitle?.slice(0, 50), content: translatedContent?.slice(0, 100) })

    const translationData = {
      section: active.value.id,
      language_code: targetLang,
      title: translatedTitle,
      content_markdown: translatedContent,
      content_html: translatedContent,
      is_manual: false,
    }

    const existing = translations.value.find(t => t.language_code === targetLang)
    let saved
    if (existing) {
      saved = await updateTranslation(existing.id, translationData)
    } else {
      saved = await createTranslation(translationData)
    }
    currentTranslation.value = saved

    const idx = translations.value.findIndex(t => t.language_code === targetLang)
    if (idx >= 0) translations.value[idx] = saved
    else translations.value.push(saved)

    loadingContent.value = false
    await nextTick()

    console.log('[autoTranslate] setting editor content, length:', translatedContent?.length)

    // 嘗試多種方式更新編輯器內容
    isProgrammaticUpdate.value = true
    editorContent.value = translatedContent || ''
    isAutoTranslated.value = true
    dirty.value = false
    try {
      const ed = editorRef.value?.getEditor?.()
      if (ed && ed.initialized) {
        ed.setContent(translatedContent || '')
      }
    } catch (err) {
      console.warn('[autoTranslate] getEditor failed:', err)
    } finally {
      await nextTick()
      setTimeout(() => { isProgrammaticUpdate.value = false }, 500)
    }

    await loadTree(false, targetLang)
    ElMessage.success(t('editor.autoTranslateSuccess'))
  } catch (e) {
    console.error(t('editor.autoTranslateFailed'), e)
    if (e.message === 'LIMIT') {
      ElMessage.warning(t('editor.translateLimitReached'))
    } else if (e.message === 'NO_KEY') {
      ElMessage.warning(t('editor.translateNoKey'))
    } else {
      ElMessage.warning(e.message || t('editor.autoTranslateFailed'))
    }
    editorContent.value = active.value?.content_markdown || ''
  } finally {
    loadingContent.value = false
    reTranslating.value = false
  }
}

// ============ 媒體庫 ============
function onPickMedia(m) {
  const url = m.url || m.path
  const name = m.original_name || m.path
  const isImage = /\.(jpg|jpeg|png|gif|webp|svg|bmp|ico)$/i.test(name)
  const isVideo = /\.(mp4|webm|ogg|mov|avi)$/i.test(name)
  
  if (isImage) {
    editorContent.value += `<p><img src="${url}" alt="${name}" /></p>`
  } else if (isVideo) {
    editorContent.value += `<video src="${url}" controls></video>`
  } else {
    editorContent.value += `<p><a href="${url}">${name}</a></p>`
  }
  dirty.value = true
  scheduleSave()
}

// ============ 儲存 ============
function scheduleSave() {
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => save(), 2000)
}

async function save(silent = false) {
  if (saveTimer) { clearTimeout(saveTimer); saveTimer = null }
  if (!active.value) return
  saving.value = true
  try {
    const html = editorContent.value
    const trans = currentTranslationData.value
    const manualFlag = !isAutoTranslated.value

    if (trans) {
      // 有翻譯 → 更新翻譯
      const translationData = {
        section: active.value.id,
        language_code: currentLang.value,
        title: trans.title || '',
        content_markdown: html,
        content_html: html,
        is_manual: manualFlag,
      }
      const saved = await updateTranslation(trans.id, translationData)
      currentTranslation.value = saved
      const idx = translations.value.findIndex(t => t.language_code === currentLang.value)
      if (idx >= 0) translations.value[idx] = saved
    } else if (isOriginalLang.value) {
      // 預設語言且無翻譯 → 更新原文
      await updateSection(active.value.id, {
        title: active.value.title,
        content_markdown: html,
        content_html: html,
      })
      active.value.content_markdown = html
      active.value.content_html = html
    } else {
      // 非預設語言且無翻譯 → 創建翻譯
      const translationData = {
        section: active.value.id,
        language_code: currentLang.value,
        title: active.value.title || '',
        content_markdown: html,
        content_html: html,
        is_manual: manualFlag,
      }
      const saved = await createTranslation(translationData)
      currentTranslation.value = saved
      translations.value.push(saved)
    }

    dirty.value = false
    if (!silent) ElMessage.success(t('editor.saveSuccess'))
  } finally {
    saving.value = false
  }
}

// ============ 章節操作 ============
async function addRoot() {
  const isDefaultLang = currentLang.value === (platform.value?.default_language || 'zh-hant')
  const langLabel = LANG_LABELS[currentLang.value] || currentLang.value

  const promptTitle = isDefaultLang ? t('section.addRootTitle') : t('section.addRootTitleLang', { lang: langLabel })

  const { value } = await ElMessageBox.prompt(t('section.newSectionTitle'), promptTitle, {
    confirmButtonText: t('section.add'), cancelButtonText: t('common.cancel'), inputPattern: /.+/,
    inputErrorMessage: t('common.required'),
  })

  if (isDefaultLang) {
    const s = await createSection({ platform: platform.value.id, title: value })
    await loadTree()
    await selectNode(s.id)
  } else {
    const s = await createSection({ platform: platform.value.id, title: 'New Section' })
    await createTranslation({
      section: s.id,
      language_code: currentLang.value,
      title: value,
      content_markdown: '',
      content_html: '',
    })
    await loadTree(false, currentLang.value)
    await selectNode(s.id)
  }
  ElMessage.success(t('section.added'))
}

async function addChild() {
  if (!activeId.value) return ElMessage.warning(t('section.selectHint'))
  const isDefaultLang = currentLang.value === (platform.value?.default_language || 'zh-hant')
  const langLabel = LANG_LABELS[currentLang.value] || currentLang.value

  const promptTitle = isDefaultLang
    ? t('section.addChildTitle', { title: active.value?.title })
    : t('section.addChildTitleLang', { title: active.value?.title, lang: langLabel })

  const { value } = await ElMessageBox.prompt(t('section.newSectionTitle'), promptTitle, {
    confirmButtonText: t('section.add'), cancelButtonText: t('common.cancel'), inputPattern: /.+/, inputErrorMessage: t('common.required'),
  })

  if (isDefaultLang) {
    const s = await createSection({ platform: platform.value.id, parent: activeId.value, title: value })
    await loadTree()
    await selectNode(s.id)
  } else {
    const s = await createSection({ platform: platform.value.id, parent: activeId.value, title: active.value?.title || 'New Section' })
    await createTranslation({
      section: s.id,
      language_code: currentLang.value,
      title: value,
      content_markdown: '',
      content_html: '',
    })
    await loadTree(false, currentLang.value)
    await selectNode(s.id)
  }
  ElMessage.success(t('section.added'))
}

async function rename() {
  if (!active.value) return
  const currentTitle = displayTitle.value
  const { value } = await ElMessageBox.prompt(t('section.newTitle'), t('section.renameTitle'), {
    confirmButtonText: t('common.save'), cancelButtonText: t('common.cancel'),
    inputValue: currentTitle, inputPattern: /.+/, inputErrorMessage: t('common.required'),
  })
  
  if (isOriginalLang.value) {
    await updateSection(active.value.id, { title: value })
    active.value.title = value
  } else {
    if (!currentTranslation.value) {
      currentTranslation.value = {
        section: active.value.id,
        language_code: currentLang.value,
        title: '',
        content_markdown: active.value.content_markdown || '',
        content_html: active.value.content_html || '',
      }
    }
    currentTranslation.value.title = value
    
    const translationData = {
      section: active.value.id,
      language_code: currentLang.value,
      title: value,
      content_markdown: currentTranslation.value.content_markdown,
      content_html: currentTranslation.value.content_html || '',
    }
    const existing = translations.value.find(t => t.language_code === currentLang.value)
    if (existing) {
      await updateTranslation(existing.id, translationData)
    } else {
      await createTranslation(translationData)
    }
    const idx = translations.value.findIndex(t => t.language_code === currentLang.value)
    if (idx >= 0) translations.value[idx] = { ...currentTranslation.value }
    else translations.value.push({ ...currentTranslation.value })
  }
  await loadTree(false, currentLang.value)
  ElMessage.success(t('section.renamed'))
}

async function remove() {
  if (!active.value) return
  await ElMessageBox.confirm(t('section.deleteConfirm', { title: active.value.title }), t('common.confirm'), { type: 'warning' })
  await deleteSection(active.value.id)
  activeId.value = null
  active.value = null
  await loadTree(true)
  ElMessage.success(t('common.delete'))
}

// ============ 拖拽排序 ============
function allowDrop(_drag, dropNode, type) {
  return !!dropNode
}

async function onDrop(draggingNode, dropNode, dropType) {
  const parentNode = dropType === 'inner' ? dropNode : dropNode.parent
  const isRoot = !parentNode || parentNode.level === 0
  const parentId = isRoot ? null : parentNode.data.id
  const siblings = parentNode.childNodes
  const items = siblings.map((c, i) => ({ id: c.data.id, parent: parentId, sort_order: i }))
  try {
    tree.value = await reorderSections(platformKey.value, items)
    ElMessage.success(t('editor.reorderSuccess'))
  } catch (e) {
    await loadTree()
  }
}

onMounted(async () => {
  await loadAll()
})

onBeforeUnmount(() => {
  if (saveTimer) clearTimeout(saveTimer)
})
</script>

<template>
  <div class="editor">
    <!-- 左：目錄樹 -->
    <div class="pane left" :style="{ width: leftWidth + 'px' }">
      <div class="pane-head">
        <div class="head-left">
          <img v-if="platform?.logo_url" :src="platform.logo_url" class="head-logo" :alt="platform.title" />
          <span class="title">{{ translatedPlatformTitle }}</span>
        </div>
        <el-button size="small" type="primary" link @click="addRoot">+ {{ t('section.createRoot') }}</el-button>
      </div>
      <div v-loading="loadingTree" class="tree-wrap">
        <el-tree
          ref="treeRef"
          :data="tree"
          node-key="id"
          draggable
          :allow-drop="allowDrop"
          :default-expanded-keys="[]"
          :highlight-current="true"
          :current-node-key="activeId"
          :expand-on-click-node="false"
          @node-click="(n) => selectNode(n.id)"
          @node-drop="onDrop"
        >
          <template #default="{ data: n }">
            <span class="tnode" :class="{ active: n.id === activeId }">
              {{ n.title }}
            </span>
          </template>
        </el-tree>
      </div>
    </div>
    <div class="resizer" @mousedown="startResize"></div>

    <!-- 右：編輯區 -->
    <div class="pane right">
      <div v-if="active" class="editor-toolbar">
        <el-input :model-value="displayTitle" class="title-input" @update:model-value="onTitleInput" />
        <el-button-group>
        <el-button size="small" @click="addChild">{{ t('section.createChild') }}</el-button>
        <el-button size="small" @click="rename">{{ t('section.rename') }}</el-button>
        <el-button size="small" type="danger" @click="remove">{{ t('section.delete') }}</el-button>
        </el-button-group>
        <el-button size="small" @click="mediaPickerVisible = true">{{ t('editor.mediaLibrary') }}</el-button>
        <el-button size="small" type="primary" :loading="saving" @click="save(false)">
          {{ dirty ? t('section.unsaved') : t('section.save') }}
        </el-button>
      </div>

      <!-- 語言切換標籤 -->
      <div v-if="active && availableLanguages.length > 1" class="lang-tabs">
        <div
          v-for="lang in availableLanguages"
          :key="lang"
          class="lang-tab"
          :class="{ active: currentLang === lang }"
          @click="switchLanguage(lang)"
        >
          {{ LANG_LABELS[lang] }}
          <span v-if="lang !== platform?.default_language" class="lang-status">
            <span v-if="translations.find(t => t.language_code === lang && t.is_manual)" class="manual-tag">{{ t('editor.manualTranslated') }}</span>
            <span v-else-if="translations.find(t => t.language_code === lang)" class="translated">✓</span>
            <span v-else class="untranslated">○</span>
          </span>
        </div>
        <el-button
          v-if="!isOriginalLang && active"
          size="small"
          type="warning"
          :loading="reTranslating"
          class="re-translate-btn"
          @click="reTranslate"
        >
          {{ t('editor.reTranslate') }}
        </el-button>
        <el-button
          v-if="!isOriginalLang && active"
          size="small"
          :icon="Setting"
          class="translate-settings-btn"
          @click="translationSettingsVisible = true"
        >
          {{ activeProviderName }}
          <span v-if="providerTestStatus === 'ok'" class="provider-ok">✓</span>
          <span v-else-if="providerTestStatus === 'fail'" class="provider-fail">✗</span>
        </el-button>
      </div>

      <div v-if="active" class="editor-host" v-loading="loadingContent">
        <Editor
          ref="editorRef"
          v-model="editorContent"
          :init="editorInit"
        />
      </div>
      <el-empty v-else :description="t('editor.selectOrAdd')" class="empty" />
    </div>

    <!-- 媒體庫選擇 -->
    <MediaPicker v-model="mediaPickerVisible" :title="t('editor.insertMedia')" @select="onPickMedia" />

    <!-- 翻譯設置 -->
    <TranslationSettingsDialog v-model="translationSettingsVisible" />
  </div>
</template>

<style scoped>
.editor {
  display: flex;
  gap: 12px;
  height: calc(100vh - 110px);
}
.pane { background: #fff; border-radius: 8px; display: flex; flex-direction: column; overflow: hidden; }
.left { width: 300px; flex-shrink: 0; }
.right { flex: 1; min-width: 0; }
.resizer {
  width: 4px;
  cursor: col-resize;
  background: transparent;
  transition: background 0.2s;
  flex-shrink: 0;
}
.resizer:hover { background: #165dff; }
.pane-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 12px; border-bottom: 1px solid #f0f0f0;
}
.pane-head .head-left { display: flex; align-items: center; gap: 8px; min-width: 0; }
.pane-head .head-logo { width: 28px; height: 28px; object-fit: contain; border-radius: 4px; flex-shrink: 0; }
.pane-head .title { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-wrap { flex: 1; overflow: auto; padding: 6px; }
.tree-wrap :deep(.el-tree-node__label) { color: #1f2329; }
.tnode { font-size: 14px; }
.editor-toolbar {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 12px; border-bottom: 1px solid #f0f0f0; flex-wrap: wrap;
}
.title-input { width: 280px; }
.title-input :deep(input) { font-weight: 600; }
.editor-host { flex: 1; min-height: 0; }
.editor-host :deep(.tox-tinymce) { border: none !important; }
.empty { margin: auto; }

/* 語言切換標籤 */
.lang-tabs {
  display: flex;
  gap: 4px;
  padding: 8px 12px;
  border-bottom: 1px solid #f0f0f0;
  background: #fafafa;
}
.lang-tab {
  padding: 6px 12px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  color: #4e5969;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 4px;
}
.lang-tab:hover {
  background: #e5e6eb;
}
.lang-tab.active {
  background: #165dff;
  color: #fff;
}
.lang-status {
  font-size: 11px;
}
.lang-status .translated {
  color: #52c41a;
}
.lang-tab.active .lang-status .translated {
  color: #fff;
}
.lang-status .untranslated {
  color: #c0c4cc;
}
.lang-tab.active .lang-status .untranslated {
  color: rgba(255, 255, 255, 0.7);
}
.lang-status .manual-tag {
  font-size: 10px;
  background: #fa8c16;
  color: #fff;
  padding: 1px 5px;
  border-radius: 4px;
  white-space: nowrap;
}
.lang-tab.active .lang-status .manual-tag {
  background: rgba(255, 255, 255, 0.3);
  color: #fff;
}
.re-translate-btn {
  margin-left: auto;
}
.translate-settings-btn {
  flex-shrink: 0;
}
.provider-ok {
  color: #52c41a;
  margin-left: 4px;
  font-weight: bold;
}
.provider-fail {
  color: #ff4d4f;
  margin-left: 4px;
  font-weight: bold;
}
</style>
