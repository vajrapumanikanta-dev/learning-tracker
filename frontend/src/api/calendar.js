import apiClient from './client.js'

export async function fetchCalendarEvents(startDate, endDate, signal) {
  const response = await apiClient.get('/calendar/events', {
    params: { start_date: startDate, end_date: endDate },
    signal,
  })
  return response.data.data
}
