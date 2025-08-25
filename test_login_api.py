#!/usr/bin/env python
import requests
import json

print("=== Testing Login API ===")

# API endpoint
login_url = "http://127.0.0.1:8000/api/auth/login/"

# Login credentials
credentials = {
    "username": "admin",
    "password": "admin123"
}

print(f"Testing login at: {login_url}")
print(f"Credentials: {credentials}")

try:
    # Make POST request to login endpoint
    response = requests.post(
        login_url,
        json=credentials,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        timeout=10
    )
    
    print(f"\nResponse Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    
    if response.status_code == 200:
        print("✓ Login successful!")
        response_data = response.json()
        print(f"Response Data: {json.dumps(response_data, indent=2)}")
        
        # Check if we have access and refresh tokens
        if 'access' in response_data and 'refresh' in response_data:
            print("✓ JWT tokens received")
            print(f"Access Token: {response_data['access'][:50]}...")
            print(f"Refresh Token: {response_data['refresh'][:50]}...")
        else:
            print("✗ JWT tokens missing in response")
            
    else:
        print(f"✗ Login failed with status {response.status_code}")
        try:
            error_data = response.json()
            print(f"Error Response: {json.dumps(error_data, indent=2)}")
        except:
            print(f"Error Response (text): {response.text}")
            
except requests.exceptions.ConnectionError:
    print("✗ Connection error - Is the Django server running?")
except requests.exceptions.Timeout:
    print("✗ Request timeout")
except Exception as e:
    print(f"✗ Unexpected error: {e}")

print("\n=== Testing with curl command ===")
print("You can also test manually with:")
print(f'curl -X POST {login_url} -H "Content-Type: application/json" -d \'{json.dumps(credentials)}\'')