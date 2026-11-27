import apiClient from './client.js'

function createWorkClient(resource) {
  const path = `/${resource}`

  return {
    async list(params = {}, signal) {
      const response = await apiClient.get(path, { params, signal })
      return response.data.data
    },
    async summary(signal) {
      const response = await apiClient.get(`${path}/summary`, { signal })
      return response.data.data
    },
    async get(id, signal) {
      const response = await apiClient.get(`${path}/${id}`, { signal })
      return response.data.data
    },
    async create(payload) {
      const response = await apiClient.post(path, payload)
      return response.data.data
    },
    async update(id, payload) {
      const response = await apiClient.patch(`${path}/${id}`, payload)
      return response.data.data
    },
    async remove(id) {
      await apiClient.delete(`${path}/${id}`)
    },
  }
}

export const revisionApi = createWorkClient('revisions')
export const assignmentApi = createWorkClient('assignments')
