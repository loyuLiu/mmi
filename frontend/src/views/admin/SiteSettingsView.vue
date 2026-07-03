<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { getSiteConfig, updateSiteConfig } from '@/api/siteConfig'
import { uploadMedia } from '@/api/media'
import { useSiteConfigStore } from '@/stores/siteConfig'
import MediaPicker from '@/components/MediaPicker.vue'

const siteStore = useSiteConfigStore()
const loading = ref(false)
const saving = ref(false)

const form = reactive({ site_name: '', site_title: '', logo: '', favicon: '', footer_copyright: '' })
// 預覺用（絕對 URL）
const current = reactive({ logo_url: '', favicon_url: '' })

// 媒體庫選擇器：記錄當前要設定的目標欄位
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
    const m = await uploadMedia(fd) // 直接存入媒體庫
    if (target === 'logo') {
      form.logo = m.path
      current.logo_url = m.url
    } else {
      form.favicon = m.path
      current.favicon_url = m.url
    }
    ElMessage.success(`已上傳至媒體庫：${m.original_name}`)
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
    ElMessage.success('已儲存')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="ss" v-loading="loading">
    <h2>站點設定</h2>
    <p class="hint">設定整個平臺的 Logo、瀏覽器 Favicon（title icon）與名稱。圖片來自媒體庫。</p>

    <el-form label-width="110px" class="form" @submit.prevent>
      <el-form-item label="網站名稱">
        <el-input v-model="form.site_name" placeholder="顯示於頂部與登入頁" />
      </el-form-item>
      <el-form-item label="瀏覽器標題">
        <el-input v-model="form.site_title" placeholder="瀏覽器分頁顯示的文字" />
      </el-form-item>

      <el-form-item label="平臺 Logo">
        <div class="field">
          <div class="ops">
            <el-button @click="openPicker('logo')">從媒體庫選擇</el-button>
            <el-upload
              :show-file-list="false"
              :before-upload="(f) => onUpload('logo', f)"
              accept="image/*"
            >
              <el-button :icon="UploadFilled">上傳新圖片</el-button>
            </el-upload>
            <el-button v-if="current.logo_url" link type="danger" @click="clearField('logo')">清除</el-button>
          </div>
          <div class="preview">
            <img v-if="current.logo_url" :src="current.logo_url" class="pv-logo" />
            <span v-else class="muted">（未設定，將顯示預設「Loyu」徽章）</span>
          </div>
          <div v-if="form.logo" class="src">已選擇：{{ form.logo }}</div>
        </div>
      </el-form-item>

      <el-form-item label="Favicon">
        <div class="field">
          <div class="ops">
            <el-button @click="openPicker('favicon')">從媒體庫選擇</el-button>
            <el-upload
              :show-file-list="false"
              :before-upload="(f) => onUpload('favicon', f)"
              accept="image/*"
            >
              <el-button :icon="UploadFilled">上傳新圖片</el-button>
            </el-upload>
            <el-button v-if="current.favicon_url" link type="danger" @click="clearField('favicon')">清除</el-button>
          </div>
          <div class="preview">
            <img v-if="current.favicon_url" :src="current.favicon_url" class="pv-fav" />
            <span v-else class="muted">（未設定，使用預設）</span>
          </div>
          <div v-if="form.favicon" class="src">已選擇：{{ form.favicon }}</div>
          <div class="tip">建議正方形 PNG/ICO/SVG（如 64×64）</div>
        </div>
      </el-form-item>

      <el-form-item label="頁脚版權">
        <div class="copyright-field">
          <span class="copyright-prefix">© {{ new Date().getFullYear() }} </span>
          <el-input v-model="form.footer_copyright" placeholder="例如：Loyu. All rights reserved." class="copyright-input" />
        </div>
      </el-form-item>

      <el-form-item>
        <el-button type="primary" :loading="saving" @click="save">儲存</el-button>
      </el-form-item>
    </el-form>

    <MediaPicker v-model="picker.visible" :title="picker.target === 'logo' ? '選擇 Logo' : '選擇 Favicon'" @select="onPick" />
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
