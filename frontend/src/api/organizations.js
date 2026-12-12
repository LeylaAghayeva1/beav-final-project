// Organization workspaces, members, invitations and dashboard (backend: api/routers/organizations.py)
import { http } from './client'

export const orgsApi = {
  mine: () => http.getData('/organizations'),
  get: (orgId) => http.getData(`/organizations/${orgId}`),
  create: (body) => http.post('/organizations', body),
  update: (orgId, body) => http.put(`/organizations/${orgId}`, body),
  remove: (orgId) => http.del(`/organizations/${orgId}`),
  analytics: (orgId) => http.getData(`/organizations/${orgId}/analytics`),

  members: (orgId) => http.getData(`/organizations/${orgId}/members`),
  changeRole: (orgId, membershipId, role) => http.patch(`/organizations/${orgId}/members/${membershipId}`, { role }),
  removeMember: (orgId, membershipId) => http.del(`/organizations/${orgId}/members/${membershipId}`),

  invitations: (orgId) => http.getData(`/organizations/${orgId}/invitations`),
  invite: (orgId, role) => http.post(`/organizations/${orgId}/invitations`, { role }),
  revokeInvitation: (orgId, invitationId) => http.del(`/organizations/${orgId}/invitations/${invitationId}`),
}

// Invitation links (the person who received the link)
export const invitationsApi = {
  view: (token) => http.getData(`/invitations/${token}`),
  accept: (token) => http.post(`/invitations/${token}/accept`),
  decline: (token) => http.post(`/invitations/${token}/decline`),
}
