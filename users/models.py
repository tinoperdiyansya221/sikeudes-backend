from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin_desa', 'Admin Desa'),
        ('bendahara', 'Bendahara'),
        ('perangkat_desa', 'Perangkat Desa'),
    ]
    
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='perangkat_desa')
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'first_name', 'last_name']
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.get_role_display()})"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()
    
    def has_permission(self, permission):
        """Check if user has specific permission based on role"""
        permissions = {
            'admin_desa': ['view', 'add', 'change', 'delete', 'manage_users', 'view_reports'],
            'bendahara': ['view', 'add', 'change', 'view_reports'],
            'perangkat_desa': ['view'],
        }
        return permission in permissions.get(self.role, [])
