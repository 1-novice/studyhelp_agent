<template>
  <div class="status-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">⚡ 处理监控</span>
          <el-button type="primary" @click="loadJobs" :icon="Refresh">刷新</el-button>
        </div>
      </template>

      <el-table
        :data="jobs"
        style="width: 100%"
        border
        stripe
      >
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="job_id" label="作业ID" width="180" />
        <el-table-column prop="student_id" label="学生" width="100" />
        <el-table-column prop="subject" label="学科" width="100" />
        <el-table-column label="得分" width="120">
          <template #default="{ row }">
            <span v-if="row.total_score != null" class="score-text">
              {{ row.total_score }} / {{ row.max_total_score || 100 }}
            </span>
            <span v-else class="text-gray">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="日期" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="viewDetail(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="jobs.length === 0" description="暂无作业记录" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Refresh } from '@element-plus/icons-vue'
import { jobApi } from '@/api'
import { formatDateTime, getStatusType, getStatusText } from '@/utils'

const router = useRouter()

const jobs = ref([])

const mockJobs = [
  {
    job_id: 'JOB-20240501-001',
    student_id: 'S001',
    subject: '数学',
    status: 'completed',
    total_score: 85,
    max_total_score: 100,
    created_at: '2024-05-01 14:30:00'
  },
  {
    job_id: 'JOB-20240502-002',
    student_id: 'S001',
    subject: '语文',
    status: 'evaluating',
    total_score: null,
    max_total_score: 100,
    created_at: '2024-05-02 10:15:00'
  }
]

async function loadJobs() {
  try {
    const data = await jobApi.getList()
    jobs.value = data.jobs?.length > 0 ? data.jobs : mockJobs
  } catch (e) {
    jobs.value = mockJobs
  }
}

function viewDetail(job) {
  router.push({ name: 'Result', query: { jobId: job.job_id } })
}

onMounted(() => {
  loadJobs()
})
</script>

<style scoped>
.status-page {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header .title {
  font-size: 18px;
  font-weight: bold;
}

.score-text {
  font-weight: bold;
  color: #409eff;
}

.text-gray {
  color: #909399;
}
</style>
