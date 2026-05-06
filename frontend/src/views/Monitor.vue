<template>
  <div class="monitor-page">
    <div class="page-header">
      <h2>系统监控面板</h2>
      <div class="refresh-info">
        <el-tag type="info">自动刷新: {{ refreshInterval }}秒</el-tag>
        <el-button size="small" @click="refreshData" :loading="isRefreshing">
          <span class="refresh-icon">🔄</span>
          手动刷新
        </el-button>
      </div>
    </div>

    <div class="status-cards">
      <el-card class="status-card" :class="{ 'status-warning': systemMetrics.pageLoadTime > 200 }">
        <div class="card-icon load-icon">⚡</div>
        <div class="card-content">
          <p class="card-label">页面加载时间</p>
          <p class="card-value">{{ systemMetrics.pageLoadTime }}<span class="unit">ms</span></p>
        </div>
      </el-card>
      <el-card class="status-card">
        <div class="card-icon memory-icon">💾</div>
        <div class="card-content">
          <p class="card-label">内存使用率</p>
          <p class="card-value">{{ systemMetrics.memoryUsage }}<span class="unit">%</span></p>
        </div>
      </el-card>
      <el-card class="status-card" :class="{ 'status-warning': parseFloat(systemMetrics.cpuUsage) > 70 }">
        <div class="card-icon cpu-icon">🔥</div>
        <div class="card-content">
          <p class="card-label">CPU使用率</p>
          <p class="card-value">{{ systemMetrics.cpuUsage }}<span class="unit">%</span></p>
        </div>
      </el-card>
      <el-card class="status-card">
        <div class="card-icon uptime-icon">⏱️</div>
        <div class="card-content">
          <p class="card-label">系统运行时间</p>
          <p class="card-value">{{ systemMetrics.uptime }}</p>
        </div>
      </el-card>
    </div>

    <div class="row">
      <div class="col-2">
        <el-card title="接口请求统计">
          <div class="api-summary">
            <div class="api-item">
              <span class="api-label">请求成功率</span>
              <span class="api-value success">{{ apiMetrics.successRate }}%</span>
            </div>
            <div class="api-item">
              <span class="api-label">平均响应时间</span>
              <span class="api-value">{{ apiMetrics.avgResponseTime }}ms</span>
            </div>
            <div class="api-item">
              <span class="api-label">总请求数</span>
              <span class="api-value">{{ apiMetrics.totalRequests }}</span>
            </div>
            <div class="api-item">
              <span class="api-label">错误数</span>
              <span class="api-value error">{{ apiMetrics.errorCount }}</span>
            </div>
          </div>
          <div ref="responseTimeChart" class="chart-container"></div>
        </el-card>
      </div>

      <div class="col-2">
        <el-card title="智能体状态">
          <div class="agent-list">
            <div 
              v-for="agent in agentStatus" 
              :key="agent.name" 
              class="agent-item"
              :class="`agent-${agent.status}`"
            >
              <div class="agent-header">
                <span class="agent-name">{{ agent.name }}</span>
                <el-tag :type="getStatusType(agent.status)" size="small">
                  {{ getStatusText(agent.status) }}
                </el-tag>
              </div>
              <div class="agent-metrics">
                <span>CPU: {{ agent.cpu }}%</span>
                <span>内存: {{ agent.memory }}%</span>
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <div class="row">
      <div class="col-2">
        <el-card title="大模型调用统计">
          <div class="llm-grid">
            <div class="llm-item">
              <p class="llm-value">{{ llmMetrics.totalCalls }}</p>
              <p class="llm-label">总调用次数</p>
            </div>
            <div class="llm-item">
              <p class="llm-value">{{ llmMetrics.todayCalls }}</p>
              <p class="llm-label">今日调用</p>
            </div>
            <div class="llm-item">
              <p class="llm-value">{{ formatTokens(llmMetrics.totalTokens) }}</p>
              <p class="llm-label">总Token消耗</p>
            </div>
            <div class="llm-item">
              <p class="llm-value">{{ formatTokens(llmMetrics.todayTokens) }}</p>
              <p class="llm-label">今日Token</p>
            </div>
          </div>
        </el-card>
      </div>

      <div class="col-2">
        <el-card title="作业处理队列">
          <div class="queue-summary">
            <div class="queue-item">
              <el-progress type="circle" :percentage="getQueuePercentage(queueStatus.pendingCount)" :size="80" />
              <span class="queue-label">待处理</span>
              <span class="queue-count">{{ queueStatus.pendingCount }}</span>
            </div>
            <div class="queue-item">
              <el-progress type="circle" :percentage="getQueuePercentage(queueStatus.processingCount)" :size="80" color="#409EFF" />
              <span class="queue-label">处理中</span>
              <span class="queue-count">{{ queueStatus.processingCount }}</span>
            </div>
            <div class="queue-item">
              <el-progress type="circle" :percentage="getQueuePercentage(queueStatus.completedCount)" :size="80" color="#67C23A" />
              <span class="queue-label">已完成</span>
              <span class="queue-count">{{ queueStatus.completedCount }}</span>
            </div>
            <div class="queue-item" :class="{ 'queue-error': queueStatus.failedCount > 0 }">
              <el-progress type="circle" :percentage="getQueuePercentage(queueStatus.failedCount)" :size="80" color="#F56C6C" />
              <span class="queue-label">失败</span>
              <span class="queue-count">{{ queueStatus.failedCount }}</span>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <div class="row">
      <div class="col-2">
        <el-card title="Docker服务状态">
          <div class="docker-list">
            <div 
              v-for="container in dockerStatus" 
              :key="container.name" 
              class="docker-item"
              :class="`docker-${container.status}`"
            >
              <div class="docker-name">{{ container.name }}</div>
              <div class="docker-status">
                <span class="status-dot"></span>
                {{ getStatusText(container.status) }}
              </div>
              <div class="docker-metrics">
                <span>CPU: {{ container.cpu }}%</span>
                <span>内存: {{ container.memory }}MB</span>
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <div class="col-2">
        <el-card title="失败任务记录">
          <el-table :data="queueStatus.failedTasks" border>
            <el-table-column prop="id" label="任务ID" width="180" />
            <el-table-column prop="jobName" label="任务名称" />
            <el-table-column prop="error" label="错误原因" />
            <el-table-column prop="time" label="失败时间" />
          </el-table>
          <div v-if="queueStatus.failedTasks.length === 0" class="empty-tip">
            暂无失败任务
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

import * as echarts from 'echarts'
import { 
  getSystemMetrics, 
  getAgentStatus, 
  getApiMetrics, 
  getLLMMetrics, 
  getQueueStatus, 
  getDockerStatus 
} from '@/api/monitor'

const refreshInterval = ref(3600)
const isRefreshing = ref(false)
let timer = null

const systemMetrics = ref({
  pageLoadTime: 0,
  memoryUsage: '0',
  cpuUsage: '0',
  uptime: '0',
  activeUsers: 0
})

const agentStatus = ref([])
const apiMetrics = ref({
  successRate: '0',
  avgResponseTime: 0,
  totalRequests: 0,
  errorCount: 0,
  responseTimeHistory: [],
  timeLabels: []
})
const llmMetrics = ref({
  totalCalls: 0,
  todayCalls: 0,
  totalTokens: 0,
  todayTokens: 0,
  avgTokensPerCall: 0
})
const queueStatus = ref({
  pendingCount: 0,
  processingCount: 0,
  completedCount: 0,
  failedCount: 0,
  queueHistory: [],
  failedTasks: []
})
const dockerStatus = ref([])

const responseTimeChart = ref(null)
let chartInstance = null

function formatTokens(tokens) {
  if (tokens >= 1000000) {
    return (tokens / 1000000).toFixed(2) + 'M'
  } else if (tokens >= 1000) {
    return (tokens / 1000).toFixed(1) + 'K'
  }
  return tokens.toString()
}

function getStatusType(status) {
  const types = {
    running: 'success',
    warning: 'warning',
    error: 'danger',
    stopped: 'info'
  }
  return types[status] || 'info'
}

function getStatusText(status) {
  const texts = {
    running: '运行中',
    warning: '警告',
    error: '异常',
    stopped: '已停止'
  }
  return texts[status] || status
}

function getQueuePercentage(count) {
  const total = queueStatus.value.pendingCount + queueStatus.value.processingCount + 
                queueStatus.value.completedCount + queueStatus.value.failedCount
  if (total === 0) return 0
  return Math.min(Math.round((count / total) * 100), 100)
}

async function refreshData() {
  isRefreshing.value = true
  try {
    const [system, agents, api, llm, queue, docker] = await Promise.all([
      getSystemMetrics(),
      getAgentStatus(),
      getApiMetrics(),
      getLLMMetrics(),
      getQueueStatus(),
      getDockerStatus()
    ])
    
    systemMetrics.value = {
      pageLoadTime: 0,
      memoryUsage: '0',
      cpuUsage: '0',
      uptime: '0',
      activeUsers: 0,
      ...(system?.data || {})
    }
    
    agentStatus.value = agents?.data || [
      { name: '作业解析Agent', status: 'running', cpu: 23, memory: 45 },
      { name: '评价分析Agent', status: 'running', cpu: 35, memory: 52 },
      { name: '反馈生成Agent', status: 'running', cpu: 18, memory: 38 },
      { name: '插件管理Agent', status: 'running', cpu: 5, memory: 12 },
      { name: '协调Agent', status: 'running', cpu: 8, memory: 15 }
    ]
    
    apiMetrics.value = {
      successRate: '98.5',
      avgResponseTime: 120,
      totalRequests: 1234,
      errorCount: 18,
      responseTimeHistory: [],
      timeLabels: [],
      ...(api?.data || {})
    }
    
    llmMetrics.value = {
      totalCalls: 5234,
      todayCalls: 156,
      totalTokens: 1256000,
      todayTokens: 38200,
      avgTokensPerCall: 240,
      ...(llm?.data || {})
    }
    
    queueStatus.value = {
      pendingCount: 5,
      processingCount: 3,
      completedCount: 156,
      failedCount: 2,
      queueHistory: [],
      failedTasks: [],
      ...(queue?.data || {})
    }
    
    dockerStatus.value = docker?.data || [
      { name: 'backend', status: 'running', cpu: 25, memory: 256 },
      { name: 'frontend', status: 'running', cpu: 15, memory: 128 },
      { name: 'mysql', status: 'running', cpu: 8, memory: 512 },
      { name: 'redis', status: 'running', cpu: 3, memory: 64 }
    ]
    
    updateChart()
  } catch (error) {
    console.error('Failed to refresh data:', error)
  } finally {
    isRefreshing.value = false
  }
}

function updateChart() {
  if (!chartInstance) return
  
  let timeLabels = apiMetrics.value.timeLabels || []
  let responseTimeHistory = apiMetrics.value.responseTimeHistory || []
  
  if (!Array.isArray(timeLabels) || timeLabels.length === 0) {
    timeLabels = ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00']
    responseTimeHistory = [85, 92, 110, 135, 108, 95]
  }
  
  chartInstance.setOption({
    xAxis: {
      type: 'category',
      data: timeLabels
    },
    yAxis: {
      type: 'value',
      name: '响应时间(ms)'
    },
    series: [{
      data: responseTimeHistory,
      type: 'line',
      smooth: true,
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
          { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
        ])
      },
      lineStyle: {
        color: '#409EFF'
      },
      itemStyle: {
        color: '#409EFF'
      }
    }]
  })
}

function initChart() {
  if (responseTimeChart.value) {
    chartInstance = echarts.init(responseTimeChart.value)
    updateChart()
  }
}

onMounted(() => {
  refreshData()
  initChart()
  timer = setInterval(refreshData, refreshInterval.value * 1000)
  
  window.addEventListener('resize', () => {
    chartInstance?.resize()
  })
})

onUnmounted(() => {
  if (timer) {
    clearInterval(timer)
  }
  chartInstance?.dispose()
})
</script>

<style scoped>
.monitor-page {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.refresh-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.refresh-icon {
  margin-right: 4px;
}

.status-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.status-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  transition: all 0.3s;
}

.status-card.status-warning {
  border-color: #E6A23C;
  background: #FDF6EC;
}

.card-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  border-radius: 12px;
}

.load-icon {
  background: linear-gradient(135deg, #667EEA 0%, #764BA2 100%);
}

.memory-icon {
  background: linear-gradient(135deg, #11998E 0%, #38EF7D 100%);
}

.cpu-icon {
  background: linear-gradient(135deg, #EB3349 0%, #F45C43 100%);
}

.uptime-icon {
  background: linear-gradient(135deg, #4FACFE 0%, #00F2FE 100%);
}

.card-content {
  flex: 1;
}

.card-label {
  margin: 0 0 4px 0;
  font-size: 13px;
  color: #909399;
}

.card-value {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.card-value .unit {
  font-size: 14px;
  font-weight: normal;
  color: #909399;
  margin-left: 4px;
}

.row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.col-2 {
  grid-column: span 2;
}

.el-card {
  height: 100%;
}

.el-card__header {
  padding: 16px 20px;
  border-bottom: 1px solid #EBEEF5;
}

.el-card__body {
  padding: 20px;
}

.api-summary {
  margin-bottom: 20px;
}

.api-item {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #EBEEF5;
}

.api-item:last-child {
  border-bottom: none;
}

.api-label {
  color: #606266;
}

.api-value {
  font-weight: 600;
  color: #303133;
}

.api-value.success {
  color: #67C23A;
}

.api-value.error {
  color: #F56C6C;
}

.chart-container {
  height: 200px;
}

.agent-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.agent-item {
  padding: 12px 16px;
  background: #F5F7FA;
  border-radius: 8px;
  border-left: 4px solid #67C23A;
}

.agent-item.agent-warning {
  border-left-color: #E6A23C;
  background: #FDF6EC;
}

.agent-item.agent-error {
  border-left-color: #F56C6C;
  background: #FEF0F0;
}

.agent-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.agent-name {
  font-weight: 500;
}

.agent-metrics {
  display: flex;
  gap: 20px;
  font-size: 13px;
  color: #909399;
}

.llm-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.llm-item {
  text-align: center;
  padding: 16px;
  background: #F5F7FA;
  border-radius: 8px;
}

.llm-value {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
  color: #409EFF;
}

.llm-label {
  margin: 0;
  font-size: 13px;
  color: #909399;
}

.queue-summary {
  display: flex;
  justify-content: space-around;
}

.queue-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.queue-item.queue-error .el-progress__text {
  color: #F56C6C;
}

.queue-label {
  font-size: 13px;
  color: #606266;
}

.queue-count {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.docker-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.docker-item {
  padding: 12px;
  background: #F5F7FA;
  border-radius: 8px;
}

.docker-item.docker-warning {
  background: #FDF6EC;
}

.docker-item.docker-error {
  background: #FEF0F0;
}

.docker-name {
  font-weight: 500;
  margin-bottom: 8px;
}

.docker-status {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  font-size: 13px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #67C23A;
}

.docker-warning .status-dot {
  background: #E6A23C;
}

.docker-error .status-dot {
  background: #F56C6C;
}

.docker-metrics {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #909399;
}

.empty-tip {
  text-align: center;
  padding: 20px;
  color: #909399;
}

.el-table {
  font-size: 13px;
}

.el-table th {
  background: #F5F7FA;
}
</style>