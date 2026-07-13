<template>
  <nav class="navbar">
    <div class="brand">多智能体电商客服</div>
    <div class="user-info" v-if="auth.isLoggedIn">
      <span>{{ auth.username }}</span>
      <button @click="handleLogout" class="btn-logout">退出</button>
    </div>
  </nav>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>