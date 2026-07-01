<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Document, VideoPlay, Folder, FolderOpened } from '@element-plus/icons-vue'
import {
  batchDeleteMedia, batchMoveMedia, createFolder, deleteFolder, deleteMedia,
  fmtSize, listFolders, listMedia, moveMedia, renameFolder, renameMedia, uploadMedia,
} from '@/api/media'

// ============ 狀態 ============
const loading = ref(false)
const list = ref([])
const filter = reactive({ type: '', search: '' })

const preview = reactive({ visible: false, item: null })

// 文件夾
const folders = ref([])
const currentFolderId = ref(null) // null = 根目錄
const breadcrumb = ref([])

// 批量選擇
const selectedIds = ref(new Set())
const selectMode = ref(false)

// 彈窗
const renameDialog = reactive({ visible: false, id: null, name: '', isFolder: false })
const createFolderDialog = reactive({ visible: false, name: '' })
const moveToFolderDialog = reactive({ visible: false, targetFolder: null })

// ============ 計算屬性 ============
const paged = computed(() =>
  Array.isArray(list.value) ? list.value : list.value?.results || []
)
const selectedCount = computed(() => selectedIds.value.size)

// ============ 數據載入 ============
async function loadFolders() {
  const data = await listFolders({ parent: currentFolderId.value || 'root' })
  folders.value = Array.isArray(data) ? data : data.results || []
}

async function load() {
  loading.value = true
  try {
    const data = await listMedia({
      folder: currentFolderId.value || 'root',
      type: filter.type || undefined,
      search: filter.search || undefined,
    })
    list.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loading.value = false
  }
}

async function loadAll() {
  await loadFolders()
  await load()
}

function applyFilter() {
  load()
}

// ============ 文件夾導航 ============
async function enterFolder(id) {
  currentFolderId.value = id
  selectedIds.value.clear()
  await buildBreadcrumb()
  await loadAll()
}

async function goBack() {
  if (!currentFolderId.value) return
  // 從 breadcrumb 取得上一級 ID
  const idx = breadcrumb.value.findIndex(c => c.id === currentFolderId.value)
  const parentId = idx > 0 ? breadcrumb.value[idx - 1].id : null
  await enterFolder(parentId)
}

async function buildBreadcrumb() {
  const crumbs = [{ id: null, name: '根目錄' }]
  let fid = currentFolderId.value
  while (fid) {
    try {
      const data = await listFolders({ parent: fid })
      const folder = Array.isArray(data) ? data.find(f => f.id === fid) : null
      if (folder) {
        crumbs.unshift({ id: folder.id, name: folder.name })
        fid = folder.parent
      } else {
        // 直接查詢當前文件夾
        const res = await listFolders({ id: fid })
        const f = Array.isArray(res) ? res[0] : res.results?.[0]
        if (f) {
          crumbs.unshift({ id: f.id, name: f.name })
          fid = f.parent
        } else break
      }
    } catch { break }
  }
  breadcrumb.value = crumbs
}

// ============ 文件夾操作 ============
function openCreateFolder() {
  createFolderDialog.name = ''
  createFolderDialog.visible = true
}

async function confirmCreateFolder() {
  if (!createFolderDialog.name.trim()) return ElMessage.warning('請輸入文件夾名稱')
  await createFolder({ name: createFolderDialog.name.trim(), parent: currentFolderId.value || undefined })
  ElMessage.success('已建立文件夾')
  createFolderDialog.visible = false
  loadFolders()
}

function openRenameFolder(folder) {
  renameDialog.id = folder.id
  renameDialog.name = folder.name
  renameDialog.isFolder = true
  renameDialog.visible = true
}

function openRenameFile(item) {
  renameDialog.id = item.id
  renameDialog.name = item.original_name
  renameDialog.isFolder = false
  renameDialog.visible = true
}

async function confirmRename() {
  if (!renameDialog.name.trim()) return ElMessage.warning('名稱不能為空')
  if (renameDialog.isFolder) {
    await renameFolder(renameDialog.id, renameDialog.name.trim())
  } else {
    await renameMedia(renameDialog.id, renameDialog.name.trim())
  }
  ElMessage.success('已重命名')
  renameDialog.visible = false
  loadAll()
}

async function removeFolder(folder) {
  await ElMessageBox.confirm(`刪除文件夾「${folder.name}」？文件夾內的檔案將移至根目錄。`, '刪除確認', { type: 'warning' })
  await deleteFolder(folder.id)
  ElMessage.success('已刪除文件夾')
  if (currentFolderId.value === folder.id) {
    currentFolderId.value = null
    await buildBreadcrumb()
  }
  loadAll()
}

// ============ 檔案操作 ============
async function onUpload(file) {
  const raw = file.raw ?? file
  if (!raw) return false
  const fd = new FormData()
  fd.append('file', raw)
  if (currentFolderId.value) fd.append('folder', currentFolderId.value)
  try {
    await uploadMedia(fd)
    ElMessage.success(`已上傳：${raw.name}`)
    load()
  } catch (e) { /* 攔截器已提示 */ }
  return false
}

async function copyUrl(item) {
  try {
    await navigator.clipboard.writeText(item.url)
    ElMessage.success('已複製連結')
  } catch {
    ElMessage.info(item.url)
  }
}

function openPreview(item) {
  if (selectMode.value) {
    toggleSelect(item.id)
    return
  }
  preview.item = item
  preview.visible = true
}

async function remove(item) {
  await ElMessageBox.confirm(`刪除「${item.original_name}」？`, '刪除確認', { type: 'warning' })
  await deleteMedia(item.id)
  ElMessage.success('已刪除')
  selectedIds.value.delete(item.id)
  load()
}

// ============ 批量操作 ============
function toggleSelectMode() {
  selectMode.value = !selectMode.value
  if (!selectMode.value) selectedIds.value.clear()
}

function toggleSelect(id) {
  if (selectedIds.value.has(id)) {
    selectedIds.value.delete(id)
  } else {
    selectedIds.value.add(id)
  }
}

function selectAll() {
  if (selectedIds.value.size === paged.value.length) {
    selectedIds.value.clear()
  } else {
    paged.value.forEach((m) => selectedIds.value.add(m.id))
  }
}

function isSelected(id) {
  return selectedIds.value.has(id)
}

async function batchDelete() {
  if (!selectedIds.value.size) return ElMessage.warning('請先選擇要刪除的項目')
  await ElMessageBox.confirm(`確定刪除選中的 ${selectedIds.value.size} 個檔案？`, '批量刪除', { type: 'warning' })
  await batchDeleteMedia([...selectedIds.value])
  ElMessage.success('已批量刪除')
  selectedIds.value.clear()
  selectMode.value = false
  load()
}

function openMoveToFolder() {
  if (!selectedIds.value.size) return ElMessage.warning('請先選擇要移動的項目')
  moveToFolderDialog.targetFolder = null
  moveToFolderDialog.visible = true
}

async function confirmMoveToFolder() {
  await batchMoveMedia([...selectedIds.value], moveToFolderDialog.targetFolder || null)
  ElMessage.success('已移動')
  moveToFolderDialog.visible = false
  selectedIds.value.clear()
  selectMode.value = false
  load()
}

onMounted(async () => {
  await buildBreadcrumb()
  loadAll()
})
</script>

<template>
  <div class="ml">
    <div class="bar">
      <h2>媒體庫</h2>
      <div class="actions">
        <el-select v-model="filter.type" placeholder="類型" style="width:120px" @change="applyFilter">
          <el-option label="全部" value="" />
          <el-option label="圖片" value="image" />
          <el-option label="影片" value="video" />
          <el-option label="附件" value="file" />
        </el-select>
        <el-input
          v-model="filter.search"
          placeholder="搜尋檔名"
          clearable
          style="width:200px"
          @clear="applyFilter"
          @keyup.enter="applyFilter"
        />
        <el-button @click="applyFilter">查詢</el-button>
        <el-upload :show-file-list="false" :before-upload="onUpload" :auto-upload="true" multiple>
          <el-button type="primary" :icon="UploadFilled">上傳</el-button>
        </el-upload>
      </div>
    </div>

    <!-- 麵包屑 + 文件夾操作 -->
    <div class="nav-bar">
      <div class="breadcrumb">
        <el-button
          v-if="currentFolderId"
          size="small"
          link
          type="primary"
          @click="goBack"
        >
          ← 返回上一級
        </el-button>
        <span
          v-for="(crumb, idx) in breadcrumb"
          :key="idx"
          class="crumb"
          :class="{ active: idx === breadcrumb.length - 1 }"
          @click="idx < breadcrumb.length - 1 && enterFolder(crumb.id)"
        >
          <span v-if="currentFolderId || idx > 0" class="sep">/</span>
          {{ crumb.name }}
        </span>
      </div>
      <div class="nav-actions">
        <el-button size="small" @click="openCreateFolder">新建文件夾</el-button>
      </div>
    </div>

    <!-- 批量操作列 -->
    <div class="batch-bar">
      <el-button :type="selectMode ? 'warning' : 'default'" size="small" @click="toggleSelectMode">
        {{ selectMode ? '取消選擇' : '批量選擇' }}
      </el-button>
      <template v-if="selectMode">
        <el-button size="small" @click="selectAll">
          {{ selectedIds.size === paged.length ? '取消全選' : '全選' }}
        </el-button>
        <el-button size="small" @click="openMoveToFolder" :disabled="!selectedCount">
          移動到文件夾（{{ selectedCount }}）
        </el-button>
        <el-button size="small" type="danger" :disabled="!selectedCount" @click="batchDelete">
          批量刪除（{{ selectedCount }}）
        </el-button>
      </template>
    </div>

    <div v-loading="loading" class="content">
      <!-- 文件夾列表 -->
      <div v-if="folders.length" class="folder-grid">
        <div
          v-for="folder in folders"
          :key="folder.id"
          class="folder-card"
          @click="enterFolder(folder.id)"
        >
          <el-icon :size="32" color="#f5a623"><Folder /></el-icon>
          <div class="folder-name" :title="folder.name">{{ folder.name }}</div>
          <div class="folder-count">{{ folder.file_count }} 個檔案</div>
          <div class="folder-ops" @click.stop>
            <el-button link type="primary" size="small" @click="openRenameFolder(folder)">重命名</el-button>
            <el-button link type="danger" size="small" @click="removeFolder(folder)">刪除</el-button>
          </div>
        </div>
      </div>

      <!-- 檔案列表 -->
      <div class="grid">
        <el-empty v-if="!paged.length && !folders.length && !loading" description="此文件夾為空" />

        <el-card
          v-for="m in paged"
          :key="m.id"
          class="card"
          :class="{ selected: isSelected(m.id) }"
          shadow="hover"
          @click="openPreview(m)"
        >
          <div class="thumb">
            <div v-if="selectMode" class="check-mark" :class="{ checked: isSelected(m.id) }">
              <span v-if="isSelected(m.id)">✓</span>
            </div>
            <img v-if="m.type === 'image'" :src="m.url" :alt="m.original_name" />
            <div v-else-if="m.type === 'video'" class="iconbox"><el-icon :size="40"><VideoPlay /></el-icon></div>
            <div v-else class="iconbox"><el-icon :size="40"><Document /></el-icon></div>
          </div>
          <div class="meta">
            <div class="name" :title="m.original_name">{{ m.original_name }}</div>
            <div class="sub">
              <el-tag size="small" :type="m.type === 'image' ? 'success' : m.type === 'video' ? 'warning' : 'info'">
                {{ m.type }}
              </el-tag>
              <span class="size">{{ fmtSize(m.size) }}</span>
            </div>
          </div>
          <div class="ops" @click.stop>
            <el-button link type="primary" size="small" @click="copyUrl(m)">複製</el-button>
            <el-button link type="primary" size="small" @click="openRenameFile(m)">重命名</el-button>
            <el-button link type="danger" size="small" @click="remove(m)">刪除</el-button>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 預覽 -->
    <el-dialog v-model="preview.visible" :title="preview.item?.original_name" width="720px" top="6vh">
      <div class="preview">
        <img v-if="preview.item?.type === 'image'" :src="preview.item?.url" />
        <video v-else-if="preview.item?.type === 'video'" :src="preview.item?.url" controls autoplay style="max-width:100%" />
        <div v-else class="fileinfo">
          <el-icon :size="56"><Document /></el-icon>
          <p>此為附件檔案</p>
        </div>
      </div>
      <template #footer>
        <el-button @click="copyUrl(preview.item)">複製連結</el-button>
        <a v-if="preview.item" :href="preview.item.url" target="_blank" download>
          <el-button type="primary">下載</el-button>
        </a>
      </template>
    </el-dialog>

    <!-- 重命名彈窗 -->
    <el-dialog v-model="renameDialog.visible" title="重命名" width="420px">
      <el-form label-width="60px">
        <el-form-item :label="renameDialog.isFolder ? '文件夾' : '檔名'">
          <el-input v-model="renameDialog.name" placeholder="請輸入新名稱" @keyup.enter="confirmRename" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="renameDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="confirmRename">確定</el-button>
      </template>
    </el-dialog>

    <!-- 新建文件夾彈窗 -->
    <el-dialog v-model="createFolderDialog.visible" title="新建文件夾" width="420px">
      <el-form label-width="60px">
        <el-form-item label="名稱">
          <el-input v-model="createFolderDialog.name" placeholder="請輸入文件夾名稱" @keyup.enter="confirmCreateFolder" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createFolderDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="confirmCreateFolder">建立</el-button>
      </template>
    </el-dialog>

    <!-- 移動到文件夾彈窗 -->
    <el-dialog v-model="moveToFolderDialog.visible" title="移動到文件夾" width="420px">
      <el-form label-width="80px">
        <el-form-item label="目標文件夾">
          <el-select v-model="moveToFolderDialog.targetFolder" placeholder="根目錄" clearable style="width:100%">
            <el-option label="根目錄" :value="null" />
            <el-option v-for="f in folders" :key="f.id" :label="f.name" :value="f.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="moveToFolderDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="confirmMoveToFolder">移動</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.bar { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; flex-wrap:wrap; gap:8px; }
.bar h2 { margin:0; }
.actions { display:flex; gap:8px; flex-wrap:wrap; }

.nav-bar { display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; }
.breadcrumb { display:flex; align-items:center; gap:4px; font-size:14px; }
.crumb { cursor:pointer; color:#4e5969; }
.crumb:hover { color:#165dff; }
.crumb.active { color:#1f2329; font-weight:600; cursor:default; }
.sep { color:#c0c4cc; margin-left:4px; }

.batch-bar { display:flex; align-items:center; gap:8px; margin-bottom:12px; }

.content { min-height:300px; }

/* 文件夾 */
.folder-grid {
  display:grid; grid-template-columns:repeat(auto-fill, minmax(160px, 1fr)); gap:12px; margin-bottom:16px;
}
.folder-card {
  display:flex; flex-direction:column; align-items:center; padding:16px 12px;
  background:#fff; border-radius:10px; cursor:pointer; border:1px solid #e5e6eb;
  transition: all 0.15s; position:relative;
}
.folder-card:hover { border-color:#f5a623; box-shadow:0 2px 8px rgba(245,166,35,0.15); }
.folder-name { font-size:13px; font-weight:600; margin-top:8px; text-align:center;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:100%; }
.folder-count { font-size:12px; color:#86909c; margin-top:4px; }
.folder-ops { display:flex; gap:8px; margin-top:8px; }

/* 檔案 */
.grid {
  display:grid; grid-template-columns:repeat(auto-fill, minmax(190px, 1fr)); gap:14px;
}
.card { cursor:pointer; border-radius:10px; transition: box-shadow 0.2s; }
.card.selected { box-shadow: 0 0 0 2px #4080ff; }
.card :deep(.el-card__body) { padding:10px; }
.thumb {
  height:130px; background:#f5f6f7; border-radius:6px; display:flex; align-items:center;
  justify-content:center; overflow:hidden; position:relative;
}
.thumb img { max-width:100%; max-height:100%; object-fit:contain; }
.iconbox { color:#86909c; }
.check-mark {
  position:absolute; top:6px; left:6px; width:22px; height:22px; border-radius:50%;
  border:2px solid #c0c4cc; background:#fff; display:flex; align-items:center; justify-content:center;
  z-index:1; transition: all 0.15s; font-size:12px;
}
.check-mark.checked { background:#4080ff; border-color:#4080ff; color:#fff; }
.meta { margin-top:8px; }
.name { font-size:13px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sub { display:flex; align-items:center; gap:6px; margin-top:4px; }
.size { color:#86909c; font-size:12px; }
.ops { margin-top:6px; display:flex; justify-content:space-between; }
.preview { text-align:center; min-height:200px; display:flex; align-items:center; justify-content:center; }
.preview img { max-width:100%; max-height:65vh; }
.fileinfo { color:#86909c; }
</style>
