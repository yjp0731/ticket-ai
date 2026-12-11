// Vue Router：4 个页面 + 登录守卫
import { createRouter, createWebHistory } from 'vue-router'
import { getToken } from '../utils/auth'
import TicketList from '../views/TicketList.vue'
import TicketDetail from '../views/TicketDetail.vue'
import Stats from '../views/Stats.vue'
import Login from '../views/Login.vue'

const routes = [
  { path: '/', redirect: '/tickets' },
  { path: '/login', name: 'login', component: Login, meta: { public: true } },
  { path: '/tickets', name: 'tickets', component: TicketList },
  { path: '/tickets/:id', name: 'ticket-detail', component: TicketDetail },
  { path: '/stats', name: 'stats', component: Stats },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 未登录访问任何受保护页面 → 跳登录页，并记下原地址，登录后回跳
router.beforeEach((to, from, next) => {
  if (!to.meta.public && !getToken()) {
    next({ name: 'login', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

export default router
