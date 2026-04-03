import requests

url = 'https://projecttest5698.app.n8n.cloud/webhook/762bc376-033d-4af0-8f68-e690e811bf31'
data = {'message': 'test', 'sessionId': 'test123'}

print(f"Testing: {url}")
try:
    r = requests.post(url, json=data, timeout=10)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.text[:500]}")
except Exception as e:
    print(f"Error: {e}")
