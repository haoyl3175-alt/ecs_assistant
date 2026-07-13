<template>
  <div class="input-area">
    <textarea v-model="text" @keydown.enter.exact.prevent="handleSend"
      placeholder="输入消息... (Enter 发送，Shift+Enter 换行)" :disabled="disabled" rows="1" ref="textareaRef"></textarea>
    <button @click="handleSend" :disabled="disabled || !text.trim()" class="btn-send">发送</button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ disabled: boolean }>()
const emit = defineEmits<{ send: [content: string] }>()

const text = ref('')
const textareaRef = ref<HTMLTextAreaElement>()

function handleSend() {
  if (!text.value.trim() || props.disabled) return
  emit('send', text.value.trim())
  text.value = ''
}
</script>