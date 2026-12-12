// The bell: in-app notifications (backend: api/routers/notifications.py)
import { http } from './client'

export const notificationsApi = {
  list: () => http.get('/notifications?limit=50'), // { data, meta: { unread } }
  unreadCount: () => http.get('/notifications?unread=true&limit=1').then((r) => r.meta.unread),
  markRead: (notificationId) => http.post(`/notifications/${notificationId}/read`),
  markAllRead: () => http.post('/notifications/read-all'),
}
