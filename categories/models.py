from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Category(models.Model):
    TYPE_CHOICES = [
        ('pendapatan', 'Pendapatan'),
        ('pengeluaran', 'Pengeluaran'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='Nama Kategori')
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name='Jenis')
    description = models.TextField(blank=True, null=True, verbose_name='Deskripsi')
    is_active = models.BooleanField(default=True, verbose_name='Aktif')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_categories')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'categories'
        verbose_name = 'Kategori'
        verbose_name_plural = 'Kategori'
        unique_together = ['name', 'type']
        ordering = ['type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"
    
    @property
    def transaction_count(self):
        """Get total number of transactions in this category"""
        return self.transactions.count()
    
    @property
    def total_amount(self):
        """Get total amount of transactions in this category"""
        from django.db.models import Sum
        total = self.transactions.aggregate(total=Sum('amount'))['total']
        return total or 0
    
    def get_monthly_total(self, year, month):
        """Get total amount for specific month"""
        from django.db.models import Sum
        total = self.transactions.filter(
            date__year=year,
            date__month=month
        ).aggregate(total=Sum('amount'))['total']
        return total or 0
