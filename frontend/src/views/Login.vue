<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Ticket, MagicStick, Aim, DataLine } from '@element-plus/icons-vue'
import { authApi } from '../api'
import { setAuth } from '../utils/auth'

const router = useRouter()
const route = useRoute()
const mode = ref('login') // login | register
const loading = ref(false)
const formRef = ref()

const form = reactive({
  username: '',
  password: '',
  role: 'customer', // 演示用：注册可选角色
})

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '长度 3-50 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
  ],
}

async function submit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const data = mode.value === 'login'
      ? await authApi.login({ username: form.username, password: form.password })
      : await authApi.register({
          username: form.username,
          password: form.password,
          role: form.role,
        })
    setAuth(data.access_token, { username: data.username, role: data.role })
    ElMessage.success(`${mode.value === 'login' ? '登录' : '注册'}成功`)
    // 登录后回跳到被守卫拦下的原地址，没有就回工单列表
    router.replace(route.query.redirect || { name: 'tickets' })
  } finally {
    loading.value = false
  }
}

function switchMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  formRef.value?.resetFields()
}
</script>

<template>
  <div class="login-page">
    <!-- 左侧品牌介绍，纯装饰，撑起"丰富"的观感 -->
    <div class="login-intro">
      <div class="intro-top">
        <div class="intro-logo"><el-icon><Ticket /></el-icon> Ticket AI</div>
        <h1>让每一张工单<br />都被认真对待</h1>
        <p>提交、流转、分析，一站式智能工单管理。</p>
      </div>
      <div class="intro-features">
        <div class="feature"><el-icon><MagicStick /></el-icon><span>AI 自动分类与摘要</span></div>
        <div class="feature"><el-icon><Aim /></el-icon><span>SLA 超时实时预警</span></div>
        <div class="feature"><el-icon><DataLine /></el-icon><span>可视化统计看板</span></div>
      </div>
      <div class="intro-footer">© 2026 Ticket AI · 演示项目</div>
    </div>

    <!-- 右侧登录表单 -->
    <div class="login-panel">
      <div class="login-card">
        <h2 class="card-title">{{ mode === 'login' ? '欢迎回来' : '创建账号' }}</h2>
        <p class="card-subtitle">
          {{ mode === 'login' ? '登录后继续管理你的工单' : '填写信息，开始使用 Ticket AI' }}
        </p>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          size="large"
          @keyup.enter="submit"
        >
          <el-form-item label="用户名" prop="username">
            <el-input v-model="form.username" :prefix-icon="User" placeholder="请输入用户名" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              :prefix-icon="Lock"
              type="password"
              show-password
              placeholder="请输入密码"
            />
          </el-form-item>
          <el-form-item v-if="mode === 'register'" label="角色（演示用）">
            <el-select v-model="form.role" style="width: 100%">
              <el-option label="客户 customer" value="customer" />
              <el-option label="客服 agent" value="agent" />
              <el-option label="管理员 admin" value="admin" />
            </el-select>
          </el-form-item>
          <el-button
            type="primary"
            class="submit-btn"
            :loading="loading"
            @click="submit"
          >
            {{ mode === 'login' ? '登 录' : '注 册' }}
          </el-button>
        </el-form>

        <div class="switch-line">
          {{ mode === 'login' ? '还没有账号？' : '已有账号？' }}
          <el-button link type="primary" @click="switchMode">
            {{ mode === 'login' ? '立即注册' : '去登录' }}
          </el-button>
        </div>
        <div v-if="mode === 'login'" class="demo-tip">
          演示账号：注册时自选 customer / agent / admin 体验不同权限
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  display: flex;
  min-height: 100%;
}

.login-intro {
  flex: 1;
  background: linear-gradient(150deg, #1e1b4b 0%, #312e81 45%, #4338ca 100%);
  color: #fff;
  padding: 56px 64px;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
}

.login-intro::after {
  content: '';
  position: absolute;
  width: 420px;
  height: 420px;
  border-radius: 50%;
  right: -160px;
  bottom: -160px;
  background: rgba(255, 255, 255, 0.06);
}

.intro-logo {
  font-size: 22px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 8px;
}

.intro-top {
  margin-top: 12vh;
  position: relative;
  z-index: 1;
}

.intro-top h1 {
  font-size: 40px;
  line-height: 1.3;
  margin: 32px 0 16px;
  font-weight: 700;
}

.intro-top p {
  font-size: 15px;
  color: #c7d2fe;
}

.intro-features {
  margin-top: 40px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  position: relative;
  z-index: 1;
}

.feature {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 14px;
  color: #e0e7ff;
}

.feature .el-icon {
  font-size: 20px;
  color: #a5b4fc;
}

.intro-footer {
  margin-top: auto;
  font-size: 12px;
  color: #a5b4fc;
  position: relative;
  z-index: 1;
}

.login-panel {
  width: 480px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
  background: var(--page-bg);
}

.login-card {
  width: 100%;
  max-width: 380px;
  background: var(--card-bg);
  border-radius: 16px;
  padding: 40px 32px;
  box-shadow: 0 12px 40px rgba(15, 23, 42, 0.08);
}

.card-title {
  margin: 0 0 6px;
  font-size: 24px;
  font-weight: 700;
}

.card-subtitle {
  margin: 0 0 28px;
  font-size: 13px;
  color: var(--text-muted);
}

.submit-btn {
  width: 100%;
  margin-top: 8px;
}

.switch-line {
  text-align: center;
  margin-top: 20px;
  font-size: 13px;
  color: var(--text-muted);
}

.demo-tip {
  margin-top: 16px;
  padding: 10px 12px;
  background: var(--brand-light);
  border-radius: 8px;
  font-size: 12px;
  color: #4338ca;
  line-height: 1.5;
}

@media (max-width: 960px) {
  .login-intro {
    display: none;
  }
  .login-panel {
    width: 100%;
  }
}
</style>
