<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { listPlatforms, getPlatformTree } from '@/api/manuals'
import { createShare, deleteShare, listShares, updateShare } from '@/api/shares'
import { uploadMedia } from '@/api/media'
import MediaPicker from '@/components/MediaPicker.vue'

const { t } = useI18n()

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
    section: null,
    title: '',
    password: '',
    clearPassword: false,
    expires_at: null,
    max_views: null,
    is_active: true,
    allow_export_pdf: false,
    favicon: '',
    favicon_url: '',
  },
  treeData: [],
})

const faviconPickerVisible = ref(false)

function fullUrl(token) {
  return `${window.location.origin}/help/${token}/`
}

async function copyLink(token) {
  const url = fullUrl(token)
  try {
    await navigator.clipboard.writeText(url)
    ElMessage.success(t('share.linkCopied'))
  } catch {
    ElMessage.info(url)
  }
}

async function copyPassword(pwd) {
  try {
    await navigator.clipboard.writeText(pwd)
    ElMessage.success(t('share.passwordCopied'))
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
  dialog.form.section = null
  loadTreeFor(dialog.form.platform)
}

function onPickFavicon(m) {
  dialog.form.favicon = m.path
  dialog.form.favicon_url = m.url
}

async function onUploadFavicon(file) {
  const raw = file.raw ?? file
  if (!raw) return false
  const fd = new FormData()
  fd.append('file', raw)
  try {
    const m = await uploadMedia(fd)
    dialog.form.favicon = m.path
    dialog.form.favicon_url = m.url
    ElMessage.success(t('media.uploadedToMedia', { name: m.original_name }))
  } catch (e) { /* 攔截器已提示 */ }
  return false
}

function clearFavicon() {
  dialog.form.favicon = ''
  dialog.form.favicon_url = ''
}

function openCreate() {
  dialog.isEdit = false
  dialog.token = null
  Object.assign(dialog.form, {
    platform: platforms.value[0]?.id || null,
    section: null, title: '', password: '', clearPassword: false,
    expires_at: null, max_views: null, is_active: true, allow_export_pdf: false,
    favicon: '', favicon_url: '',
  })
  dialog.treeData = []
  dialog.visible = true
  if (dialog.form.platform) loadTreeFor(dialog.form.platform)
}

async function openEdit(row) {
  dialog.isEdit = true
  dialog.token = row.token
  Object.assign(dialog.form, {
    platform: row.platform,
    section: row.section || null,
    title: row.title || '',
    password: row.password_plain || '',
    clearPassword: false,
    expires_at: row.expires_at ? new Date(row.expires_at) : null,
    max_views: row.max_views ?? null,
    is_active: row.is_active,
    allow_export_pdf: row.allow_export_pdf ?? false,
    favicon: row.favicon || '',
    favicon_url: row.favicon_url || '',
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
    allow_export_pdf: f.allow_export_pdf,
    favicon: f.favicon || '',
  }
  if (f.clearPassword) {
    data.password = ''
  } else if (f.password) {
    data.password = f.password
  }
  return data
}

async function submit() {
  if (!dialog.form.platform) return ElMessage.warning(t('share.pleaseSelectPlatform'))
  const payload = buildPayload()
  dialog.submitting = true
  try {
    if (dialog.isEdit) {
      await updateShare(dialog.token, payload)
      ElMessage.success(t('share.updatedShare'))
      dialog.visible = false
      await load()
    } else {
      const sl = await createShare(payload)
      ElMessage.success(t('share.createdShare'))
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
  ElMessage.success(row.is_active ? t('share.disable') : t('share.enable'))
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(t('share.deleteConfirm'), t('common.confirm'), { type: 'warning' })
  await deleteShare(row.token)
  ElMessage.success(t('share.deleted'))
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
      <h2>{{ t('share.management') }}</h2>
      <div class="actions">
        <el-select v-model="filterPlatform" :placeholder="t('share.allPlatforms')" clearable style="width:180px" @change="load">
          <el-option v-for="p in platforms" :key="p.id" :label="p.title" :value="p.id" />
        </el-select>
        <el-input v-model="search" :placeholder="t('share.searchTitle')" clearable style="width:180px" @clear="load" @keyup.enter="load" />
        <el-button @click="load">{{ t('share.query') }}</el-button>
        <el-button type="primary" @click="openCreate">{{ t('share.createShare') }}</el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column :label="t('share.logo')" width="72" align="center">
        <template #default="{ row }">
          <img v-if="row.platform_logo_url" :src="row.platform_logo_url" class="row-logo" :alt="row.platform_title" />
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column :label="t('share.titleScope')" min-width="180">
        <template #default="{ row }">
          <div>{{ row.title || row.platform_title }}</div>
          <el-tag size="small" type="info">{{ row.scope_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="platform_title" :label="t('share.platform')" min-width="120" />
      <el-table-column :label="t('share.protection')" width="180">
        <template #default="{ row }">
          <el-tag v-if="row.has_password" size="small" type="warning">{{ t('share.password') }}</el-tag>
          <el-tag v-if="row.expires_at" size="small" type="warning" style="margin-left:4px">{{ t('share.expiry') }}</el-tag>
          <el-tag v-if="row.max_views" size="small" type="warning" style="margin-left:4px">{{ t('share.viewLimit') }}</el-tag>
          <span v-if="!row.has_password && !row.expires_at && !row.max_views" class="muted">{{ t('share.public') }}</span>
        </template>
      </el-table-column>
      <el-table-column :label="t('share.passwordLabel')" width="120">
        <template #default="{ row }">
          <span v-if="row.password_plain" class="pwd-display pwd-blur" :title="t('share.clickToCopy')" @click="copyPassword(row.password_plain)">{{ row.password_plain }}</span>
          <span v-else class="muted">{{ t('share.noPassword') }}</span>
        </template>
      </el-table-column>
      <el-table-column :label="t('share.status')" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" effect="plain">
            {{ row.is_active ? t('share.active') : t('share.inactive') }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column :label="t('share.views')" width="110">
        <template #default="{ row }">{{ row.view_count }}{{ row.max_views ? ' / ' + row.max_views : '' }} {{ t('share.times') }}</template>
      </el-table-column>
      <el-table-column :label="t('share.expiresAt')" width="150">
        <template #default="{ row }">
          <span v-if="row.expires_at">{{ row.expires_at.slice(0, 16).replace('T', ' ') }}</span>
          <span v-else class="muted">{{ t('share.permanent') }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" :label="t('share.createdAt')" min-width="150">
        <template #default="{ row }">{{ row.created_at?.slice(0, 16).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column :label="t('share.shareLink')" min-width="220">
        <template #default="{ row }">
          <a :href="fullUrl(row.token)" target="_blank" class="link-text">{{ fullUrl(row.token) }}</a>
        </template>
      </el-table-column>
      <el-table-column :label="t('common.actions')" width="260" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="copyLink(row.token)">{{ t('share.copyLink') }}</el-button>
          <el-button link type="primary" @click="openEdit(row)">{{ t('share.edit') }}</el-button>
          <el-button link :type="row.is_active ? 'warning' : 'success'" @click="toggleActive(row)">
            {{ row.is_active ? t('share.disable') : t('share.enable') }}
          </el-button>
          <el-button link type="danger" @click="remove(row)">{{ t('share.delete') }}</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog
      v-model="dialog.visible"
      :title="dialog.isEdit ? t('share.editShare') : t('share.newShareLink')"
      width="520px"
    >
      <el-form label-width="110px">
        <el-form-item :label="t('share.platform')">
          <el-select v-model="dialog.form.platform" style="width:100%" @change="onPlatformChange">
            <el-option v-for="p in platforms" :key="p.id" :label="p.title" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('share.shareScope')">
          <el-tree-select
            v-model="dialog.form.section"
            :data="dialog.treeData"
            :props="{ label: 'title', value: 'id', children: 'children' }"
            check-strictly
            clearable
            :placeholder="t('share.wholeDocument')"
            style="width:100%"
          />
        </el-form-item>
        <el-form-item :label="t('share.shareTitle')">
          <el-input v-model="dialog.form.title" :placeholder="t('common.optional')" />
        </el-form-item>

        <el-form-item :label="t('share.sharePassword')">
          <div class="pwd">
            <el-input
              v-model="dialog.form.password"
              :placeholder="dialog.isEdit ? t('share.passwordPlaceholderEdit') : t('share.passwordPlaceholderNew')"
              :disabled="dialog.form.clearPassword"
              show-password
            />
            <el-checkbox v-if="dialog.isEdit" v-model="dialog.form.clearPassword">{{ t('share.clearPassword') }}</el-checkbox>
            <span v-if="dialog.isEdit" class="muted">{{ dialog.form.clearPassword ? t('share.clearPasswordHint') : '' }}</span>
          </div>
        </el-form-item>

        <el-form-item :label="t('share.expiresAtLabel')">
          <el-date-picker
            v-model="dialog.form.expires_at"
            type="datetime"
            :placeholder="t('share.expiresPlaceholder')"
            style="width:100%"
          />
          <el-button v-if="dialog.form.expires_at" link type="info" size="small" @click="dialog.form.expires_at = null" style="margin-left:8px">{{ t('share.clearExpiry') }}</el-button>
        </el-form-item>
        <el-form-item :label="t('share.maxViews')">
          <el-input-number v-model="dialog.form.max_views" :min="1" :placeholder="t('share.maxViewsPlaceholder')" controls-position="right" />
          <span class="muted" style="margin-left:8px">{{ t('share.maxViewsHint') }}</span>
          <el-button v-if="dialog.form.max_views" link type="info" size="small" @click="dialog.form.max_views = null" style="margin-left:8px">{{ t('share.setUnlimited') }}</el-button>
        </el-form-item>
        <el-form-item :label="t('share.enabled')">
          <el-switch v-model="dialog.form.is_active" />
        </el-form-item>
        <el-form-item :label="t('share.allowExportPdf')">
          <el-switch v-model="dialog.form.allow_export_pdf" />
        </el-form-item>
        <el-form-item :label="t('share.favicon')">
          <div class="logo-field">
            <div class="logo-ops">
              <el-button size="small" @click="faviconPickerVisible = true">{{ t('media.selectFromMedia') }}</el-button>
              <el-upload :show-file-list="false" :before-upload="onUploadFavicon" accept="image/*">
                <el-button size="small" :icon="UploadFilled">{{ t('admin.uploadNew') }}</el-button>
              </el-upload>
              <el-button v-if="dialog.form.favicon_url" size="small" link type="danger" @click="clearFavicon">{{ t('admin.clear') }}</el-button>
            </div>
            <div class="logo-preview">
              <img v-if="dialog.form.favicon_url" :src="dialog.form.favicon_url" class="favicon-img" />
              <span v-else class="muted">{{ t('admin.notSet') }}</span>
            </div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">{{ t('share.cancel') }}</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">
          {{ dialog.isEdit ? t('share.save') : t('share.createAndCopy') }}
        </el-button>
      </template>
    </el-dialog>

    <MediaPicker v-model="faviconPickerVisible" :title="t('media.selectFavicon')" @select="onPickFavicon" />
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
.logo-field { width: 100%; }
.logo-ops { display: flex; gap: 8px; flex-wrap: wrap; }
.logo-preview { margin-top: 8px; }
.favicon-img { max-height: 40px; border: 1px solid #f0f0f0; border-radius: 6px; padding: 2px 6px; }
</style>
