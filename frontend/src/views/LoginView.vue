<script setup>
import { ref, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { useSiteConfigStore } from '@/stores/siteConfig'

const { t } = useI18n()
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
    ElMessage.warning(t('login.inputCredentials'))
    return
  }
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    ElMessage.success(t('login.loginSuccess'))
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
        <img v-else src="/logo.png" class="login-logo" alt="logo" />
        <h1>{{ site.site_name || t('common.appName') }}</h1>
        <p class="subtitle">{{ t('login.subtitle') }}</p>
      </div>

      <el-form @submit.prevent="onSubmit" label-position="top">
        <el-form-item :label="t('login.username')">
          <el-input
            v-model="form.username"
            :placeholder="t('login.usernamePlaceholder')"
            size="large"
            @keyup.enter="onSubmit"
          />
        </el-form-item>
        <el-form-item :label="t('login.password')">
          <el-input
            v-model="form.password"
            type="password"
            :placeholder="t('login.passwordPlaceholder')"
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
          {{ t('login.submit') }}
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
