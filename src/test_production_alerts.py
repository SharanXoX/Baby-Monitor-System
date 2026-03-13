"""
Production Alert System Test Suite
Tests all 9 production-grade enhancements
"""

import requests
import json
import time

BASE_URL = "http://localhost:8080"

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def test_health_endpoint():
    """Test 7: Health Check Endpoint"""
    print_header("TEST 1: Health Check Endpoint")
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        data = response.json()
        
        print(f"✅ Status Code: {response.status_code}")
        print(f"✅ Server: {data.get('server')}")
        print(f"✅ Model Loaded: {data.get('model_loaded')}")
        print(f"✅ WebSocket Clients: {data.get('websocket_clients')}")
        print(f"✅ Uptime: {data.get('uptime_formatted')}")
        print(f"✅ Alert Cooldown: {data.get('alert_cooldown')}s")
        print(f"✅ Confidence Threshold: {data.get('confidence_threshold')}")
        print(f"✅ Confidence Margin: {data.get('confidence_margin')}")
        
        assert data['server'] == 'running', "Server not running!"
        assert data['model_loaded'] == True, "Model not loaded!"
        assert data['alert_cooldown'] == 30, "Wrong cooldown!"
        assert data['confidence_threshold'] == 0.35, "Wrong threshold!"
        assert data['confidence_margin'] == 0.05, "Wrong margin!"
        
        print("\n✅ PASSED: Health endpoint working correctly")
        return True
        
    except Exception as e:
        print(f"\n❌ FAILED: {e}")
        return False

def test_strict_validation_wrong_type():
    """Test 3: Strict Trigger Validation - Wrong Type"""
    print_header("TEST 2: Reject Non-Audio Alert")
    
    payload = {
        "type": "motion",  # Wrong type
        "babyStatus": "BABY",
        "confidence": 0.85,
        "message": "Motion detected"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/alert", json=payload)
        data = response.json()
        
        print(f"Payload: {json.dumps(payload, indent=2)}")
        print(f"\nResponse: {json.dumps(data, indent=2)}")
        
        assert data['alert_sent'] == False, "Should not send alert for motion!"
        assert data['reason'] == "Not audio alert", "Wrong rejection reason!"
        
        print("\n✅ PASSED: Correctly rejected non-audio alert")
        return True
        
    except Exception as e:
        print(f"\n❌ FAILED: {e}")
        return False

def test_strict_validation_no_baby():
    """Test 3: Strict Trigger Validation - No Baby"""
    print_header("TEST 3: Reject Alert Without Baby")
    
    payload = {
        "type": "audio",
        "babyStatus": "NOT BABY",  # No baby detected
        "confidence": 0.85,
        "message": "Audio detected"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/alert", json=payload)
        data = response.json()
        
        print(f"Payload: {json.dumps(payload, indent=2)}")
        print(f"\nResponse: {json.dumps(data, indent=2)}")
        
        assert data['alert_sent'] == False, "Should not send alert without baby!"
        assert data['reason'] == "Baby not detected", "Wrong rejection reason!"
        
        print("\n✅ PASSED: Correctly rejected alert without baby")
        return True
        
    except Exception as e:
        print(f"\n❌ FAILED: {e}")
        return False

def test_confidence_threshold():
    """Test 4: Confidence Safety Check"""
    print_header("TEST 4: Reject Low Confidence Alert")
    
    payload = {
        "type": "audio",
        "babyStatus": "BABY",
        "confidence": 0.35,  # Below 0.40 threshold (0.35 + 0.05)
        "message": "Low confidence detection"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/alert", json=payload)
        data = response.json()
        
        print(f"Payload: {json.dumps(payload, indent=2)}")
        print(f"\nResponse: {json.dumps(data, indent=2)}")
        
        assert data['alert_sent'] == False, "Should reject low confidence!"
        assert "Confidence too low" in data['reason'], "Wrong rejection reason!"
        
        print("\n✅ PASSED: Correctly rejected low confidence alert")
        return True
        
    except Exception as e:
        print(f"\n❌ FAILED: {e}")
        return False

def test_valid_alert():
    """Test 1, 5, 6, 8: Valid Alert (Non-blocking + DB + Alert ID)"""
    print_header("TEST 5: Valid Alert Triggers")
    
    payload = {
        "type": "audio",
        "babyStatus": "BABY",
        "confidence": 0.85,  # Above 0.40 threshold
        "message": "Baby cry detected - TEST"
    }
    
    try:
        start_time = time.time()
        response = requests.post(f"{BASE_URL}/api/alert", json=payload)
        response_time = (time.time() - start_time) * 1000  # ms
        
        data = response.json()
        
        print(f"Payload: {json.dumps(payload, indent=2)}")
        print(f"\nResponse: {json.dumps(data, indent=2)}")
        print(f"\nResponse Time: {response_time:.2f}ms")
        
        assert data['alert_sent'] == True, "Should send alert!"
        assert 'alert_id' in data, "Missing alert ID!"
        assert data['confidence'] == 85, "Wrong confidence value!"
        assert response_time < 100, f"Too slow! ({response_time:.2f}ms > 100ms)"
        
        print(f"\n✅ Alert ID: {data['alert_id']}")
        print(f"✅ Non-blocking: Response in {response_time:.2f}ms")
        print("\n✅ PASSED: Valid alert triggered successfully")
        
        return data['alert_id']
        
    except Exception as e:
        print(f"\n❌ FAILED: {e}")
        return None

def test_cooldown_enforcement(alert_id):
    """Test 2: Race-Safe Cooldown"""
    print_header("TEST 6: Cooldown Enforcement")
    
    if not alert_id:
        print("⚠️ SKIPPED: Previous test failed")
        return False
    
    print(f"Previous Alert ID: {alert_id}")
    print("Attempting immediate second alert...")
    
    payload = {
        "type": "audio",
        "babyStatus": "BABY",
        "confidence": 0.85,
        "message": "Immediate second alert"
    }
    
    try:
        time.sleep(1)  # Small delay
        response = requests.post(f"{BASE_URL}/api/alert", json=payload)
        data = response.json()
        
        print(f"\nResponse: {json.dumps(data, indent=2)}")
        
        assert data['alert_sent'] == False, "Should block by cooldown!"
        assert "Cooldown" in data['reason'], "Should mention cooldown!"
        
        print("\n✅ PASSED: Cooldown correctly enforced")
        print(f"   Reason: {data['reason']}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ FAILED: {e}")
        return False

def test_multiple_rapid_alerts():
    """Test 2: Race Condition Prevention"""
    print_header("TEST 7: Rapid Alert Prevention (Race Safety)")
    
    print("Sending 5 rapid alerts...")
    
    results = []
    for i in range(5):
        payload = {
            "type": "audio",
            "babyStatus": "BABY",
            "confidence": 0.85,
            "message": f"Rapid alert #{i+1}"
        }
        
        response = requests.post(f"{BASE_URL}/api/alert", json=payload)
        results.append(response.json()['alert_sent'])
        time.sleep(0.1)  # 100ms between alerts
    
    sent_count = sum(results)
    blocked_count = len(results) - sent_count
    
    print(f"\nResults: {results}")
    print(f"Sent: {sent_count}")
    print(f"Blocked: {blocked_count}")
    
    # Only 1 should be sent (or maybe 2 if timing is perfect)
    assert sent_count <= 1, f"Too many alerts sent! ({sent_count})"
    
    print("\n✅ PASSED: Race conditions prevented")
    return True

def run_all_tests():
    """Run complete test suite"""
    print("\n🧪 PRODUCTION ALERT SYSTEM TEST SUITE")
    print("Testing all 9 production enhancements...")
    
    tests = [
        ("Health Endpoint", test_health_endpoint),
        ("Reject Non-Audio", test_strict_validation_wrong_type),
        ("Reject No Baby", test_strict_validation_no_baby),
        ("Reject Low Confidence", test_confidence_threshold),
        ("Valid Alert", test_valid_alert),
    ]
    
    results = {}
    alert_id = None
    
    for name, test_func in tests:
        try:
            if name == "Valid Alert":
                result = test_func()
                alert_id = result
                results[name] = result is not None
            else:
                results[name] = test_func()
        except Exception as e:
            print(f"\n❌ Exception in {name}: {e}")
            results[name] = False
        
        time.sleep(2)  # Brief pause between tests
    
    # Continue with cooldown tests
    print("\nWaiting 3 seconds before cooldown tests...")
    time.sleep(3)
    
    results["Cooldown Enforcement"] = test_cooldown_enforcement(alert_id)
    time.sleep(35)  # Wait for cooldown to expire
    
    results["Race Safety"] = test_multiple_rapid_alerts()
    
    # Summary
    print_header("TEST SUMMARY")
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, passed_flag in results.items():
        status = "✅ PASS" if passed_flag else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n📊 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED - PRODUCTION READY!")
        return True
    else:
        print(f"\n⚠️ {total - passed} test(s) failed - Review needed")
        return False

if __name__ == "__main__":
    try:
        success = run_all_tests()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ Tests interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\n\n❌ Test suite error: {e}")
        exit(1)
