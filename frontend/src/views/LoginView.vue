<template>
  <div class="auth-page">
    <div class="auth-left">
      <div class="auth-brand">
        <div class="logo">
          <svg viewBox="0 0 40 40" fill="none">
            <rect width="40" height="40" rx="10" fill="#6366f1"/>
            <path d="M12 20L18 26L28 14" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        <h1>智选商城</h1>
        <p>多智能体驱动，智能购物体验</p>
      </div>
      <div class="auth-features">
        <div class="feature">
          <div class="feature-icon">🧠</div>
          <div><h3>多智能体架构</h3><p>6 大专业智能体协同服务</p></div>
        </div>
        <div class="feature">
          <div class="feature-icon">🎯</div>
          <div><h3>智能推荐</h3><p>AI 驱动的个性化商品推荐</p></div>
        </div>
        <div class="feature">
          <div class="feature-icon">💬</div>
          <div><h3>智能客服</h3><p>7×24小时 AI 客服在线</p></div>
        </div>
      </div>
    </div>
    <div class="auth-right">
      <div class="auth-card">
        <h2>欢迎回来</h2>
        <p class="subtitle">登录您的账户继续购物</p>
        <form @submit.prevent="handleLogin">
          <div class="form-group">
            <label>用户名</label>
            <div class="input-wrapper">
              <svg class="input-icon" viewBox="0 0 20 20" fill="currentColor"><path d="M10 10a4 4 0 100-8 4 4 0 000 8zm-7 8a7 7 0 0114 0H3z"/></svg>
              <input v-model="username" type="text" placeholder="请输入用户名" required />
            </div>
          </div>
          <div class="form-group">
            <label>密码</label>
            <div class="input-wrapper">
              <svg class="input-icon" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M5 9V7a5 5 0 0110 0v2a2 2 0 012 2v5a2 2 0 01-2 2H5a2 2 0 01-2-2v-5a2 2 0 012-2zm8-2v2H7V7a3 3 0 016 0z" clip-rule="evenodd"/></svg>
              <input v-model="password" type="password" placeholder="请输入密码" required />
            </div>
          </div>
          <p v-if="error" class="error">{{ error }}</p>
          <button type="submit" class="btn-primary" :disabled="loading">
            <span v-if="loading" class="spinner"></span>
            {{ loading ? '登录中...' : '登录' }}
          </button>
        </form>
        <p class="link">还没有账号？<router-link to="/register">立即注册</router-link></p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')
const router = useRouter()
const auth = useAuthStore()

async function handleLogin() {
  loading.value = true
  error.value = ''
  try {
    await auth.login(username.value, password.value)
    router.push('/')
  } catch (e: any) {
    error.value = e.response?.data?.detail || '登录失败，请检查用户名和密码'
  } finally {
    loading.value = false
  }
}
</script>