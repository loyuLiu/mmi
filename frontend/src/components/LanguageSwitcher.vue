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
    <el-button :size="size" link class="lang-btn">
      <span class="lang-name">{{ LANG_MAP[currentLang] }}</span>
    </el-button>
    <template #dropdown>
      <el-dropdown-menu>
        <el-dropdown-item
          v-for="lang in availableLanguages"
          :key="lang"
          :command="lang"
          :class="{ 'is-active': lang === currentLang }"
        >
          {{ LANG_MAP[lang] }}
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
</template>

<style scoped>
.lang-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
}
.lang-name {
  font-size: 13px;
}
.is-active {
  color: #165dff;
  font-weight: 600;
}
</style>
