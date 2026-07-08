<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'

const props = defineProps({
  platformLanguages: { type: Array, default: () => [] },
  modelValue: { type: String, default: '' },
  size: { type: String, default: 'default' },
})

const emit = defineEmits(['update:modelValue'])
const { locale } = useI18n()
const route = useRoute()

const LANG_MAP = {
  'zh-hant': '繁體中文',
  'zh-hans': '简体中文',
  'en': 'English',
  'pt': 'Português',
}

const isReaderOrShare = computed(() => {
  return ['reader', 'share'].includes(route.name)
})

const availableLanguages = computed(() => {
  if (isReaderOrShare.value && props.platformLanguages.length) {
    return props.platformLanguages
  }
  return Object.keys(LANG_MAP)
})

const currentLang = computed({
  get: () => props.modelValue || locale.value,
  set: (val) => {
    emit('update:modelValue', val)
    locale.value = val
    localStorage.setItem('locale', val)
  },
})

function switchLang(lang) {
  currentLang.value = lang
}
</script>

<template>
  <el-dropdown trigger="click" @command="switchLang">
    <el-button :size="size" class="lang-btn" round>
      <span class="lang-icon">🌐</span>
      <span class="lang-name">{{ LANG_MAP[currentLang] }}</span>
      <span class="arrow">▾</span>
    </el-button>
    <template #dropdown>
      <el-dropdown-menu class="lang-menu">
        <el-dropdown-item
          v-for="lang in availableLanguages"
          :key="lang"
          :command="lang"
          :class="{ 'is-active': lang === currentLang }"
        >
          <span class="check" v-if="lang === currentLang">✓</span>
          <span v-else class="check-placeholder"></span>
          {{ LANG_MAP[lang] }}
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
</template>

<style scoped>
.lang-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: rgba(255, 255, 255, 0.8);
  border: 1px solid #e5e6eb;
  border-radius: 20px;
  color: #4e5969;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.2s ease;
  backdrop-filter: blur(4px);
}
.lang-btn:hover {
  background: #fff;
  border-color: #165dff;
  color: #165dff;
  box-shadow: 0 2px 8px rgba(22, 93, 255, 0.15);
}
.lang-icon {
  font-size: 14px;
}
.arrow {
  font-size: 10px;
  opacity: 0.6;
  margin-left: 2px;
}
.lang-menu :deep(.el-dropdown-menu__item) {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  font-size: 13px;
}
.lang-menu :deep(.el-dropdown-menu__item.is-active) {
  color: #165dff;
  font-weight: 600;
  background: #f0f5ff;
}
.check {
  color: #165dff;
  font-weight: bold;
}
.check-placeholder {
  width: 16px;
}
</style>
