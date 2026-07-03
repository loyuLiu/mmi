<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { createChangelog, deleteChangelog, listChangelogs, updateChangelog } from '@/api/manuals'
import ChangelogTranslationDialog from './ChangelogTranslationDialog.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  platform: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const loading = ref(false)
const list = ref([])
const dialog = reactive({ visible: false, isEdit: false, id: null, submitting: false, form: { title: '', content: '' } })
const translationDialog = reactive({ visible: false, changelog: null })

async function load() {
  if (!props.platform?.id) return
  loading.value = true
  try {
    const data = await listChangelogs({ platform: props.platform.id })
    list.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loading.value = false
  }
}

watch(visible, (v) => { if (v) load() })

function openCreate() {
  dialog.isEdit = false
  dialog.id = null
  dialog.form = { title: '', content: '' }
  dialog.visible = true
}

function openEdit(row) {
  dialog.isEdit = true
  dialog.id = row.id
  dialog.form = { title: row.title, content: row.content }
  dialog.visible = true
}

function openTranslation(row) {
  translationDialog.changelog = row
  translationDialog.visible = true
}

async function submit() {
  if (!dialog.form.title) return ElMessage.warning('請輸入標題')
  dialog.submitting = true
  try {
    if (dialog.isEdit) {
      await updateChangelog(dialog.id, dialog.form)
      ElMessage.success('已更新')
    } else {
      await createChangelog({ ...dialog.form, platform: props.platform.id })
      ElMessage.success('已新增')
    }
    dialog.visible = false
    load()
  } finally {
    dialog.submitting = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`確定刪除更新日志「${row.title}」？`, '刪除確認', { type: 'warning' })
  await deleteChangelog(row.id)
  ElMessage.success('已刪除')
  load()
}
</script>

<template>
  <el-dialog v-model="visible" :title="`更新日志 — ${platform?.title || ''}`" width="900px" top="6vh">
    <div class="toolbar">
      <el-button type="primary" @click="openCreate">新增日志</el-button>
    </div>

    <el-table v-loading="loading" :data="list" border stripe empty-text="暫無更新日志">
      <el-table-column prop="title" label="標題" min-width="180" />
      <el-table-column label="內容" min-width="260" show-overflow-tooltip>
        <template #default="{ row }">{{ row.content?.slice(0, 80) || '—' }}</template>
      </el-table-column>
      <el-table-column prop="created_by" label="建立者" width="110" />
      <el-table-column label="建立時間" width="150">
        <template #default="{ row }">{{ row.created_at?.slice(0, 16).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">編輯</el-button>
          <el-button link type="primary" @click="openTranslation(row)">翻譯</el-button>
          <el-button link type="danger" @click="remove(row)">刪除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增/編輯 -->
    <el-dialog v-model="dialog.visible" :title="dialog.isEdit ? '編輯日志' : '新增日志'" width="520px" append-to-body>
      <el-form label-width="70px">
        <el-form-item label="標題">
          <el-input v-model="dialog.form.title" />
        </el-form-item>
        <el-form-item label="內容">
          <el-input v-model="dialog.form.content" type="textarea" :rows="6" placeholder="更新內容說明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">確定</el-button>
      </template>
    </el-dialog>

    <!-- 翻譯 -->
    <ChangelogTranslationDialog
      v-model="translationDialog.visible"
      :changelog="translationDialog.changelog"
      :platform-languages="platform?.languages || []"
    />
  </el-dialog>
</template>

<style scoped>
.toolbar { margin-bottom: 12px; }
</style>
