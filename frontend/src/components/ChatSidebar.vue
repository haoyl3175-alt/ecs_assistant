<template>
  <aside class="sidebar">
    <div class="sidebar-header">
      <button @click="chat.clearMessages()" class="btn-new-chat">新对话</button>
    </div>
    <div class="sidebar-info">
      <p>多智能体架构</p>
      <ul>
        <li>🤖 订单助手</li>
        <li>🚚 物流助手</li>
        <li>🔄 售后助手</li>
        <li>📱 商品助手</li>
        <li>📋 FAQ助手</li>
      </ul>
    </div>
    <div class="sidebar-footer">
      <button @click="clearHistory" class="btn-clear">清空历史</button>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { useChatStore } from '../stores/chat'
import client from '../api/client'

const chat = useChatStore()

async function clearHistory() {
  try {
    await client.delete('/v1/chat/history')
    chat.clearMessages()
  } catch {}
}
</script>