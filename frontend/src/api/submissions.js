// Applications: apply, edit, withdraw, review, history (backend: api/routers/submissions.py)
import { http, query } from './client'

export const submissionsApi = {
  // volunteers
  apply: (formId, answers) => http.post(`/forms/${formId}/submissions`, { answers }),
  editMine: (submissionId, answers) => http.put(`/submissions/${submissionId}`, { answers }),
  withdraw: (submissionId) => http.post(`/submissions/${submissionId}/withdraw`),
  mine: () => http.getData('/me/submissions'),
  history: () => http.getData('/me/history'),

  // organizations
  listForForm: (formId, status) => http.getData(`/forms/${formId}/submissions${query({ status })}`),
  review: (submissionId, status, note) => http.patch(`/submissions/${submissionId}`, { status, note }),
}
