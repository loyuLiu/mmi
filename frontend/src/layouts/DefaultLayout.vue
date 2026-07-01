<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useSiteConfigStore } from '@/stores/siteConfig'

const router = useRouter()
const auth = useAuthStore()
const site = useSiteConfigStore()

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
        <span v-else class="logo">Loyu</span>
        <span class="title">{{ site.site_name || '平臺文檔' }}</span>
      </div>

      <div class="nav">
        <router-link :to="{ name: 'home' }">我的文檔</router-link>
        <router-link v-if="auth.isEditor" :to="{ name: 'admin' }">文檔管理</router-link>
        <router-link v-if="auth.isEditor" :to="{ name: 'admin-media' }">媒體庫</router-link>
        <router-link v-if="auth.isEditor" :to="{ name: 'admin-shares' }">分享管理</router-link>
        <router-link v-if="auth.user?.is_super_admin" :to="{ name: 'admin-users' }">用戶管理</router-link>
        <router-link v-if="auth.user?.is_super_admin" :to="{ name: 'admin-settings' }">站點設定</router-link>
      </div>

      <el-dropdown v-if="auth.user">
        <span class="user">
          <el-avatar :size="28">{{ auth.user.username.charAt(0).toUpperCase() }}</el-avatar>
          <span class="name">{{ auth.user.username }}</span>
          <el-tag size="small" type="info">{{ auth.user.role }}</el-tag>
        </span>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item @click="onLogout">登出</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </el-header>

    <el-main class="main">
      <router-view />
    </el-main>

    <footer v-if="site.footer_copyright" class="footer">
      {{ site.footer_copyright }}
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
