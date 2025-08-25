#!/usr/bin/env python
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from django.contrib.auth import authenticate
from users.models import User

def test_authentication():
    print("=== Testing Authentication ===")
    
    # Test user admin@desa.co.id
    email = "admin@desa.co.id"
    password = "admin123"
    
    print(f"Testing login for: {email}")
    
    # Check if user exists
    try:
        user = User.objects.get(email=email)
        print(f"✓ User found: {user.username}")
        print(f"  - Email: {user.email}")
        print(f"  - Is Active: {user.is_active}")
        print(f"  - Role: {user.role}")
        
        # Test password check
        password_valid = user.check_password(password)
        print(f"  - Password valid: {password_valid}")
        
        # Test Django authenticate
        auth_user = authenticate(username=user.username, password=password)
        print(f"  - Django authenticate result: {auth_user is not None}")
        
        if not password_valid:
            print("\n=== Resetting password ===")
            user.set_password(password)
            user.save()
            print("✓ Password reset successfully")
            
            # Test again
            password_valid = user.check_password(password)
            print(f"  - Password valid after reset: {password_valid}")
            
            auth_user = authenticate(username=user.username, password=password)
            print(f"  - Django authenticate after reset: {auth_user is not None}")
        
    except User.DoesNotExist:
        print(f"✗ User not found: {email}")
        return
    
    print("\n=== Testing API Login Flow ===")
    # Simulate the API login process
    try:
        user = User.objects.get(email=email)
        if user.check_password(password) and user.is_active:
            print("✓ API login would succeed")
        else:
            print("✗ API login would fail")
            if not user.check_password(password):
                print("  - Reason: Invalid password")
            if not user.is_active:
                print("  - Reason: User not active")
    except User.DoesNotExist:
        print("✗ API login would fail - User not found")

if __name__ == "__main__":
    test_authentication()