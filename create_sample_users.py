#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sikeudes.settings')
django.setup()

from users.models import User
from django.contrib.auth.hashers import make_password

def create_sample_users():
    # Sample user untuk role bendahara
    bendahara_data = {
        'username': 'bendahara_desa',
        'email': 'bendahara@desa.go.id',
        'first_name': 'Siti',
        'last_name': 'Rahayu',
        'phone': '081234567890',
        'address': 'Jl. Desa Makmur No. 15, RT 02/RW 03',
        'role': 'bendahara',
        'password': make_password('password123'),
        'is_active': True
    }
    
    # Sample user untuk role perangkat_desa
    perangkat_data = {
        'username': 'perangkat_desa',
        'email': 'perangkat@desa.go.id',
        'first_name': 'Ahmad',
        'last_name': 'Wijaya',
        'phone': '081234567891',
        'address': 'Jl. Desa Sejahtera No. 25, RT 01/RW 02',
        'role': 'perangkat_desa',
        'password': make_password('password123'),
        'is_active': True
    }
    
    try:
        # Cek apakah user sudah ada
        if not User.objects.filter(username='bendahara_desa').exists():
            bendahara = User.objects.create(**bendahara_data)
            print(f"✓ User bendahara berhasil dibuat: {bendahara.username}")
        else:
            print("✓ User bendahara sudah ada")
            
        if not User.objects.filter(username='perangkat_desa').exists():
            perangkat = User.objects.create(**perangkat_data)
            print(f"✓ User perangkat desa berhasil dibuat: {perangkat.username}")
        else:
            print("✓ User perangkat desa sudah ada")
            
        print("\n=== Sample Users Created Successfully ===")
        print("Bendahara - Username: bendahara_desa, Password: password123")
        print("Perangkat Desa - Username: perangkat_desa, Password: password123")
        
    except Exception as e:
        print(f"Error creating users: {e}")

if __name__ == '__main__':
    create_sample_users()