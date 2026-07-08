<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { getSiteConfig, updateSiteConfig } from '@/api/siteConfig'
import { uploadMedia } from '@/api/media'
import { useSiteConfigStore } from '@/stores/siteConfig'
import MediaPicker from '@/components/MediaPicker.vue'

const { t } = useI18n()
const siteStore = useSiteConfigStore()
const loading = ref(false)
const saving = ref(false)

const form = reactive({ site_name: '', site_title: '', logo: '', favicon: '', footer_copyright: '' })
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
    await updateSiteConfig({
      site_name: form.site_name,
      site_title: form.site_title,
      logo: form.logo,
      favicon: form.favicon,
      footer_copyright: form.footer_copyright,
    })
    await load()
    await siteStore.refresh()
    ElMessage.success(t('siteSettings.saved'))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="ss" v-loading="loading">
    <h2>{{ t('siteSettings.title') }}</h2>
    <p class="hint">{{ t('siteSettings.hint') }}</p>

    <el-form label-width="110px" class="form" @submit.prevent>
      <el-form-item :label="t('siteSettings.siteName')">
        <el-input v-model="form.site_name" :placeholder="t('siteSettings.siteNamePlaceholder')" />
      </el-form-item>
      <el-form-item :label="t('siteSettings.browserTitle')">
        <el-input v-model="form.site_title" :placeholder="t('siteSettings.browserTitlePlaceholder')" />
      </el-form-item>

      <el-form-item :label="t('siteSettings.platformLogo')">
        <div class="field">
          <div class="ops">
            <el-button @click="openPicker('logo')">{{ t('siteSettings.selectFromMedia') }}</el-button>
            <el-upload
              :show-file-list="false"
              :before-upload="(f) => onUpload('logo', f)"
              accept="image/*"
            >
              <el-button :icon="UploadFilled">{{ t('siteSettings.uploadNewImage') }}</el-button>
            </el-upload>
            <el-button v-if="current.logo_url" link type="danger" @click="clearField('logo')">{{ t('siteSettings.clear') }}</el-button>
          </div>
          <div class="preview">
            <img v-if="current.logo_url" :src="current.logo_url" class="pv-logo" />
            <span v-else class="muted">{{ t('siteSettings.notSetLogo') }}</span>
          </div>
          <div v-if="form.logo" class="src">{{ t('siteSettings.selected', { path: form.logo }) }}</div>
        </div>
      </el-form-item>

      <el-form-item :label="t('siteSettings.favicon')">
        <div class="field">
          <div class="ops">
            <el-button @click="openPicker('favicon')">{{ t('siteSettings.selectFromMedia') }}</el-button>
            <el-upload
              :show-file-list="false"
              :before-upload="(f) => onUpload('favicon', f)"
              accept="image/*"
            >
              <el-button :icon="UploadFilled">{{ t('siteSettings.uploadNewImage') }}</el-button>
            </el-upload>
            <el-button v-if="current.favicon_url" link type="danger" @click="clearField('favicon')">{{ t('siteSettings.clear') }}</el-button>
          </div>
          <div class="preview">
            <img v-if="current.favicon_url" :src="current.favicon_url" class="pv-fav" />
            <span v-else class="muted">{{ t('siteSettings.notSetFavicon') }}</span>
          </div>
          <div v-if="form.favicon" class="src">{{ t('siteSettings.selected', { path: form.favicon }) }}</div>
          <div class="tip">{{ t('siteSettings.faviconTip') }}</div>
        </div>
      </el-form-item>

      <el-form-item :label="t('siteSettings.footerCopyright')">
        <div class="copyright-field">
          <span class="copyright-prefix">© {{ new Date().getFullYear() }} </span>
          <el-input v-model="form.footer_copyright" :placeholder="t('siteSettings.copyrightPlaceholder')" class="copyright-input" />
        </div>
      </el-form-item>

      <el-form-item>
        <el-button type="primary" :loading="saving" @click="save">{{ t('siteSettings.save') }}</el-button>
      </el-form-item>
    </el-form>

    <MediaPicker v-model="picker.visible" :title="picker.target === 'logo' ? t('media.selectLogoTitle') : t('media.selectFavicon')" @select="onPick" />
  </div>
</template>

<style scoped>
.ss {
  max-width: 640px;
  margin: 0 auto;
}
.hint { color: #86909c; margin-top: -8px; }
.form { margin-top: 16px; }
.field { width: 100%; }
.ops { display: flex; gap: 8px; flex-wrap: wrap; }
.preview { margin-top: 10px; }
.pv-logo { max-height: 48px; border: 1px solid #f0f0f0; border-radius: 6px; padding: 2px 6px; }
.pv-fav { width: 32px; height: 32px; border-radius: 4px; }
.muted { color: #c0c4cc; font-size: 13px; }
.src { font-size: 12px; color: #165dff; margin-top: 6px; word-break: break-all; }
.tip { font-size: 12px; color: #86929c; margin-top: 6px; }
.copyright-field { display: flex; align-items: center; width: 100%; }
.copyright-prefix { white-space: nowrap; margin-right: 8px; font-size: 14px; color: #606266; }
.copyright-input { flex: 1; }
</style>
