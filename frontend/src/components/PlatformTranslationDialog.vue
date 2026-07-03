<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { listPlatformTranslations, upsertPlatformTranslation, deletePlatformTranslation } from '@/api/manuals'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  platform: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const LANG_LABELS = {
  'zh-hant': '繁體中文',
  'zh-hans': '简体中文',
  'en': 'English',
  'pt': 'Português',
}

const loading = ref(false)
const saving = ref(false)
const translations = ref({})
const originalIds = ref({})

async function load() {
  if (!props.platform?.id) return
  loading.value = true
  try {
    const data = await listPlatformTranslations({ platform: props.platform.id })
    const list = Array.isArray(data) ? data : data.results || []
    const map = {}
    const ids = {}
    for (const t of list) {
      map[t.language_code] = { title: t.title, description: t.description }
      ids[t.language_code] = t.id
    }
    translations.value = map
    originalIds.value = ids
  } finally {
    loading.value = false
  }
}

watch(visible, (v) => { if (v) load() })

function getTranslation(lang) {
  return translations.value[lang] || { title: '', description: '' }
}

function setTranslation(lang, field, value) {
  if (!translations.value[lang]) {
    translations.value[lang] = { title: '', description: '' }
  }
  translations.value[lang][field] = value
}

async function save() {
  if (!props.platform?.id) return
  saving.value = true
  try {
    const languages = props.platform.languages || []
    for (const lang of languages) {
      const trans = translations.value[lang]
      if (!trans) continue
      const data = {
        platform: props.platform.id,
        language_code: lang,
        title: trans.title || '',
        description: trans.description || '',
      }
      const id = originalIds.value[lang]
      if (id) {
        data.id = id
      }
      await upsertPlatformTranslation(data)
    }
    ElMessage.success('翻譯已儲存')
    visible.value = false
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-dialog v-model="visible" :title="`文檔翻譯 — ${platform?.title || ''}`" width="680px" top="6vh">
    <div v-loading="loading">
      <el-alert
        v-if="!platform?.languages?.length"
        title="請先在文檔設定中配置支持語言"
        type="warning"
        :closable="false"
        style="margin-bottom: 16px"
      />
      <template v-else>
        <div v-for="lang in platform.languages" :key="lang" class="lang-section">
          <h4 class="lang-title">{{ LANG_LABELS[lang] || lang }}</h4>
          <el-form label-width="80px" size="default">
            <el-form-item label="標題">
              <el-input
                :model-value="getTranslation(lang).title"
                :placeholder="`翻譯 ${platform.title}`"
                @input="(v) => setTranslation(lang, 'title', v)"
              />
            </el-form-item>
            <el-form-item label="說明">
              <el-input
                :model-value="getTranslation(lang).description"
                type="textarea"
                :rows="2"
                :placeholder="`翻譯文檔說明`"
                @input="(v) => setTranslation(lang, 'description', v)"
              />
            </el-form-item>
          </el-form>
        </div>
      </template>
    </div>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="saving" :disabled="!platform?.languages?.length" @click="save">儲存</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.lang-section {
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #ebeef5;
}
.lang-section:last-child {
  margin-bottom: 0;
  padding-bottom: 0;
  border-bottom: none;
}
.lang-title {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}
</style>
