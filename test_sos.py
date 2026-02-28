"""
test_sos.py - Manual SOS Alert Tester

This script simulates a user sending an SOS alert to your running server.
Use this to test the admin dashboard without needing a real phone.

Usage:
  1. Start the server: python app.py
  2. In another terminal: python test_sos.py
"""

import requests
import random
import time
from datetime import datetime

BASE_URL = "http://127.0.0.1:5000"

# ─── Sample test data (different users) ───────────────────────────────────────
SAMPLE_USERS = [
    {"name": "Priya Sharma",  "phone": "+91-98765-43210"},
    {"name": "Arjun Mehta",   "phone": "+91-91234-56789"},
    {"name": "Ananya Singh",  "phone": "+91-87654-32109"},
    {"name": "Rahul Verma",   "phone": "+91-99887-76655"},
]

# Locations in India (Delhi, Mumbai, Bangalore, Chennai)
SAMPLE_LOCATIONS = [
    {"lat": 28.6139, "lng": 77.2090,  "city": "Delhi"},
    {"lat": 19.0760, "lng": 72.8777,  "city": "Mumbai"},
    {"lat": 12.9716, "lng": 77.5946,  "city": "Bangalore"},
    {"lat": 13.0827, "lng": 80.2707,  "city": "Chennai"},
]

def send_test_sos(user, location):
    """Send a mock SOS alert to the server."""
    payload = {
        "user_name": user["name"],
        "phone":     user["phone"],
        "latitude":  location["lat"] + random.uniform(-0.01, 0.01),  # Add slight randomness
        "longitude": location["lng"] + random.uniform(-0.01, 0.01),
        "accuracy":  random.randint(5, 50),
        "timestamp": datetime.now().isoformat()
    }

    print(f"\n🚨 Sending SOS from {user['name']} in {location['city']}...")

    try:
        response = requests.post(f"{BASE_URL}/api/sos", json=payload, timeout=5)
        data = response.json()
        if data.get("success"):
            print(f"   ✅ Alert #{data['alert_id']} sent successfully!")
        else:
            print(f"   ❌ Failed: {data.get('message')}")
    except requests.exceptions.ConnectionError:
        print("   ❌ Could not connect to server. Is app.py running?")

def main():
    print("=" * 50)
    print("  SilentSignal - SOS Test Tool")
    print("=" * 50)
    print(f"  Target: {BASE_URL}")
    print()

    choice = input("Options:\n  1. Send 1 random SOS\n  2. Send 5 rapid SOSes\n  3. Keep sending every 5s\nChoice (1/2/3): ").strip()

    if choice == '1':
        user     = random.choice(SAMPLE_USERS)
        location = random.choice(SAMPLE_LOCATIONS)
        send_test_sos(user, location)

    elif choice == '2':
        for i in range(5):
            user     = random.choice(SAMPLE_USERS)
            location = random.choice(SAMPLE_LOCATIONS)
            send_test_sos(user, location)
            time.sleep(0.5)

    elif choice == '3':
        print("\n🔁 Sending SOSes every 5 seconds. Press Ctrl+C to stop.\n")
        try:
            while True:
                user     = random.choice(SAMPLE_USERS)
                location = random.choice(SAMPLE_LOCATIONS)
                send_test_sos(user, location)
                time.sleep(5)
        except KeyboardInterrupt:
            print("\n\nStopped.")

    print("\nCheck the admin dashboard: http://127.0.0.1:5000/admin")

if __name__ == "__main__":
    main()
