import client from './client'

export async function login(username: string, password: string) {
  const res = await client.post('/v1/auth/login', { username, password })
  return res.data
}

export async function register(username: string, password: string, email?: string) {
  const res = await client.post('/v1/auth/register', { username, password, email })
  return res.data
}

export async function refreshToken(refresh_token: string) {
  const res = await client.post('/v1/auth/refresh', { refresh_token })
  return res.data
}