from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from decimal import Decimal

User = get_user_model()

class Transaction(models.Model):
    TYPE_CHOICES = [
        ('pendapatan', 'Pendapatan'),
        ('pengeluaran', 'Pengeluaran'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('approved', 'Disetujui'),
        ('rejected', 'Ditolak'),
    ]
    
    # Unit Type Choices
    UNIT_TYPE_CHOICES = [
        ('pcs', 'Pieces'),
        ('lbr', 'Lembar'),
        ('kg', 'Kilogram'),
        ('m', 'Meter'),
        ('ltr', 'Liter'),
        ('box', 'Box'),
        ('unit', 'Unit'),
        ('set', 'Set'),
        ('pack', 'Pack'),
        ('roll', 'Roll'),
    ]
    
    # Basic Information
    title = models.CharField(max_length=200, verbose_name='Judul Transaksi')
    description = models.TextField(blank=True, null=True, verbose_name='Deskripsi')
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name='Jenis')
    
    # Unit-based pricing fields
    unit_price = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        validators=[MinValueValidator(Decimal('0.01'))],
        blank=True,
        null=True,
        verbose_name='Harga Satuan'
    )
    unit_type = models.CharField(
        max_length=10, 
        choices=UNIT_TYPE_CHOICES, 
        blank=True, 
        null=True,
        verbose_name='Jenis Satuan'
    )
    quantity = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        validators=[MinValueValidator(Decimal('0.01'))],
        blank=True,
        null=True,
        verbose_name='Jumlah'
    )
    
    # Total amount (can be calculated or manually entered)
    amount = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Total Jumlah'
    )
    date = models.DateField(verbose_name='Tanggal Transaksi')
    
    # Relationships
    category = models.ForeignKey(
        'categories.Category', 
        on_delete=models.PROTECT, 
        related_name='transactions',
        verbose_name='Kategori'
    )
    
    # Status and Approval
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='Status')
    
    # File Attachments
    receipt_file = models.FileField(
        upload_to='receipts/%Y/%m/', 
        blank=True, 
        null=True,
        verbose_name='File Bukti'
    )
    
    # Audit Fields
    created_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='created_transactions',
        verbose_name='Dibuat Oleh'
    )
    approved_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='approved_transactions',
        verbose_name='Disetujui Oleh'
    )
    approved_at = models.DateTimeField(blank=True, null=True, verbose_name='Tanggal Persetujuan')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Additional Fields
    reference_number = models.CharField(
        max_length=50, 
        blank=True, 
        null=True,
        verbose_name='Nomor Referensi'
    )
    notes = models.TextField(blank=True, null=True, verbose_name='Catatan')
    
    class Meta:
        db_table = 'transactions'
        verbose_name = 'Transaksi'
        verbose_name_plural = 'Transaksi'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['date']),
            models.Index(fields=['type']),
            models.Index(fields=['status']),
            models.Index(fields=['category']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.get_type_display()} - Rp {self.amount:,.2f}"
    
    @property
    def formatted_amount(self):
        """Return formatted amount with currency"""
        return f"Rp {self.amount:,.2f}"
    
    @property
    def is_approved(self):
        """Check if transaction is approved"""
        return self.status == 'approved'
    
    @property
    def is_pending(self):
        """Check if transaction is pending approval"""
        return self.status == 'draft'
    
    @property
    def created_by_role(self):
        """Get the role display of the user who created this transaction"""
        if self.created_by:
            return self.created_by.get_role_display()
        return None
    
    def can_be_approved(self):
        """Check if transaction can be approved"""
        return self.status == 'draft'
    
    def approve(self, approved_by_user):
        """Approve the transaction"""
        from django.utils import timezone
        self.status = 'approved'
        self.approved_by = approved_by_user
        self.approved_at = timezone.now()
        self.save()
    
    def reject(self):
        """Reject the transaction"""
        self.status = 'rejected'
        self.approved_by = None
        self.approved_at = None
        self.save()
    
    def calculate_total_amount(self):
        """Calculate total amount from unit_price and quantity"""
        if self.unit_price and self.quantity:
            return self.unit_price * self.quantity
        return None
    
    @property
    def has_unit_pricing(self):
        """Check if transaction uses unit-based pricing"""
        return bool(self.unit_price and self.quantity and self.unit_type)
    
    @property
    def unit_display(self):
        """Get display text for unit information"""
        if self.has_unit_pricing:
            return f"{self.quantity} {self.get_unit_type_display()}"
        return None
    
    def save(self, *args, **kwargs):
        # Ensure type matches category type
        if self.category and self.type != self.category.type:
            self.type = self.category.type
        
        # Auto-calculate amount if unit pricing is used and amount is not manually set
        if self.unit_price and self.quantity and not kwargs.get('skip_auto_calculation', False):
            calculated_amount = self.calculate_total_amount()
            if calculated_amount:
                self.amount = calculated_amount
        
        super().save(*args, **kwargs)
    
    @classmethod
    def get_monthly_summary(cls, year, month):
        """Get monthly summary of transactions"""
        from django.db.models import Sum, Count
        
        queryset = cls.objects.filter(
            date__year=year,
            date__month=month
        )
        
        pendapatan = queryset.filter(type='pendapatan').aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        pengeluaran = queryset.filter(type='pengeluaran').aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        return {
            'pendapatan': {
                'total': pendapatan['total'] or 0,
                'count': pendapatan['count'] or 0
            },
            'pengeluaran': {
                'total': pengeluaran['total'] or 0,
                'count': pengeluaran['count'] or 0
            },
            'saldo': (pendapatan['total'] or 0) - (pengeluaran['total'] or 0)
        }
    
    @classmethod
    def get_yearly_summary(cls, year):
        """Get yearly summary of transactions"""
        from django.db.models import Sum, Count
        
        queryset = cls.objects.filter(
            date__year=year
        )
        
        pendapatan = queryset.filter(type='pendapatan').aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        pengeluaran = queryset.filter(type='pengeluaran').aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        return {
            'pendapatan': {
                'total': pendapatan['total'] or 0,
                'count': pendapatan['count'] or 0
            },
            'pengeluaran': {
                'total': pengeluaran['total'] or 0,
                'count': pengeluaran['count'] or 0
            },
            'saldo': (pendapatan['total'] or 0) - (pengeluaran['total'] or 0)
        }
