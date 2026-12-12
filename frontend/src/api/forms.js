// Forms: browse, view, create, edit, publish/close (backend: api/routers/forms.py)
import { http, query } from './client'

export const formsApi = {
  // Volunteers browsing published forms. Returns { data, meta } (meta has the page count).
  browse: ({ q, tag, page, perPage }) => http.get(`/forms${query({ q, tag, page, perPage })}`),
  tags: () => http.getData('/forms/tags'),
  get: (formId) => http.getData(`/forms/${formId}`),

  // Organizations managing their forms
  listForOrg: (orgId) => http.getData(`/organizations/${orgId}/forms`),
  create: (orgId, form) => http.post(`/organizations/${orgId}/forms`, form),
  update: (formId, form) => http.put(`/forms/${formId}`, form),
  publish: (formId) => http.post(`/forms/${formId}/publish`),
  close: (formId) => http.post(`/forms/${formId}/close`),
  remove: (formId) => http.del(`/forms/${formId}`),
  stats: (formId) => http.getData(`/forms/${formId}/analytics`),
}
