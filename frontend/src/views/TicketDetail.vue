<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowLeft, MagicStick, InfoFilled, EditPen, UploadFilled, Timer, WarningFilled,
} from '@element-plus/icons-vue'
import { ticketApi } from '../api'
import { canChangeStatus } from '../utils/auth'

const route = useRoute()
const router = useRouter()
const ticket = ref(null)
const loading = ref(false)

const STATUS = {
  pending: { label: '待受理', type: 'warning' },
  processing: { label: '处理中', type: 'primary' },
  resolved: { label: '已解决', type: 'success' },
  closed: { label: '已关闭', type: 'info' },
}
// 状态机：与后端 ALLOWED_TRANSITIONS 一致，只允许单向推进
const NEXT = { pending: 'processing', processing: 'resolved', resolved: 'closed', closed: null }
const NEXT_LABEL = { processing: '开始处理', resolved: '标记解决', closed: '关闭工单' }

const fmt = (v) => (v ? new Date(v).toLocaleString('zh-CN', { hour12: false }) : '—')

// 按钮级权限：agent/admin 才能看到"推进状态"和"重跑分类"
const mayManage = computed(() => canChangeStatus())
const nextStatus = computed(() => ticket.value ? NEXT[ticket.value.status] : null)

async function load() {
  loading.value = true
  try {
    ticket.value = await ticketApi.get(route.params.id)
  } finally {
    loading.value = false
  }
}

async function advance() {
  if (!nextStatus.value) return
  await ticketApi.updateStatus(ticket.value.id, nextStatus.value)
  ElMessage.success(`状态已更新为「${STATUS[nextStatus.value].label}」`)
  await load()
}

async function rerunClassify() {
  await ticketApi.classify(ticket.value.id)
  ElMessage.success('AI 分类已重跑')
  await load()
}

// 时间线：用已有的 created_at / updated_at 拼出处理轨迹
const timeline = computed(() => {
  if (!ticket.value) return []
  const items = [{ content: '工单创建', time: ticket.value.created_at, type: 'primary' }]
  if (ticket.value.updated_at !== ticket.value.created_at) {
    items.push({ content: `状态更新为「${STATUS[ticket.value.status]?.label || ticket.value.status}」`, time: ticket.value.updated_at, type: 'success' })
  }
  return items
})

onMounted(load)
</script>

<template>
  <div v-loading="loading">
    <div class="page-head detail-head">
      <div>
        <el-button :icon="ArrowLeft" text @click="router.back()">返回列表</el-button>
        <h2 class="page-title" style="margin-top: 8px">
          工单 #{{ ticket?.id }} · {{ ticket?.title }}
        </h2>
        <p class="page-desc">查看工单详情、AI 分析结果，按角色推进状态</p>
      </div>
      <div class="head-actions" v-if="ticket">
        <el-tag :type="STATUS[ticket.status]?.type" size="large" effect="dark">
          {{ STATUS[ticket.status]?.label || ticket.status }}
        </el-tag>
        <el-tag v-if="ticket.is_overdue" type="danger" size="large" :icon="WarningFilled">
          SLA 逾期
        </el-tag>
      </div>
    </div>

    <template v-if="ticket">
      <el-row :gutter="16">
        <!-- 左列：主信息 -->
        <el-col :span="16">
          <el-card shadow="never" class="section-card">
            <template #header>
              <div class="card-header"><el-icon><InfoFilled /></el-icon><span>工单信息</span></div>
            </template>
            <el-descriptions :column="2" border>
              <el-descriptions-item label="编号">{{ ticket.id }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="STATUS[ticket.status]?.type" size="small">
                  {{ STATUS[ticket.status]?.label }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="优先级">{{ ticket.priority }}（1 高 / 2 中 / 3 低）</el-descriptions-item>
              <el-descriptions-item label="创建时间">{{ fmt(ticket.created_at) }}</el-descriptions-item>
              <el-descriptions-item label="SLA 截止">
                <span :class="{ 'overdue-text': ticket.is_overdue }">
                  <el-icon class="inline-icon"><Timer /></el-icon>{{ fmt(ticket.sla_deadline) }}
                </span>
              </el-descriptions-item>
              <el-descriptions-item label="AI 来源">
                <el-tag size="small" :type="ticket.ai_source === 'ai' ? 'success' : 'info'">
                  {{ ticket.ai_source === 'ai' ? '大模型' : (ticket.ai_source === 'fallback' ? '规则兜底' : '—') }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="问题描述" :span="2">
                <div class="content-box">{{ ticket.content }}</div>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>

          <!-- AI 分析结果 -->
          <el-card shadow="never" class="section-card">
            <template #header>
              <div class="card-header">
                <el-icon><MagicStick /></el-icon><span>AI 分析结果</span>
                <el-button
                  v-if="mayManage"
                  link
                  type="primary"
                  size="small"
                  style="margin-left: auto"
                  @click="rerunClassify"
                >
                  重新分类
                </el-button>
              </div>
            </template>
            <div v-if="ticket.category" class="ai-result">
              <div class="ai-row">
                <span class="ai-label">自动分类</span>
                <el-tag type="primary" effect="light">{{ ticket.category }}</el-tag>
              </div>
              <div class="ai-row">
                <span class="ai-label">内容摘要</span>
                <span class="ai-summary">{{ ticket.summary || '—' }}</span>
              </div>
            </div>
            <el-empty v-else description="AI 尚未完成分类，可点击右上角重新分类" :image-size="60" />
          </el-card>

          <!-- 附件上传：文档只要求练 el-upload 组件，演示环境前端本地预览，不落库 -->
          <el-card shadow="never" class="section-card">
            <template #header>
              <div class="card-header"><el-icon><UploadFilled /></el-icon><span>附件</span></div>
            </template>
            <el-upload
              class="upload-demo"
              drag
              :auto-upload="false"
              :limit="5"
              multiple
            >
              <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
              <div class="el-upload__text">将文件拖到此处，或<em>点击选择</em></div>
              <template #tip>
                <div class="el-upload__tip">演示环境：仅练习组件用法，文件不会上传到服务器</div>
              </template>
            </el-upload>
          </el-card>
        </el-col>

        <!-- 右列：操作 + 时间线 -->
        <el-col :span="8">
          <el-card shadow="never" class="section-card">
            <template #header>
              <div class="card-header"><el-icon><EditPen /></el-icon><span>处理操作</span></div>
            </template>
            <div v-if="mayManage">
              <p class="op-tip">按状态机单向推进，不可回退</p>
              <el-button
                v-if="nextStatus"
                type="primary"
                style="width: 100%"
                @click="advance"
              >
                {{ NEXT_LABEL[nextStatus] }}
              </el-button>
              <el-alert
                v-else
                title="工单已关闭，无后续操作"
                type="info"
                :closable="false"
                show-icon
              />
              <!-- 直观展示状态流转路径 -->
              <div class="flow">
                <span
                  v-for="(v, k) in STATUS"
                  :key="k"
                  class="flow-node"
                  :class="{ active: k === ticket.status, done: ['pending','processing','resolved','closed'].indexOf(k) < ['pending','processing','resolved','closed'].indexOf(ticket.status) }"
                >{{ v.label }}</span>
              </div>
            </div>
            <el-alert
              v-else
              title="只读模式"
              description="客户角色可查看工单，状态流转由客服/管理员操作"
              type="info"
              :closable="false"
              show-icon
            />
          </el-card>

          <el-card shadow="never" class="section-card">
            <template #header><div class="card-header">处理轨迹</div></template>
            <el-timeline>
              <el-timeline-item
                v-for="(item, i) in timeline"
                :key="i"
                :timestamp="fmt(item.time)"
                :type="item.type"
                placement="top"
              >
                {{ item.content }}
              </el-timeline-item>
            </el-timeline>
          </el-card>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<style scoped>
.detail-head { display: flex; justify-content: space-between; align-items: flex-start; }
.head-actions { display: flex; gap: 8px; }
.section-card { margin-bottom: 16px; }
.card-header { display: flex; align-items: center; gap: 8px; font-weight: 600; }
.content-box { white-space: pre-wrap; line-height: 1.7; }
.ai-result { display: flex; flex-direction: column; gap: 14px; }
.ai-row { display: flex; align-items: flex-start; gap: 12px; }
.ai-label { width: 70px; color: var(--text-muted); font-size: 13px; flex-shrink: 0; }
.ai-summary { line-height: 1.6; }
.op-tip { font-size: 13px; color: var(--text-muted); margin: 0 0 12px; }
.flow { display: flex; justify-content: space-between; margin-top: 20px; }
.flow-node { font-size: 11px; color: #9ca3af; padding: 4px 6px; border-radius: 4px; }
.flow-node.done { color: #10b981; }
.flow-node.active { color: #fff; background: var(--brand); font-weight: 600; }
.overdue-text { color: #dc2626; }
.inline-icon { vertical-align: middle; margin-right: 4px; }
.upload-demo :deep(.el-upload) { width: 100%; }
</style>
