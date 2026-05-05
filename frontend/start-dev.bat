@echo off
chcp 65001 >nul
echo ========================================
echo   StudyHelp Agent - 前端开发
echo ========================================
echo.

echo [1/2] 检查依赖...
if not exist "node_modules" (
    echo 正在安装依赖...
    call npm install
    if errorlevel 1 (
        echo 依赖安装失败！
        pause
        exit /b 1
    )
)

echo.
echo [2/2] 启动开发服务器...
echo 前端地址: http://localhost:3000
echo.
echo 请确保后端服务已在 http://localhost:8000 运行
echo.
echo 按 Ctrl+C 停止服务器
echo.

call npm run dev
