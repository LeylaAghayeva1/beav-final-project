// The one place that talks HTTP to the beav backend.
// Pages never call fetch() or write URLs themselves: they use the small modules
// in this folder (forms.js, groups.js, ...), which use this client.
//
// Conventions used by every module:
//   - reading something  -> returns just `data` (what the page shows)
//   - changing something -> returns the whole response { success, message, data },
//                           so the page can show the server's message in a toast
//   - lists with paging  -> return the whole response, because the page needs `meta`
const BASE = '/api/v1'
const TOKEN_KEY = 'beav_token'

export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}

export function setToken(token) {
  try { token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY) } catch { /* private mode */ }
}

// Error with the backend's error code and field details, e.g. { code: 'VALIDATION_ERROR', details: [...] }
export class ApiError extends Error {
  constructor(status, error) {
    super(error?.message || 'Something went wrong.')
    this.status = status
    this.code = error?.code
    this.details = error?.details || []
  }
}

async function request(method, path, body, { raw = false } = {}) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let res
  try {
    res = await fetch(BASE + path, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined })
  } catch {
    throw new ApiError(0, { message: 'Cannot reach the server. Is the backend running?' })
  }
  if (raw && res.ok) return res

  const json = await res.json().catch(() => ({}))
  if (!res.ok || json.success === false) {
    if (res.status === 401 && token) {
      // the session expired: forget it and tell the app (AuthContext listens for this)
      setToken(null)
      window.dispatchEvent(new Event('beav:logout'))
    }
    throw new ApiError(res.status, json.error)
  }
  return json // { success, message, data, meta }
}

// Build "?a=1&b=x" from an object, skipping empty values
export function query(params) {
  const q = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '') q.set(k, v) })
  const s = q.toString()
  return s ? `?${s}` : ''
}

export const http = {
  get: (path) => request('GET', path),
  getData: (path) => request('GET', path).then((r) => r.data),
  post: (path, body) => request('POST', path, body ?? {}),
  put: (path, body) => request('PUT', path, body),
  patch: (path, body) => request('PATCH', path, body),
  del: (path) => request('DELETE', path),
  // Download a file (e.g. the PDF) and save it with the given name
  download: async (path, filename) => {
    const res = await request('GET', path, undefined, { raw: true })
    const url = URL.createObjectURL(await res.blob())
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  },
}
