# StudyHelp Agent - Web管理界面

基于Vue3 + TailwindCSS的单页应用，与多智能体系统无缝集成。

## 🚀 快速启动

### 方式一：直接启动

```bash
python run_web.py
```

然后访问: http://localhost:8000

### 方式二：使用uvicorn

```bash
python -m uvicorn src.core.api:app --reload
```

## 📱 功能特性

| 功能模块 | 说明 |
|----------|------|
| 📤 作业上传 | 支持拖拽上传，PDF/图片/文本格式 |
| ⚡ 处理监控 | 实时查看作业处理状态和进度 |
| 📊 结果展示 | 得分雷达图、错误分析、个性化反馈 |
| 🧩 插件管理 | 查看已加载的学科插件信息 |
| 📋 历史记录 | 查看和筛选历史批改记录 |

## 📁 项目结构

```
studyhelp_agent/
├── src/
│   ├── agents/            # 智能体
│   ├── core/              # 核心模块
│   │   └── api.py         # FastAPI后端
│   ├── models/            # 数据模型
│   └── plugins/           # 学科插件
├── frontend/
│   └── dist/
│       └── index.html     # 前端单页应用
├── tests/
├── run_web.py             # 启动脚本
└── README_WEB.md          # 本文档
```

## 💡 使用说明

### 1. 配置环境

确保已配置好 `.env` 文件中的阿里云API密钥：
```
DASHSCOPE_API_KEY=your_api_key
```

### 2. 上传作业

1. 访问 http://localhost:8000
2. 点击"作业上传"
3. 拖拽文件或点击选择（支持 PDF/PNG/JPG/TXT）
4. 填写学生信息和学科
5. 点击"开始批改"

### 3. 查看结果

系统会自动处理并跳转到结果页面，展示：
- 得分雷达图
- 详细错误分析
- 个性化改进建议

## 📡 API接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/jobs` | POST | 提交作业 |
| `/api/v1/jobs/{id}/process` | POST | 处理作业 |
| `/api/v1/jobs/{id}` | GET | 获取作业状态 |
| `/api/v1/jobs/{id}/result` | GET | 获取结果 |
| `/api/v1/plugins` | GET | 获取插件列表 |
| `/api/v1/system/status` | GET | 系统状态 |
