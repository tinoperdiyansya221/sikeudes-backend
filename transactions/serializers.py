from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from decimal import Decimal

from .models import Transaction
from categories.models import Category
from users.models import User

class TransactionSerializer(serializers.ModelSerializer):
    """Full transaction serializer with all fields"""
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_type = serializers.CharField(source='category.type', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    created_by_role = serializers.CharField(source='created_by.get_role_display', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.get_full_name', read_only=True)
    formatted_amount = serializers.CharField(source='formatted_amount', read_only=True)
    is_approved = serializers.BooleanField(source='is_approved', read_only=True)
    can_be_approved = serializers.BooleanField(source='can_be_approved', read_only=True)
    has_unit_pricing = serializers.BooleanField(source='has_unit_pricing', read_only=True)
    unit_display = serializers.CharField(source='unit_display', read_only=True)
    receipt_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Transaction
        fields = [
            'id', 'title', 'description', 'type', 'amount', 'formatted_amount',
            'unit_price', 'unit_type', 'quantity', 'has_unit_pricing', 'unit_display',
            'date', 'category', 'category_name', 'category_type', 'status',
            'receipt_file', 'receipt_url', 'reference_number', 'notes',
            'created_by', 'created_by_name', 'created_by_role', 'approved_by', 'approved_by_name',
            'approved_at', 'created_at', 'updated_at', 'is_approved', 'can_be_approved'
        ]
        read_only_fields = [
            'id', 'created_by', 'approved_by', 'approved_at', 
            'created_at', 'updated_at', 'reference_number'
        ]
    
    def get_receipt_url(self, obj):
        if obj.receipt_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.receipt_file.url)
        return None
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Jumlah harus lebih besar dari 0")
        if value > Decimal('999999999999.99'):
            raise serializers.ValidationError("Jumlah terlalu besar")
        return value
    
    def validate_date(self, value):
        if value > timezone.now().date():
            raise serializers.ValidationError("Tanggal tidak boleh di masa depan")
        return value
    
    def validate_category(self, value):
        if not value.is_active:
            raise serializers.ValidationError("Kategori tidak aktif")
        return value
    
    def validate_unit_price(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Harga satuan harus lebih besar dari 0")
        return value
    
    def validate_quantity(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Jumlah harus lebih besar dari 0")
        return value
    
    def validate(self, attrs):
        # Validate category type matches transaction type if both are provided
        if 'category' in attrs and 'type' in attrs:
            if attrs['category'].type != attrs['type']:
                raise serializers.ValidationError({
                    'category': 'Tipe kategori harus sesuai dengan tipe transaksi'
                })
        elif 'category' in attrs:
            # If only category is provided, check against current type
            if attrs['category'].type != self.instance.type:
                raise serializers.ValidationError({
                    'category': 'Tipe kategori harus sesuai dengan tipe transaksi'
                })
        
        # Validate unit pricing consistency
        unit_price = attrs.get('unit_price', self.instance.unit_price if self.instance else None)
        unit_type = attrs.get('unit_type', self.instance.unit_type if self.instance else None)
        quantity = attrs.get('quantity', self.instance.quantity if self.instance else None)
        amount = attrs.get('amount', self.instance.amount if self.instance else None)
        
        # If using unit pricing, all unit fields should be provided
        if any([unit_price, unit_type, quantity]):
            if not all([unit_price, unit_type, quantity]):
                raise serializers.ValidationError(
                    "Jika menggunakan harga satuan, semua field (harga satuan, jenis satuan, jumlah) harus diisi"
                )
            
            # Calculate expected amount
            calculated_amount = unit_price * quantity
            if amount and abs(amount - calculated_amount) > Decimal('0.01'):
                raise serializers.ValidationError({
                    'amount': f'Total jumlah harus sesuai dengan perhitungan: {unit_price} x {quantity} = {calculated_amount}'
                })
        
        return attrs

class CategoryListSerializer(serializers.ModelSerializer):
    """Nested serializer for category in transaction lists"""
    class Meta:
        model = Category
        fields = ['id', 'name', 'type']

class TransactionListSerializer(serializers.ModelSerializer):
    """Simplified serializer for transaction lists"""
    category = CategoryListSerializer(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    created_by_role = serializers.CharField(read_only=True)
    formatted_amount = serializers.CharField(read_only=True)
    is_approved = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Transaction
        fields = [
            'id', 'title', 'type', 'amount', 'formatted_amount', 'date',
            'category', 'category_name', 'status', 'created_by_name', 'created_by_role', 'created_at', 'is_approved'
        ]

class TransactionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating transactions"""
    
    class Meta:
        model = Transaction
        fields = [
            'title', 'description', 'type', 'amount', 'date',
            'unit_price', 'unit_type', 'quantity',
            'category', 'receipt_file', 'notes'
        ]
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Jumlah harus lebih besar dari 0")
        if value > Decimal('999999999999.99'):
            raise serializers.ValidationError("Jumlah terlalu besar")
        return value
    
    def validate_date(self, value):
        if value > timezone.now().date():
            raise serializers.ValidationError("Tanggal tidak boleh di masa depan")
        return value
    
    def validate_category(self, value):
        if not value.is_active:
            raise serializers.ValidationError("Kategori tidak aktif")
        return value
    
    def validate_unit_price(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Harga satuan harus lebih besar dari 0")
        return value
    
    def validate_quantity(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Jumlah harus lebih besar dari 0")
        return value
    
    def validate(self, attrs):
        # Validate category type matches transaction type
        if attrs['category'].type != attrs['type']:
            raise serializers.ValidationError({
                'category': 'Tipe kategori harus sesuai dengan tipe transaksi'
            })
        
        # Validate unit pricing consistency
        unit_price = attrs.get('unit_price')
        unit_type = attrs.get('unit_type')
        quantity = attrs.get('quantity')
        amount = attrs.get('amount')
        
        # If using unit pricing, all unit fields should be provided
        if any([unit_price, unit_type, quantity]):
            if not all([unit_price, unit_type, quantity]):
                raise serializers.ValidationError(
                    "Jika menggunakan harga satuan, semua field (harga satuan, jenis satuan, jumlah) harus diisi"
                )
            
            # Calculate expected amount
            calculated_amount = unit_price * quantity
            if amount and abs(amount - calculated_amount) > Decimal('0.01'):
                raise serializers.ValidationError({
                    'amount': f'Total jumlah harus sesuai dengan perhitungan: {unit_price} x {quantity} = {calculated_amount}'
                })
        
        return attrs
    
    def create(self, validated_data):
        # Set created_by to current user and status to approved
        validated_data['created_by'] = self.context['request'].user
        validated_data['status'] = 'approved'
        return super().create(validated_data)

class TransactionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating transactions"""
    
    class Meta:
        model = Transaction
        fields = [
            'title', 'description', 'amount', 'date',
            'unit_price', 'unit_type', 'quantity',
            'category', 'receipt_file', 'notes'
        ]
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Jumlah harus lebih besar dari 0")
        if value > Decimal('999999999999.99'):
            raise serializers.ValidationError("Jumlah terlalu besar")
        return value
    
    def validate_date(self, value):
        if value > timezone.now().date():
            raise serializers.ValidationError("Tanggal tidak boleh di masa depan")
        return value
    
    def validate_category(self, value):
        if not value.is_active:
            raise serializers.ValidationError("Kategori tidak aktif")
        return value
    
    def validate(self, attrs):
        instance = self.instance
        
        # Check if transaction can be updated
        if instance.status == 'approved':
            raise serializers.ValidationError(
                "Transaksi yang sudah disetujui tidak dapat diubah"
            )
        
        # Validate category type matches transaction type if both are being updated
        category = attrs.get('category', instance.category)
        transaction_type = instance.type  # Type cannot be changed
        
        if category.type != transaction_type:
            raise serializers.ValidationError({
                'category': 'Tipe kategori harus sesuai dengan tipe transaksi'
            })
        
        return attrs

class TransactionApprovalSerializer(serializers.Serializer):
    """Serializer for transaction approval/rejection"""
    action = serializers.ChoiceField(choices=['approve', 'reject'])
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True)
    
    def validate(self, attrs):
        transaction_obj = self.context['transaction']
        user = self.context['request'].user
        
        # Check if user can approve transactions
        if user.role not in ['admin_desa', 'bendahara']:
            raise serializers.ValidationError(
                "Hanya admin dan bendahara yang dapat menyetujui transaksi"
            )
        
        # Check if transaction can be approved
        if not transaction_obj.can_be_approved():
            raise serializers.ValidationError(
                "Transaksi tidak dapat disetujui dalam status saat ini"
            )
        
        # User cannot approve their own transaction
        if transaction_obj.created_by == user:
            raise serializers.ValidationError(
                "Anda tidak dapat menyetujui transaksi yang Anda buat sendiri"
            )
        
        return attrs

class TransactionStatsSerializer(serializers.Serializer):
    """Serializer for transaction statistics"""
    total_pendapatan = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_pengeluaran = serializers.DecimalField(max_digits=15, decimal_places=2)
    saldo = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_transactions = serializers.IntegerField()
    pending_transactions = serializers.IntegerField()
    approved_transactions = serializers.IntegerField()
    rejected_transactions = serializers.IntegerField()

class MonthlyTransactionSerializer(serializers.Serializer):
    """Serializer for monthly transaction data"""
    month = serializers.IntegerField()
    year = serializers.IntegerField()
    total_pendapatan = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_pengeluaran = serializers.DecimalField(max_digits=15, decimal_places=2)
    saldo = serializers.DecimalField(max_digits=15, decimal_places=2)
    transaction_count = serializers.IntegerField()

class TransactionSummarySerializer(serializers.Serializer):
    """Serializer for transaction summary reports"""
    period = serializers.CharField()
    total_pendapatan = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_pengeluaran = serializers.DecimalField(max_digits=15, decimal_places=2)
    saldo = serializers.DecimalField(max_digits=15, decimal_places=2)
    transaction_count = serializers.IntegerField()
    categories = serializers.ListField(child=serializers.DictField())
    monthly_data = serializers.ListField(child=MonthlyTransactionSerializer(), required=False)