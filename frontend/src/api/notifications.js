import apiClient from './client.js'

export const notificationApi = {
  async list(signal) {
    const response = await apiClient.get('/notifications', { signal })
    return response.data.data
  },
  async markRead(id) {
    const response = await apiClient.patch(`/notifications/${id}/read`)
    return response.data.data
  },
  async markAllRead() {
    const response = await apiClient.post('/notifications/read-all')
    return response.data.data
  },
  async dismiss(id) {
    await apiClient.patch(`/notifications/${id}/dismiss`)
  },
}
