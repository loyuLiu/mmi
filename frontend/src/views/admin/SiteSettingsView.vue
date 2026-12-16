<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { UploadFilled, Setting, Connection, Picture, Link, Check } from '@element-plus/icons-vue'
import { getSiteConfig, updateSiteConfig, testLDAP } from '@/api/siteConfig'
import { uploadMedia } from '@/api/media'
import { useSiteConfigStore } from '@/stores/siteConfig'
import MediaPicker from '@/components/MediaPicker.vue'

const { t } = useI18n()
const siteStore = useSiteConfigStore()
const loading = ref(false)
const saving = ref(false)
const testingLDAP = ref(false)

const form = reactive({
  site_name: '', site_title: '', logo: '', favicon: '', footer_copyright: '',
  ldap_enabled: false,
  ldap_server_uri: '',
  ldap_bind_dn: '',
  ldap_bind_password: '',
  ldap_search_base: '',
  ldap_search_filter: '',
  ldap_attr_map: '',
})
const current = reactive({ logo_url: '', favicon_url: '' })

const picker = reactive({ visible: false, target: 'logo' })

async function load() {
  loading.value = true
  try {
    const d = await getSiteConfig()
    form.site_name = d.site_name || ''
    form.site_title = d.site_title || ''
    form.logo = d.logo || ''
    form.favicon = d.favicon || ''
    form.footer_copyright = d.footer_copyright || ''
    form.ldap_enabled = d.ldap_enabled || false
    form.ldap_server_uri = d.ldap_server_uri || ''
    form.ldap_bind_dn = d.ldap_bind_dn || ''
    form.ldap_bind_password = d.ldap_bind_password || ''
    form.ldap_search_base = d.ldap_search_base || ''
    form.ldap_search_filter = d.ldap_search_filter || ''
    form.ldap_attr_map = d.ldap_attr_map ? JSON.stringify(d.ldap_attr_map, null, 2) : ''
    current.logo_url = d.logo_url || ''
    current.favicon_url = d.favicon_url || ''
  } finally {
    loading.value = false
  }
}

onMounted(load)

function openPicker(target) {
  picker.target = target
  picker.visible = true
}

function onPick(m) {
  if (picker.target === 'logo') {
    form.logo = m.path
    current.logo_url = m.url
  } else {
    form.favicon = m.path
    current.favicon_url = m.url
  }
}

async function onUpload(target, file) {
  const raw = file.raw ?? file
  if (!raw) return false
  const fd = new FormData()
  fd.append('file', raw)
  try {
    const m = await uploadMedia(fd)
    if (target === 'logo') {
      form.logo = m.path
      current.logo_url = m.url
    } else {
      form.favicon = m.path
      current.favicon_url = m.url
    }
    ElMessage.success(t('siteSettings.uploadedToMedia', { name: m.original_name }))
  } catch (e) {
    /* 攔截器已提示 */
  }
  return false
}

function clearField(target) {
  if (target === 'logo') {
    form.logo = ''
    current.logo_url = ''
  } else {
    form.favicon = ''
    current.favicon_url = ''
  }
}

async function save() {
  saving.value = true
  try {
    let attrMap = {}
    if (form.ldap_attr_map) {
      try {
        attrMap = JSON.parse(form.ldap_attr_map)
      } catch (e) {
        ElMessage.error('字段映射 JSON 格式錯誤')
        return
      }
    }
    await updateSiteConfig({
      site_name: form.site_name,
      site_title: form.site_title,
      logo: form.logo,
      favicon: form.favicon,
      footer_copyright: form.footer_copyright,
      ldap_enabled: form.ldap_enabled,
      ldap_server_uri: form.ldap_server_uri,
      ldap_bind_dn: form.ldap_bind_dn,
      ldap_bind_password: form.ldap_bind_password,
      ldap_search_base: form.ldap_search_base,
      ldap_search_filter: form.ldap_search_filter,
      ldap_attr_map: attrMap,
    })
    await load()
    await siteStore.refresh()
    ElMessage.success(t('siteSettings.saved'))
  } finally {
    saving.value = false
  }
}

async function testLDAPConnection() {
  testingLDAP.value = true
  try {
    const res = await testLDAP({
      ldap_server_uri: form.ldap_server_uri,
      ldap_bind_dn: form.ldap_bind_dn,
      ldap_bind_password: form.ldap_bind_password,
      ldap_search_base: form.ldap_search_base,
      ldap_search_filter: form.ldap_search_filter,
    })
    ElMessage.success(res.message || 'LDAP 測試成功')
  } catch (e) {
    const msg = e.response?.data?.message || 'LDAP 測試失敗'
    ElMessage.error(msg)
  } finally {
    testingLDAP.value = false
  }
}
</script>

<template>
  <div class="site-settings" v-loading="loading">
    <div class="page-header">
      <div class="header-content">
        <el-icon :size="24" class="header-icon"><Setting /></el-icon>
        <div class="header-text">
          <h2>{{ t('siteSettings.title') }}</h2>
          <p class="hint">{{ t('siteSettings.hint') }}</p>
        </div>
      </div>
    </div>

    <div class="settings-container">
      <el-card class="settings-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon :size="18" class="card-icon"><Picture /></el-icon>
            <span>{{ t('siteSettings.basicSettings') }}</span>
          </div>
        </template>

        <el-form :model="form" label-position="top" class="settings-form" @submit.prevent>
          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item :label="t('siteSettings.siteName')">
                <el-input
                  v-model="form.site_name"
                  :placeholder="t('siteSettings.siteNamePlaceholder')"
                  size="large"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item :label="t('siteSettings.browserTitle')">
                <el-input
                  v-model="form.site_title"
                  :placeholder="t('siteSettings.browserTitlePlaceholder')"
                  size="large"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item :label="t('siteSettings.platformLogo')" class="image-upload-item">
            <div class="image-upload-area">
              <div class="image-preview" :class="{ 'has-image': current.logo_url }">
                <img v-if="current.logo_url" :src="current.logo_url" class="preview-logo" />
                <div v-else class="preview-placeholder">
                  <el-icon :size="32"><Picture /></el-icon>
                  <span>{{ t('siteSettings.notSetLogo') }}</span>
                </div>
              </div>
              <div class="image-actions">
                <el-button @click="openPicker('logo')">{{ t('siteSettings.selectFromMedia') }}</el-button>
                <el-upload
                  :show-file-list="false"
                  :before-upload="(f) => onUpload('logo', f)"
                  accept="image/*"
                >
                  <el-button :icon="UploadFilled">{{ t('siteSettings.uploadNewImage') }}</el-button>
                </el-upload>
                <el-button v-if="current.logo_url" type="danger" plain @click="clearField('logo')">
                  {{ t('siteSettings.clear') }}
                </el-button>
              </div>
              <div v-if="form.logo" class="image-path">{{ t('siteSettings.selected', { path: form.logo }) }}</div>
            </div>
          </el-form-item>

          <el-form-item :label="t('siteSettings.favicon')" class="image-upload-item">
            <div class="image-upload-area">
              <div class="image-preview favicon-preview" :class="{ 'has-image': current.favicon_url }">
                <img v-if="current.favicon_url" :src="current.favicon_url" class="preview-favicon" />
                <div v-else class="preview-placeholder">
                  <el-icon :size="24"><Link /></el-icon>
                  <span>{{ t('siteSettings.notSetFavicon') }}</span>
                </div>
              </div>
              <div class="image-actions">
                <el-button @click="openPicker('favicon')">{{ t('siteSettings.selectFromMedia') }}</el-button>
                <el-upload
                  :show-file-list="false"
                  :before-upload="(f) => onUpload('favicon', f)"
                  accept="image/*"
                >
                  <el-button :icon="UploadFilled">{{ t('siteSettings.uploadNewImage') }}</el-button>
                </el-upload>
                <el-button v-if="current.favicon_url" type="danger" plain @click="clearField('favicon')">
                  {{ t('siteSettings.clear') }}
                </el-button>
              </div>
              <div v-if="form.favicon" class="image-path">{{ t('siteSettings.selected', { path: form.favicon }) }}</div>
              <div class="image-tip">{{ t('siteSettings.faviconTip') }}</div>
            </div>
          </el-form-item>

          <el-form-item :label="t('siteSettings.footerCopyright')">
            <div class="copyright-field">
              <div class="copyright-input-wrapper">
                <span class="copyright-symbol">©</span>
                <el-input
                  v-model="form.footer_copyright"
                  :placeholder="t('siteSettings.copyrightPlaceholder')"
                  class="copyright-input"
                  clearable
                />
              </div>
              <div class="copyright-preview" v-if="form.footer_copyright">
                <span class="preview-label">預覽：</span>
                <span class="preview-text">© {{ new Date().getFullYear() }} {{ form.footer_copyright }}</span>
              </div>
              <div class="copyright-preview" v-else>
                <span class="preview-label">預覽：</span>
                <span class="preview-text muted">© {{ new Date().getFullYear() }} [版權信息]</span>
              </div>
            </div>
          </el-form-item>
        </el-form>
      </el-card>

      <el-card class="settings-card ldap-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon :size="18" class="card-icon"><Connection /></el-icon>
            <span>{{ t('siteSettings.ldapSettings') }}</span>
            <el-switch v-model="form.ldap_enabled" class="ldap-switch" />
          </div>
        </template>

        <el-form v-if="form.ldap_enabled" :model="form" label-position="top" class="settings-form" @submit.prevent>
          <el-form-item :label="t('siteSettings.ldapServerUri')">
            <el-input
              v-model="form.ldap_server_uri"
              :placeholder="t('siteSettings.ldapServerUriPlaceholder')"
            >
              <template #prefix>
                <el-icon><Connection /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item :label="t('siteSettings.ldapBindDn')">
                <el-input
                  v-model="form.ldap_bind_dn"
                  :placeholder="t('siteSettings.ldapBindDnPlaceholder')"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item :label="t('siteSettings.ldapBindPassword')">
                <el-input
                  v-model="form.ldap_bind_password"
                  type="password"
                  show-password
                  :placeholder="t('siteSettings.ldapBindPasswordPlaceholder')"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item :label="t('siteSettings.ldapSearchBase')">
            <el-input
              v-model="form.ldap_search_base"
              :placeholder="t('siteSettings.ldapSearchBasePlaceholder')"
            />
          </el-form-item>

          <el-form-item :label="t('siteSettings.ldapSearchFilter')">
            <el-input
              v-model="form.ldap_search_filter"
              :placeholder="t('siteSettings.ldapSearchFilterPlaceholder')"
            />
            <div class="form-hint">{{ t('siteSettings.ldapSearchFilterHint') }}</div>
          </el-form-item>

          <el-form-item :label="t('siteSettings.ldapAttrMap')">
            <el-input
              v-model="form.ldap_attr_map"
              type="textarea"
              :rows="6"
              :placeholder="t('siteSettings.ldapAttrMapPlaceholder')"
              class="code-textarea"
            />
            <div class="form-hint">{{ t('siteSettings.ldapAttrMapHint') }}</div>
          </el-form-item>

          <el-form-item class="ldap-test-item">
            <el-button type="warning" :loading="testingLDAP" @click="testLDAPConnection">
              <el-icon><Connection /></el-icon>
              {{ t('siteSettings.ldapTest') }}
            </el-button>
          </el-form-item>
        </el-form>

        <el-empty v-else :description="t('siteSettings.ldapDisabled')" :image-size="80" />
      </el-card>
    </div>

    <div class="settings-footer">
      <el-button type="primary" size="large" :loading="saving" @click="save">
        <el-icon><Check /></el-icon>
        {{ t('siteSettings.save') }}
      </el-button>
    </div>

    <MediaPicker v-model="picker.visible" :title="picker.target === 'logo' ? t('media.selectLogoTitle') : t('media.selectFavicon')" @select="onPick" />
  </div>
</template>

<style scoped>
.site-settings {
  max-width: 960px;
  margin: 0 auto;
  padding: 0 8px;
}

.page-header {
  margin-bottom: 24px;
}

.header-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-icon {
  color: #4080ff;
  flex-shrink: 0;
}

.header-text h2 {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: #1f2329;
}

.hint {
  margin: 6px 0 0;
  color: #86909c;
  font-size: 14px;
}

.settings-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.settings-card {
  border-radius: 12px;
  border: 1px solid #e5e6eb;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
  color: #1f2329;
}

.card-icon {
  color: #4080ff;
}

.ldap-card .card-icon {
  color: #00b42a;
}

.ldap-switch {
  margin-left: auto;
}

.settings-form {
  padding-top: 8px;
}

.settings-form :deep(.el-form-item__label) {
  font-weight: 500;
  color: #4e5969;
  margin-bottom: 8px;
}

.image-upload-item {
  margin-bottom: 24px;
}

.image-upload-area {
  background: #f7f8fa;
  border-radius: 10px;
  padding: 16px;
  border: 1px dashed #e5e6eb;
}

.image-preview {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100px;
  background: #fff;
  border-radius: 8px;
  margin-bottom: 12px;
  border: 1px solid #e5e6eb;
  transition: all 0.2s;
}

.image-preview.has-image {
  border-color: #4080ff;
  background: #f0f5ff;
}

.preview-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: #c0c4cc;
  font-size: 13px;
}

.preview-logo {
  max-height: 64px;
  max-width: 100%;
  object-fit: contain;
}

.favicon-preview {
  min-height: 80px;
}

.preview-favicon {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  object-fit: cover;
}

.image-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.image-path {
  font-size: 12px;
  color: #4080ff;
  margin-top: 10px;
  word-break: break-all;
}

.image-tip {
  font-size: 12px;
  color: #86909c;
  margin-top: 8px;
  line-height: 1.5;
}

.copyright-field {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.copyright-input-wrapper {
  display: flex;
  align-items: center;
  gap: 10px;
  background: #fff;
  padding: 10px 14px;
  border-radius: 8px;
  border: 1px solid #e5e6eb;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.copyright-input-wrapper:hover {
  border-color: #c0c4cc;
}

.copyright-input-wrapper:focus-within {
  border-color: #4080ff;
  box-shadow: 0 0 0 2px rgba(64, 128, 255, 0.1);
}

.copyright-symbol {
  font-size: 18px;
  font-weight: 600;
  color: #4080ff;
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0f5ff;
  border-radius: 50%;
}

.copyright-input {
  flex: 1;
}

.copyright-input :deep(.el-input__wrapper) {
  box-shadow: none;
  border: none;
  background: transparent;
  padding: 0;
}

.copyright-input :deep(.el-input__inner) {
  font-size: 14px;
}

.copyright-preview {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  background: #f7f8fa;
  border-radius: 6px;
  font-size: 13px;
}

.preview-label {
  color: #86909c;
  font-weight: 500;
}

.preview-text {
  color: #1f2329;
  font-weight: 500;
}

.preview-text.muted {
  color: #c0c4cc;
  font-style: italic;
}

.form-hint {
  font-size: 12px;
  color: #86909c;
  margin-top: 8px;
  line-height: 1.6;
  white-space: pre-line;
  background: #f7f8fa;
  padding: 10px 12px;
  border-radius: 6px;
  border-left: 3px solid #e5e6eb;
}

.code-textarea :deep(.el-textarea__inner) {
  font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.5;
}

.ldap-test-item {
  margin-top: 8px;
  margin-bottom: 0;
}

.settings-footer {
  margin-top: 28px;
  padding: 20px 0;
  display: flex;
  justify-content: flex-end;
  border-top: 1px solid #e5e6eb;
}

.settings-footer .el-button {
  min-width: 140px;
}

@media (max-width: 768px) {
  .site-settings {
    padding: 0 4px;
  }

  .header-content {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .settings-form :deep(.el-row) {
    flex-direction: column;
  }

  .image-actions {
    flex-direction: column;
  }

  .image-actions .el-button {
    width: 100%;
  }

  .settings-footer {
    justify-content: center;
  }

  .settings-footer .el-button {
    width: 100%;
  }
}
</style>
