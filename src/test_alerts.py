"""
Test script to verify alert notification system
This simulates an audio alert to test SMS and Email notifications
"""

import requests
import json

# Test data - simulates a baby cry detection
test_alert = {
    "type": "audio",
    "message": "Loud sound detected nearby (Baby visible)",
    "confidence": 0.85
}

print("🧪 Testing Alert Notification System...")
print(f"   Type: {test_alert['type']}")
print(f"   Confidence: {test_alert['confidence']*100}%")
print()

try:
    response = requests.post(
        "http://localhost:8080/api/alert",
        json=test_alert,
        headers={"Content-Type": "application/json"}
    )
    
    if response.status_code == 200:
        print("✅ Alert sent successfully!")
        print(f"   Response: {response.json()}")
        print()
        print("Check console logs to see:")
        print("   - 🚨 ALERT TRIGGERED message")
        print("   - ✅ SMS SENT (if Twilio configured)")
        print("   - ✅ EMAIL SENT (if Gmail configured)")
        print("   - ⚠️ Warning messages (if credentials not configured)")
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"   {response.text}")
        
except Exception as e:
    print(f"❌ Connection Error: {e}")
    print("   Make sure the server is running on http://localhost:8080")
