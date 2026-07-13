<template>
  <div class="chat-layout">
    <NavBar />
    <div class="chat-main">
      <ChatSidebar />
      <div class="chat-content">
        <div class="messages" ref="messagesRef">
          <div v-if="chat.messages.length === 0" class="empty-state">
            <h2>欢迎使用多智能体客服</h2>
            <p>6 大专业智能体为您服务：</p>
            <div class="agent-list">
              <div class="agent-item">🤖 订单管理 — 查询订单、修改地址、取消订单</div>
              <div class="agent-item">🚚 物流服务 — 物流查询、快递投诉</div>
              <div class="agent-item">🔄 售后服务 — 退款、退货、换货</div>
              <div class="agent-item">📱 商品问答 — 商品推荐、分类浏览（Neo4j 图谱）</div>
              <div class="agent-item">📋 FAQ — 平台政策、退换货规则（Milvus 向量检索）</div>
            </div>
            <div class="suggestions">
              <button @click="sendSuggestion('查询我的订单')">查询订单</button>
              <button @click="sendSuggestion('帮我推荐手机')">商品推荐</button>
              <button @click="sendSuggestion('退换货政策是什么')">退换货政策</button>
              <button @click="sendSuggestion('查看订单详情')">订单详情</button>
            </div>
          </div>
          <ChatMessage v-for="(msg, i) in chat.messages" :key="i" :role="msg.role" :content="msg.content" />
          <div v-if="chat.isStreaming && lastMessageEmpty" class="typing-indicator"><span></span><span></span><span></span></div>
        </div>
        <ChatInput @send="handleSend" :disabled="chat.isStreaming" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick, onUnmounted, computed } from 'vue'
import { useChatStore } from '../stores/chat'
import NavBar from '../components/NavBar.vue'
import ChatSidebar from '../components/ChatSidebar.vue'
import ChatMessage from '../components/ChatMessage.vue'
import ChatInput from '../components/ChatInput.vue'

const chat = useChatStore()
const messagesRef = ref<HTMLElement>()

const lastMessageEmpty = computed(() => {
  const msgs = chat.messages
  if (msgs.length === 0) return true
  const last = msgs[msgs.length - 1]
  return last.role === 'assistant' && !last.content
})

function scrollToBottom() {
  nextTick(() => { if (messagesRef.value) messagesRef.value.scrollTop = messagesRef.value.scrollHeight })
}

function handleSend(content: string) { chat.sendMessage(content) }
function sendSuggestion(text: string) { chat.sendMessage(text) }

watch(() => chat.messages.length, scrollToBottom)

let scrollTimer: ReturnType<typeof setInterval> | null = null
watch(() => chat.isStreaming, (streaming) => {
  if (streaming) { scrollTimer = setInterval(scrollToBottom, 100) }
  else if (scrollTimer) { clearInterval(scrollTimer); scrollTimer = null; scrollToBottom() }
})

onUnmounted(() => { if (scrollTimer) clearInterval(scrollTimer) })
</script>