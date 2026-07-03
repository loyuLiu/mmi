<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { createCustomerSupport, deleteCustomerSupport, listCustomerSupports, updateCustomerSupport } from '@/api/manuals'
import { uploadMedia } from '@/api/media'
import MediaPicker from '@/components/MediaPicker.vue'
import CustomerSupportTranslationDialog from './CustomerSupportTranslationDialog.vue'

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
const dialog = reactive({
  visible: false, isEdit: false, id: null, submitting: false,
  form: { contact_name: '', phone: '', email: '', wechat_id: '', wechat_qrcode: '', wechat_qrcode_url: '' },
})
const translationDialog = reactive({ visible: false, customerSupport: null })

const mediaPickerVisible = ref(false)

async function load() {
  if (!props.platform?.id) return
  loading.value = true
  try {
    const data = await listCustomerSupports({ platform: props.platform.id })
    list.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loading.value = false
  }
}

watch(visible, (v) => { if (v) load() })

function openCreate() {
  dialog.isEdit = false
  dialog.id = null
  dialog.form = { contact_name: '', phone: '', email: '', wechat_id: '', wechat_qrcode: '', wechat_qrcode_url: '' }
  dialog.visible = true
}

function openEdit(row) {
  dialog.isEdit = true
  dialog.id = row.id
  dialog.form = {
    contact_name: row.contact_name,
    phone: row.phone,
    email: row.email,
    wechat_id: row.wechat_id || '',
    wechat_qrcode: row.wechat_qrcode || '',
    wechat_qrcode_url: row.wechat_qrcode_url || '',
  }
  dialog.visible = true
}

function openTranslation(row) {
  translationDialog.customerSupport = row
  translationDialog.visible = true
}

function onPickQrcode(m) {
  dialog.form.wechat_qrcode = m.path
  dialog.form.wechat_qrcode_url = m.url
}

async function onUploadQrcode(file) {
  const raw = file.raw ?? file
  if (!raw) return false
  const fd = new FormData()
  fd.append('file', raw)
  try {
    const m = await uploadMedia(fd)
    dialog.form.wechat_qrcode = m.path
    dialog.form.wechat_qrcode_url = m.url
    ElMessage.success(`已上傳：${m.original_name}`)
  } catch (e) { /* 攔截器已提示 */ }
  return false
}

function clearQrcode() {
  dialog.form.wechat_qrcode = ''
  dialog.form.wechat_qrcode_url = ''
}

async function submit() {
  if (!dialog.form.contact_name) return ElMessage.warning('請輸入聯絡人')
  dialog.submitting = true
  try {
    const payload = {
      contact_name: dialog.form.contact_name,
      phone: dialog.form.phone,
      email: dialog.form.email,
      wechat_id: dialog.form.wechat_id,
      wechat_qrcode: dialog.form.wechat_qrcode,
    }
    if (dialog.isEdit) {
      await updateCustomerSupport(dialog.id, payload)
      ElMessage.success('已更新')
    } else {
      await createCustomerSupport({ ...payload, platform: props.platform.id })
      ElMessage.success('已新增')
    }
    dialog.visible = false
    load()
  } finally {
    dialog.submitting = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`確定刪除客服聯絡人「${row.contact_name}」？`, '刪除確認', { type: 'warning' })
  await deleteCustomerSupport(row.id)
  ElMessage.success('已刪除')
  load()
}
</script>

<template>
  <el-dialog v-model="visible" :title="`客服支援 — ${platform?.title || ''}`" width="900px" top="6vh">
    <div class="toolbar">
      <el-button type="primary" @click="openCreate">新增聯絡人</el-button>
    </div>

    <el-table v-loading="loading" :data="list" border stripe empty-text="暫無客服聯絡人">
      <el-table-column prop="contact_name" label="聯絡人" min-width="120" />
      <el-table-column prop="phone" label="電話" min-width="120">
        <template #default="{ row }">{{ row.phone || '—' }}</template>
      </el-table-column>
      <el-table-column prop="email" label="電郵" min-width="160">
        <template #default="{ row }">{{ row.email || '—' }}</template>
      </el-table-column>
      <el-table-column label="微信" min-width="140">
        <template #default="{ row }">
          <span v-if="row.wechat_id">{{ row.wechat_id }}</span>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column label="二維碼" width="80" align="center">
        <template #default="{ row }">
          <el-image
            v-if="row.wechat_qrcode_url"
            :src="row.wechat_qrcode_url"
            :preview-src-list="[row.wechat_qrcode_url]"
            fit="contain"
            style="width:40px;height:40px;border-radius:4px;"
          />
          <span v-else class="muted">—</span>
        </template>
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
    <el-dialog v-model="dialog.visible" :title="dialog.isEdit ? '編輯聯絡人' : '新增聯絡人'" width="560px" append-to-body>
      <el-form label-width="80px">
        <el-form-item label="聯絡人">
          <el-input v-model="dialog.form.contact_name" placeholder="必填" />
        </el-form-item>
        <el-form-item label="電話">
          <el-input v-model="dialog.form.phone" placeholder="選填" />
        </el-form-item>
        <el-form-item label="電郵">
          <el-input v-model="dialog.form.email" placeholder="選填" />
        </el-form-item>
        <el-form-item label="微信號">
          <el-input v-model="dialog.form.wechat_id" placeholder="選填" />
        </el-form-item>
        <el-form-item label="微信二維碼">
          <div class="qrcode-field">
            <div class="qrcode-ops">
              <el-button size="small" @click="mediaPickerVisible = true">從媒體庫選擇</el-button>
              <el-upload :show-file-list="false" :before-upload="onUploadQrcode" accept="image/*">
                <el-button size="small">上傳圖片</el-button>
              </el-upload>
              <el-button v-if="dialog.form.wechat_qrcode_url" size="small" link type="danger" @click="clearQrcode">清除</el-button>
            </div>
            <div v-if="dialog.form.wechat_qrcode_url" class="qrcode-preview">
              <el-image
                :src="dialog.form.wechat_qrcode_url"
                fit="contain"
                style="width:120px;height:120px;border-radius:6px;border:1px solid #e5e6eb;"
              />
            </div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">確定</el-button>
      </template>

      <MediaPicker v-model="mediaPickerVisible" title="選擇二維碼圖片" @select="onPickQrcode" />
    </el-dialog>

    <!-- 翻譯 -->
    <CustomerSupportTranslationDialog
      v-model="translationDialog.visible"
      :customer-support="translationDialog.customerSupport"
      :platform-languages="platform?.languages || []"
    />
  </el-dialog>
</template>

<style scoped>
.toolbar { margin-bottom: 12px; }
.muted { color: #c0c4cc; font-size: 13px; }
.qrcode-field { width: 100%; }
.qrcode-ops { display: flex; gap: 8px; flex-wrap: wrap; }
.qrcode-preview { margin-top: 10px; }
</style>
