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
      
      <el-empty description="批改结果展示" />
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <span class="section-title">💡 个性化反馈</span>
      </template>
      
      <el-empty description="个性化反馈内容" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import { getStatusType, getStatusText, formatDateTime } from '@/utils'

const router = useRouter()
const route = useRoute()

const jobInfo = reactive({
  job_id: '',
  student_id: 'S001',
  subject: '数学',
  status: 'completed',
  total_score: 85,
  max_total_score: 100,
  created_at: '2024-05-01 14:30:00'
})

function goBack() {
  router.back()
}

function exportResult() {
  ElMessage.info('导出功能开发中')
}

onMounted(() => {
  if (route.query.jobId) {
    jobInfo.job_id = route.query.jobId
  }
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
</style>
