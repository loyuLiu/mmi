<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Download } from '@element-plus/icons-vue'
import { createPlatform, deletePlatform, getAccess, listPlatforms, putAccess, updatePlatform, exportPdf } from '@/api/manuals'
import { listUsers } from '@/api/users'
import { uploadMedia } from '@/api/media'
import { useAuthStore } from '@/stores/auth'
import MediaPicker from '@/components/MediaPicker.vue'
import ChangelogManageDialog from '@/components/ChangelogManageDialog.vue'
import CustomerSupportDialog from '@/components/CustomerSupportDialog.vue'
import PlatformTranslationDialog from '@/components/PlatformTranslationDialog.vue'

const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const list = ref([])

const dialog = ref({ visible: false, isEdit: false, submitting: false, form: {} })
const logoPickerVisible = ref(false)

const changelogDialog = ref({ visible: false, platform: null })
const customerSupportDialog = ref({ visible: false, platform: null })
const translationDialog = ref({ visible: false, platform: null })
const exportPdfDialog = ref({ visible: false, platform: null, language: '', exporting: false })

const accessDialog = ref({
  visible: false,
  platform: null,
  users: [],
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
      footer_copyright: '', website_url: '',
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
      footer_copyright: row.footer_copyright || '',
      website_url: row.website_url || '',
    },
  }
}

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
    ElMessage.success(t('media.uploadedToMedia', { name: m.original_name }))
  } catch (e) { /* 攔截器已提示 */ }
  return false
}
function clearLogo() {
  dialog.value.form.logo = ''
  dialog.value.form.logo_url = ''
}

async function submit() {
  const f = dialog.value.form
  if (!f.title) return ElMessage.warning(t('platform.inputTitle'))
  const base = {
    title: f.title, description: f.description, is_published: f.is_published,
    sort_order: f.sort_order, logo: f.logo || '',
    languages: f.languages || ['zh-hant'],
    default_language: f.default_language || 'zh-hant',
    footer_copyright: f.footer_copyright || '',
    website_url: f.website_url || '',
  }
  dialog.value.submitting = true
  try {
    if (dialog.value.isEdit) {
      await updatePlatform(f.id, base)
      ElMessage.success(t('platform.updated'))
    } else {
      const p = await createPlatform(base)
      ElMessage.success(t('platform.created'))
      router.push({ name: 'manual-editor', params: { slug: p.slug || p.id } })
    }
    dialog.value.visible = false
    load()
  } finally {
    dialog.value.submitting = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(t('platform.deleteConfirm', { title: row.title }), t('common.confirm'), { type: 'warning' })
  await deletePlatform(row.id)
  ElMessage.success(t('platform.deleted'))
  load()
}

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
    ElMessage.success(t('access.updated'))
    accessDialog.value.visible = false
    load()
  } finally {
    accessDialog.value.submitting = false
  }
}

function openChangelog(row) {
  changelogDialog.value.platform = row
  changelogDialog.value.visible = true
}

function openCustomerSupport(row) {
  customerSupportDialog.value.platform = row
  customerSupportDialog.value.visible = true
}

function openTranslation(row) {
  translationDialog.value.platform = row
  translationDialog.value.visible = true
}

function openExportPdf(row) {
  exportPdfDialog.value.platform = row
  exportPdfDialog.value.language = row.default_language || 'zh-hant'
  exportPdfDialog.value.exporting = false
  exportPdfDialog.value.visible = true
}

async function confirmExportPdf() {
  exportPdfDialog.value.exporting = true
  try {
    const res = await exportPdf(exportPdfDialog.value.platform.id, {
      language: exportPdfDialog.value.language,
    })
    const blob = res.data

    // 解析后端返回的文件名
    let filename = `${exportPdfDialog.value.platform.title}_${exportPdfDialog.value.language}.pdf`
    // 兼容不同 axios 版本获取 header
    const headers = res.headers
    const disposition = typeof headers.get === 'function' 
      ? headers.get('content-disposition') 
      : headers['content-disposition']
    
    if (disposition) {
      const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/)
      if (utf8Match) {
        filename = decodeURIComponent(utf8Match[1])
      }
    }

    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)

    ElMessage.success(t('platform.exportPdfSuccess'))
    exportPdfDialog.value.visible = false
  } catch (e) {
    const msg = e.response?.data?.message || t('platform.exportPdfFailed')
    ElMessage.error(msg)
  } finally {
    exportPdfDialog.value.exporting = false
  }
}

onMounted(load)
</script>

<template>
  <div class="admin">
    <div class="bar">
      <h2>{{ t('platform.management') }}</h2>
      <el-button type="primary" @click="openCreate">{{ t('platform.createPlatform') }}</el-button>
    </div>

    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column :label="t('platform.logo')" width="72" align="center">
        <template #default="{ row }">
          <img v-if="row.logo_url" :src="row.logo_url" class="row-logo" :alt="row.title" />
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="title" :label="t('platform.title')" min-width="180" />
      <el-table-column :label="t('platform.websiteUrl')" min-width="180">
        <template #default="{ row }">
          <a v-if="row.website_url" :href="row.website_url" target="_blank" class="website-link">{{ row.website_url }}</a>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="description" :label="t('platform.description')" min-width="200" show-overflow-tooltip />
      <el-table-column prop="section_count" :label="t('platform.sectionCount')" width="90" />
      <el-table-column :label="t('platform.status')" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_published ? 'success' : 'info'" effect="plain">
            {{ row.is_published ? t('platform.published') : t('platform.draft') }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" :label="t('platform.createdAt')" min-width="160">
        <template #default="{ row }">{{ row.created_at?.slice(0, 19).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column :label="t('common.actions')" width="540" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="router.push({ name: 'manual-editor', params: { slug: row.slug || row.id } })">{{ t('platform.editContent') }}</el-button>
          <el-button link type="primary" @click="openChangelog(row)">{{ t('platform.changelog') }}</el-button>
          <el-button link type="primary" @click="openCustomerSupport(row)">{{ t('platform.customerSupport') }}</el-button>
          <el-button link type="primary" @click="openTranslation(row)">{{ t('platform.titleTranslation') }}</el-button>
          <el-button link type="success" @click="openExportPdf(row)"><el-icon class="btn-icon"><Download /></el-icon>{{ t('platform.exportPdf') }}</el-button>
          <el-button v-if="auth.user?.is_super_admin" link type="success" @click="openAccess(row)">{{ t('platform.authorization') }}</el-button>
          <el-button link @click="openEdit(row)">{{ t('platform.settings') }}</el-button>
          <el-button link type="danger" @click="remove(row)">{{ t('common.delete') }}</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialog.visible" :title="dialog.isEdit ? t('platform.editPlatform') : t('platform.createPlatform')" width="560px">
      <el-form label-width="90px">
        <el-form-item :label="t('platform.title')"><el-input v-model="dialog.form.title" /></el-form-item>
        <el-form-item :label="t('platform.logo')">
          <div class="logo-field">
            <div class="logo-ops">
              <el-button size="small" @click="logoPickerVisible = true">{{ t('media.selectFromMedia') }}</el-button>
              <el-upload :show-file-list="false" :before-upload="onUploadLogo" accept="image/*">
                <el-button size="small" :icon="UploadFilled">{{ t('admin.uploadNew') }}</el-button>
              </el-upload>
              <el-button v-if="dialog.form.logo_url" size="small" link type="danger" @click="clearLogo">{{ t('admin.clear') }}</el-button>
            </div>
            <div class="logo-preview">
              <img v-if="dialog.form.logo_url" :src="dialog.form.logo_url" class="logo-img" />
              <span v-else class="muted">{{ t('platform.notSet') }}</span>
            </div>
          </div>
        </el-form-item>
        <el-form-item :label="t('platform.description')"><el-input v-model="dialog.form.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item :label="t('platform.languages')">
          <el-checkbox-group v-model="dialog.form.languages">
            <el-checkbox label="zh-hant">{{ t('language.zh-hant') }}</el-checkbox>
            <el-checkbox label="zh-hans">{{ t('language.zh-hans') }}</el-checkbox>
            <el-checkbox label="en">{{ t('language.en') }}</el-checkbox>
            <el-checkbox label="pt">{{ t('language.pt') }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item :label="t('platform.defaultLanguage')">
          <el-select v-model="dialog.form.default_language" style="width:100%">
            <el-option
              v-for="lang in dialog.form.languages"
              :key="lang"
              :label="LANG_LABELS[lang]"
              :value="lang"
            />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('platform.sortOrder')"><el-input-number v-model="dialog.form.sort_order" :min="0" /></el-form-item>
        <el-form-item :label="t('platform.footerCopyright')">
          <el-input v-model="dialog.form.footer_copyright" :placeholder="t('platform.footerCopyrightPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('platform.websiteUrl')">
          <el-input v-model="dialog.form.website_url" :placeholder="t('platform.websiteUrlPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('platform.publish')"><el-switch v-model="dialog.form.is_published" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">{{ t('common.confirm') }}</el-button>
      </template>
    </el-dialog>
    <el-dialog v-model="accessDialog.visible" :title="t('access.management', { title: accessDialog.platform?.title })" width="620px" top="6vh">
      <el-table :data="accessDialog.users" border max-height="60vh">
        <el-table-column prop="username" :label="t('access.username')" min-width="120" />
        <el-table-column :label="t('access.role')" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.is_super_admin ? 'danger' : row.role === 'editor' ? 'warning' : 'info'">
              {{ row.is_super_admin ? t('access.superAdmin') : row.role }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="t('access.viewAccess')" width="100" align="center">
          <template #default="{ row }">
            <el-checkbox
              :model-value="isGranted(row.id)"
              :disabled="row.is_super_admin"
              @change="(v) => toggleGrant(row.id, v)"
            />
          </template>
        </el-table-column>
        <el-table-column :label="t('access.canEdit')" width="100" align="center">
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
        <el-button @click="accessDialog.visible = false">{{ t('access.cancel') }}</el-button>
        <el-button type="primary" :loading="accessDialog.submitting" @click="saveAccess">{{ t('access.save') }}</el-button>
      </template>
    </el-dialog>

    <MediaPicker v-model="logoPickerVisible" :title="t('media.selectLogoTitle')" @select="onPickLogo" />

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

    <el-dialog
      v-model="exportPdfDialog.visible"
      :title="t('platform.exportPdfTitle', { title: exportPdfDialog.platform?.title })"
      width="420px"
    >
      <el-form label-width="80px">
        <el-form-item :label="t('platform.exportLanguage')">
          <el-select v-model="exportPdfDialog.language" style="width: 100%">
            <el-option
              v-for="lang in exportPdfDialog.platform?.languages || ['zh-hant']"
              :key="lang"
              :label="LANG_LABELS[lang] || lang"
              :value="lang"
            />
          </el-select>
        </el-form-item>
        <div class="export-hint">
          {{ t('platform.exportPdfHint') }}
        </div>
      </el-form>
      <template #footer>
        <el-button @click="exportPdfDialog.visible = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="exportPdfDialog.exporting" @click="confirmExportPdf">
          <el-icon class="btn-icon"><Download /></el-icon>
          {{ t('platform.exportPdf') }}
        </el-button>
      </template>
    </el-dialog>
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
.website-link { color: #165dff; text-decoration: none; font-size: 13px; }
.website-link:hover { text-decoration: underline; }
.export-hint { font-size: 12px; color: #86909c; line-height: 1.6; margin-top: 8px; padding: 10px; background: #f7f8fa; border-radius: 6px; }
.btn-icon { margin-right: 4px; }
</style>
