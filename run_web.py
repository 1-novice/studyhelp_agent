#!/usr/bin/env python3
"""
启动StudyHelp Agent Web界面
"""
import uvicorn
import logging
from src.core.api import app

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

if __name__ == "__main__":
    print("=" * 60)
    print("  StudyHelp Agent - 作业批改助手")
    print("=" * 60)
    print("\nWeb界面地址: http://localhost:8000")
    print("API文档: http://localhost:8000/docs")
    print("\n按 Ctrl+C 停止服务\n")
    print("-" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="debug")
