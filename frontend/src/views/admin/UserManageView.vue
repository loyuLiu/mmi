<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ROLE_OPTIONS,
  createUser,
  deleteUser,
  listUsers,
  resetPassword,
  roleLabel,
  updateUser,
} from '@/api/users'

const loading = ref(false)
const list = ref([])
const search = ref('')

const dialog = reactive({
  visible: false,
  isEdit: false,
  submitting: false,
  form: { id: null, username: '', email: '', role: 'viewer', phone: '', remark: '', is_active: true, password: '' },
})

const pwdDialog = reactive({
  visible: false,
  id: null,
  username: '',
  password: '',
  submitting: false,
})

async function load() {
  loading.value = true
  try {
    const data = await listUsers({ search: search.value })
    list.value = Array.isArray(data) ? data : data.results || []
  } finally {
    loading.value = false
  }
}

function openCreate() {
  dialog.isEdit = false
  dialog.form = { id: null, username: '', email: '', role: 'viewer', phone: '', remark: '', is_active: true, password: '' }
  dialog.visible = true
}

function openEdit(row) {
  dialog.isEdit = true
  dialog.form = { ...row, password: '', role: row.is_super_admin ? 'super_admin' : row.role }
  dialog.visible = true
}

async function submit() {
  const f = dialog.form
  if (!f.username) return ElMessage.warning('請輸入帳號')
  if (!dialog.isEdit && !f.password) return ElMessage.warning('請輸入密碼')
  dialog.submitting = true
  try {
    if (dialog.isEdit) {
      await updateUser(f.id, {
        email: f.email, role: f.role, phone: f.phone, remark: f.remark, is_active: f.is_active,
      })
      ElMessage.success('已更新')
    } else {
      await createUser({
        username: f.username, email: f.email, password: f.password,
        role: f.role, phone: f.phone, remark: f.remark, is_active: f.is_active,
      })
      ElMessage.success('已建立')
    }
    dialog.visible = false
    load()
  } finally {
    dialog.submitting = false
  }
}

function openReset(row) {
  pwdDialog.id = row.id
  pwdDialog.username = row.username
  pwdDialog.password = ''
  pwdDialog.visible = true
}

async function submitReset() {
  if (!pwdDialog.password) return ElMessage.warning('請輸入新密碼')
  pwdDialog.submitting = true
  try {
    await resetPassword(pwdDialog.id, pwdDialog.password)
    ElMessage.success(`已重置 ${pwdDialog.username} 的密碼`)
    pwdDialog.visible = false
  } finally {
    pwdDialog.submitting = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`確定刪除用戶「${row.username}」？`, '提示', { type: 'warning' })
  await deleteUser(row.id)
  ElMessage.success('已刪除')
  load()
}

onMounted(load)
</script>

<template>
  <div class="um">
    <div class="bar">
      <h2>用戶管理</h2>
      <div class="actions">
        <el-input
          v-model="search"
          placeholder="搜尋帳號/郵箱"
          clearable
          style="width: 220px"
          @clear="load"
          @keyup.enter="load"
        />
        <el-button @click="load">查詢</el-button>
        <el-button type="primary" @click="openCreate">新增用戶</el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="username" label="帳號" min-width="120" />
      <el-table-column prop="email" label="郵箱" min-width="180" />
      <el-table-column label="角色" width="110">
        <template #default="{ row }">
          <el-tag :type="row.is_super_admin ? 'danger' : row.role === 'editor' ? 'warning' : 'info'">
            {{ row.is_super_admin ? '超級管理員' : roleLabel(row.role) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="phone" label="電話" width="130" />
      <el-table-column label="狀態" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" effect="plain">
            {{ row.is_active ? '啟用' : '停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="date_joined" label="建立時間" min-width="170">
        <template #default="{ row }">{{ row.date_joined?.slice(0, 19).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column label="操作" width="240" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">編輯</el-button>
          <el-button link type="warning" @click="openReset(row)">改密</el-button>
          <el-button link type="danger" :disabled="row.is_super_admin" @click="remove(row)">刪除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新建/編輯 -->
    <el-dialog v-model="dialog.visible" :title="dialog.isEdit ? '編輯用戶' : '新增用戶'" width="480px">
      <el-form label-width="80px">
        <el-form-item label="帳號">
          <el-input v-model="dialog.form.username" :disabled="dialog.isEdit" />
        </el-form-item>
        <el-form-item label="郵箱"><el-input v-model="dialog.form.email" /></el-form-item>
        <el-form-item v-if="!dialog.isEdit" label="密碼">
          <el-input v-model="dialog.form.password" type="password" show-password placeholder="至少 6 位" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="dialog.form.role" :disabled="dialog.form.is_super_admin" style="width: 100%">
            <el-option v-for="r in ROLE_OPTIONS" :key="r.value" :label="r.label" :value="r.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="電話"><el-input v-model="dialog.form.phone" /></el-form-item>
        <el-form-item label="備註"><el-input v-model="dialog.form.remark" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="狀態">
          <el-switch v-model="dialog.form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">確定</el-button>
      </template>
    </el-dialog>

    <!-- 改密 -->
    <el-dialog v-model="pwdDialog.visible" :title="`重置 ${pwdDialog.username} 的密碼`" width="420px">
      <el-form label-width="80px">
        <el-form-item label="新密碼">
          <el-input v-model="pwdDialog.password" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="pwdDialog.submitting" @click="submitReset">確定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.um { background: transparent; }
.bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}
.bar h2 { margin: 0; }
.actions { display: flex; gap: 8px; }
</style>
