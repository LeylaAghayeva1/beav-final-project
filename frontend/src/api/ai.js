// AI features: recommendations and form summaries (backend: api/routers/insights.py).
// The browser only talks to OUR backend. The AI key stays on the server.
import { http } from './client'

export const aiApi = {
  recommendations: () => http.get('/me/recommendations'), // { data, meta: { provider, model, fallback_reason } }
  latestSummary: (formId) => http.getData(`/forms/${formId}/ai-summary`),
  createSummary: (formId) => http.post(`/forms/${formId}/ai-summary`),
  downloadSummaryPdf: (formId) => http.download(`/forms/${formId}/ai-summary.pdf`, `beav-summary-${formId}.pdf`),
}
