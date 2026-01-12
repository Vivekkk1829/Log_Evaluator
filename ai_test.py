import requests
import datetime
import time

URL = "http://127.0.0.1:8000/logs"

# The "Bad" Log
payload = {
    "project": "payment-service",
    "service": "api-gateway",
    "level": "ERROR",
    "message": "Database connection timeout: 5432 unreachable",
    "timestamp": datetime.datetime.utcnow().isoformat()
}

print("🔥 Firing 3 error logs to trigger the AI...")

for i in range(1, 4):
    response = requests.post(URL, json=payload)
    print(f"Log #{i}: {response.status_code}")
    
    if i < 3:
        # Wait a tiny bit between logs (optional)
        time.sleep(0.5)

print("\n⏳ Waiting for AI analysis logs in your terminal...")