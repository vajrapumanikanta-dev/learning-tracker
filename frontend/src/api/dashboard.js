import apiClient from './client.js'

export async function fetchDashboardSummary(signal) {
  const response = await apiClient.get('/dashboard/summary', { signal })
  return response.data.data
}
