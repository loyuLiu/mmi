<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { createPlatform, deletePlatform, getAccess, listPlatforms, putAccess, updatePlatform } from '@/api/manuals'
import { listUsers } from '@/api/users'
import { uploadMedia } from '@/api/media'
import { useAuthStore } from '@/stores/auth'
import MediaPicker from '@/components/MediaPicker.vue'
import ChangelogManageDialog from '@/components/ChangelogManageDialog.vue'
import CustomerSupportDialog from '@/components/CustomerSupportDialog.vue'
import PlatformTranslationDialog from '@/components/PlatformTranslationDialog.vue'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const list = ref([])

const dialog = ref({ visible: false, isEdit: false, submitting: false, form: {} })
const logoPickerVisible = ref(false)

// 更新日志管理
const changelogDialog = ref({ visible: false, platform: null })

// 客服支援管理
const customerSupportDialog = ref({ visible: false, platform: null })

// 文檔翻譯管理
const translationDialog = ref({ visible: false, platform: null })

// 授權管理
const accessDialog = ref({
  visible: false,
  platform: null,
  users: [],
  // Map: userId -> { granted: bool, can_edit: bool }
  grants: {},
  submitting: false,
})

async function load() {
  loading.value = true
  try {
    const data = await listPlatforms()
    list.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loading.value = false
  }
}

const LANG_LABELS = {
  'zh-hant': '繁體中文',
  'zh-hans': '简体中文',
  'en': 'English',
  'pt': 'Português',
}

function openCreate() {
  dialog.value = {
    visible: true, isEdit: false, submitting: false,
    form: {
      title: '', description: '', is_published: true, sort_order: 0,
      logo: '', logo_url: '',
      languages: ['zh-hant'], default_language: 'zh-hant',
    },
  }
}

function openEdit(row) {
  dialog.value = {
    visible: true, isEdit: true, submitting: false,
    form: {
      ...row,
      logo: row.logo || '', logo_url: row.logo_url || '',
      languages: row.languages || ['zh-hant'],
      default_language: row.default_language || 'zh-hant',
    },
  }
}

// Logo：從媒體庫選 / 上傳（入庫）/ 清除
function onPickLogo(m) {
  dialog.value.form.logo = m.path
  dialog.value.form.logo_url = m.url
}
async function onUploadLogo(file) {
  const raw = file.raw ?? file
  if (!raw) return false
  const fd = new FormData()
  fd.append('file', raw)
  try {
    const m = await uploadMedia(fd)
    dialog.value.form.logo = m.path
    dialog.value.form.logo_url = m.url
    ElMessage.success(`已上傳至媒體庫：${m.original_name}`)
  } catch (e) { /* 攔截器已提示 */ }
  return false
}
function clearLogo() {
  dialog.value.form.logo = ''
  dialog.value.form.logo_url = ''
}

async function submit() {
  const f = dialog.value.form
  if (!f.title) return ElMessage.warning('請輸入標題')
  const base = {
    title: f.title, description: f.description, is_published: f.is_published,
    sort_order: f.sort_order, logo: f.logo || '',
    languages: f.languages || ['zh-hant'],
    default_language: f.default_language || 'zh-hant',
  }
  dialog.value.submitting = true
  try {
    if (dialog.value.isEdit) {
      await updatePlatform(f.id, base)
      ElMessage.success('已更新')
    } else {
      const p = await createPlatform(base)
      ElMessage.success('已建立')
      router.push({ name: 'manual-editor', params: { slug: p.slug || p.id } })
    }
    dialog.value.visible = false
    load()
  } finally {
    dialog.value.submitting = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`確定刪除文檔「${row.title}」？所有章節將一併刪除。`, '刪除確認', { type: 'warning' })
  await deletePlatform(row.id)
  ElMessage.success('已刪除')
  load()
}

// ============ 授權管理 ============
async function openAccess(row) {
  accessDialog.value.platform = row
  accessDialog.value.grants = {}
  accessDialog.value.visible = true
  const [users, grants] = await Promise.all([listUsers(), getAccess(row.id)])
  accessDialog.value.users = Array.isArray(users) ? users : users.results || []
  const map = {}
  for (const g of grants) map[g.user] = { granted: true, can_edit: g.can_edit }
  accessDialog.value.grants = map
}

function isGranted(uid) {
  return !!accessDialog.value.grants[uid]?.granted
}

function toggleGrant(uid, on) {
  const cur = accessDialog.value.grants[uid] || { granted: false, can_edit: false }
  cur.granted = on
  accessDialog.value.grants[uid] = cur
}

function setCanEdit(uid, val) {
  const cur = accessDialog.value.grants[uid] || { granted: false, can_edit: false }
  cur.can_edit = val
  if (val) cur.granted = true
  accessDialog.value.grants[uid] = cur
}

async function saveAccess() {
  const grants = []
  for (const [uid, info] of Object.entries(accessDialog.value.grants)) {
    if (info.granted) grants.push({ user: Number(uid), can_edit: !!info.can_edit })
  }
  accessDialog.value.submitting = true
  try {
    await putAccess(accessDialog.value.platform.id, grants)
    ElMessage.success('授權已更新')
    accessDialog.value.visible = false
    load()
  } finally {
    accessDialog.value.submitting = false
  }
}

// ============ 更新日志管理 ============
function openChangelog(row) {
  changelogDialog.value.platform = row
  changelogDialog.value.visible = true
}

// ============ 客服支援管理 ============
function openCustomerSupport(row) {
  customerSupportDialog.value.platform = row
  customerSupportDialog.value.visible = true
}

// ============ 文檔翻譯管理 ============
function openTranslation(row) {
  translationDialog.value.platform = row
  translationDialog.value.visible = true
}

onMounted(load)
</script>

<template>
  <div class="admin">
    <div class="bar">
      <h2>文檔管理</h2>
      <el-button type="primary" @click="openCreate">新增平臺文檔</el-button>
    </div>

    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column label="Logo" width="72" align="center">
        <template #default="{ row }">
          <img v-if="row.logo_url" :src="row.logo_url" class="row-logo" :alt="row.title" />
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="title" label="文檔名稱" min-width="180" />
      <el-table-column prop="description" label="説明" min-width="200" show-overflow-tooltip />
      <el-table-column prop="section_count" label="章節數" width="90" />
      <el-table-column label="狀態" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_published ? 'success' : 'info'" effect="plain">
            {{ row.is_published ? '已發佈' : '草稿' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="建立時間" min-width="160">
        <template #default="{ row }">{{ row.created_at?.slice(0, 19).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column label="操作" width="460" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="router.push({ name: 'manual-editor', params: { slug: row.slug || row.id } })">編輯內容</el-button>
          <el-button link type="primary" @click="openChangelog(row)">更新日志</el-button>
          <el-button link type="primary" @click="openCustomerSupport(row)">客服支援</el-button>
          <el-button link type="primary" @click="openTranslation(row)">翻譯</el-button>
          <el-button v-if="auth.user?.is_super_admin" link type="success" @click="openAccess(row)">授權</el-button>
          <el-button link @click="openEdit(row)">設定</el-button>
          <el-button link type="danger" @click="remove(row)">刪除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialog.visible" :title="dialog.isEdit ? '編輯文檔' : '新增平臺文檔'" width="560px">
      <el-form label-width="90px">
        <el-form-item label="標題"><el-input v-model="dialog.form.title" /></el-form-item>
        <el-form-item label="Logo">
          <div class="logo-field">
            <div class="logo-ops">
              <el-button size="small" @click="logoPickerVisible = true">從媒體庫選擇</el-button>
              <el-upload :show-file-list="false" :before-upload="onUploadLogo" accept="image/*">
                <el-button size="small" :icon="UploadFilled">上傳新圖片</el-button>
              </el-upload>
              <el-button v-if="dialog.form.logo_url" size="small" link type="danger" @click="clearLogo">清除</el-button>
            </div>
            <div class="logo-preview">
              <img v-if="dialog.form.logo_url" :src="dialog.form.logo_url" class="logo-img" />
              <span v-else class="muted">（未設定）</span>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="説明"><el-input v-model="dialog.form.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="支持語言">
          <el-checkbox-group v-model="dialog.form.languages">
            <el-checkbox label="zh-hant">繁體中文</el-checkbox>
            <el-checkbox label="zh-hans">简体中文</el-checkbox>
            <el-checkbox label="en">English</el-checkbox>
            <el-checkbox label="pt">Português</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="預設語言">
          <el-select v-model="dialog.form.default_language" style="width:100%">
            <el-option
              v-for="lang in dialog.form.languages"
              :key="lang"
              :label="LANG_LABELS[lang]"
              :value="lang"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="排序"><el-input-number v-model="dialog.form.sort_order" :min="0" /></el-form-item>
        <el-form-item label="發佈"><el-switch v-model="dialog.form.is_published" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">確定</el-button>
      </template>
    </el-dialog>
    <el-dialog v-model="accessDialog.visible" :title="`授權管理 — ${accessDialog.platform?.title}`" width="620px" top="6vh">
      <el-table :data="accessDialog.users" border max-height="60vh">
        <el-table-column prop="username" label="帳號" min-width="120" />
        <el-table-column label="角色" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.is_super_admin ? 'danger' : row.role === 'editor' ? 'warning' : 'info'">
              {{ row.is_super_admin ? '超管' : row.role }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="授權查看" width="100" align="center">
          <template #default="{ row }">
            <el-checkbox
              :model-value="isGranted(row.id)"
              :disabled="row.is_super_admin"
              @change="(v) => toggleGrant(row.id, v)"
            />
          </template>
        </el-table-column>
        <el-table-column label="可編輯" width="100" align="center">
          <template #default="{ row }">
            <el-switch
              :model-value="!!accessDialog.grants[row.id]?.can_edit"
              :disabled="row.is_super_admin || !isGranted(row.id)"
              @change="(v) => setCanEdit(row.id, v)"
            />
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="accessDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="accessDialog.submitting" @click="saveAccess">儲存授權</el-button>
      </template>
    </el-dialog>

    <MediaPicker v-model="logoPickerVisible" title="選擇文檔 Logo" @select="onPickLogo" />

    <ChangelogManageDialog
      v-model="changelogDialog.visible"
      :platform="changelogDialog.platform"
    />

    <CustomerSupportDialog
      v-model="customerSupportDialog.visible"
      :platform="customerSupportDialog.platform"
    />

    <PlatformTranslationDialog
      v-model="translationDialog.visible"
      :platform="translationDialog.platform"
    />
  </div>
</template>

<style scoped>
.bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.bar h2 { margin: 0; }
.logo-field { width: 100%; }
.logo-ops { display: flex; gap: 8px; flex-wrap: wrap; }
.logo-preview { margin-top: 8px; }
.logo-img { max-height: 40px; border: 1px solid #f0f0f0; border-radius: 6px; padding: 2px 6px; }
.muted { color: #c0c4cc; font-size: 13px; }
.row-logo { width: 40px; height: 40px; object-fit: contain; border-radius: 6px; border: 1px solid #f0f0f0; padding: 2px; }
</style>
