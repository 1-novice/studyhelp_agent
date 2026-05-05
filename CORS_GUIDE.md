# 🔌 CORS 跨域问题解决方案

## ✅ 已完成的修复

### 后端修复（`src/core/api.py`）

**问题**：原来的配置有冲突
```python
allow_origins=["*"],  # 通配符
allow_credentials=True,  # 需要凭证
# ⚠️ 这两个不能同时使用！
```

**修复后**：
```python
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8080",
    "http://localhost:5173",
    "http://localhost:5000",
    "http://localhost:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"^http://localhost:\d+$",  # 支持任何localhost端口
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)
```

---

## 🚀 使用方式

### 方案1：直接访问（推荐 ✅）

通过同一个FastAPI服务器提供前端，没有跨域问题：

```bash
# 1. 启动后端服务
python run_web.py

# 2. 在浏览器访问
http://localhost:8000
```

### 方案2：前后端分离开发

如果你想在单独的开发服务器上运行前端（如 3000、5173 端口）：

```bash
# 前端开发服务器（假设）
npm run dev  # 端口 5173

# 后端服务
python run_web.py  # 端口 8000
```

CORS配置已经支持任何 `localhost` 端口，无需额外配置。

---

## 🧪 测试CORS

我创建了一个测试页面：

1. 启动后端服务
2. 在浏览器访问：`http://localhost:8000/cors-test.html`
3. 点击"运行 CORS 测试"按钮

---

## 📋 支持的开发端口

配置自动支持以下常见开发端口：
- `3000` (React/Vite)
- `5173` (Vite)
- `8080` (Webpack)
- `5000` (Flask)
- `8000` (FastAPI)
- 任何其他 `localhost` 端口

---

## 🔧 如果遇到问题

### 问题1：浏览器控制台显示 CORS 错误

**检查**：
- 确保后端服务已启动
- 确认访问地址是 `localhost` 而不是其他域名
- 打开浏览器开发者工具查看详细错误

### 问题2：需要添加新的允许源

修改 `src/core/api.py` 中的 `CORS_ORIGINS` 列表：

```python
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://你的新域名:端口",  # 添加这里
]
```

### 问题3：生产环境部署

对于生产环境，修改为实际的域名：

```python
CORS_ORIGINS = [
    "https://yourdomain.com",
    "https://app.yourdomain.com",
]
```

---

## 📚 技术说明

### CORS 是什么？
跨域资源共享（CORS）是浏览器的安全机制，限制不同域名间的HTTP请求。

### 为什么不能用 `*` + `credentials`？
- `allow_origins=["*"]` 允许任何来源
- `allow_credentials=True` 允许发送 cookies 等凭证
- ⚠️ 出于安全原因，这两个不能同时使用！

### 解决方案
- 明确列出允许的源
- 或使用正则表达式匹配模式
- 或关闭凭证支持（不推荐）

---

## 🎉 完成！

现在你可以：
1. 直接访问 `http://localhost:8000` 使用完整功能
2. 或在其他端口的前端开发服务器上开发，CORS已配置好

需要帮助吗？查看 `cors-test.html` 测试连接！