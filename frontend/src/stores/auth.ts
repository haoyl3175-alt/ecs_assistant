import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as loginApi, register as registerApi, refreshToken as refreshTokenApi } from '../api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const refreshToken = ref(localStorage.getItem('refreshToken') || '')
  const username = ref(localStorage.getItem('username') || '')
  const userId = ref(localStorage.getItem('userId') || '')

  const isLoggedIn = computed(() => !!token.value)

  async function login(user: string, password: string) {
    const res = await loginApi(user, password)
    token.value = res.access_token
    refreshToken.value = res.refresh_token
    username.value = user
    localStorage.setItem('token', res.access_token)
    localStorage.setItem('refreshToken', res.refresh_token)
    localStorage.setItem('username', user)
    try {
      const payload = JSON.parse(atob(res.access_token.split('.')[1]))
      if (payload.user_id) {
        userId.value = payload.user_id
        localStorage.setItem('userId', payload.user_id)
      }
    } catch {}
  }

  async function register(user: string, password: string) {
    const res = await registerApi(user, password)
    userId.value = res.user_id
    localStorage.setItem('userId', res.user_id)
  }

  /** 尝试用 refresh_token 刷新 access_token。成功返回 true，失败则自动登出。 */
  async function refreshAccessToken(): Promise<boolean> {
    if (!refreshToken.value) {
      logout()
      return false
    }
    try {
      const res = await refreshTokenApi(refreshToken.value)
      token.value = res.access_token
      localStorage.setItem('token', res.access_token)
      return true
    } catch {
      logout()
      return false
    }
  }

  function logout() {
    token.value = ''
    refreshToken.value = ''
    username.value = ''
    userId.value = ''
    localStorage.removeItem('token')
    localStorage.removeItem('refreshToken')
    localStorage.removeItem('username')
    localStorage.removeItem('userId')
  }

  /** 判断 token 是否已过期（基于 JWT payload 中的 exp） */
  function isTokenExpired(): boolean {
    if (!token.value) return true
    try {
      const payload = JSON.parse(atob(token.value.split('.')[1]))
      return payload.exp * 1000 < Date.now()
    } catch {
      return true
    }
  }

  return { token, refreshToken, username, userId, isLoggedIn, isTokenExpired, login, register, refreshAccessToken, logout }
})