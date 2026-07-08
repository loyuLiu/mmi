<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { listMedia, fmtSize } from '@/api/media'

const { t } = useI18n()

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  type: { type: String, default: 'image' },
  title: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue', 'select'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 18
const search = ref('')

const dialogTitle = computed(() => props.title || t('media.pickerTitle'))

async function load() {
  loading.value = true
  try {
    const data = await listMedia({
      page: page.value,
      page_size: pageSize,
      type: props.type || undefined,
      search: search.value || undefined,
    })
    list.value = data.results || data
    total.value = data.count ?? (Array.isArray(data) ? data.length : 0)
  } finally {
    loading.value = false
  }
}

watch(visible, (v) => {
  if (v) {
    page.value = 1
    search.value = ''
    load()
  }
})

function pick(m) {
  emit('select', m)
  visible.value = false
}
</script>

<template>
  <el-dialog v-model="visible" :title="dialogTitle" width="780px" top="6vh" append-to-body>
    <div class="bar">
      <el-input
        v-model="search"
        :placeholder="t('media.searchFilename')"
        clearable
        style="width: 220px"
        @clear="() => { page = 1; load() }"
        @keyup.enter="() => { page = 1; load() }"
      />
      <el-button @click="() => { page = 1; load() }">{{ t('media.query') }}</el-button>
    </div>

    <div v-loading="loading" class="grid">
      <el-empty v-if="!list.length && !loading" :description="t('media.mediaEmpty')" />
      <div v-for="m in list" :key="m.id" class="cell" @click="pick(m)">
        <div class="thumb">
          <img v-if="m.type === 'image'" :src="m.url" :alt="m.original_name" />
          <div v-else class="ext">{{ m.original_name.split('.').pop() }}</div>
        </div>
        <div class="name" :title="m.original_name">{{ m.original_name }}</div>
        <div class="sz">{{ fmtSize(m.size) }}</div>
      </div>
    </div>

    <el-pagination
      v-if="total > pageSize"
      class="pager"
      background
      layout="prev, pager, next"
      :total="total"
      :page-size="pageSize"
      :current-page="page"
      @current-change="(p) => { page = p; load() }"
    />
  </el-dialog>
</template>

<style scoped>
.bar { margin-bottom: 12px; }
.grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(130px, 1fr)); gap:10px; max-height: 56vh; overflow:auto; }
.cell { cursor:pointer; border:1px solid #f0f0f0; border-radius:8px; overflow:hidden; transition: all .15s; }
.cell:hover { border-color:#165dff; box-shadow:0 2px 8px rgba(22,93,255,.15); }
.thumb { height:96px; background:#f5f6f7; display:flex; align-items:center; justify-content:center; }
.thumb img { max-width:100%; max-height:100%; object-fit:contain; }
.ext { color:#86909c; font-weight:600; }
.name { font-size:12px; padding:4px 6px 0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sz { font-size:11px; color:#86909c; padding:0 6px 6px; }
.pager { margin-top:12px; justify-content:center; display:flex; }
</style>
