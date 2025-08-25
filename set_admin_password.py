#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

print("=== Setting Admin Password ===")

try:
    admin_user = User.objects.get(username='admin')
    
    # Set password to 'admin123'
    admin_user.set_password('admin123')
    admin_user.save()
    
    print(f"✓ Password set successfully for user: {admin_user.username}")
    
    # Test the password
    password_check = admin_user.check_password('admin123')
    print(f"Password verification: {'✓ Success' if password_check else '✗ Failed'}")
    
    # Test authentication
    from django.contrib.auth import authenticate
    auth_user = authenticate(username='admin', password='admin123')
    print(f"Authentication test: {'✓ Success' if auth_user else '✗ Failed'}")
    
except User.DoesNotExist:
    print("✗ Admin user not found!")
except Exception as e:
    print(f"Error: {e}")