import requests
import json

# Test n8n webhook
webhook_url = 'https://projecttest5698.app.n8n.cloud/webhook/762bc376-033d-4af0-8f68-e690e811bf31'

payload = {
    'message': 'Hello, this is a test',
    'sessionId': 'test_session_123'
}

print(f"Testing webhook: {webhook_url}")
print(f"Payload: {json.dumps(payload, indent=2)}")
print("\nSending request...")

try:
    response = requests.post(
        webhook_url,
        json=payload,
        headers={'Content-Type': 'application/json'},
        timeout=30
    )
    
    print(f"\nStatus Code: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")
    print(f"\nResponse Text:\n{response.text}")
    
    if response.status_code == 200:
        try:
            data = response.json()
            print(f"\nParsed JSON:\n{json.dumps(data, indent=2)}")
        except:
            print("\nCould not parse as JSON")
    
except requests.exceptions.Timeout:
    print("\n❌ ERROR: Request timed out (30 seconds)")
except requests.exceptions.ConnectionError as e:
    print(f"\n❌ ERROR: Connection failed - {e}")
except Exception as e:
    print(f"\n❌ ERROR: {type(e).__name__}: {e}")
