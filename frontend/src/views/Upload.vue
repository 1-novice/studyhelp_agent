<template>
  <div class="upload-page">
    <el-card>
      <template #header>
        <span class="title">📤 作业上传</span>
      </template>

      <el-upload
        drag
        action="#"
        :auto-upload="false"
        :on-change="handleFileChange"
        :limit="1"
        accept=".pdf,.png,.jpg,.jpeg,.txt"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">
          拖拽文件到此处或 <em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            支持 PDF、JPG、PNG、TXT 格式，最大 100MB
          </div>
        </template>
      </el-upload>

      <el-form :model="form" label-width="100px" style="margin-top: 30px">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="学生ID">
              <el-input v-model="form.studentId" placeholder="请输入学生ID" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="学科">
              <el-select v-model="form.subject" placeholder="请选择学科" style="width: 100%">
                <el-option label="数学" value="数学" />
                <el-option label="语文" value="语文" />
                <el-option label="英语" value="英语" />
                <el-option label="物理" value="物理" />
                <el-option label="化学" value="化学" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="年级">
              <el-select v-model="form.grade" placeholder="请选择年级" style="width: 100%">
                <el-option label="三年级" value="三年级" />
                <el-option label="四年级" value="四年级" />
                <el-option label="五年级" value="五年级" />
                <el-option label="六年级" value="六年级" />
                <el-option label="初一" value="初一" />
                <el-option label="初二" value="初二" />
                <el-option label="初三" value="初三" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <div class="action-bar">
        <el-button type="primary" size="large" @click="handleSubmit" :loading="isUploading">
          开始批改
        </el-button>
      </div>

      <el-card v-if="currentJob" class="job-status-card">
        <template #header>
          <div class="job-status-header">
            <span>处理进度</span>
            <el-tag :type="getStatusType(currentJob.status)">
              {{ getStatusText(currentJob.status) }}
            </el-tag>
          </div>
        </template>
        <el-steps :active="stepIndex" finish-status="success">
          <el-step title="上传" />
          <el-step title="解析中" />
          <el-step title="评价中" />
          <el-step title="生成反馈" />
          <el-step title="完成" />
        </el-steps>
        <div class="job-actions" v-if="currentJob.status === 'completed'">
          <el-button type="primary" @click="viewResult">查看结果</el-button>
        </div>
      </el-card>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { jobApi } from '@/api'
import { getStatusType, getStatusText } from '@/utils'

const router = useRouter()

const form = reactive({
  studentId: 'S001',
  subject: '数学',
  grade: '初一'
})

const selectedFile = ref(null)
const isUploading = ref(false)
const currentJob = ref(null)

const stepIndex = computed(() => {
  if (!currentJob.value) return 0
  const stepMap = {
    pending: 0,
    parsing: 1,
    evaluating: 2,
    generating: 3,
    completed: 4
  }
  return stepMap[currentJob.value.status] || 0
})

function handleFileChange(file) {
  selectedFile.value = file.raw
}

async function handleSubmit() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }

  if (!form.subject) {
    ElMessage.warning('请选择学科')
    return
  }

  isUploading.value = true

  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    formData.append('student_id', form.studentId)
    formData.append('subject', form.subject)
    formData.append('grade', form.grade)

    const data = await jobApi.submit(formData)
    currentJob.value = {
      jobId: data.job_id,
      status: 'pending'
    }

    ElMessage.success('上传成功，开始处理')
    
    await jobApi.process(data.job_id)
    
    currentJob.value.status = 'parsing'
    await new Promise(resolve => setTimeout(resolve, 1500))
    
    currentJob.value.status = 'evaluating'
    await new Promise(resolve => setTimeout(resolve, 1500))
    
    currentJob.value.status = 'generating'
    await new Promise(resolve => setTimeout(resolve, 1500))
    
    currentJob.value.status = 'completed'
    
    ElMessage.success('处理完成')
  } catch (e) {
    ElMessage.error('上传失败，请重试')
  } finally {
    isUploading.value = false
  }
}

function viewResult() {
  router.push({ name: 'Result', query: { jobId: currentJob.value.jobId } })
}
</script>

<style scoped>
.upload-page {
  padding: 0;
}

.title {
  font-size: 18px;
  font-weight: bold;
}

.action-bar {
  margin-top: 30px;
  text-align: center;
}

.job-status-card {
  margin-top: 30px;
}

.job-status-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.job-actions {
  margin-top: 20px;
  text-align: center;
}
</style>
