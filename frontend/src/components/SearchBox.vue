<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Search } from '@element-plus/icons-vue'

const { t } = useI18n()

const props = defineProps({
  placeholder: { type: String, default: '' },
  search: { type: Function, required: true }, // (q) => Promise<{results: []}>
})

const emit = defineEmits(['select'])

const keyword = ref('')
const results = ref([])
const loading = ref(false)
const show = ref(false)
let timer = null

watch(keyword, (v) => {
  if (timer) clearTimeout(timer)
  if (!v || !v.trim()) { results.value = []; show.value = false; return }
  timer = setTimeout(async () => {
    loading.value = true
    show.value = true
    try {
      const data = await props.search(v)
      results.value = data.results || []
    } finally {
      loading.value = false
    }
  }, 300)
})

function pick(r) {
  emit('select', r)
  show.value = false
}

function onBlur() {
  // 延遲關閉以允許點擊結果
  setTimeout(() => (show.value = false), 200)
}
</script>

<template>
  <div class="sb">
    <el-input
      v-model="keyword"
      :placeholder="placeholder || $t('common.search') + '…'"
      size="small"
      clearable
      @blur="onBlur"
      @focus="keyword && (show = true)"
    >
      <template #prefix><el-icon><Search /></el-icon></template>
    </el-input>
    <div v-if="show" class="popover">
      <div v-if="loading" class="ph">{{ $t('common.searching') }}…</div>
      <div v-else-if="!results.length && keyword" class="ph">{{ $t('common.noResults') }}</div>
      <div
        v-for="r in results"
        :key="r.id"
        class="item"
        @mousedown.prevent="pick(r)"
      >
        <div class="it-title">{{ r.title }}</div>
        <div class="it-snip" v-html="r.snippet" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.sb { position: relative; }
.popover {
  position: absolute; z-index: 30; top: calc(100% + 4px); left: 0; right: 0;
  background: #fff; border: 1px solid #e5e6eb; border-radius: 6px;
  box-shadow: 0 4px 16px rgba(0,0,0,.08); max-height: 360px; overflow: auto;
}
.ph { padding: 10px 12px; color: #86909c; font-size: 13px; }
.item { padding: 8px 12px; cursor: pointer; border-bottom: 1px solid #f2f3f5; }
.item:hover { background: #f7f8fa; }
.it-title { font-weight: 600; font-size: 13px; margin-bottom: 2px; }
.it-snip { font-size: 12px; color: #4e5969; line-height: 1.5; }
.it-snip :deep(mark) { background: #fff3a0; color: inherit; padding: 0 2px; border-radius: 2px; }
</style>
