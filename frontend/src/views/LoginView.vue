<script setup>
import { ref, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { useSiteConfigStore } from '@/stores/siteConfig'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const site = useSiteConfigStore()

const form = reactive({
  username: '',
  password: '',
})
const loading = ref(false)

async function onSubmit() {
  if (!form.username || !form.password) {
    ElMessage.warning('請輸入帳號與密碼')
    return
  }
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    ElMessage.success('登入成功')
    const redirect = route.query.redirect || '/'
    router.replace(redirect)
  } catch (e) {
    // 错误已由 axios 拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <el-card class="login-card" shadow="always">
      <div class="login-header">
        <img v-if="site.hasLogo" :src="site.logo_url" class="login-logo" alt="logo" />
        <span v-else class="logo">Loyu</span>
        <h1>{{ site.site_name || '平臺文檔' }}</h1>
        <p class="subtitle">各平臺操作説明 · 授權訪問</p>
      </div>

      <el-form @submit.prevent="onSubmit" label-position="top">
        <el-form-item label="帳號">
          <el-input
            v-model="form.username"
            placeholder="用戶名或郵箱"
            size="large"
            @keyup.enter="onSubmit"
          />
        </el-form-item>
        <el-form-item label="密碼">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="請輸入密碼"
            size="large"
            show-password
            @keyup.enter="onSubmit"
          />
        </el-form-item>
        <el-button
          type="primary"
          size="large"
          class="submit"
          :loading="loading"
          @click="onSubmit"
        >
          登入
        </el-button>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #165dff 0%, #4080ff 100%);
}
.login-card {
  width: 380px;
  border-radius: 12px;
}
.login-header {
  text-align: center;
  margin-bottom: 24px;
}
.logo {
  background: #165dff;
  color: #fff;
  font-weight: 700;
  padding: 6px 12px;
  border-radius: 8px;
}
.login-logo {
  max-height: 56px;
  max-width: 80%;
  object-fit: contain;
}
.login-header h1 {
  margin: 16px 0 4px;
  font-size: 22px;
}
.subtitle {
  color: #86909c;
  margin: 0;
  font-size: 13px;
}
.submit {
  width: 100%;
  margin-top: 8px;
}
</style>
