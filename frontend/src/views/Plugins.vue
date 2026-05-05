<template>
  <div class="plugins-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">🧩 插件管理</span>
          <el-button type="primary" @click="loadPlugins" :icon="Refresh">刷新</el-button>
        </div>
      </template>

      <el-row :gutter="20">
        <el-col :span="8" v-for="plugin in displayPlugins" :key="plugin.subject">
          <el-card class="plugin-card" shadow="hover">
            <div class="plugin-content">
              <div class="plugin-header">
                <span class="plugin-icon">{{ getSubjectIcon(plugin.subject) }}</span>
                <div class="plugin-info">
                  <h3>{{ plugin.name }}</h3>
                  <p class="subject">{{ plugin.subject }}</p>
                </div>
                <el-tag :type="getStatusType(plugin.status)" size="small">
                  {{ getStatusText(plugin.status) }}
                </el-tag>
              </div>

              <el-divider />

              <div class="plugin-details">
                <div class="detail-item">
                  <span class="label">版本：</span>
                  <span class="value">{{ plugin.version }}</span>
                </div>
                <div class="detail-item">
                  <span class="label">支持年级：</span>
                  <span class="value">{{ plugin.supported_grades?.join(', ') || '-' }}</span>
                </div>
              </div>

              <div v-if="loadingSubject === plugin.subject" class="update-progress">
                <el-progress :percentage="updateProgress" :stroke-width="8" />
                <p class="progress-text">处理中... {{ Math.round(updateProgress) }}%</p>
              </div>

              <div class="plugin-actions">
                <el-button
                  :type="plugin.status === 'loaded' ? 'danger' : 'primary'"
                  @click="togglePlugin(plugin)"
                  :loading="loadingSubject === plugin.subject"
                  size="small"
                >
                  {{ plugin.status === 'loaded' ? '卸载' : '加载' }}
                </el-button>
                <el-button
                  type="success"
                  @click="updatePlugin(plugin)"
                  :loading="loadingSubject === plugin.subject"
                  size="small"
                >
                  更新
                </el-button>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-empty v-if="displayPlugins.length === 0" description="暂无插件" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { pluginApi } from '@/api'
import { getSubjectIcon } from '@/utils'

const plugins = ref([])
const loadingSubject = ref(null)
const updateProgress = ref(0)

const mockPlugins = ref([
  { name: '数学学科插件', subject: '数学', version: '1.0', supported_grades: ['7-9年级', '高一-高三'], status: 'loaded' },
  { name: '语文学科插件', subject: '语文', version: '1.0', supported_grades: ['3-9年级'], status: 'loaded' },
  { name: '英语学科插件', subject: '英语', version: '1.1', supported_grades: ['3-9年级'], status: 'loaded' }
])

const displayPlugins = computed(() => {
  return plugins.value.length > 0 ? plugins.value : mockPlugins.value
})

function getStatusType(status) {
  const typeMap = {
    loaded: 'success',
    unloaded: 'info',
    error: 'danger'
  }
  return typeMap[status] || 'info'
}

function getStatusText(status) {
  const textMap = {
    loaded: '已加载',
    unloaded: '未加载',
    error: '异常'
  }
  return textMap[status] || status
}

async function loadPlugins() {
  try {
    const data = await pluginApi.getList()
    plugins.value = data.plugins || []
  } catch (e) {
    console.error('加载插件失败:', e)
  }
}

function startProgress() {
  updateProgress.value = 0
  const interval = setInterval(() => {
    updateProgress.value += Math.random() * 30
    if (updateProgress.value > 90) {
      updateProgress.value = 90
    }
  }, 200)
  return () => {
    clearInterval(interval)
    updateProgress.value = 100
  }
}

async function togglePlugin(plugin) {
  loadingSubject.value = plugin.subject
  const stopProgress = startProgress()

  try {
    const action = plugin.status === 'loaded' ? 'unload' : 'load'
    const actionText = plugin.status === 'loaded' ? '卸载' : '加载'
    
    const data = plugin.status === 'loaded' 
      ? await pluginApi.unload(plugin.subject)
      : await pluginApi.load(plugin.subject)
    
    if (data.status === 'success') {
      plugin.status = action === 'load' ? 'loaded' : 'unloaded'
      ElMessage.success(`${plugin.subject}插件${actionText}成功`)
    } else {
      ElMessage.error(data.message || `${plugin.subject}插件${actionText}失败`)
    }
  } catch (e) {
    plugin.status = plugin.status === 'loaded' ? 'unloaded' : 'loaded'
    ElMessage.error(`${plugin.subject}插件操作失败，请重试`)
  } finally {
    stopProgress()
    setTimeout(() => {
      loadingSubject.value = null
    }, 300)
  }
}

async function updatePlugin(plugin) {
  loadingSubject.value = plugin.subject
  const stopProgress = startProgress()

  try {
    const data = await pluginApi.update(plugin.subject)
    
    if (data.status === 'success') {
      plugin.version = data.version
      ElMessage.success(`${plugin.subject}插件更新成功，当前版本${data.version}`)
    } else if (data.status === 'info') {
      ElMessage.info(data.message || '当前已是最新版本')
    } else {
      ElMessage.error(data.message || `${plugin.subject}插件更新失败`)
    }
  } catch (e) {
    ElMessage.error(`${plugin.subject}插件更新失败，请重试`)
  } finally {
    stopProgress()
    setTimeout(() => {
      loadingSubject.value = null
    }, 300)
  }
}

onMounted(() => {
  loadPlugins()
})
</script>

<style scoped>
.plugins-page {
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

.plugin-card {
  margin-bottom: 20px;
}

.plugin-content {
  padding: 10px 0;
}

.plugin-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.plugin-icon {
  font-size: 40px;
}

.plugin-info {
  flex: 1;
}

.plugin-info h3 {
  margin: 0;
  font-size: 16px;
  color: #303133;
}

.plugin-info .subject {
  margin: 4px 0 0;
  font-size: 13px;
  color: #909399;
}

.plugin-details {
  margin-top: 8px;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  margin-bottom: 6px;
}

.detail-item .label {
  color: #909399;
}

.detail-item .value {
  color: #606266;
}

.update-progress {
  margin: 12px 0;
}

.progress-text {
  text-align: center;
  font-size: 12px;
  color: #909399;
  margin-top: 6px;
}

.plugin-actions {
  display: flex;
  gap: 10px;
  margin-top: 16px;
}
</style>
