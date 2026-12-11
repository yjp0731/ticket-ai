// 登录态：文档要求极简，不用 Pinia，一个模块存 token 即可
const TOKEN_KEY = 'ticket_ai_token'
const USER_KEY = 'ticket_ai_user'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function getUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export function setAuth(token, user) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

// 按钮级权限：customer 只能提单看自己的；agent/admin 才能改状态
export function canChangeStatus() {
  const user = getUser()
  return !!user && ['agent', 'admin'].includes(user.role)
}

export function canManage() {
  return canChangeStatus()
}
