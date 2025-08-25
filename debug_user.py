import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

try:
    user = User.objects.get(username='admin1')
    print(f'Email: {user.email}')
    print(f'Username: {user.username}')
    print(f'Is Active: {user.is_active}')
    print(f'Password check admin123: {user.check_password("admin123")}')
    
    # Test with different passwords
    print(f'Password check admin: {user.check_password("admin")}')
    print(f'Password check 123: {user.check_password("123")}')
    
except User.DoesNotExist:
    print('User admin1 not found')