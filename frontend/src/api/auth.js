import apiClient from './client.js'

export async function login(credentials) {
  const response = await apiClient.post('/auth/login', credentials)
  return response.data.data
}

export async function fetchCurrentUser() {
  const response = await apiClient.get('/auth/me')
  return response.data.data
}

export async function fetchCsrfToken() {
  const response = await apiClient.get('/auth/csrf')
  return response.data.data.csrf_token
}

export function logout() {
  return apiClient.post('/auth/logout')
}
