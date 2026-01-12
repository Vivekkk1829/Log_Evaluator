import requests
import datetime
import time

URL = "http://127.0.0.1:8000/logs"

# The "OOM" Log (Java style)
payload = {
    "project": "analytics-engine",
    "service": "batch-processor",
    "level": "CRITICAL",
    # A classic Java heap crash
    "message": "java.lang.OutOfMemoryError: Java heap space - failed to allocate 2048MB", 
    "timestamp": datetime.datetime.utcnow().isoformat()
}

print("🔥 Firing 3 OOM logs to trigger the AI...")

for i in range(1, 4):
    response = requests.post(URL, json=payload)
    print(f"Log #{i}: {response.status_code}")
    
    if i < 3:
        time.sleep(0.5)

print("\n⏳ Waiting for AI analysis logs in your terminal...")