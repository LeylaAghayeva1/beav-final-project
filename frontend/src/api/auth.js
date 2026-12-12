// Accounts, login and Telegram verification (backend: api/routers/auth.py)
import { http } from './client'

export const authApi = {
  me: () => http.getData('/auth/me'),
  login: (body) => http.post('/auth/login', body),
  register: (body) => http.post('/auth/register', body),
  logout: () => http.post('/auth/logout'),
  telegramStatus: () => http.getData('/auth/telegram'),
  devVerify: (telegramId) => http.post('/auth/telegram/dev-verify', { telegram_id: telegramId }),
}

// The logged-in person's own profile
export const profileApi = {
  update: (changes) => http.patch('/me', changes),
  changePassword: (body) => http.post('/me/password', body),
  deleteAccount: () => http.del('/me'),
}
