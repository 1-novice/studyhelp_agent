<template>
  <div id="app">
    <el-container>
      <el-header>
        <div class="header-left">
          <span class="logo-icon">📚</span>
          <span class="logo-text">StudyHelp Agent</span>
        </div>
        <div class="header-right">
          <el-tag :type="systemStatus === 'healthy' ? 'success' : 'warning'">
            {{ systemStatus === 'healthy' ? '系统正常' : '系统离线' }}
          </el-tag>
        </div>
      </el-header>
      
      <el-container>
        <el-aside width="220px">
          <el-menu
            :default-active="activeMenu"
            router
            class="sidebar-menu"
          >
            <el-menu-item index="/upload">
              <el-icon><Upload /></el-icon>
              <span>作业上传</span>
            </el-menu-item>
            <el-menu-item index="/status">
              <el-icon><Lightning /></el-icon>
              <span>处理监控</span>
            </el-menu-item>
            <el-menu-item index="/plugins">
              <el-icon><Grid /></el-icon>
              <span>插件管理</span>
            </el-menu-item>
            <el-menu-item index="/history">
              <el-icon><Document /></el-icon>
              <span>历史记录</span>
            </el-menu-item>
            <el-menu-item index="/personal">
              <el-icon><User /></el-icon>
              <span>个人中心</span>
            </el-menu-item>
            <el-menu-item index="/monitor">
              <span class="icon-emoji">🔧</span>
              <span>系统监控</span>
            </el-menu-item>
            <el-menu-item index="/evaluation">
              <span class="icon-emoji">📊</span>
              <span>系统评测</span>
            </el-menu-item>
          </el-menu>
        </el-aside>
        
        <el-main>
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { Upload, Lightning, Grid, Document, User } from '@element-plus/icons-vue'

const route = useRoute()
const systemStatus = ref('healthy')

const activeMenu = computed(() => route.path)
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

#app {
  height: 100vh;
  background-color: #f5f7fa;
}

.el-header {
  background-color: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e6e6e6;
  padding: 0 30px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  font-size: 28px;
}

.logo-text {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

.el-aside {
  background-color: #fff;
  border-right: 1px solid #e6e6e6;
}

.sidebar-menu {
  border-right: none;
}

.el-main {
  padding: 24px;
  background-color: #f5f7fa;
}

.icon-emoji {
  font-size: 18px;
  margin-right: 8px;
}
</style>
