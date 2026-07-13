import { defineStore } from 'pinia'
import { ref } from 'vue'
import { sendMessageApi, streamMessageApi } from '../api/chat'
import { useAuthStore } from './auth'

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: number
}

export const useChatStore = defineStore('chat', () => {
  const messages = ref<ChatMessage[]>([])
  const isStreaming = ref(false)

  async function sendMessage(content: string) {
    const auth = useAuthStore()
    if (!content.trim() || isStreaming.value) return

    messages.value.push({
      role: 'user',
      content,
      timestamp: Date.now(),
    })

    messages.value.push({
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
    })
    const aiIndex = messages.value.length - 1
    isStreaming.value = true

    try {
      const history = messages.value.slice(0, -2).map((m) => ({
        role: m.role,
        content: m.content,
      }))

      const stream = streamMessageApi(content, history, auth.token)
      for await (const event of stream) {
        if (event.type === 'token') {
          messages.value[aiIndex].content += event.text
        } else if (event.type === 'end') {
          messages.value[aiIndex].content = event.reply
        }
      }
      if (!messages.value[aiIndex].content) {
        messages.value[aiIndex].content = '抱歉，暂时无法回复，请稍后再试。'
      }
    } catch (e: any) {
      const msg = e.message || ''
      if (msg.includes('登录已过期')) {
        messages.value[aiIndex].content = '⏰ 登录已过期，请刷新页面后重新登录。'
      } else if (msg === 'HTTP 401') {
        messages.value[aiIndex].content = '⏰ 登录已过期，请刷新页面后重新登录。'
      } else {
        messages.value[aiIndex].content = `错误：${msg || '请求失败'}`
      }
    } finally {
      isStreaming.value = false
    }
  }

  function clearMessages() {
    messages.value = []
  }

  return { messages, isStreaming, sendMessage, clearMessages }
})