<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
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
import { getAvatarColor, getAvatarText } from '@/utils/avatar'

const { t } = useI18n()

const loading = ref(false)
const list = ref([])
const search = ref('')

const dialog = reactive({
  visible: false,
  isEdit: false,
  submitting: false,
  form: { id: null, username: '', email: '', alias: '', role: 'viewer', phone: '', remark: '', is_active: true, password: '' },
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
  dialog.form = { id: null, username: '', email: '', alias: '', role: 'viewer', phone: '', remark: '', is_active: true, password: '' }
  dialog.visible = true
}

function openEdit(row) {
  dialog.isEdit = true
  dialog.form = { ...row, password: '', role: row.is_super_admin ? 'super_admin' : row.role }
  dialog.visible = true
}

async function submit() {
  const f = dialog.form
  if (!f.username) return ElMessage.warning(t('user.inputUsername'))
  if (!dialog.isEdit && !f.password) return ElMessage.warning(t('user.inputPassword'))
  dialog.submitting = true
  try {
    if (dialog.isEdit) {
      await updateUser(f.id, {
        email: f.email, alias: f.alias, role: f.role, phone: f.phone, remark: f.remark, is_active: f.is_active,
      })
      ElMessage.success(t('user.updated'))
    } else {
      await createUser({
        username: f.username, email: f.email, alias: f.alias, password: f.password,
        role: f.role, phone: f.phone, remark: f.remark, is_active: f.is_active,
      })
      ElMessage.success(t('user.created'))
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
  if (!pwdDialog.password) return ElMessage.warning(t('user.inputNewPassword'))
  pwdDialog.submitting = true
  try {
    await resetPassword(pwdDialog.id, pwdDialog.password)
    ElMessage.success(t('user.passwordReset', { username: pwdDialog.username }))
    pwdDialog.visible = false
  } finally {
    pwdDialog.submitting = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(t('user.deleteConfirm', { username: row.username }), t('user.deleteHint'), { type: 'warning' })
  await deleteUser(row.id)
  ElMessage.success(t('user.deleted'))
  load()
}

onMounted(load)
</script>

<template>
  <div class="um">
    <div class="bar">
      <h2>{{ t('user.management') }}</h2>
      <div class="actions">
        <el-input
          v-model="search"
          :placeholder="t('user.searchHint')"
          clearable
          style="width: 220px"
          @clear="load"
          @keyup.enter="load"
        />
        <el-button @click="load">{{ t('user.query') }}</el-button>
        <el-button type="primary" @click="openCreate">{{ t('user.createUser') }}</el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column :label="t('user.avatar')" width="60" align="center">
        <template #default="{ row }">
          <el-avatar v-if="row.avatar_url" :size="32" :src="row.avatar_url" />
          <el-avatar v-else :size="32" :style="{ background: getAvatarColor(row.alias || row.username), color: '#fff', fontSize: '14px' }">
            {{ getAvatarText(row) }}
          </el-avatar>
        </template>
      </el-table-column>
      <el-table-column prop="id" :label="t('user.id')" width="60" />
      <el-table-column prop="username" :label="t('user.username')" min-width="120" />
      <el-table-column prop="alias" :label="t('user.alias')" min-width="120" />
      <el-table-column :label="t('user.source')" width="90">
        <template #default="{ row }">
          <el-tag :type="row.source === 'ldap' ? 'success' : 'info'" size="small">
            {{ row.source === 'ldap' ? 'LDAP' : t('user.local') }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="email" :label="t('user.email')" min-width="180" />
      <el-table-column :label="t('user.role')" width="110">
        <template #default="{ row }">
          <el-tag :type="row.is_super_admin ? 'danger' : row.role === 'editor' ? 'warning' : 'info'">
            {{ row.is_super_admin ? t('user.superAdmin') : roleLabel(row.role) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="phone" :label="t('user.phone')" width="130" />
      <el-table-column :label="t('user.status')" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" effect="plain">
            {{ row.is_active ? t('user.active') : t('user.inactive') }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="date_joined" :label="t('user.createdAt')" min-width="170">
        <template #default="{ row }">{{ row.date_joined?.slice(0, 19).replace('T', ' ') }}</template>
      </el-table-column>
      <el-table-column :label="t('user.actions')" width="240" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">{{ t('user.edit') }}</el-button>
          <el-button link type="warning" @click="openReset(row)">{{ t('user.resetPassword') }}</el-button>
          <el-button link type="danger" :disabled="row.is_super_admin" @click="remove(row)">{{ t('user.delete') }}</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialog.visible" :title="dialog.isEdit ? t('user.editUserTitle') : t('user.newUser')" width="480px">
      <el-form label-width="80px">
        <el-form-item :label="t('user.username')">
          <el-input v-model="dialog.form.username" :disabled="dialog.isEdit" />
        </el-form-item>
        <el-form-item :label="t('user.alias')">
          <el-input v-model="dialog.form.alias" :disabled="dialog.isEdit" />
        </el-form-item>
        <el-form-item :label="t('user.emailLabel')"><el-input v-model="dialog.form.email" /></el-form-item>
        <el-form-item v-if="!dialog.isEdit" :label="t('user.password')">
          <el-input v-model="dialog.form.password" type="password" show-password :placeholder="t('user.passwordPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('user.roleLabel')">
          <el-select v-model="dialog.form.role" :disabled="dialog.form.is_super_admin" style="width: 100%">
            <el-option v-for="r in ROLE_OPTIONS" :key="r.value" :label="r.label" :value="r.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('user.phoneLabel')"><el-input v-model="dialog.form.phone" /></el-form-item>
        <el-form-item :label="t('user.remark')"><el-input v-model="dialog.form.remark" type="textarea" :rows="2" /></el-form-item>
        <el-form-item :label="t('user.enabled')">
          <el-switch v-model="dialog.form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog.visible = false">{{ t('user.cancel') }}</el-button>
        <el-button type="primary" :loading="dialog.submitting" @click="submit">{{ t('user.confirm') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="pwdDialog.visible" :title="t('user.resetPasswordTitle', { username: pwdDialog.username })" width="420px">
      <el-form label-width="80px">
        <el-form-item :label="t('user.newPassword')">
          <el-input v-model="pwdDialog.password" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdDialog.visible = false">{{ t('user.cancel') }}</el-button>
        <el-button type="primary" :loading="pwdDialog.submitting" @click="submitReset">{{ t('user.confirm') }}</el-button>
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
