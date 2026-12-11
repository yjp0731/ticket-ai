// axios 封装：请求拦截统一带 token，响应拦截统一 toast 报错 + 401 自动登出
import axios from 'axios'
import { ElMessage } from 'element-plus'
import { getToken, clearAuth } from '../utils/auth'
import router from '../router'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 10000,
})

request.interceptors.request.use(
  (config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail

    if (status === 401) {
      clearAuth()
      ElMessage.error('登录已过期，请重新登录')
      // 用 replace 防止浏览器后退又回到需要登录的页面
      router.replace({ name: 'login' })
      return Promise.reject(error)
    }

    // 后端 detail 可能是字符串，也可能是 pydantic 的校验错误数组
    let message = '请求失败，请稍后重试'
    if (typeof detail === 'string') {
      message = detail
    } else if (Array.isArray(detail) && detail.length) {
      message = detail.map((d) => d.msg || d.message).join('；')
    }
    ElMessage.error(message)
    return Promise.reject(error)
  },
)

export default request
