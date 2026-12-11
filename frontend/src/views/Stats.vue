<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import * as echarts from 'echarts'
import { statsApi } from '../api'
import { DataAnalysis, Tickets, WarningFilled, CircleCheck } from '@element-plus/icons-vue'

const stats = ref({
  total: 0,
  status_counts: { pending: 0, processing: 0, resolved: 0, closed: 0 },
  priority_counts: { 1: 0, 2: 0, 3: 0 },
  overdue_count: 0,
  last_7_days: [],
})

const pieRef = ref()
const barRef = ref()
let pieChart = null
let barChart = null

const STATUS_LABELS = { pending: '待受理', processing: '处理中', resolved: '已解决', closed: '已关闭' }
const PIE_COLORS = ['#f59e0b', '#3b82f6', '#10b981', '#9ca3af']

function renderPie() {
  if (!pieChart) pieChart = echarts.init(pieRef.value)
  const data = Object.entries(stats.value.status_counts).map(([k, v]) => ({
    name: STATUS_LABELS[k] || k,
    value: v,
  }))
  pieChart.setOption({
    color: PIE_COLORS,
    tooltip: { trigger: 'item', formatter: '{b}: {c} 单 ({d}%)' },
    legend: { bottom: 0, left: 'center' },
    series: [{
      type: 'pie',
      radius: ['45%', '70%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: false,
      label: { show: true, formatter: '{b}\n{c}' },
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      data,
    }],
  })
}

function renderBar() {
  if (!barChart) barChart = echarts.init(barRef.value)
  const days = stats.value.last_7_days
  barChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 16, top: 24, bottom: 30 },
    xAxis: {
      type: 'category',
      data: days.map((d) => d.date.slice(5)), // 显示 MM-DD
    },
    yAxis: { type: 'value', minInterval: 1 },
    series: [{
      type: 'bar',
      data: days.map((d) => d.count),
      barWidth: '50%',
      itemStyle: {
        borderRadius: [6, 6, 0, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#6366f1' },
          { offset: 1, color: '#a5b4fc' },
        ]),
      },
    }],
  })
}

async function load() {
  stats.value = await statsApi.get()
  renderPie()
  renderBar()
}

function onResize() {
  pieChart?.resize()
  barChart?.resize()
}

onMounted(() => {
  load()
  window.addEventListener('resize', onResize)
})
onUnmounted(() => {
  window.removeEventListener('resize', onResize)
  pieChart?.dispose()
  barChart?.dispose()
})
</script>

<template>
  <div>
    <div class="page-head">
      <h2 class="page-title">统计看板</h2>
      <p class="page-desc">工单状态分布与近 7 日新增趋势</p>
    </div>

    <!-- 概览卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <el-card class="stat-card" shadow="never">
          <div class="stat-item">
            <div class="stat-icon" style="background:#eef2ff;color:#4f46e5"><el-icon><Tickets /></el-icon></div>
            <div><div class="stat-value">{{ stats.total }}</div><div class="stat-label">工单总数</div></div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="never">
          <div class="stat-item">
            <div class="stat-icon" style="background:#fef3c7;color:#d97706"><el-icon><DataAnalysis /></el-icon></div>
            <div>
              <div class="stat-value" style="color:#d97706">
                {{ stats.status_counts.pending + stats.status_counts.processing }}
              </div>
              <div class="stat-label">进行中</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="never">
          <div class="stat-item">
            <div class="stat-icon" style="background:#fee2e2;color:#dc2626"><el-icon><WarningFilled /></el-icon></div>
            <div><div class="stat-value" style="color:#dc2626">{{ stats.overdue_count }}</div><div class="stat-label">SLA 逾期</div></div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="never">
          <div class="stat-item">
            <div class="stat-icon" style="background:#d1fae5;color:#059669"><el-icon><CircleCheck /></el-icon></div>
            <div>
              <div class="stat-value" style="color:#059669">
                {{ stats.status_counts.resolved + stats.status_counts.closed }}
              </div>
              <div class="stat-label">已完成</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表 -->
    <el-row :gutter="16">
      <el-col :span="10">
        <el-card shadow="never">
          <template #header><div class="card-header">状态分布</div></template>
          <div ref="pieRef" class="chart"></div>
        </el-card>
      </el-col>
      <el-col :span="14">
        <el-card shadow="never">
          <template #header><div class="card-header">近 7 日新增工单</div></template>
          <div ref="barRef" class="chart"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stat-row { margin-bottom: 16px; }
.stat-item { display: flex; align-items: center; gap: 16px; }
.stat-icon {
  width: 52px; height: 52px; border-radius: 12px;
  display: flex; align-items: center; justify-content: center; font-size: 24px;
}
.card-header { font-weight: 600; }
.chart { height: 360px; width: 100%; }
</style>
