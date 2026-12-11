// 所有接口集中放这里，页面只管调函数，不散落 URL
import request from './request'

export const authApi = {
  register: (data) => request.post('/auth/register', data),
  login: (data) => request.post('/auth/login', data),
}

export const ticketApi = {
  list: () => request.get('/tickets'),
  get: (id) => request.get(`/tickets/${id}`),
  create: (data) => request.post('/tickets', data),
  updateStatus: (id, status) => request.patch(`/tickets/${id}/status`, { status }),
  classify: (id) => request.post(`/tickets/${id}/classify`),
}

export const statsApi = {
  get: () => request.get('/stats'),
}
