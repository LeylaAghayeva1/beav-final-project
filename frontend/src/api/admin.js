// Platform admin: overview, monitoring metrics, events, reports, users (backend: api/routers/admin.py)
import { http, query } from './client'

export const adminApi = {
  overview: () => http.getData('/admin/overview'),
  metrics: () => http.getData('/admin/metrics'),
  events: (level) => http.getData(`/admin/events${query({ level })}`),
  reports: () => http.getData('/admin/reports'),
  resolveReport: (reportId) => http.post(`/admin/reports/${reportId}/resolve`),
  users: (q) => http.getData(`/admin/users${query({ q })}`),
  setSuspended: (userId, suspended) => http.post(`/admin/users/${userId}/${suspended ? 'suspend' : 'unsuspend'}`),
}
