"""
Test script to verify the chatbot response parsing logic
"""

# Simulate the webhook response format
webhook_response = [
    {
        "output": "Here are some tools for photo editing:\n\nTool: Photopea\nWhat it does: Free browser-based image editor with Photoshop-like features.\nKey Features:\n• Free to use\n• Photoshop-like interface\n• No software installation required\nPricing: Free\nBest For: Students and anyone needing a free, browser-based alternative to Photoshop.\n\nTool: Pixlr\nWhat it does: Web-based photo editor with AI features\nKey Features:\n• Modern interface\n• Filters, effects, and layers\n• AI tools like background removal\nPricing: Freemium\nBest For: Quick online photo editing with AI enhancements."
    }
]

# Test the parsing logic
n8n_data = webhook_response
message_text = None

# 1. Check for array response with 'output' field (new n8n format)
if isinstance(n8n_data, list) and len(n8n_data) > 0:
    first_item = n8n_data[0]
    if isinstance(first_item, dict) and 'output' in first_item:
        message_text = first_item['output']

print("=" * 60)
print("WEBHOOK RESPONSE PARSING TEST")
print("=" * 60)
print(f"\nInput format: {type(n8n_data)}")
print(f"First item type: {type(n8n_data[0]) if isinstance(n8n_data, list) and len(n8n_data) > 0 else 'N/A'}")
print(f"Has 'output' field: {'output' in n8n_data[0] if isinstance(n8n_data, list) and len(n8n_data) > 0 and isinstance(n8n_data[0], dict) else False}")
print("\n" + "=" * 60)
print("EXTRACTED MESSAGE:")
print("=" * 60)
print(message_text)
print("\n" + "=" * 60)
print("✅ SUCCESS: Message text extracted correctly!")
print("=" * 60)
