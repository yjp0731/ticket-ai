<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, Refresh, Plus, Tickets, WarningFilled, Timer } from '@element-plus/icons-vue'
import { ticketApi } from '../api'
import { canManage } from '../utils/auth'

const router = useRouter()
const loading = ref(false)
const allTickets = ref([])

// 筛选条件（前端拼 query，文档要求"筛选条件拼进 query"，这里在本地过滤后再展示）
const filters = reactive({ keyword: '', status: '', priority: '' })

// 分页
const page = ref(1)
const pageSize = ref(8)

const STATUS = {
  pending: { label: '待受理', type: 'warning' },
  processing: { label: '处理中', type: 'primary' },
  resolved: { label: '已解决', type: 'success' },
  closed: { label: '已关闭', type: 'info' },
}
const PRIORITY = {
  1: { label: '高', type: 'danger' },
  2: { label: '中', type: 'warning' },
  3: { label: '低', type: 'info' },
}

// 先按筛选条件过滤，再分页
const filtered = computed(() =>
  allTickets.value.filter((t) => {
    if (filters.keyword && !`${t.id}${t.title}${t.category || ''}`.toLowerCase()
      .includes(filters.keyword.toLowerCase())) return false
    if (filters.status && t.status !== filters.status) return false
    if (filters.priority && t.priority !== Number(filters.priority)) return false
    return true
  }),
)
const paged = computed(() =>
  filtered.value.slice((page.value - 1) * pageSize.value, page.value * pageSize.value),
)

// 顶部概览数字
const overview = computed(() => ({
  total: allTickets.value.length,
  open: allTickets.value.filter((t) => ['pending', 'processing'].includes(t.status)).length,
  overdue: allTickets.value.filter((t) => t.is_overdue).length,
}))

async function load() {
  loading.value = true
  try {
    allTickets.value = await ticketApi.list()
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  filters.keyword = ''
  filters.status = ''
  filters.priority = ''
  page.value = 1
}

function goDetail(id) {
  router.push({ name: 'ticket-detail', params: { id } })
}

// 新建工单对话框
const createVisible = ref(false)
const createRef = ref()
const creating = ref(false)
const createForm = reactive({ title: '', content: '', priority: 2 })
const createRules = {
  title: [
    { required: true, message: '请输入标题', trigger: 'blur' },
    { min: 2, max: 100, message: '长度 2-100 个字符', trigger: 'blur' },
  ],
  content: [{ required: true, message: '请描述问题', trigger: 'blur' }],
}

async function submitCreate() {
  const valid = await createRef.value.validate().catch(() => false)
  if (!valid) return
  creating.value = true
  try {
    await ticketApi.create({ ...createForm })
    ElMessage.success('工单创建成功，AI 正在后台分类')
    createVisible.value = false
    createRef.value.resetFields()
    await load() // 刷新列表；后台分类完成后再手动刷新可看到结果
  } finally {
    creating.value = false
  }
}

const fmt = (v) => (v ? new Date(v).toLocaleString('zh-CN', { hour12: false }) : '—')

onMounted(load)
</script>

<template>
  <div>
    <div class="page-head">
      <h2 class="page-title">工单列表</h2>
      <p class="page-desc">查看、筛选工单，点击行进入详情处理</p>
    </div>

    <!-- 概览卡片 -->
    <el-row :gutter="16" class="overview-row">
      <el-col :span="8">
        <el-card class="stat-card" shadow="never">
          <div class="stat-value">{{ overview.total }}</div>
          <div class="stat-label">工单总数</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="stat-card" shadow="never">
          <div class="stat-value" style="color: #2563eb">{{ overview.open }}</div>
          <div class="stat-label">处理中（待受理 + 处理中）</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="stat-card" shadow="never">
          <div class="stat-value" style="color: #dc2626">{{ overview.overdue }}</div>
          <div class="stat-label">SLA 逾期</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never">
      <!-- 筛选栏 -->
      <div class="toolbar">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索标题 / 编号 / 分类"
          clearable
          :prefix-icon="Search"
          style="width: 260px"
          @keyup.enter="page = 1"
        />
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 140px">
          <el-option v-for="(v, k) in STATUS" :key="k" :label="v.label" :value="k" />
        </el-select>
        <el-select v-model="filters.priority" placeholder="全部优先级" clearable style="width: 140px">
          <el-option label="高" value="1" />
          <el-option label="中" value="2" />
          <el-option label="低" value="3" />
        </el-select>
        <el-button :icon="Search" type="primary" @click="page = 1">查询</el-button>
        <el-button :icon="Refresh" @click="resetFilters">重置</el-button>
        <div class="toolbar-spacer" />
        <el-button :icon="Plus" type="primary" @click="createVisible = true">新建工单</el-button>
      </div>

      <!-- 表格 -->
      <el-table
        v-loading="loading"
        :data="paged"
        stripe
        style="width: 100%"
        row-key="id"
        @row-click="goDetail"
      >
        <el-table-column prop="id" label="编号" width="80" />
        <el-table-column prop="title" label="标题" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="title-link">{{ row.title }}</span>
            <el-icon v-if="row.is_overdue" class="overdue-icon"><WarningFilled /></el-icon>
          </template>
        </el-table-column>
        <el-table-column label="分类" width="130">
          <template #default="{ row }">
            <el-tag v-if="row.category" size="small" type="info" effect="plain">
              {{ row.category }}
            </el-tag>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="优先级" width="90">
          <template #default="{ row }">
            <el-tag :type="PRIORITY[row.priority]?.type" size="small" effect="dark">
              {{ PRIORITY[row.priority]?.label || row.priority }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="STATUS[row.status]?.type" size="small">
              {{ STATUS[row.status]?.label || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="SLA 截止" width="180">
          <template #default="{ row }">
            <span :class="{ 'overdue-text': row.is_overdue }">
              <el-icon class="inline-icon"><Timer /></el-icon>{{ fmt(row.sla_deadline) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">{{ fmt(row.created_at) }}</template>
        </el-table-column>
      </el-table>

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="filtered.length"
          :page-sizes="[5, 8, 20]"
          layout="total, sizes, prev, pager, next"
          background
        />
      </div>
    </el-card>

    <!-- 新建工单 -->
    <el-dialog v-model="createVisible" title="新建工单" width="520px">
      <el-form ref="createRef" :model="createForm" :rules="createRules" label-position="top">
        <el-form-item label="标题" prop="title">
          <el-input v-model="createForm.title" placeholder="一句话描述问题" />
        </el-form-item>
        <el-form-item label="问题描述" prop="content">
          <el-input v-model="createForm.content" type="textarea" :rows="4" placeholder="详细描述遇到的问题" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-radio-group v-model="createForm.priority">
            <el-radio-button :value="1">高</el-radio-button>
            <el-radio-button :value="2">中</el-radio-button>
            <el-radio-button :value="3">低</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitCreate">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.overview-row { margin-bottom: 16px; }
.toolbar { display: flex; gap: 10px; align-items: center; margin-bottom: 16px; flex-wrap: wrap; }
.toolbar-spacer { flex: 1; }
.title-link { color: var(--brand); font-weight: 600; cursor: pointer; }
.overdue-icon { color: #dc2626; margin-left: 6px; }
.overdue-text { color: #dc2626; }
.inline-icon { vertical-align: middle; margin-right: 4px; }
.muted { color: #9ca3af; }
.pager { display: flex; justify-content: flex-end; margin-top: 16px; }
:deep(.el-table__row) { cursor: pointer; }
</style>
