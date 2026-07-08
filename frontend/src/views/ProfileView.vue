<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { uploadMedia } from '@/api/media'
import api from '@/api/index'

const { t } = useI18n()
const auth = useAuthStore()
const loading = ref(false)
const saving = ref(false)
const changingPassword = ref(false)

const form = reactive({
  username: '',
  email: '',
  phone: '',
  avatar: '',
  avatar_url: '',
  remark: '',
  role_display: '',
  date_joined: '',
})

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

async function load() {
  loading.value = true
  try {
    const data = await api.get('/accounts/me/')
    form.username = data.username || ''
    form.email = data.email || ''
    form.phone = data.phone || ''
    form.avatar = data.avatar || ''
    form.avatar_url = data.avatar_url || ''
    form.remark = data.remark || ''
    form.role_display = data.role_display || ''
    form.date_joined = data.date_joined?.slice(0, 16).replace('T', ' ') || ''
    
    if (form.avatar && !form.avatar_url) {
      const base = import.meta.env.VITE_API_BASE?.replace(/\/api$/, '') || ''
      form.avatar_url = `${base}/media/${form.avatar}`
    }
  } finally {
    loading.value = false
  }
}

async function onUploadAvatar(file) {
  const raw = file.raw ?? file
  if (!raw) return false
  const fd = new FormData()
  fd.append('file', raw)
  try {
    const m = await uploadMedia(fd)
    form.avatar = m.path
    form.avatar_url = m.url
    ElMessage.success(t('profile.uploaded', { name: m.original_name }))
  } catch (e) { /* 攔截器已提示 */ }
  return false
}

function clearAvatar() {
  form.avatar = ''
  form.avatar_url = ''
}

async function saveProfile() {
  saving.value = true
  try {
    await api.patch('/accounts/me/', {
      email: form.email,
      phone: form.phone,
      avatar: form.avatar,
      remark: form.remark,
    })
    await auth.fetchMe()
    ElMessage.success(t('profile.profileUpdated'))
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (!passwordForm.old_password) return ElMessage.warning(t('profile.inputOldPassword'))
  if (!passwordForm.new_password) return ElMessage.warning(t('profile.inputNewPassword'))
  if (passwordForm.new_password !== passwordForm.confirm_password) {
    return ElMessage.warning(t('profile.passwordMismatch'))
  }
  if (passwordForm.new_password.length < 6) {
    return ElMessage.warning(t('profile.passwordTooShort'))
  }

  changingPassword.value = true
  try {
    await api.post('/accounts/me/password/', {
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password,
    })
    ElMessage.success(t('profile.passwordUpdated'))
    passwordForm.old_password = ''
    passwordForm.new_password = ''
    passwordForm.confirm_password = ''
  } finally {
    changingPassword.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="profile" v-loading="loading">
    <h2>{{ t('profile.title') }}</h2>

    <el-card class="section">
      <template #header>
        <span>{{ t('profile.basicInfo') }}</span>
      </template>
      <el-form label-width="100px" class="form">
        <el-form-item :label="t('profile.avatar')">
          <div class="avatar-field">
            <div class="avatar-preview">
              <el-avatar v-if="form.avatar_url" :size="64" :src="form.avatar_url" />
              <el-avatar v-else :size="64">{{ form.username?.charAt(0)?.toUpperCase() }}</el-avatar>
            </div>
            <div class="avatar-ops">
              <el-upload :show-file-list="false" :before-upload="onUploadAvatar" accept="image/*">
                <el-button size="small" :icon="UploadFilled">{{ t('profile.uploadAvatar') }}</el-button>
              </el-upload>
              <el-button v-if="form.avatar_url" size="small" link type="danger" @click="clearAvatar">{{ t('profile.clear') }}</el-button>
            </div>
          </div>
        </el-form-item>
        <el-form-item :label="t('profile.username')">
          <el-input :model-value="form.username" disabled />
        </el-form-item>
        <el-form-item :label="t('profile.role')">
          <el-input :model-value="form.role_display" disabled />
        </el-form-item>
        <el-form-item :label="t('profile.registeredAt')">
          <el-input :model-value="form.date_joined" disabled />
        </el-form-item>
        <el-form-item :label="t('profile.email')">
          <el-input v-model="form.email" :placeholder="t('profile.emailPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('profile.phone')">
          <el-input v-model="form.phone" :placeholder="t('profile.phonePlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('profile.remark')">
          <el-input v-model="form.remark" type="textarea" :rows="3" :placeholder="t('profile.remarkPlaceholder')" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="saveProfile">{{ t('profile.save') }}</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card class="section">
      <template #header>
        <span>{{ t('profile.changePassword') }}</span>
      </template>
      <el-form label-width="100px" class="form">
        <el-form-item :label="t('profile.oldPassword')">
          <el-input v-model="passwordForm.old_password" type="password" show-password :placeholder="t('profile.oldPasswordPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('profile.newPassword')">
          <el-input v-model="passwordForm.new_password" type="password" show-password :placeholder="t('profile.newPasswordPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('profile.confirmPassword')">
          <el-input v-model="passwordForm.confirm_password" type="password" show-password :placeholder="t('profile.confirmPasswordPlaceholder')" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="changingPassword" @click="changePassword">{{ t('profile.changePasswordBtn') }}</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.profile {
  max-width: 640px;
  margin: 0 auto;
}
.profile h2 {
  margin-bottom: 20px;
}
.section {
  margin-bottom: 20px;
}
.form {
  margin-top: 16px;
}
.avatar-field {
  display: flex;
  align-items: center;
  gap: 16px;
}
.avatar-preview {
  flex-shrink: 0;
}
.avatar-ops {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
</style>
