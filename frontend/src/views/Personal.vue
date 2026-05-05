<template>
  <div class="personal-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">👤 个人中心</span>
          <el-button type="primary" @click="isEditing = true" :icon="Edit">编辑</el-button>
        </div>
      </template>

      <el-row :gutter="24">
        <el-col :span="12">
          <el-card class="info-card">
            <template #header>
              <span class="section-title">📝 基本信息</span>
            </template>
            <el-descriptions :column="1" border>
              <el-descriptions-item label="学生ID">{{ studentProfile.student_id }}</el-descriptions-item>
              <el-descriptions-item label="姓名">{{ studentProfile.name }}</el-descriptions-item>
              <el-descriptions-item label="年级">{{ studentProfile.grade }}</el-descriptions-item>
              <el-descriptions-item label="学习风格">
                <el-tag type="primary" size="small">{{ studentProfile.learning_style }}</el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>

        <el-col :span="12">
          <el-card class="stats-card">
            <template #header>
              <span class="section-title">📊 错误类型统计</span>
            </template>
            <div class="error-stats">
              <div v-for="(count, type) in studentProfile.error_stats" :key="type" class="stat-item">
                <div class="stat-header">
                  <span class="stat-label">{{ type }}</span>
                  <span class="stat-value">{{ count }}次</span>
                </div>
                <el-progress
                  :percentage="Math.min(count / 20 * 100, 100)"
                  :stroke-width="8"
                  :color="getProgressColor(count)"
                />
              </div>
            </div>
          </el-card>
        </el-col>

        <el-col :span="24">
          <el-card class="knowledge-card">
            <template #header>
              <div class="knowledge-header">
                <span class="section-title">📚 薄弱知识点</span>
                <el-button type="primary" size="small" @click="addWeakKnowledge" :icon="Plus">添加</el-button>
              </div>
            </template>
            <el-tag
              v-for="(item, index) in studentProfile.weak_knowledge"
              :key="index"
              class="knowledge-tag"
              closable
              @close="removeWeakKnowledge(index)"
            >
              {{ item }}
            </el-tag>
            <el-empty v-if="studentProfile.weak_knowledge.length === 0" description="暂无薄弱知识点" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>
    </el-card>

    <el-dialog
      v-model="isEditing"
      title="编辑个人信息"
      width="500px"
      @close="cancelEdit"
    >
      <el-form :model="editingProfile" label-width="100px">
        <el-form-item label="姓名">
          <el-input v-model="editingProfile.name" />
        </el-form-item>
        <el-form-item label="年级">
          <el-select v-model="editingProfile.grade" style="width: 100%">
            <el-option label="三年级" value="三年级" />
            <el-option label="四年级" value="四年级" />
            <el-option label="五年级" value="五年级" />
            <el-option label="六年级" value="六年级" />
            <el-option label="初一" value="初一" />
            <el-option label="初二" value="初二" />
            <el-option label="初三" value="初三" />
            <el-option label="高一" value="高一" />
            <el-option label="高二" value="高二" />
            <el-option label="高三" value="高三" />
          </el-select>
        </el-form-item>
        <el-form-item label="学习风格">
          <el-select v-model="editingProfile.learning_style" style="width: 100%">
            <el-option v-for="style in learningStyles" :key="style" :label="style" :value="style" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cancelEdit">取消</el-button>
        <el-button type="primary" @click="saveEdit" :loading="isSaving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Edit, Plus } from '@element-plus/icons-vue'
import { studentApi } from '@/api'

const isEditing = ref(false)
const isSaving = ref(false)
const isLoading = ref(false)

const studentProfile = reactive({
  student_id: 'S001',
  name: '张三',
  grade: '初一',
  learning_style: '视觉型',
  error_stats: {
    '粗心': 15,
    '概念混淆': 8,
    '方法错误': 5,
    '理解偏差': 3
  },
  weak_knowledge: ['一元二次方程求解', '正比例与反比例函数', '几何证明']
})

const editingProfile = reactive({...studentProfile})

const learningStyles = ['视觉型', '听觉型', '读写型', '动觉型', '视觉+听觉型', '视觉+动觉型']

function getProgressColor(count) {
  if (count >= 15) return '#f56c6c'
  if (count >= 10) return '#e6a23c'
  return '#67c23a'
}

async function fetchProfile() {
  isLoading.value = true
  try {
    const data = await studentApi.getProfile(studentProfile.student_id)
    Object.assign(studentProfile, data)
    Object.assign(editingProfile, data)
  } catch (e) {
    console.error('获取学生信息失败:', e)
  } finally {
    isLoading.value = false
  }
}

function cancelEdit() {
  Object.assign(editingProfile, studentProfile)
  isEditing.value = false
}

async function saveEdit() {
  isSaving.value = true
  try {
    const data = await studentApi.updateProfile(studentProfile.student_id, editingProfile)
    if (data.status === 'success') {
      Object.assign(studentProfile, editingProfile)
      isEditing.value = false
      ElMessage.success('修改成功')
    } else {
      ElMessage.error('修改失败，请重试')
    }
  } catch (e) {
    ElMessage.error('修改失败，请重试')
  } finally {
    isSaving.value = false
  }
}

function addWeakKnowledge() {
  const newKnowledge = prompt('请输入新的薄弱知识点：')
  if (newKnowledge && newKnowledge.trim()) {
    studentProfile.weak_knowledge.push(newKnowledge.trim())
    ElMessage.success('已添加薄弱知识点')
  }
}

function removeWeakKnowledge(index) {
  studentProfile.weak_knowledge.splice(index, 1)
  ElMessage.success('已删除薄弱知识点')
}

onMounted(() => {
  fetchProfile()
})
</script>

<style scoped>
.personal-page {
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

.info-card,
.stats-card,
.knowledge-card {
  margin-bottom: 24px;
}

.section-title {
  font-weight: bold;
  font-size: 15px;
}

.error-stats {
  padding: 10px 0;
}

.stat-item {
  margin-bottom: 18px;
}

.stat-item:last-child {
  margin-bottom: 0;
}

.stat-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 13px;
}

.stat-label {
  color: #606266;
}

.stat-value {
  font-weight: bold;
  color: #303133;
}

.knowledge-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.knowledge-tag {
  margin-right: 10px;
  margin-bottom: 10px;
  font-size: 13px;
}
</style>
