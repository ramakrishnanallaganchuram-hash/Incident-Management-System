import requests
from datetime import datetime

url = "http://localhost:8080/signals"
data = {
    "component_id": "CACHE_CLUSTER_01",
    "payload": {"error": "connection timeout"},
    "timestamp": datetime.utcnow().isoformat()
}

response = requests.post(url, json=data)
print(response.json())

# Get incidents
response = requests.get("http://localhost:8080/incidents")
print("Incidents:", response.json())