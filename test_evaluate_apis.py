import requests
import json
import time

print("Testing Evaluation APIs...\n")

time.sleep(2)

# Test metrics API
print("1. Testing /api/evaluate/metrics")
try:
    response = requests.get('http://localhost:8000/api/evaluate/metrics')
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   Total Jobs: {data.get('data', {}).get('totalJobs')}")
except Exception as e:
    print(f"   Error: {e}")

print("\n2. Testing /api/evaluate/agents")
try:
    response = requests.get('http://localhost:8000/api/evaluate/agents')
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"   Agents Count: {len(data.get('data', []))}")
except Exception as e:
    print(f"   Error: {e}")

print("\n3. Testing /api/evaluate/performance")
try:
    response = requests.get('http://localhost:8000/api/evaluate/performance')
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        perf = data.get('data', {})
        print(f"   API Response Speed: {perf.get('apiResponseSpeed')}ms")
except Exception as e:
    print(f"   Error: {e}")

print("\n✅ API test completed!")
