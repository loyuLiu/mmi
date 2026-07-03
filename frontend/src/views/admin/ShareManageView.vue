<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listPlatforms, getPlatformTree } from '@/api/manuals'
import { createShare, deleteShare, listShares, updateShare } from '@/api/shares'

const loading = ref(false)
const list = ref([])
const platforms = ref([])
const filterPlatform = ref('')
const search = ref('')

const dialog = reactive({
  visible: false,
  isEdit: false,
  token: null,
  submitting: false,
  form: {
    platform: null,
    section: null, // null = 整本
    title: '',
    password: '',
    clearPassword: false,
    expires_at: null,
    max_views: null,
    is_active: true,
  },
  treeData: [],
})

function fullUrl(token) {
  return `${window.location.origin}/help/${token}/`
}

async function copyLink(token) {
  const url = fullUrl(token)
  try {
    await navigator.clipboard.writeText(url)
    ElMessage.success('已複製分享鏈接')
  } catch {
    ElMessage.info(url)
  }
}

async function copyPassword(pwd) {
  try {
    await navigator.clipboard.writeText(pwd)
    ElMessage.success('已複製密碼')
  } catch {
    ElMessage.info(pwd)
  }
}

async function loadPlatforms() {
  const data = await listPlatforms()
  platforms.value = Array.isArray(data) ? data : data.results || []
}

async function load() {
  loading.value = true
  try {
    const data = await listShares({ platform: filterPlatform.value || undefined, search: search.value || undefined })
    list.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loading.value = false
  }
}

async function loadTreeFor(platformId) {
  if (!platformId) { dialog.treeData = []; return }
  dialog.treeData = await getPlatformTree(platformId)
}

function onPlatformChange() {
  // 切換文檔時清掉舊的章節範圍並重載樹
  dialog.form.section = null
  loadTreeFor(dialog.form.platform)
}

// ============ 新增 ============
function openCreate() {
  dialog.isEdit = false
  dialog.token = null
  Object.assign(dialog.form, {
    platform: platforms.value[0]?.id || null,
    section: null, title: '', password: '', clearPassword: false,
    expires_at: null, max_views: null, is_active: true,
  })
  dialog.treeData = []
  dialog.visible = true
  if (dialog.form.platform) loadTreeFor(dialog.form.platform)
}

// ============ 編輯 ============
async function openEdit(row) {
  dialog.isEdit = true
  dialog.token = row.token
  Object.assign(dialog.form, {
    platform: row.platform,
    section: row.section || null,
    title: row.title || '',
    password: row.password_plain || '',  // 預填現有密碼
    clearPassword: false,
    expires_at: row.expires_at ? new Date(row.expires_at) : null,
    max_views: row.max_views ?? null,
    is_active: row.is_active,
  })
  dialog.treeData = []
  dialog.visible = true
  await loadTreeFor(row.platform)
}

function buildPayload() {
  const f = dialog.form
  const data = {
    platform: f.platform,
    section: f.section || null,
    title: f.title,
    expires_at: f.expires_at || null,
    max_views: f.max_views === null || f.max_views === '' ? null : f.max_views,
    is_active: f.is_active,
  }
  // 密碼處理
  if (f.clearPassword) {
    data.password = ''                    // 清除密碼
  } else if (f.password) {
    data.password = f.password            // 變更密碼
  }
  // 其餘欄位保持
  return data
}

async function submit() {
  if (!dialog.form.platform) return ElMessage.warning('請選擇文檔')
  const payload = buildPayload()
  dialog.submitting = true
  try {
    if (dialog.isEdit) {
      await updateShare(dialog.token, payload)
      ElMessage.success('已更新分享設定')
      dialog.visible = false
      await load()
    } else {
      const sl = await createShare(payload)
      ElMessage.success('已建立分享鏈接')
      dialog.visible = false
      await load()
      copyLink(sl.token)
    }
  } finally {
    dialog.submitting = false
  }
}

async function toggleActive(row) {
  await updateShare(row.token, { is_active: !row.is_active })
  ElMessage.success(row.is_active ? '已停用' : '已啟用')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`確定刪除分享鏈接？`, '刪除確認', { type: 'warning' })
  await deleteShare(row.token)
  ElMessage.success('已刪除')
  load()
}

onMounted(async () => {
  await loadPlatforms()
  await load()
})

const totalViews = computed(() => list.value.reduce((s, r) => s + (r.view_count || 0), 0))
</script>

<template>
  <div class="sm">
    <div class="bar">
      <h2>發佈鏈接管理</h2>
      <div class="actions">
        <el-select v-model="filterPlatform" placeholder="全部文檔" clearable style="width:180px" @change="load">
          <el-option v-for="p in platforms" :key="p.id" :label="p.title" :value="p.id" />
        </el-select>
        <el-input v-model="search" placeholder="搜尋標題" clearable style="width:180px" @clear="load" @keyup.enter="load" />
        <el-button @click="load">查詢</el-button>
        <el-button type="primary" @click="openCreate">新增分享</el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column label="Logo" width="72" align="center">
        <template #default="{ row }">
          <img v-if="row.platform_logo_url" :src="row.platform_logo_url" class="row-logo" :alt="row.platform_title" />
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column label="標題 / 範圍" min-width="180">
        <template #default="{ row }">
          <div>{{ row.title || row.platform_title }}</div>
          <el-tag size="small" type="info">{{ row.scope_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="platform_title" label="文檔" min-width="120" />
      <el-table-column label="保護" width="180">
        <template #default="{ row }">
          <el-tag v-if="row.has_password" size="small" type="warning">密碼</el-tag>
          <el-tag v-if="row.expires_at" size="small" type="warning" style="margin-left:4px">過期</el-tag>
          <el-tag v-if="row.max_views" size="small" type="warning" style="margin-left:4px">限次</el-tag>
          <span v-if="!row.has_password && !row.expires_at && !row.max_views" class="muted">公開</span>
        </template>
      </el-table-column>
      <el-table-column label="密碼" width="120">
        <template #default="{ row }">
          <span v-if="row.password_plain" class="pwd-display pwd-blur" :title="點擊複製" @click="copyPassword(row.password_plain)">{{ row.password_plain }}</span>
          <span v-else class="muted">無</span>
        </template>
      </el-table-column>
      <el-table-column label="狀態" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" effect="plain">
            {{ row.is_active ? '啟用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="訪問" width="110">
        <template #default="{ row }">{{ row.view_count }}{{ row.max_views ? ' / ' + row.max_views : '' }} 次</template>
      </el-table-column>
      <el-table-column label="過期時間" width="150">
        <template #default="{ row }">
          <span v-if="row.expires_at">{{ row.expires_at.slice(0, 16).replace('T', ' ') }}</span>
          <span v-else class="muted">永久</span>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="建立時間" min-width="150">
        <template #default="{ row }">{{ row.created_at?.slice(0, 16).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column label="發佈鏈接" min-width="220">
        <template #default="{ row }">
          <a :href="fullUrl(row.token)" target="_blank" class="link-text">{{ fullUrl(row.token) }}</a>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="copyLink(row.token)">複製鏈接</el-button>
          <el-button link type="primary" @click="openEdit(row)">編輯</el-button>
          <el-button link :type="row.is_active ? 'warning' : 'success'" @click="toggleActive(row)">
            {{ row.is_active ? '停用' : '啟用' }}
          </el-button>
          <el-button link type="danger" @click="remove(row)">刪除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增 / 編輯 對話框 -->
    <el-dialog
      v-model="dialog.visible"
      :title="dialog.isEdit ? '編輯分享設定' : '新增分享鏈接'"
      width="520px"
    >
      <el-form label-width="90px">
        <el-form-item label="文檔">
          <el-select v-model="dialog.form.platform" style="width:100%" @change="onPlatformChange">
            <el-option v-for="p in platforms" :key="p.id" :label="p.title" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="分享範圍">
          <el-tree-select
            v-model="dialog.form.section"
            :data="dialog.treeData"
            :props="{ label: 'title', value: 'id', children: 'children' }"
            check-strictly
            clearable
            placeholder="整本文檔（不選=全部）"
            style="width:100%"
          />
        </el-form-item>
        <el-form-item label="標題">
          <el-input v-model="dialog.form.title" placeholder="可選" />
        </el-form-item>

        <el-form-item label="密碼">
          <div class="pwd">
            <el-input
              v-model="dialog.form.password"
              :placeholder="dialog.isEdit ? '留空=不修改；輸入=變更' : '留空=無密碼'"
              :disabled="dialog.form.clearPassword"
              show-password
            />
            <el-checkbox v-if="dialog.isEdit" v-model="dialog.form.clearPassword">清除密碼</el-checkbox>
            <span v-if="dialog.isEdit" class="muted">{{ dialog.form.clearPassword ? '將清除密碼保護' : '' }}</span>
          </div>
        </el-form-item>

        <el-form-item label="過期時間">
          <el-date-picker
            v-model="dialog.form.expires_at"
            type="datetime"
            placeholder="留空=永久"
            style="width:100%"
          />
          <el-button v-if="dialog.form.expires_at" link type="info" size="small" @click="dialog.form.expires_at = null" style="margin-left:8px">清除過期</el-button>
        </el-form-item>
        <el-form-item label="訪問次數">
          <el-input-number v-model="dialog.form.max_views" :min="1" placeholder="留空=不限" controls-position="right" />
          <span class="muted" style="margin-left:8px">留空=不限</span>
          <el-button v-if="dialog.form.max_views" link type="info" size="small" @click="dialog.form.max_views = null" style="margin-left:8px">設為不限</el-button>
        </el-form-item>
        <el-form-item label="啟用">
          <el-switch v-model="dialog.form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">
          {{ dialog.isEdit ? '儲存' : '建立並複製' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.bar { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; flex-wrap:wrap; gap:8px; }
.bar h2 { margin:0; }
.actions { display:flex; gap:8px; flex-wrap:wrap; }
.muted { color:#86909c; font-size:12px; }
.pwd-display { font-size:12px; color:#4e5969; margin-left:4px; font-family:monospace; }
.pwd-blur { filter: blur(4px); cursor: pointer; transition: filter 0.2s; }
.pwd-blur:hover { filter: none; }
.row-logo { width:40px; height:40px; object-fit:contain; border-radius:6px; border:1px solid #f0f0f0; padding:2px; }
.pwd { display:flex; align-items:center; gap:10px; width:100%; flex-wrap:wrap; }
.pwd :deep(.el-input) { flex:1; min-width:200px; }
.link-text { color:#165dff; text-decoration:none; font-size:12px; word-break:break-all; }
.link-text:hover { text-decoration:underline; }
</style>
