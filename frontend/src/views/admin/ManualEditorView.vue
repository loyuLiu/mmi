<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import Vditor from 'vditor'
import 'vditor/dist/index.css'
import {
  createSection,
  deleteSection,
  getPlatform,
  getPlatformTree,
  getSection,
  moveSection,
  reorderSections,
  updateSection,
} from '@/api/manuals'
import MediaPicker from '@/components/MediaPicker.vue'

const route = useRoute()
const router = useRouter()
const platformKey = computed(() => route.params.slug)

const platform = ref(null)
const tree = ref([])
const treeRef = ref(null)
const activeId = ref(null)
const active = ref(null) // 當前章節明細
const loadingTree = ref(false)
const loadingContent = ref(false)
const saving = ref(false)
const dirty = ref(false)

let vditor = null
let saveTimer = null

const VDITOR_MODE_KEY = 'ers-vditor-mode'

// 自定義表格插入
const tableDialog = ref({ visible: false, rows: 3, cols: 3 })

// 媒體庫選擇
const mediaPickerVisible = ref(false)

function token() {
  return localStorage.getItem('access') || ''
}

// ============ 載入 ============
async function loadAll() {
  platform.value = await getPlatform(platformKey.value)
  await loadTree(true)
}

async function loadTree(selectFirst = false) {
  loadingTree.value = true
  try {
    tree.value = await getPlatformTree(platformKey.value)
    if (selectFirst) {
      const first = findFirst(tree.value)
      if (first) await selectNode(first.id)
    }
  } finally {
    loadingTree.value = false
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
    if (vditor) vditor.setValue(active.value.content_markdown || '', true)
  } finally {
    loadingContent.value = false
  }
}

// ============ Vditor ============
function openTableDialog() {
  tableDialog.value = { visible: true, rows: 3, cols: 3 }
}

function insertTable() {
  if (!vditor) return
  const { rows, cols } = tableDialog.value
  if (rows < 1 || cols < 1) return ElMessage.warning('行列數必須大於 0')
  const header = '| ' + Array.from({ length: cols }, () => '標題').join(' | ') + ' |'
  const sep = '| ' + Array.from({ length: cols }, () => '---').join(' | ') + ' |'
  const body = Array.from({ length: rows - 1 }, () =>
    '| ' + Array.from({ length: cols }, () => ' ').join(' | ') + ' |'
  ).join('\n')
  const md = `${header}\n${sep}\n${body}\n`
  vditor.insertValue(md)
  tableDialog.value.visible = false
}

function onPickMedia(m) {
  if (!vditor) return
  const url = m.url || m.path
  const name = m.original_name || m.path
  const isImage = /\.(jpg|jpeg|png|gif|webp|svg|bmp|ico)$/i.test(name)
  const isVideo = /\.(mp4|webm|ogg|mov|avi)$/i.test(name)
  let md = ''
  if (isImage) {
    md = `![${name}](${url})`
  } else if (isVideo) {
    md = `<video src="${url}" controls></video>`
  } else {
    md = `[${name}](${url})`
  }
  vditor.insertValue(md + '\n')
}

async function initVditor() {
  await nextTick()
  vditor = new Vditor('vditor', {
    height: '100%',
    mode: localStorage.getItem(VDITOR_MODE_KEY) || 'wysiwyg',
    cache: { enable: false },
    preview: { hljs: { lineNumber: true, style: 'github' } },
    toolbar: [
      'emoji', 'headings', 'bold', 'italic', 'strike', '|',
      'line', 'quote', 'list', 'order-list', 'check', 'outdent', 'indent', '|',
      'code', 'inline-code', 'link',
      {
        name: 'custom-table',
        tipPosition: 's',
        tip: '插入表格',
        className: 'right',
        icon: '<svg viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg" width="32" height="32"><path d="M928 128H96c-35.2 0-64 28.8-64 64v640c0 35.2 28.8 64 64 64h832c35.2 0 64-28.8 64-64V192c0-35.2-28.8-64-64-64zM320 832H160V672h160v160zm0-224H160V448h160v160zm0-224H160V224h160v160zm224 448H384V672h160v160zm0-224H384V448h160v160zm0-224H384V224h160v160zm224 448H608V672h160v160zm0-224H608V448h160v160zm0-224H608V224h160v160z"/></svg>',
        click: () => openTableDialog(),
      },
      '|',
      'upload', 'record', '|',
      'undo', 'redo', '|',
      'edit-mode', 'preview', 'fullscreen', '|',
      'help',
    ],
    toolbarConfig: { pin: true },
    upload: {
      url: `${import.meta.env.VITE_API_BASE || '/api'}/media/vditor-upload/`,
      fieldName: 'file[]',
      multiple: true,
      accept: 'image/*,video/*,application/pdf,audio/*,application/zip',
      // Vditor 的 headers 僅接受純物件；改用 setHeaders() 每次上傳前動態帶 JWT
      setHeaders: () => ({ Authorization: `Bearer ${token()}` }),
      filename: (name) => name.replace(/[^(a-zA-Z0-9\u4e00-\u9fa5.)]/g, ''),
    },
    input: (value) => {
      dirty.value = true
      active.value && (active.value.content_markdown = value)
      scheduleSave()
    },
    after: () => {
      if (active.value) vditor.setValue(active.value.content_markdown || '', true)
    },
  })
}

// ============ 儲存（防抖自動存） ============
function scheduleSave() {
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => save(), 2000)
}

async function save(silent = false) {
  if (saveTimer) { clearTimeout(saveTimer); saveTimer = null }
  if (!active.value) return
  if (!vditor) return
  saving.value = true
  try {
    const markdown = vditor.getValue()
    const html = vditor.getHTML()
    await updateSection(active.value.id, {
      title: active.value.title,
      content_markdown: markdown,
      content_html: html,
    })
    active.value.content_markdown = markdown
    active.value.content_html = html
    dirty.value = false
    if (!silent) ElMessage.success('已儲存')
  } finally {
    saving.value = false
  }
}

// ============ 章節操作 ============
async function addRoot() {
  const { value } = await ElMessageBox.prompt('章節標題', '新增頂層章節', {
    confirmButtonText: '新增', cancelButtonText: '取消', inputPattern: /.+/,
    inputErrorMessage: '標題必填',
  })
  const s = await createSection({ platform: platform.value.id, title: value })
  await loadTree()
  await selectNode(s.id)
  ElMessage.success('已新增')
}

async function addChild() {
  if (!activeId.value) return ElMessage.warning('請先選擇一個父章節')
  const { value } = await ElMessageBox.prompt('章節標題', `在「${active.value?.title}」下新增子章節`, {
    confirmButtonText: '新增', cancelButtonText: '取消', inputPattern: /.+/, inputErrorMessage: '標題必填',
  })
  const s = await createSection({ platform: platform.value.id, parent: activeId.value, title: value })
  await loadTree()
  await selectNode(s.id)
  ElMessage.success('已新增')
}

async function rename() {
  if (!active.value) return
  const { value } = await ElMessageBox.prompt('新標題', '重新命名', {
    confirmButtonText: '儲存', cancelButtonText: '取消',
    inputValue: active.value.title, inputPattern: /.+/, inputErrorMessage: '標題必填',
  })
  await updateSection(active.value.id, { title: value })
  active.value.title = value
  await loadTree()
  ElMessage.success('已重新命名')
}

async function remove() {
  if (!active.value) return
  await ElMessageBox.confirm(`確定刪除章節「${active.value.title}」及其所有子章節？`, '刪除確認', { type: 'warning' })
  await deleteSection(active.value.id)
  activeId.value = null
  active.value = null
  await loadTree(true)
  ElMessage.success('已刪除')
}

// ============ 拖拽排序 ============
function allowDrop(_drag, dropNode, type) {
  // 允許任意位置（inner/before/after）
  return !!dropNode
}

async function onDrop(draggingNode, dropNode, dropType) {
  // 取得拖落後目標父層與其子節點順序
  const parentNode =
    dropType === 'inner' ? dropNode : dropNode.parent
  const isRoot = !parentNode || parentNode.level === 0
  const parentId = isRoot ? null : parentNode.data.id
  const siblings = parentNode.childNodes
  const items = siblings.map((c, i) => ({ id: c.data.id, parent: parentId, sort_order: i }))
  try {
    tree.value = await reorderSections(platformKey.value, items)
    ElMessage.success('已調整順序')
  } catch (e) {
    await loadTree()
  }
}

onMounted(async () => {
  await loadAll()
  await initVditor()
})

onBeforeUnmount(() => {
  if (saveTimer) clearTimeout(saveTimer)
  if (vditor) { try { vditor.destroy() } catch (e) {} vditor = null }
})
</script>

<template>
  <div class="editor">
    <!-- 左：目錄樹 -->
    <div class="pane left">
      <div class="pane-head">
        <div class="head-left">
          <img v-if="platform?.logo_url" :src="platform.logo_url" class="head-logo" :alt="platform.title" />
          <span class="title">{{ platform?.title || '載入中…' }}</span>
        </div>
        <el-button size="small" type="primary" link @click="addRoot">+ 頂層</el-button>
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

    <!-- 右：編輯區 -->
    <div class="pane right">
      <div v-if="active" class="editor-toolbar">
        <el-input v-model="active.title" class="title-input" @change="rename" />
        <el-button-group>
          <el-button size="small" @click="addChild">新增子章節</el-button>
          <el-button size="small" @click="rename">重新命名</el-button>
          <el-button size="small" type="danger" @click="remove">刪除</el-button>
        </el-button-group>
        <el-button size="small" @click="mediaPickerVisible = true">媒體庫</el-button>
        <el-button size="small" type="primary" :loading="saving" @click="save(false)">
          {{ dirty ? '儲存 *' : '儲存' }}
        </el-button>
      </div>

      <div v-if="active" id="vditor" class="vditor-host" v-loading="loadingContent" />
      <el-empty v-else description="請從左側選擇或新增章節" class="empty" />
    </div>

    <!-- 插入表格彈窗 -->
    <el-dialog v-model="tableDialog.visible" title="插入表格" width="360px" append-to-body>
      <el-form label-width="60px">
        <el-form-item label="行數">
          <el-input-number v-model="tableDialog.rows" :min="1" :max="50" />
        </el-form-item>
        <el-form-item label="列數">
          <el-input-number v-model="tableDialog.cols" :min="1" :max="20" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="tableDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="insertTable">插入</el-button>
      </template>
    </el-dialog>

    <!-- 媒體庫選擇 -->
    <MediaPicker v-model="mediaPickerVisible" title="從媒體庫插入" @select="onPickMedia" />
  </div>
</template>

<style scoped>
.editor {
  display: flex;
  gap: 12px;
  height: calc(100vh - 110px);
}
.pane { background: #fff; border-radius: 8px; display: flex; flex-direction: column; overflow: hidden; }
.left { width: 300px; }
.right { flex: 1; min-width: 0; }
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
.vditor-host { flex: 1; min-height: 0; }
.empty { margin: auto; }
</style>
