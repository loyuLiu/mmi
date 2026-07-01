import { defineStore } from 'pinia'
import { fetchMe, login as apiLogin } from '@/api/auth'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    access: localStorage.getItem('access') || '',
    refresh: localStorage.getItem('refresh') || '',
    user: null,
  }),

  getters: {
    isAuthenticated: (state) => !!state.access,
    isEditor: (state) => !!state.user?.is_editor,
  },

  actions: {
    async login(username, password) {
      const data = await apiLogin(username, password)
      this.access = data.access
      this.refresh = data.refresh
      localStorage.setItem('access', data.access)
      localStorage.setItem('refresh', data.refresh)
      await this.fetchMe()
    },

    async fetchMe() {
      if (!this.access) return null
      try {
        this.user = await fetchMe()
        return this.user
      } catch (e) {
        this.logout()
        return null
      }
    },

    logout() {
      this.access = ''
      this.refresh = ''
      this.user = null
      localStorage.removeItem('access')
      localStorage.removeItem('refresh')
    },
  },
})
