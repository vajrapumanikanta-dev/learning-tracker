import apiClient from './client.js'

export const studySessionApi = {
  async list(params = {}, signal) {
    const response = await apiClient.get('/study-sessions', { params, signal })
    return response.data.data
  },
  async today(signal) {
    const response = await apiClient.get('/study-sessions/today', { signal })
    return response.data.data
  },
  async summary(startDate, endDate, signal) {
    const response = await apiClient.get('/study-sessions/summary', {
      params: { start_date: startDate, end_date: endDate },
      signal,
    })
    return response.data.data
  },
  async get(id, signal) {
    const response = await apiClient.get(`/study-sessions/${id}`, { signal })
    return response.data.data
  },
  async create(payload, idempotencyKey) {
    const response = await apiClient.post('/study-sessions', payload, {
      headers: idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : undefined,
    })
    return response.data.data
  },
  async update(id, payload) {
    const response = await apiClient.patch(`/study-sessions/${id}`, payload)
    return response.data.data
  },
  async remove(id) {
    await apiClient.delete(`/study-sessions/${id}`)
  },
}
