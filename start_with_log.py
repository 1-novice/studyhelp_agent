import subprocess
import time
import requests

# 启动后端服务
print("Starting backend server...")
process = subprocess.Popen(
    ["poetry", "run", "python", "-m", "uvicorn", "src.core.api:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "debug"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

# 等待服务启动
time.sleep(5)

# 测试 API
print("\nTesting API...")
try:
    response = requests.get('http://localhost:8000/api/monitor/system')
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")

# 获取服务日志
print("\nServer Logs:")
while True:
    line = process.stdout.readline()
    if line:
        print(line.strip())
    else:
        break

# 终止进程
process.terminate()
