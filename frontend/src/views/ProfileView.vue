<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { uploadMedia } from '@/api/media'
import api from '@/api/index'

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
    
    // 如果 avatar 存在但 avatar_url 為空，構建 URL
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
    ElMessage.success(`已上傳：${m.original_name}`)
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
    ElMessage.success('個人資料已更新')
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (!passwordForm.old_password) return ElMessage.warning('請輸入原密碼')
  if (!passwordForm.new_password) return ElMessage.warning('請輸入新密碼')
  if (passwordForm.new_password !== passwordForm.confirm_password) {
    return ElMessage.warning('兩次輸入的密碼不一致')
  }
  if (passwordForm.new_password.length < 6) {
    return ElMessage.warning('密碼長度至少 6 位')
  }

  changingPassword.value = true
  try {
    await api.post('/accounts/me/password/', {
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password,
    })
    ElMessage.success('密碼已更新，請使用新密碼重新登入')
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
    <h2>個人資料</h2>

    <el-card class="section">
      <template #header>
        <span>基本資訊</span>
      </template>
      <el-form label-width="100px" class="form">
        <el-form-item label="頭像">
          <div class="avatar-field">
            <div class="avatar-preview">
              <el-avatar v-if="form.avatar_url" :size="64" :src="form.avatar_url" />
              <el-avatar v-else :size="64">{{ form.username?.charAt(0)?.toUpperCase() }}</el-avatar>
            </div>
            <div class="avatar-ops">
              <el-upload :show-file-list="false" :before-upload="onUploadAvatar" accept="image/*">
                <el-button size="small" :icon="UploadFilled">上傳頭像</el-button>
              </el-upload>
              <el-button v-if="form.avatar_url" size="small" link type="danger" @click="clearAvatar">清除</el-button>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="用戶名">
          <el-input :model-value="form.username" disabled />
        </el-form-item>
        <el-form-item label="角色">
          <el-input :model-value="form.role_display" disabled />
        </el-form-item>
        <el-form-item label="註冊時間">
          <el-input :model-value="form.date_joined" disabled />
        </el-form-item>
        <el-form-item label="郵箱">
          <el-input v-model="form.email" placeholder="用於登入和接收通知" />
        </el-form-item>
        <el-form-item label="電話">
          <el-input v-model="form.phone" placeholder="選填" />
        </el-form-item>
        <el-form-item label="備註">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="選填" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="saveProfile">儲存</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card class="section">
      <template #header>
        <span>修改密碼</span>
      </template>
      <el-form label-width="100px" class="form">
        <el-form-item label="原密碼">
          <el-input v-model="passwordForm.old_password" type="password" show-password placeholder="請輸入原密碼" />
        </el-form-item>
        <el-form-item label="新密碼">
          <el-input v-model="passwordForm.new_password" type="password" show-password placeholder="至少 6 位" />
        </el-form-item>
        <el-form-item label="確認密碼">
          <el-input v-model="passwordForm.confirm_password" type="password" show-password placeholder="再次輸入新密碼" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="changingPassword" @click="changePassword">修改密碼</el-button>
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
