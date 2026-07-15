import client from './client'

export async function sendMessageApi(message: string, history: { role: string; content: string }[]) {
  const res = await client.post('/v1/chat', { message, history })
  return res.data
}

export async function* streamMessageApi(
  message: string,
  history: { role: string; content: string }[],
  token: string
) {
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 300000)

  try {
    const apiHost = import.meta.env.VITE_API_HOST || 'localhost'
    const apiPort = import.meta.env.VITE_API_PORT || '8001'
    const baseUrl = import.meta.env.DEV ? `http://${apiHost}:${apiPort}` : ''
    const res = await fetch(`${baseUrl}/api/v1/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ message, history }),
      signal: controller.signal,
    })

    if (res.status === 401) {
      // 尝试用 refresh_token 刷新，成功后重试请求
      const { useAuthStore } = await import('../stores/auth')
      const auth = useAuthStore()
      const refreshed = await auth.refreshAccessToken()
      if (refreshed) {
        // 用新 token 重试
        const retryRes = await fetch(`${baseUrl}/api/v1/chat/stream`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'text/event-stream',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify({ message, history }),
          signal: controller.signal,
        })
        if (!retryRes.ok) {
          throw new Error(`HTTP ${retryRes.status}`)
        }
        // 替换为新的响应对象，继续流式读取
        const reader = retryRes.body!.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try { yield JSON.parse(line.slice(6)) } catch {}
            }
          }
        }
        return
      }
      // 刷新失败，抛出错误由调用方（chat store）展示登录提示
      throw new Error('登录已过期，请重新登录')
    }

    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`)
    }

    const reader = res.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            yield JSON.parse(line.slice(6))
          } catch {}
        }
      }
    }
  } finally {
    clearTimeout(timeout)
  }
}