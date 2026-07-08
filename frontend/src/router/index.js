import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useSiteConfigStore } from '@/stores/siteConfig'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { public: true, title: '登入' },
  },
  {
    path: '/',
    component: () => import('@/layouts/DefaultLayout.vue'),
    children: [
      {
        path: '',
        name: 'home',
        component: () => import('@/views/HomeView.vue'),
        meta: { title: '我的文檔' },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/views/ProfileView.vue'),
        meta: { title: '個人資料' },
      },
      {
        path: 'manual/:slug',
        name: 'reader',
        component: () => import('@/views/ReaderView.vue'),
        meta: { title: '文檔閱讀' },
      },
      {
        path: 'admin',
        name: 'admin',
        component: () => import('@/views/admin/AdminView.vue'),
        meta: { title: '文檔管理', requireEditor: true },
      },
      {
        path: 'admin/manual/:slug/edit',
        name: 'manual-editor',
        component: () => import('@/views/admin/ManualEditorView.vue'),
        meta: { title: '編輯文檔', requireEditor: true },
      },
      {
        path: 'admin/publish',
        name: 'admin-publish',
        component: () => import('@/views/admin/ShareManageView.vue'),
        meta: { title: '發佈管理', requireEditor: true },
      },
      {
        path: 'admin/media',
        name: 'admin-media',
        component: () => import('@/views/admin/MediaLibraryView.vue'),
        meta: { title: '媒體庫', requireEditor: true },
      },
      {
        path: 'admin/users',
        name: 'admin-users',
        component: () => import('@/views/admin/UserManageView.vue'),
        meta: { title: '用戶管理', requireSuperAdmin: true },
      },
      {
        path: 'admin/settings',
        name: 'admin-settings',
        component: () => import('@/views/admin/SiteSettingsView.vue'),
        meta: { title: '站點設定', requireSuperAdmin: true },
      },
    ],
  },
  {
    // 公共分享鏈接（免登錄）
    path: '/help/:token',
    name: 'share',
    component: () => import('@/views/ShareView.vue'),
    meta: { public: true, title: '分享的文檔' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { public: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  const site = useSiteConfigStore()

  // 確保站點設定已載入（favicon / 站點名）
  if (!site.loaded) await site.load()

  // 已登录用户访问登录页 → 跳首页
  if (to.name === 'login' && auth.isAuthenticated) {
    return { name: 'home' }
  }

  // 非公开页面需登录
  if (!to.meta.public && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  // 已登录但未加载用户信息 → 拉取
  if (auth.isAuthenticated && !auth.user) {
    await auth.fetchMe()
  }

  // 需要编辑权限
  if (to.meta.requireEditor && !auth.isEditor) {
    return { name: 'home' }
  }

  // 需要超级管理员
  if (to.meta.requireSuperAdmin && !auth.user?.is_super_admin) {
    return { name: 'home' }
  }

  // 分享頁面由組件自行設定 title / favicon
  if (to.meta.public && to.name === 'share') {
    return
  }

  const base = site.site_title || site.site_name || '平臺文檔'
  document.title = to.meta.title ? `${to.meta.title} · ${base}` : base
})

export default router
