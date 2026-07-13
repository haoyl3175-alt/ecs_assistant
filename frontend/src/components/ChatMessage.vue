<template>
  <div class="message" :class="role">
    <div class="avatar">{{ role === 'user' ? '我' : 'AI' }}</div>
    <div class="bubble">
      <div v-if="role === 'assistant'" class="content" v-html="renderedContent"></div>
      <div v-else class="content">{{ content }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps<{
  role: 'user' | 'assistant'
  content: string
}>()

const renderedContent = computed(() => {
  if (!props.content) return ''
  return marked(props.content, { breaks: true })
})
</script>