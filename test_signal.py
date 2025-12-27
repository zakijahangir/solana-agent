"""
Test script for sending SOL/USDT trading signals to webhook server
"""

import requests
import json
import time
from data.webhook_receiver import create_test_signal

def send_long_signal():
    """Send a test LONG signal using helper function"""
    signal = create_test_signal("LONG")
    
    print("Sending LONG signal...")
    print(json.dumps(signal, indent=2))
    print("\n")
    
    response = requests.post('http://localhost:5000/webhook', json=signal)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    return response

def send_short_signal():
    """Send a test SHORT signal using helper function"""
    signal = create_test_signal("SHORT")
    
    print("Sending SHORT signal...")
    print(json.dumps(signal, indent=2))
    print("\n")
    
    response = requests.post('http://localhost:5000/webhook', json=signal)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    return response

def send_weak_signal():
    """Send a weak signal that should be rejected"""
    signal = {
        "current_price": 145.50,
        "direction": "LONG",
        "stop_loss": 142.00,  # Too wide for 50x
        "take_profit": 146.00,
        "ema_200": "below (bearish)",  # Wrong direction
        "impulse_macd": "weak",
        "volume": "weak",  # Weak volume
        "fvg": "bearish",  # Wrong FVG
        "notes": "This should be rejected"
    }
    
    print("Sending WEAK signal (should be rejected)...")
    print(json.dumps(signal, indent=2))
    print("\n")
    
    response = requests.post('http://localhost:5000/webhook', json=signal)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    return response

def check_health():
    """Check server health"""
    response = requests.get('http://localhost:5000/health')
    print(f"Health Check: {response.status_code}")
    print(f"Response: {response.json()}")
    return response

if __name__ == "__main__":
    print("=" * 60)
    print("SOL/USDT Alert Agent - Test Script")
    print("=" * 60)
    print("\nMake sure the server is running: python app.py\n")
    print("=" * 60)
    print()
    
    # Check server health first
    try:
        check_health()
        print("\n" + "=" * 60 + "\n")
    except requests.exceptions.ConnectionError:
        print("ERROR: Server not running!")
        print("Please start the server first: python app.py")
        exit(1)
    
    # Test LONG signal
    print("\n" + "=" * 60)
    print("TEST 1: Valid LONG Signal")
    print("=" * 60 + "\n")
    send_long_signal()
    
    time.sleep(2)
    
    # Test SHORT signal
    print("\n" + "=" * 60)
    print("TEST 2: Valid SHORT Signal")
    print("=" * 60 + "\n")
    send_short_signal()
    
    time.sleep(2)
    
    # Test weak signal
    print("\n" + "=" * 60)
    print("TEST 3: Weak Signal (Should be Rejected)")
    print("=" * 60 + "\n")
    send_weak_signal()
    
    print("\n" + "=" * 60)
    print("All tests completed!")
    print("=" * 60)
