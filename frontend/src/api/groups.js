// Community groups and their chat (backend: api/routers/groups.py)
import { http, query } from './client'

export const groupsApi = {
  discover: ({ q, joinedOnly }) => http.getData(`/groups${query({ q, joined: joinedOnly })}`),
  get: (groupId) => http.getData(`/groups/${groupId}`),
  mine: () => http.getData('/me/groups'),
  join: (groupId) => http.post(`/groups/${groupId}/join`),
  leave: (groupId) => http.post(`/groups/${groupId}/leave`),
  messages: (groupId) => http.getData(`/groups/${groupId}/messages`),
  send: (groupId, body) => http.post(`/groups/${groupId}/messages`, { body }),

  // organizations
  forOrg: (orgId) => http.getData(`/organizations/${orgId}/groups`),
  create: (orgId, group) => http.post(`/organizations/${orgId}/groups`, group),
  update: (groupId, group) => http.put(`/groups/${groupId}`, group),
  remove: (groupId) => http.del(`/groups/${groupId}`),
}

// Report a message or group to the beav team
export const reportsApi = {
  create: (report) => http.post('/reports', report),
}
