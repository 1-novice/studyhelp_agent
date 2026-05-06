<template>
  <div class="history-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">📋 历史记录</span>
          <div class="header-actions">
            <el-button
              type="danger"
              @click="batchDeleteJobs"
              :disabled="selectedJobs.length === 0"
              :icon="Delete"
            >
              批量删除 ({{ selectedJobs.length }})
            </el-button>
            <el-button type="primary" @click="loadJobs" :icon="Refresh">刷新</el-button>
          </div>
        </div>
      </template>

      <div class="filter-bar">
        <el-form :inline="true" :model="filters">
          <el-form-item label="学科">
            <el-select v-model="filters.subject" placeholder="全部" clearable @change="loadJobs">
              <el-option label="全部" value="" />
              <el-option label="数学" value="数学" />
              <el-option label="语文" value="语文" />
              <el-option label="英语" value="英语" />
            </el-select>
          </el-form-item>
          <el-form-item label="时间">
            <el-select v-model="filters.timeRange" placeholder="全部" clearable @change="loadJobs">
              <el-option label="全部时间" value="" />
              <el-option label="最近7天" value="7" />
              <el-option label="最近30天" value="30" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button
              type="success"
              @click="exportSelected"
              :disabled="selectedJobs.length === 0"
              :icon="Download"
            >
              批量导出 ({{ selectedJobs.length }})
            </el-button>
          </el-form-item>
        </el-form>
      </div>

      <el-table
        :data="filteredJobs"
        style="width: 100%"
        @selection-change="handleSelectionChange"
        border
        stripe
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="status" label="状态" width="80">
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
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="viewDetail(row)">查看</el-button>
            <el-button type="success" size="small" link @click="exportJob(row.job_id)">导出</el-button>
            <el-button type="danger" size="small" link @click="showDeleteConfirm(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-bar">
        <el-pagination
          v-model:current-page="pagination.currentPage"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadJobs"
          @current-change="loadJobs"
        />
      </div>

      <el-empty v-if="filteredJobs.length === 0" description="暂无记录" />
    </el-card>

    <el-dialog :title="deleteDialogTitle" v-model="showDeleteDialog" width="400px">
      <div v-if="deleteType === 'single'">
        <p>确定要删除作业 <span class="text-danger font-weight-bold">{{ deleteTarget.job_id }}</span> 吗？</p>
        <p class="text-gray mt-2">删除后将无法恢复，相关的评估和反馈数据也会被删除。</p>
      </div>
      <div v-else>
        <p>确定要删除选中的 <span class="text-danger font-weight-bold">{{ selectedJobs.length }}</span> 条记录吗？</p>
        <p class="text-gray mt-2">删除后将无法恢复，相关的评估和反馈数据也会被删除。</p>
      </div>
      <template #footer>
        <el-button @click="showDeleteDialog = false">取消</el-button>
        <el-button type="danger" @click="confirmDelete" :loading="deleting">确定删除</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Download, Delete } from '@element-plus/icons-vue'
import { jobApi } from '@/api'
import { formatDateTime, getStatusType, getStatusText, exportToExcel } from '@/utils'

const router = useRouter()

const jobs = ref([])
const selectedJobs = ref([])
const showDeleteDialog = ref(false)
const deleteType = ref('single')
const deleteTarget = ref(null)
const deleting = ref(false)

const filters = reactive({
  subject: '',
  timeRange: ''
})

const pagination = reactive({
  currentPage: 1,
  pageSize: 10,
  total: 0
})

const deleteDialogTitle = computed(() => {
  return deleteType.value === 'single' ? '删除作业' : '批量删除'
})

const filteredJobs = computed(() => {
  let result = jobs.value

  if (filters.subject) {
    result = result.filter(item => item.subject === filters.subject)
  }

  if (filters.timeRange) {
    const days = parseInt(filters.timeRange)
    const cutoff = new Date()
    cutoff.setDate(cutoff.getDate() - days)
    result = result.filter(item => {
      const itemDate = new Date(item.created_at)
      return itemDate >= cutoff
    })
  }

  return result
})

async function loadJobs() {
  try {
    const data = await jobApi.getList()
    jobs.value = data.jobs || []
    pagination.total = jobs.value.length
  } catch (e) {
    console.error('加载作业记录失败:', e)
  }
}

function handleSelectionChange(selection) {
  selectedJobs.value = selection
}

function viewDetail(job) {
  router.push({ name: 'Result', query: { jobId: job.job_id } })
}

async function exportJob(jobId) {
  try {
    await jobApi.export([jobId])
    ElMessage.success('导出成功')
  } catch (e) {
    ElMessage.info('导出功能开发中')
  }
}

async function exportSelected() {
  if (selectedJobs.value.length === 0) {
    ElMessage.warning('请先选择要导出的作业')
    return
  }

  try {
    const jobIds = selectedJobs.value.map(item => item.job_id)
    const exportData = selectedJobs.value.map(item => ({
      '作业ID': item.job_id,
      '学生': item.student_id,
      '学科': item.subject,
      '状态': getStatusText(item.status),
      '得分': item.total_score != null ? `${item.total_score}/${item.max_total_score || 100}` : '-',
      '日期': formatDateTime(item.created_at)
    }))
    
    exportToExcel(exportData, `作业记录_${new Date().toLocaleDateString()}`)
    ElMessage.success('导出成功')
  } catch (e) {
    ElMessage.error('导出失败')
  }
}

function showDeleteConfirm(row) {
  deleteType.value = 'single'
  deleteTarget.value = row
  showDeleteDialog.value = true
}

function batchDeleteJobs() {
  if (selectedJobs.value.length === 0) {
    ElMessage.warning('请先选择要删除的作业')
    return
  }
  deleteType.value = 'batch'
  deleteTarget.value = null
  showDeleteDialog.value = true
}

async function confirmDelete() {
  deleting.value = true
  try {
    if (deleteType.value === 'single') {
      await jobApi.delete(deleteTarget.value.job_id)
      jobs.value = jobs.value.filter(item => item.job_id !== deleteTarget.value.job_id)
      ElMessage.success('删除成功')
    } else {
      const jobIds = selectedJobs.value.map(item => item.job_id)
      await jobApi.batchDelete(jobIds)
      jobs.value = jobs.value.filter(item => !jobIds.includes(item.job_id))
      selectedJobs.value = []
      ElMessage.success(`成功删除 ${jobIds.length} 条记录`)
    }
    pagination.total = jobs.value.length
  } catch (e) {
    console.error('删除失败:', e)
    ElMessage.error('删除失败')
  } finally {
    deleting.value = false
    showDeleteDialog.value = false
  }
}

onMounted(() => {
  loadJobs()
})
</script>

<style scoped>
.history-page {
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

.header-actions {
  display: flex;
  gap: 10px;
}

.filter-bar {
  margin-bottom: 20px;
}

.score-text {
  font-weight: bold;
  color: #409eff;
}

.text-gray {
  color: #909399;
}

.text-danger {
  color: #f56c6c;
}

.font-weight-bold {
  font-weight: bold;
}

.mt-2 {
  margin-top: 16px;
}

.pagination-bar {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>