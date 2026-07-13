<template>
  <div class="chat-widget" :class="{ open: isOpen }">
    <button class="chat-fab" @click="toggleChat" :class="{ 'has-unread': hasUnread }">
      <svg v-if="!isOpen" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
      </svg>
      <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
      </svg>
      <span class="unread-dot" v-if="hasUnread && !isOpen"></span>
    </button>

    <transition name="panel">
      <div class="chat-panel" v-if="isOpen">
        <div class="chat-header">
          <div class="chat-header-info">
            <div class="chat-avatar">AI</div>
            <div>
              <h3>智能客服</h3>
              <span class="online-status">
                <span class="online-dot"></span> 在线
              </span>
            </div>
          </div>
          <div class="chat-header-actions">
            <button @click="clearChat" title="清空对话">
              <svg viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clip-rule="evenodd"/></svg>
            </button>
          </div>
        </div>

        <div class="chat-messages" ref="messagesRef">
          <div v-if="chat.messages.length === 0" class="chat-welcome">
            <div class="welcome-avatar">🤖</div>
            <h4>你好！我是智能客服</h4>
            <p>基于 LangGraph 多智能体架构，有什么可以帮您的？</p>
            <div class="quick-actions">
              <button @click="sendQuick('查询我的订单')">📦 查询订单</button>
              <button @click="sendQuick('帮我推荐手机')">📱 商品推荐</button>
              <button @click="sendQuick('退换货政策是什么')">📋 退换货政策</button>
              <button @click="sendQuick('查看物流信息')">🚚 物流查询</button>
            </div>
          </div>

          <div v-for="(msg, i) in chat.messages" :key="i" class="msg" :class="[msg.role, { streaming: chat.isStreaming && i === chat.messages.length - 1 && msg.role === 'assistant' && msg.content }]">
            <div class="msg-avatar" v-if="msg.role === 'assistant'">AI</div>
            <div class="msg-bubble">
              <div v-if="msg.role === 'assistant'" class="msg-content" v-html="renderMarkdown(msg.content)"></div>
              <div v-else class="msg-content">{{ msg.content }}</div>
              <div class="msg-time">{{ formatTime(msg.timestamp) }}</div>
            </div>
            <div class="msg-avatar" v-if="msg.role === 'user'">{{ auth.username?.[0]?.toUpperCase() || 'U' }}</div>
          </div>

          <div v-if="chat.isStreaming && lastMessageEmpty" class="msg assistant">
            <div class="msg-avatar">AI</div>
            <div class="msg-bubble">
              <div class="typing-dots"><span></span><span></span><span></span></div>
            </div>
          </div>
        </div>

        <div class="chat-input">
          <textarea v-model="inputText" @keydown.enter.exact.prevent="handleSend"
            placeholder="输入您的问题... (Enter 发送)" :disabled="chat.isStreaming" rows="1" ref="inputRef"></textarea>
          <button class="btn-send" @click="handleSend" :disabled="!inputText.trim() || chat.isStreaming">
            <svg viewBox="0 0 24 24" fill="currentColor"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>
          </button>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick, computed } from 'vue'
import { useChatStore } from '../stores/chat'
import { useAuthStore } from '../stores/auth'
import { marked } from 'marked'

const chat = useChatStore()
const auth = useAuthStore()
const isOpen = ref(false)
const hasUnread = ref(false)
const inputText = ref('')
const messagesRef = ref<HTMLElement>()
const inputRef = ref<HTMLTextAreaElement>()

const lastMessageEmpty = computed(() => {
  const msgs = chat.messages
  if (msgs.length === 0) return true
  const last = msgs[msgs.length - 1]
  return last.role === 'assistant' && !last.content
})

function toggleChat() {
  isOpen.value = !isOpen.value
  if (isOpen.value) {
    hasUnread.value = false
    nextTick(() => inputRef.value?.focus())
  }
}

function sendQuick(text: string) {
  inputText.value = text
  handleSend()
}

async function handleSend() {
  if (!inputText.value.trim() || chat.isStreaming) return
  const msg = inputText.value.trim()
  inputText.value = ''
  await chat.sendMessage(msg)
  if (!isOpen.value) hasUnread.value = true
}

function clearChat() { chat.clearMessages() }

function renderMarkdown(content: string): string {
  if (!content) return ''
  return marked(content, { breaks: true }) as string
}

function formatTime(ts: number): string {
  if (!ts) return ''
  const d = new Date(ts)
  return `${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}`
}

watch(() => chat.messages.length, async () => {
  await nextTick()
  if (messagesRef.value) messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  if (!isOpen.value && chat.messages.length > 0) {
    const last = chat.messages[chat.messages.length - 1]
    if (last.role === 'assistant') hasUnread.value = true
  }
})
</script>