#!/usr/bin/env python3
"""
Test script to simulate frontend login behavior
"""

import os
import sys
import django
import requests
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from django.contrib.auth import get_user_model
from authentication.serializers import CustomTokenObtainPairSerializer

User = get_user_model()

def test_frontend_login():
    print("=== Testing Frontend Login Simulation ===")
    
    # Test data yang sama dengan frontend
    login_data = {
        "email": "admin@desa.go.id",
        "password": "admin123"
    }
    
    print(f"Testing with data: {json.dumps(login_data, indent=2)}")
    
    try:
        # Test dengan requests (seperti frontend fetch)
        print("\n1. Testing with requests library (simulating frontend fetch):")
        response = requests.post(
            'http://localhost:8000/api/auth/login/',
            json=login_data,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            response_data = response.json()
            print("✓ Login successful!")
            print(f"Response keys: {list(response_data.keys())}")
            print(f"Has access token: {'access' in response_data}")
            print(f"Has user data: {'user' in response_data}")
            if 'user' in response_data:
                print(f"User: {response_data['user']['email']} ({response_data['user']['role']})")
        else:
            print("✗ Login failed!")
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"✗ Request failed: {e}")
    
    # Test serializer directly
    print("\n2. Testing serializer directly:")
    try:
        serializer = CustomTokenObtainPairSerializer(data=login_data)
        if serializer.is_valid():
            token_data = serializer.validated_data
            print("✓ Serializer validation successful!")
            print(f"Token data keys: {list(token_data.keys())}")
        else:
            print("✗ Serializer validation failed!")
            print(f"Errors: {serializer.errors}")
    except Exception as e:
        print(f"✗ Serializer test failed: {e}")
    
    # Check user in database
    print("\n3. Checking user in database:")
    try:
        user = User.objects.get(email="admin@desa.go.id")
        print(f"✓ User found: {user.email}")
        print(f"  - Username: {user.username}")
        print(f"  - Is active: {user.is_active}")
        print(f"  - Role: {user.role}")
        
        # Test password
        if user.check_password("admin123"):
            print("✓ Password is correct")
        else:
            print("✗ Password is incorrect")
            
    except User.DoesNotExist:
        print("✗ User not found in database")
    except Exception as e:
        print(f"✗ Database check failed: {e}")

if __name__ == "__main__":
    test_frontend_login()