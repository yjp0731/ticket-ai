<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getUser, clearAuth } from './utils/auth'
import { Tickets, DataAnalysis, SwitchButton, User } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
// 登录页全屏显示，不带侧边栏
const isLogin = computed(() => route.name === 'login')
const user = computed(() => getUser())

const ROLE_LABELS = { customer: '客户', agent: '客服', admin: '管理员' }
const roleLabel = (role) => ROLE_LABELS[role] || role || '未登录'

function logout() {
  clearAuth()
  router.replace({ name: 'login' })
}
</script>

<template>
  <!-- 登录页：独立全屏，不套后台布局 -->
  <router-view v-if="isLogin" />

  <!-- 后台：侧边栏 + 顶栏 + 内容区 -->
  <el-container v-else class="app-shell">
    <el-aside width="220px" class="app-aside">
      <div class="brand">
        <div class="brand-logo">T</div>
        <div class="brand-text">
          <strong>Ticket AI</strong>
          <span>智能工单系统</span>
        </div>
      </div>
      <el-menu
        :default-active="route.path"
        router
        background-color="#0f172a"
        text-color="#cbd5e1"
        active-text-color="#ffffff"
        class="side-menu"
      >
        <el-menu-item index="/tickets">
          <el-icon><Tickets /></el-icon>
          <span>工单管理</span>
        </el-menu-item>
        <el-menu-item index="/stats">
          <el-icon><DataAnalysis /></el-icon>
          <span>统计看板</span>
        </el-menu-item>
      </el-menu>
      <div class="aside-footer">Ticket AI · v0.1</div>
    </el-aside>

    <el-container class="main-column">
      <el-header class="app-header">
        <div class="header-title">
          <span class="crumb">工作台</span>
          <span class="crumb-sep">/</span>
          <span class="crumb-current">{{ route.meta.title || '工单管理' }}</span>
        </div>
        <div class="header-user">
          <el-icon><User /></el-icon>
          <span class="username">{{ user?.username || '未登录' }}</span>
          <el-tag size="small" type="info" effect="dark" class="role-tag">
            {{ roleLabel(user?.role) }}
          </el-tag>
          <el-button text :icon="SwitchButton" @click="logout">退出</el-button>
        </div>
      </el-header>

      <el-main class="app-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>
