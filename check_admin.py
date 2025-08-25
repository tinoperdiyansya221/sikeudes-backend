#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.hashers import check_password

User = get_user_model()

print("=== Checking Admin User ===")

# Check if admin user exists
try:
    admin_user = User.objects.get(username='admin')
    print(f"✓ Admin user found:")
    print(f"  - ID: {admin_user.id}")
    print(f"  - Username: {admin_user.username}")
    print(f"  - Email: {admin_user.email}")
    print(f"  - First Name: {admin_user.first_name}")
    print(f"  - Last Name: {admin_user.last_name}")
    print(f"  - Role: {admin_user.role}")
    print(f"  - Is Active: {admin_user.is_active}")
    print(f"  - Is Staff: {admin_user.is_staff}")
    print(f"  - Is Superuser: {admin_user.is_superuser}")
    print(f"  - Date Joined: {admin_user.date_joined}")
    
    # Test password
    print("\n=== Testing Password ===")
    password_test = admin_user.check_password('admin123')
    print(f"Password 'admin123' check: {password_test}")
    
    # Test authentication
    print("\n=== Testing Authentication ===")
    auth_user = authenticate(username='admin', password='admin123')
    if auth_user:
        print(f"✓ Authentication successful for user: {auth_user.username}")
    else:
        print("✗ Authentication failed")
        
    # Test with different passwords
    test_passwords = ['admin123', 'admin', 'password', '']
    print("\n=== Testing Different Passwords ===")
    for pwd in test_passwords:
        auth_test = authenticate(username='admin', password=pwd)
        print(f"Password '{pwd}': {'✓ Success' if auth_test else '✗ Failed'}")
        
except User.DoesNotExist:
    print("✗ Admin user not found!")
    print("\n=== All Users in Database ===")
    users = User.objects.all()
    if users:
        for user in users:
            print(f"- {user.username} ({user.email}) - Role: {user.role}")
    else:
        print("No users found in database")
        
except Exception as e:
    print(f"Error: {e}")

print("\n=== Database User Count ===")
print(f"Total users: {User.objects.count()}")
print(f"Active users: {User.objects.filter(is_active=True).count()}")
print(f"Admin users: {User.objects.filter(role='admin_desa').count()}")