import axios from 'axios'

const baseURL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

let csrfToken = null

export function setCsrfToken(token) {
  csrfToken = token
}

const apiClient = axios.create({
  baseURL,
  timeout: 5000,
  withCredentials: true,
  headers: {
    Accept: 'application/json',
  },
})

apiClient.interceptors.request.use((config) => {
  const method = config.method?.toUpperCase()
  const isLoginRequest = config.url?.endsWith('/auth/login')
  if (
    csrfToken &&
    !isLoginRequest &&
    ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)
  ) {
    config.headers['X-CSRF-Token'] = csrfToken
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || ''
    const isAuthBootstrapRequest =
      url.endsWith('/auth/login') ||
      url.endsWith('/auth/me') ||
      url.endsWith('/auth/csrf')
    if (error.response?.status === 401 && !isAuthBootstrapRequest) {
      setCsrfToken(null)
      window.dispatchEvent(new Event('auth:expired'))
    }
    return Promise.reject(error)
  },
)

export async function fetchApiHealth(signal) {
  const response = await apiClient.get('/health', { signal })
  return response.data.data
}

export default apiClient
