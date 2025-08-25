from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Category

User = get_user_model()

class CategorySerializer(serializers.ModelSerializer):
    """Serializer for Category model"""
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    transaction_count = serializers.ReadOnlyField()
    total_amount = serializers.ReadOnlyField()
    
    class Meta:
        model = Category
        fields = [
            'id', 'name', 'type', 'description', 'is_active',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
            'transaction_count', 'total_amount'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']
    
    def validate_name(self, value):
        """Validate category name uniqueness within type"""
        category_type = self.initial_data.get('type')
        if not category_type:
            category_type = self.instance.type if self.instance else None
        
        # Check for existing category with same name and type
        queryset = Category.objects.filter(name__iexact=value, type=category_type)
        
        # Exclude current instance if updating
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise serializers.ValidationError(
                f"Kategori dengan nama '{value}' sudah ada untuk jenis {category_type}."
            )
        
        return value
    
    def create(self, validated_data):
        """Create category with current user as creator"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['created_by'] = request.user
        return super().create(validated_data)

class CategoryListSerializer(serializers.ModelSerializer):
    """Simplified serializer for category list"""
    transaction_count = serializers.ReadOnlyField()
    total_amount = serializers.ReadOnlyField()
    
    class Meta:
        model = Category
        fields = [
            'id', 'name', 'type', 'description', 'is_active',
            'transaction_count', 'total_amount', 'created_at'
        ]

class CategoryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating categories"""
    
    class Meta:
        model = Category
        fields = ['name', 'type', 'description', 'is_active']
    
    def validate_name(self, value):
        """Validate category name uniqueness within type"""
        category_type = self.initial_data.get('type')
        
        if Category.objects.filter(name__iexact=value, type=category_type).exists():
            raise serializers.ValidationError(
                f"Kategori dengan nama '{value}' sudah ada untuk jenis {category_type}."
            )
        
        return value
    
    def create(self, validated_data):
        """Create category with current user as creator"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['created_by'] = request.user
        return super().create(validated_data)

class CategoryUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating categories"""
    
    class Meta:
        model = Category
        fields = ['name', 'description', 'is_active']
        # Type cannot be changed after creation to maintain data integrity
    
    def validate_name(self, value):
        """Validate category name uniqueness within type"""
        if not self.instance:
            return value
        
        # Check for existing category with same name and type (excluding current)
        queryset = Category.objects.filter(
            name__iexact=value, 
            type=self.instance.type
        ).exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise serializers.ValidationError(
                f"Kategori dengan nama '{value}' sudah ada untuk jenis {self.instance.get_type_display()}."
            )
        
        return value

class CategoryStatsSerializer(serializers.Serializer):
    """Serializer for category statistics"""
    category_id = serializers.IntegerField()
    category_name = serializers.CharField()
    category_type = serializers.CharField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    transaction_count = serializers.IntegerField()
    percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    
class CategoryMonthlyStatsSerializer(serializers.Serializer):
    """Serializer for category monthly statistics"""
    month = serializers.IntegerField()
    year = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    transaction_count = serializers.IntegerField()