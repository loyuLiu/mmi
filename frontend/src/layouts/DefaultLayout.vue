<script setup>
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '@/stores/auth'
import { useSiteConfigStore } from '@/stores/siteConfig'
import { getAvatarColor, getAvatarText } from '@/utils/avatar'
import LanguageSwitcher from '@/components/LanguageSwitcher.vue'

const router = useRouter()
const auth = useAuthStore()
const site = useSiteConfigStore()
const { t } = useI18n()

function onLogout() {
  auth.logout()
  router.replace({ name: 'login' })
}
</script>

<template>
  <el-container class="layout">
    <el-header class="header">
      <div class="brand" @click="router.push({ name: 'home' })">
        <img v-if="site.hasLogo" :src="site.logo_url" class="logo-img" alt="logo" />
        <img v-else src="/logo.png" class="logo-img" alt="logo" />
        <span class="title">{{ site.site_name || t('common.appName') }}</span>
      </div>

      <div class="nav">
        <router-link :to="{ name: 'home' }">{{ t('nav.home') }}</router-link>
        <router-link v-if="auth.isEditor" :to="{ name: 'admin' }">{{ t('nav.admin') }}</router-link>
        <router-link v-if="auth.isEditor" :to="{ name: 'admin-media' }">{{ t('nav.media') }}</router-link>
        <router-link v-if="auth.isEditor" :to="{ name: 'admin-publish' }">{{ t('nav.publish') }}</router-link>
        <router-link v-if="auth.user?.is_super_admin" :to="{ name: 'admin-users' }">{{ t('nav.users') }}</router-link>
        <router-link v-if="auth.user?.is_super_admin" :to="{ name: 'admin-settings' }">{{ t('nav.settings') }}</router-link>
      </div>

      <div class="header-right">
        <LanguageSwitcher size="small" />
        <el-dropdown v-if="auth.user">
          <span class="user">
            <el-avatar v-if="auth.user.avatar_url" :size="28" :src="auth.user.avatar_url" />
            <el-avatar v-else :size="28" :style="{ background: getAvatarColor(auth.user.alias || auth.user.username), color: '#fff' }">
              {{ getAvatarText(auth.user) }}
            </el-avatar>
            <span class="name">{{ auth.user.alias || auth.user.username }}</span>
            <el-tag size="small" type="info">{{ auth.user.role_display || auth.user.role }}</el-tag>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="router.push({ name: 'profile' })">{{ t('nav.profile') }}</el-dropdown-item>
              <el-dropdown-item divided @click="onLogout">{{ t('nav.logout') }}</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <el-main class="main">
      <router-view />
    </el-main>

    <footer v-if="site.footer_copyright" class="footer">
      {{ t('footer.copyright', { year: new Date().getFullYear(), text: site.footer_copyright }) }}
    </footer>
  </el-container>
</template>

<style scoped>
.layout {
  min-height: 100vh;
}
.header {
  display: flex;
  align-items: center;
  gap: 32px;
  background: #fff;
  border-bottom: 1px solid #e5e6eb;
  padding: 0 24px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.logo {
  background: #165dff;
  color: #fff;
  font-weight: 700;
  padding: 4px 8px;
  border-radius: 6px;
}
.logo-img {
  height: 30px;
  width: auto;
  max-width: 140px;
  object-fit: contain;
  border-radius: 4px;
}
.title {
  font-weight: 600;
  font-size: 16px;
}
.nav {
  display: flex;
  gap: 20px;
  flex: 1;
}
.nav a {
  color: #4e5969;
}
.nav a.router-link-active {
  color: #165dff;
  font-weight: 600;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.user {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.name {
  font-size: 14px;
}
.main {
  padding: 24px;
}
.footer {
  text-align: center;
  padding: 16px 24px;
  color: #86909c;
  font-size: 13px;
  border-top: 1px solid #e5e6eb;
  background: #fff;
}
</style>
