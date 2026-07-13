<template>
  <router-view />
  <ChatWidget v-if="auth.isLoggedIn" />
</template>

<script setup lang="ts">
import { useAuthStore } from './stores/auth'
import ChatWidget from './components/ChatWidget.vue'

const auth = useAuthStore()
</script>