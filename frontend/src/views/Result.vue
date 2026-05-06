<template>
  <div class="result-page">
    <el-page-header @back="goBack" content="批改结果">
      <template #extra>
        <el-button type="primary" @click="exportResult" :icon="Download">导出</el-button>
      </template>
    </el-page-header>

    <el-card style="margin-top: 20px">
      <el-descriptions :column="3" border>
        <el-descriptions-item label="作业ID">{{ jobInfo.job_id }}</el-descriptions-item>
        <el-descriptions-item label="学生">{{ jobInfo.student_id }}</el-descriptions-item>
        <el-descriptions-item label="学科">{{ jobInfo.subject }}</el-descriptions-item>
        <el-descriptions-item label="总得分">
          <span class="score-highlight">{{ jobInfo.total_score || '-' }} / {{ jobInfo.max_total_score || 100 }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(jobInfo.status)">{{ getStatusText(jobInfo.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="日期">{{ formatDateTime(jobInfo.created_at) }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <span class="section-title">📝 批改详情</span>
      </template>
      
      <div v-if="evaluation.total_score !== undefined" class="evaluation-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="得分">{{ evaluation.total_score }} / {{ evaluation.max_score }}</el-descriptions-item>
          <el-descriptions-item label="置信度">{{ (evaluation.confidence * 100).toFixed(0) }}%</el-descriptions-item>
          <el-descriptions-item label="评价时间">{{ evaluation.evaluation_time }}秒</el-descriptions-item>
          <el-descriptions-item label="错误分析">{{ evaluation.error_analysis || '暂无' }}</el-descriptions-item>
        </el-descriptions>
        
        <div v-if="evaluation.knowledge_gaps && evaluation.knowledge_gaps.length > 0" style="margin-top: 20px">
          <h4>薄弱知识点</h4>
          <el-tag
            v-for="(item, index) in evaluation.knowledge_gaps"
            :key="index"
            class="knowledge-tag"
          >
            {{ item }}
          </el-tag>
        </div>
        
        <div v-if="evaluation.suggestions && evaluation.suggestions.length > 0" style="margin-top: 20px">
          <h4>改进建议</h4>
          <ul>
            <li v-for="(item, index) in evaluation.suggestions" :key="index">{{ item }}</li>
          </ul>
        </div>
      </div>
      <el-empty v-else description="暂无批改详情" />
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <span class="section-title">💡 个性化反馈</span>
      </template>
      
      <div v-if="feedback.overall_comment" class="feedback-content">
        <div class="feedback-comment">
          <p>{{ feedback.overall_comment }}</p>
        </div>
        <div v-if="feedback.summary" class="feedback-summary">
          <h4>总结</h4>
          <p>{{ feedback.summary }}</p>
        </div>
        
        <div v-if="feedback.improvement_suggestions && feedback.improvement_suggestions.length > 0" style="margin-top: 20px">
          <h4>改进建议</h4>
          <ul>
            <li v-for="(item, index) in feedback.improvement_suggestions" :key="index">{{ item }}</li>
          </ul>
        </div>
        
        <div v-if="feedback.practice_recommendations && feedback.practice_recommendations.length > 0" style="margin-top: 20px">
          <h4>练习建议</h4>
          <ul>
            <li v-for="(item, index) in feedback.practice_recommendations" :key="index">{{ item }}</li>
          </ul>
        </div>
      </div>
      <el-empty v-else description="暂无个性化反馈" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import { getStatusType, getStatusText, formatDateTime } from '@/utils'
import { jobApi } from '@/api'

const router = useRouter()
const route = useRoute()

const isLoading = ref(false)

const jobInfo = reactive({
  job_id: '',
  student_id: '',
  subject: '',
  status: 'pending',
  total_score: null,
  max_total_score: 100,
  created_at: ''
})

const evaluation = reactive({
  total_score: undefined,
  max_score: 100,
  error_analysis: '',
  knowledge_gaps: [],
  suggestions: [],
  evaluation_time: 0,
  confidence: 0
})

const feedback = reactive({
  overall_comment: '',
  summary: '',
  question_feedback: {},
  improvement_suggestions: [],
  practice_recommendations: []
})

async function fetchJobDetail() {
  if (!route.query.jobId) return
  
  isLoading.value = true
  try {
    const data = await jobApi.getDetail(route.query.jobId)
    Object.assign(jobInfo, data)
  } catch (e) {
    console.error('获取作业详情失败:', e)
    jobInfo.job_id = route.query.jobId
  } finally {
    isLoading.value = false
  }
}

async function fetchJobResult() {
  if (!route.query.jobId) return
  
  isLoading.value = true
  try {
    const data = await jobApi.getResult(route.query.jobId)
    if (data.evaluation) {
      Object.assign(evaluation, data.evaluation)
    }
    if (data.feedback) {
      Object.assign(feedback, data.feedback)
    }
  } catch (e) {
    console.error('获取批改结果失败:', e)
  } finally {
    isLoading.value = false
  }
}

function goBack() {
  router.back()
}

function exportResult() {
  ElMessage.info('导出功能开发中')
}

onMounted(() => {
  fetchJobDetail()
  fetchJobResult()
})
</script>

<style scoped>
.result-page {
  padding: 0;
}

.section-title {
  font-weight: bold;
  font-size: 15px;
}

.score-highlight {
  font-size: 18px;
  font-weight: bold;
  color: #409eff;
}

.evaluation-content,
.feedback-content {
  padding: 10px;
}

.evaluation-content h4,
.feedback-content h4 {
  font-size: 14px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 12px;
}

.feedback-comment {
  background-color: #f5f7fa;
  padding: 15px;
  border-radius: 8px;
  margin-bottom: 15px;
}

.feedback-comment p {
  margin: 0;
  color: #606266;
  line-height: 1.6;
}

.feedback-summary {
  margin-bottom: 15px;
}

.feedback-summary p {
  color: #606266;
  line-height: 1.6;
}

.knowledge-tag {
  margin-right: 10px;
  margin-bottom: 8px;
}

ul {
  padding-left: 20px;
  margin: 0;
}

ul li {
  color: #606266;
  margin-bottom: 6px;
  line-height: 1.5;
}
</style>
