#!/usr/bin/env python
import requests
import json

# Test login endpoint
url = 'http://localhost:8000/api/auth/login/'

# Test data - using the admin user we found
test_data = {
    'email': 'admin@desa.go.id',
    'password': 'admin123'
}

print("=== Testing Login Endpoint ===")
print(f"URL: {url}")
print(f"Data: {test_data}")
print()

try:
    # Test with correct headers
    headers = {
        'Content-Type': 'application/json',
        'Origin': 'http://localhost:3001',
        'Referer': 'http://localhost:3001/',
    }
    
    print("Testing with headers:")
    print(json.dumps(headers, indent=2))
    print()
    
    response = requests.post(
        url, 
        json=test_data,
        headers=headers
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")
    print()
    
    if response.status_code == 200:
        print("SUCCESS!")
        print("Response:")
        print(json.dumps(response.json(), indent=2))
    else:
        print("ERROR!")
        print("Response text:")
        print(response.text)
        
        try:
            error_json = response.json()
            print("\nResponse JSON:")
            print(json.dumps(error_json, indent=2))
        except:
            print("\nCould not parse response as JSON")
            
except requests.exceptions.ConnectionError:
    print("ERROR: Could not connect to server. Is Django running?")
    print("Try running: python manage.py runserver")
except Exception as e:
    print(f"ERROR: {e}")

print("\n=== Testing with different data formats ===")

# Test with username instead of email
test_data_username = {
    'username': 'admin',
    'password': 'admin123'
}

print(f"\nTesting with username: {test_data_username}")
try:
    response = requests.post(url, json=test_data_username, headers=headers)
    print(f"Status Code: {response.status_code}")
    if response.status_code != 200:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")

# Test with form data instead of JSON
print(f"\nTesting with form data: {test_data}")
try:
    headers_form = {
        'Origin': 'http://localhost:3001',
        'Referer': 'http://localhost:3001/',
    }
    response = requests.post(url, data=test_data, headers=headers_form)
    print(f"Status Code: {response.status_code}")
    if response.status_code != 200:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")

print("\n=== Test Complete ===")