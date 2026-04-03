import requests
import json

# New webhook URL to test
webhook_url = 'https://projecttest5698.app.n8n.cloud/webhook/762bc376-033d-4af0-8f68-e690e811bf31'

# Test message
test_payload = {
    'message': 'what are the top coding tools',
    'sessionId': 'test-session-123'
}

print(f"Testing new webhook: {webhook_url}")
print(f"Payload: {json.dumps(test_payload, indent=2)}")
print("-" * 60)

try:
    response = requests.post(
        webhook_url,
        json=test_payload,
        headers={'Content-Type': 'application/json'},
        timeout=30
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print("-" * 60)
    
    if response.status_code == 200:
        print("SUCCESS! Webhook is responding")
        try:
            response_data = response.json()
            print(f"Response Data: {json.dumps(response_data, indent=2)}")
        except:
            print(f"Response Text: {response.text}")
    else:
        print(f"ERROR: Webhook returned status {response.status_code}")
        print(f"Response: {response.text}")
        
except requests.exceptions.Timeout:
    print("ERROR: Request timed out after 30 seconds")
except requests.exceptions.ConnectionError as e:
    print(f"ERROR: Connection failed - {e}")
except Exception as e:
    print(f"ERROR: {e}")
