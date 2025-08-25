#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from users.models import User

print("=== Checking Users in Database ===")

# Get all users
users = User.objects.all()
print(f"Total users: {users.count()}")

if users.count() == 0:
    print("No users found in database!")
else:
    print("\nUser details:")
    for user in users:
        print(f"ID: {user.id}")
        print(f"Username: {user.username}")
        print(f"Email: {user.email}")
        print(f"Role: {user.role}")
        print(f"Is Active: {user.is_active}")
        print(f"Is Superuser: {user.is_superuser}")
        print(f"Has usable password: {user.has_usable_password()}")
        print("-" * 40)

# Check for admin users specifically
admin_users = User.objects.filter(role='admin_desa')
print(f"\nAdmin users: {admin_users.count()}")

if admin_users.count() == 0:
    print("No admin users found!")
    print("\nCreating admin user...")
    
    # Create admin user
    admin_user = User.objects.create_user(
        username='admin',
        email='admin@sikeudes.com',
        password='admin123',
        first_name='Admin',
        last_name='Desa',
        role='admin_desa',
        is_superuser=True,
        is_staff=True
    )
    print(f"Admin user created: {admin_user.username} ({admin_user.email})")
else:
    print("\nAdmin user details:")
    for admin in admin_users:
        print(f"Username: {admin.username}")
        print(f"Email: {admin.email}")
        print(f"Password usable: {admin.has_usable_password()}")
        
        # Test password
        if admin.check_password('admin123'):
            print("Password 'admin123' is correct")
        else:
            print("Password 'admin123' is incorrect")
            print("Setting password to 'admin123'...")
            admin.set_password('admin123')
            admin.save()
            print("Password updated!")
        print("-" * 40)

print("\n=== Check Complete ===")