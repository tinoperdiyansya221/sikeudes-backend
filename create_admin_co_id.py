#!/usr/bin/env python
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from django.contrib.auth import get_user_model
from users.models import User

def create_admin_co_id():
    print("=== Creating Admin User with admin@desa.co.id ===")
    
    # Check if user already exists
    try:
        existing_user = User.objects.get(email='admin@desa.co.id')
        print(f"✓ User with email admin@desa.co.id already exists: {existing_user.username}")
        
        # Update password if needed
        existing_user.set_password('admin123')
        existing_user.save()
        print("✓ Password updated to 'admin123'")
        
        return existing_user
    except User.DoesNotExist:
        pass
    
    # Create new user
    try:
        user = User.objects.create_user(
            username='admin_co_id',
            email='admin@desa.co.id',
            password='admin123',
            first_name='Admin',
            last_name='Desa CO ID',
            is_staff=True,
            is_superuser=True,
            is_active=True
        )
        
        # Set user role and additional info
        user.role = 'admin_desa'
        user.phone = '+62123456789'
        user.address = 'Kantor Desa'
        user.save()
        print(f"✓ User role and info updated for {user.username}")
        
        print(f"✓ Admin user created successfully:")
        print(f"  - Username: {user.username}")
        print(f"  - Email: {user.email}")
        print(f"  - Password: admin123")
        print(f"  - Role: {user.role}")
        print(f"  - Is Staff: {user.is_staff}")
        print(f"  - Is Superuser: {user.is_superuser}")
        
        return user
        
    except Exception as e:
        print(f"✗ Error creating user: {e}")
        return None

def test_login():
    print("\n=== Testing Login ===")
    from django.contrib.auth import authenticate
    
    user = authenticate(email='admin@desa.co.id', password='admin123')
    if user:
        print(f"✓ Authentication successful for: {user.email}")
        print(f"  - Username: {user.username}")
        print(f"  - Role: {user.role}")
    else:
        print("✗ Authentication failed")

if __name__ == '__main__':
    user = create_admin_co_id()
    if user:
        test_login()
    
    print("\n=== All Users ===")
    for user in User.objects.all():
        print(f"- {user.username} ({user.email}) - Active: {user.is_active}")