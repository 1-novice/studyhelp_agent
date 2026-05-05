# StudyHelp Agent - 前端项目

## 📖 项目简介

基于 **Vue3 + Vite + Element Plus** 的现代化前端项目，采用前后端分离架构，支持插件管理、个人中心、作业历史等核心功能。

## 🛠️ 技术栈

- **框架**: Vue 3 (Composition API)
- **构建工具**: Vite 5
- **UI 组件库**: Element Plus
- **路由**: Vue Router 4
- **HTTP 请求**: Axios
- **图表库**: ECharts 5
- **Excel 导出**: XLSX

## 📂 项目结构

```
frontend/
├── src/
│   ├── api/              # API 接口封装
│   │   └── index.js
│   ├── router/           # 路由配置
│   │   └── index.js
│   ├── utils/            # 工具函数
│   │   ├── request.js    # Axios 请求封装
│   │   └── index.js      # 通用工具
│   ├── views/            # 页面组件
│   │   ├── Upload.vue    # 作业上传
│   │   ├── Status.vue    # 处理监控
│   │   ├── Plugins.vue   # 插件管理
│   │   ├── History.vue   # 历史记录
│   │   ├── Personal.vue  # 个人中心
│   │   └── Result.vue    # 批改结果
│   ├── App.vue           # 根组件
│   └── main.js           # 入口文件
├── index.html
├── package.json
├── vite.config.js
├── Dockerfile            # Docker 部署
├── nginx.conf            # Nginx 配置
└── start-dev.bat         # 快速启动脚本
```

## 🚀 快速开始

### 方式一：使用启动脚本（Windows）

双击运行 `start-dev.bat`

### 方式二：手动启动

```bash
# 1. 进入目录
cd frontend

# 2. 安装依赖
npm install

# 3. 启动开发服务器
npm run dev
```

### 访问地址

- **前端开发**: http://localhost:3000
- **后端 API**: http://localhost:8000

## 📦 构建部署

### 构建生产版本

```bash
npm run build
```

构建产物将生成在 `dist/` 目录

### Docker 部署

```bash
# 构建镜像
docker build -t studyhelp-frontend .

# 运行容器
docker run -d -p 80:80 --name studyhelp-frontend studyhelp-frontend
```

## 📱 主要功能

### 1. 作业上传 (`/upload`)
- 支持拖拽上传
- 文件类型限制
- 表单填写
- 实时进度显示

### 2. 处理监控 (`/status`)
- 作业列表展示
- 状态跟踪
- 查看详情

### 3. 插件管理 (`/plugins`)
- 插件卡片列表
- 加载/卸载操作
- 更新功能
- 进度显示

### 4. 历史记录 (`/history`)
- 学科/时间筛选
- 数据表格展示
- 分页控制
- 单条/批量导出

### 5. 个人中心 (`/personal`)
- 学生基本信息
- 学习风格设置
- 错误统计展示
- 薄弱知识点管理

## 🔧 核心特性

### 统一请求封装
- Loading 状态管理
- 错误统一提示
- 响应拦截

### 工具函数
- 日期格式化
- Excel 导出
- 状态映射

### Element Plus 集成
- 完整 UI 组件库
- 中文本地化
- 图标库集成

## 📝 开发说明

### API 地址配置

开发环境已配置 Vite 代理，无需修改 API 地址：
- 前端请求 `/api/*`
- 自动代理到 `http://localhost:8000/api/v1`

### 添加新页面

1. 在 `src/views/` 创建新组件
2. 在 `src/router/index.js` 添加路由
3. 在 `src/App.vue` 侧边栏添加菜单项

## 🐛 常见问题

### 后端连接失败
确保后端服务已在 `http://localhost:8000` 正常运行

### 依赖安装失败
```bash
# 清除缓存重新安装
rm -rf node_modules package-lock.json
npm install
```

### 端口被占用
修改 `vite.config.js` 中的 `server.port` 配置

## 📄 License

MIT License
