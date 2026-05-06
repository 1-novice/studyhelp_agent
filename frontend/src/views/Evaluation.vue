<template>
  <div class="evaluation-page">
    <div class="page-header">
      <h2>系统评测面板</h2>
      <div class="time-range">
        <el-select v-model="selectedRange" placeholder="选择时间范围">
          <el-option label="今日" value="today" />
          <el-option label="本周" value="week" />
          <el-option label="本月" value="month" />
          <el-option label="全部" value="all" />
        </el-select>
      </div>
    </div>

    <div class="eval-cards">
      <el-card class="eval-card">
        <div class="eval-icon">📝</div>
        <div class="eval-content">
          <p class="eval-value">{{ evaluationMetrics.totalJobs }}</p>
          <p class="eval-label">总批改作业数</p>
        </div>
      </el-card>
      <el-card class="eval-card">
        <div class="eval-icon">✅</div>
        <div class="eval-content">
          <p class="eval-value">{{ evaluationMetrics.accuracy }}<span class="unit">%</span></p>
          <p class="eval-label">批改准确率</p>
        </div>
      </el-card>
      <el-card class="eval-card">
        <div class="eval-icon">🔍</div>
        <div class="eval-content">
          <p class="eval-value">{{ evaluationMetrics.errorDetectionRate }}<span class="unit">%</span></p>
          <p class="eval-label">错误识别率</p>
        </div>
      </el-card>
      <el-card class="eval-card">
        <div class="eval-icon">🎯</div>
        <div class="eval-content">
          <p class="eval-value">{{ evaluationMetrics.knowledgeMatchRate }}<span class="unit">%</span></p>
          <p class="eval-label">知识点匹配率</p>
        </div>
      </el-card>
    </div>

    <div class="row">
      <div class="col-1">
        <el-card title="系统性能雷达图">
          <div ref="radarChart" class="chart-container"></div>
        </el-card>
      </div>
      <div class="col-1">
        <el-card title="每日批改趋势">
          <div ref="trendChart" class="chart-container"></div>
        </el-card>
      </div>
    </div>

    <div class="row">
      <div class="col-2">
        <el-card title="智能体执行评测">
          <el-table :data="agentEvaluation" border>
            <el-table-column prop="name" label="智能体名称" />
            <el-table-column prop="avgTime" label="平均耗时(秒)">
              <template #default="scope">
                <el-tag :type="getAvgTimeTag(scope.row.avgTime)">{{ scope.row.avgTime }}s</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="successRate" label="执行成功率">
              <template #default="scope">
                <el-progress :percentage="parseFloat(scope.row.successRate)" :show-text="false" />
                <span class="progress-text">{{ scope.row.successRate }}%</span>
              </template>
            </el-table-column>
            <el-table-column prop="timeoutCount" label="超时次数">
              <template #default="scope">
                <el-tag :type="scope.row.timeoutCount > 5 ? 'danger' : scope.row.timeoutCount > 0 ? 'warning' : 'success'">
                  {{ scope.row.timeoutCount }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </div>
    </div>

    <div class="row">
      <div class="col-1">
        <el-card title="智能体平均耗时对比">
          <div ref="agentBarChart" class="chart-container"></div>
        </el-card>
      </div>
      <div class="col-1">
        <el-card title="系统性能指标">
          <div class="performance-grid">
            <div class="performance-item">
              <div class="performance-header">
                <span class="performance-icon">⏱️</span>
                <span class="performance-label">平均处理时长</span>
              </div>
              <p class="performance-value">{{ performanceEvaluation.avgProcessingTime }}<span class="unit">秒</span></p>
              <el-progress :percentage="getProcessingTimePercentage()" color="#67C23A" />
            </div>
            <div class="performance-item">
              <div class="performance-header">
                <span class="performance-icon">⚡</span>
                <span class="performance-label">接口响应速度</span>
              </div>
              <p class="performance-value">{{ performanceEvaluation.apiResponseSpeed }}<span class="unit">ms</span></p>
              <el-progress :percentage="getResponseSpeedPercentage()" color="#409EFF" />
            </div>
            <div class="performance-item">
              <div class="performance-header">
                <span class="performance-icon">🔌</span>
                <span class="performance-label">插件加载成功率</span>
              </div>
              <p class="performance-value">{{ performanceEvaluation.pluginLoadSuccessRate }}<span class="unit">%</span></p>
              <el-progress :percentage="parseFloat(performanceEvaluation.pluginLoadSuccessRate)" color="#909399" />
            </div>
            <div class="performance-item">
              <div class="performance-header">
                <span class="performance-icon">💾</span>
                <span class="performance-label">内存使用率</span>
              </div>
              <p class="performance-value">{{ performanceEvaluation.memoryUsage }}<span class="unit">%</span></p>
              <el-progress :percentage="parseFloat(performanceEvaluation.memoryUsage)" :color="getMemoryColor()" />
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import { 
  getEvaluationMetrics, 
  getAgentEvaluation, 
  getPerformanceEvaluation 
} from '@/api/monitor'

const selectedRange = ref('week')

const evaluationMetrics = ref({
  totalJobs: 0,
  accuracy: '0',
  errorDetectionRate: '0',
  knowledgeMatchRate: '0',
  dailyTrend: []
})

const agentEvaluation = ref([])

const performanceEvaluation = ref({
  avgProcessingTime: 0,
  apiResponseSpeed: 0,
  pluginLoadSuccessRate: '0',
  memoryUsage: '0',
  cpuUsage: '0',
  radarData: {
    indicators: [],
    values: []
  }
})

const radarChart = ref(null)
const trendChart = ref(null)
const agentBarChart = ref(null)

let radarInstance = null
let trendInstance = null
let barInstance = null

function getAvgTimeTag(time) {
  if (time > 40) return 'danger'
  if (time > 25) return 'warning'
  return 'success'
}

function getProcessingTimePercentage() {
  return Math.min(Math.round((1 - (performanceEvaluation.value.avgProcessingTime / 180)) * 100), 100)
}

function getResponseSpeedPercentage() {
  return Math.max(Math.round((1 - (performanceEvaluation.value.apiResponseSpeed / 500)) * 100), 0)
}

function getMemoryColor() {
  const usage = parseFloat(performanceEvaluation.value.memoryUsage)
  if (usage > 80) return '#F56C6C'
  if (usage > 60) return '#E6A23C'
  return '#67C23A'
}

async function loadData() {
  try {
    const [metrics, agents, performance] = await Promise.all([
      getEvaluationMetrics(),
      getAgentEvaluation(),
      getPerformanceEvaluation()
    ])
    evaluationMetrics.value = metrics?.data || {
      totalJobs: 0,
      accuracy: '0',
      errorDetectionRate: '0',
      knowledgeMatchRate: '0',
      dailyTrend: []
    }
    agentEvaluation.value = agents?.data || []
    performanceEvaluation.value = performance?.data || {
      avgProcessingTime: 0,
      apiResponseSpeed: 0,
      pluginLoadSuccessRate: '0',
      memoryUsage: '0',
      cpuUsage: '0',
      radarData: {
        indicators: [],
        values: []
      }
    }
    updateCharts()
  } catch (error) {
    console.error('Failed to load evaluation data:', error)
  }
}

function updateCharts() {
  updateRadarChart()
  updateTrendChart()
  updateBarChart()
}

function updateRadarChart() {
  if (!radarInstance) return
  const radarData = performanceEvaluation.value.radarData || { indicators: [], values: [] }
  const indicators = radarData.indicators || []
  const values = radarData.values || []
  
  if (indicators.length === 0 || values.length === 0) {
    // 如果没有数据，显示空图表
    radarInstance.setOption({
      radar: {
        indicator: [
          { name: '批改准确率', max: 100 },
          { name: '响应速度', max: 100 },
          { name: '资源利用率', max: 100 },
          { name: '稳定性', max: 100 },
          { name: '扩展性', max: 100 }
        ],
        shape: 'polygon',
        splitNumber: 5,
        axisName: {
          color: '#606266',
          fontSize: 12
        }
      },
      series: []
    })
    return
  }
  
  radarInstance.setOption({
    radar: {
      indicator: indicators,
      shape: 'polygon',
      splitNumber: 5,
      axisName: {
        color: '#606266',
        fontSize: 12
      },
      splitLine: {
        lineStyle: {
          color: ['#EBEEF5', '#D9D9D9', '#C0C4CC', '#A0A4AD', '#83878F'].reverse()
        }
      },
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(64, 158, 255, 0.05)', 'rgba(64, 158, 255, 0.1)']
        }
      },
      axisLine: {
        lineStyle: {
          color: '#EBEEF5'
        }
      }
    },
    series: [{
      type: 'radar',
      data: [{
        value: values.map(v => parseFloat(v)),
        name: '系统评分',
        symbol: 'circle',
        symbolSize: 6,
        lineStyle: {
          color: '#409EFF',
          width: 2
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.4)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        },
        itemStyle: {
          color: '#409EFF'
        }
      }]
    }]
  })
}

function updateTrendChart() {
  if (!trendInstance) return
  let trend = evaluationMetrics.value.dailyTrend || []
  
  if (!Array.isArray(trend) || trend.length === 0) {
    // 如果没有数据，显示空图表
    trendInstance.setOption({
      tooltip: {
        trigger: 'axis'
      },
      legend: {
        data: ['批改数量', '准确率']
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: []
      },
      yAxis: [
        {
          type: 'value',
          name: '批改数量'
        },
        {
          type: 'value',
          name: '准确率(%)',
          min: 0,
          max: 100
        }
      ],
      series: [
        {
          name: '批改数量',
          type: 'bar',
          data: [],
          itemStyle: {
            color: '#67C23A'
          }
        },
        {
          name: '准确率',
          type: 'line',
          yAxisIndex: 1,
          data: [],
          smooth: true,
          lineStyle: {
            color: '#409EFF'
          },
          itemStyle: {
            color: '#409EFF'
          }
        }
      ]
    })
    return
  }
  
  trendInstance.setOption({
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: ['批改数量', '准确率']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: trend.map(t => t.date)
    },
    yAxis: [
      {
        type: 'value',
        name: '批改数量'
      },
      {
        type: 'value',
        name: '准确率(%)',
        min: 0,
        max: 100
      }
    ],
    series: [
      {
        name: '批改数量',
        type: 'bar',
        data: trend.map(t => t.count),
        itemStyle: {
          color: '#67C23A'
        }
      },
      {
        name: '准确率',
        type: 'line',
        yAxisIndex: 1,
        data: trend.map(t => parseFloat(t.accuracy)),
        smooth: true,
        lineStyle: {
          color: '#409EFF'
        },
        itemStyle: {
          color: '#409EFF'
        }
      }
    ]
  })
}

function updateBarChart() {
  if (!barInstance) return
  let agents = agentEvaluation.value || []
  
  if (!Array.isArray(agents) || agents.length === 0) {
    // 如果没有数据，显示空图表
    barInstance.setOption({
      tooltip: {
        trigger: 'axis',
        axisPointer: {
          type: 'shadow'
        }
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: [],
        axisLabel: {
          interval: 0,
          rotate: 30
        }
      },
      yAxis: {
        type: 'value',
        name: '平均耗时(秒)'
      },
      series: [{
        type: 'bar',
        data: [],
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#83bff6' },
            { offset: 0.5, color: '#188df0' },
            { offset: 1, color: '#188df0' }
          ]),
          borderRadius: [4, 4, 0, 0]
        }
      }]
    })
    return
  }
  
  barInstance.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: agents.map(a => a.name),
      axisLabel: {
        interval: 0,
        rotate: 30
      }
    },
    yAxis: {
      type: 'value',
      name: '平均耗时(秒)'
    },
    series: [{
      type: 'bar',
      data: agents.map(a => a.avgTime),
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#83bff6' },
          { offset: 0.5, color: '#188df0' },
          { offset: 1, color: '#188df0' }
        ]),
        borderRadius: [4, 4, 0, 0]
      }
    }]
  })
}

function initCharts() {
  if (radarChart.value) {
    radarInstance = echarts.init(radarChart.value)
  }
  if (trendChart.value) {
    trendInstance = echarts.init(trendChart.value)
  }
  if (agentBarChart.value) {
    barInstance = echarts.init(agentBarChart.value)
  }
  updateCharts()
}

watch(selectedRange, () => {
  loadData()
})

onMounted(() => {
  loadData()
  initCharts()
  
  window.addEventListener('resize', () => {
    radarInstance?.resize()
    trendInstance?.resize()
    barInstance?.resize()
  })
})

onUnmounted(() => {
  radarInstance?.dispose()
  trendInstance?.dispose()
  barInstance?.dispose()
})
</script>

<style scoped>
.evaluation-page {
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

.time-range .el-select {
  width: 120px;
}

.eval-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.eval-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, #667EEA 0%, #764BA2 100%);
}

.eval-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 12px;
}

.eval-content {
  flex: 1;
}

.eval-value {
  margin: 0 0 4px 0;
  font-size: 28px;
  font-weight: 600;
  color: #fff;
}

.eval-value .unit {
  font-size: 14px;
  font-weight: normal;
  margin-left: 4px;
}

.eval-label {
  margin: 0;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.8);
}

.row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.col-1 {
  grid-column: span 1;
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

.chart-container {
  height: 280px;
}

.el-table {
  font-size: 13px;
}

.el-table th {
  background: #F5F7FA;
}

.progress-text {
  margin-left: 12px;
  font-size: 13px;
  color: #606266;
}

.performance-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.performance-item {
  padding: 16px;
  background: #F5F7FA;
  border-radius: 8px;
}

.performance-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.performance-icon {
  font-size: 18px;
}

.performance-label {
  font-size: 13px;
  color: #606266;
}

.performance-value {
  margin: 0 0 12px 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.performance-value .unit {
  font-size: 14px;
  font-weight: normal;
  color: #909399;
  margin-left: 4px;
}
</style>