import apiClient from './client.js'

export async function fetchLearningAnalytics(startDate, endDate, signal) {
  const response = await apiClient.get('/analytics', {
    params: { start_date: startDate, end_date: endDate },
    signal,
  })
  return response.data.data
}
