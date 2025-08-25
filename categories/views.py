from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import datetime

from .models import Category
from .serializers import (
    CategorySerializer,
    CategoryListSerializer,
    CategoryCreateSerializer,
    CategoryUpdateSerializer,
    CategoryStatsSerializer
)

class CategoryListCreateView(generics.ListCreateAPIView):
    """List all categories or create a new category"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = Category.objects.all().order_by('type', 'name')
        
        # Filter by type if specified
        category_type = self.request.query_params.get('type')
        if category_type in ['pendapatan', 'pengeluaran']:
            queryset = queryset.filter(type=category_type)
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # Search by name
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CategoryCreateSerializer
        return CategoryListSerializer
    
    def perform_create(self, serializer):
        # Check permissions
        user = self.request.user
        if user.role not in ['admin_desa', 'bendahara']:
            raise permissions.PermissionDenied(
                "Hanya admin dan bendahara yang dapat membuat kategori"
            )
        serializer.save()

class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a category"""
    queryset = Category.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return CategoryUpdateSerializer
        return CategorySerializer
    
    def perform_update(self, serializer):
        # Check permissions
        user = self.request.user
        if user.role not in ['admin_desa', 'bendahara']:
            raise permissions.PermissionDenied(
                "Hanya admin dan bendahara yang dapat mengubah kategori"
            )
        serializer.save()
    
    def perform_destroy(self, instance):
        # Check permissions
        user = self.request.user
        if user.role not in ['admin_desa', 'bendahara']:
            raise permissions.PermissionDenied(
                "Hanya admin dan bendahara yang dapat menghapus kategori"
            )
        
        # Check if category has transactions
        if instance.transactions.exists():
            raise permissions.PermissionDenied(
                "Tidak dapat menghapus kategori yang memiliki transaksi. "
                "Nonaktifkan kategori sebagai gantinya."
            )
        
        instance.delete()

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def category_stats(request):
    """Get category statistics"""
    from transactions.models import Transaction
    
    # Get query parameters
    year = request.GET.get('year', timezone.now().year)
    month = request.GET.get('month')
    category_type = request.GET.get('type')  # 'pendapatan' or 'pengeluaran'
    
    try:
        year = int(year)
        if month:
            month = int(month)
    except ValueError:
        return Response(
            {'error': 'Invalid year or month parameter'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Base queryset for approved transactions
    transactions_qs = Transaction.objects.filter(
        status='approved',
        date__year=year
    )
    
    if month:
        transactions_qs = transactions_qs.filter(date__month=month)
    
    if category_type:
        transactions_qs = transactions_qs.filter(type=category_type)
    
    # Get category statistics
    category_stats = transactions_qs.values(
        'category__id',
        'category__name',
        'category__type'
    ).annotate(
        total_amount=Sum('amount'),
        transaction_count=Count('id')
    ).order_by('-total_amount')
    
    # Calculate total for percentage
    total_amount = sum(stat['total_amount'] or 0 for stat in category_stats)
    
    # Add percentage to each category
    stats_with_percentage = []
    for stat in category_stats:
        amount = stat['total_amount'] or 0
        percentage = (amount / total_amount * 100) if total_amount > 0 else 0
        
        stats_with_percentage.append({
            'category_id': stat['category__id'],
            'category_name': stat['category__name'],
            'category_type': stat['category__type'],
            'total_amount': amount,
            'transaction_count': stat['transaction_count'],
            'percentage': round(percentage, 2)
        })
    
    return Response({
        'year': year,
        'month': month,
        'type': category_type,
        'total_amount': total_amount,
        'categories': stats_with_percentage
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def category_monthly_trend(request, category_id):
    """Get monthly trend for a specific category"""
    from transactions.models import Transaction
    
    try:
        category = Category.objects.get(id=category_id)
    except Category.DoesNotExist:
        return Response(
            {'error': 'Category not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    year = request.GET.get('year', timezone.now().year)
    try:
        year = int(year)
    except ValueError:
        return Response(
            {'error': 'Invalid year parameter'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get monthly data for the category
    monthly_data = []
    for month in range(1, 13):
        monthly_total = category.get_monthly_total(year, month)
        transaction_count = Transaction.objects.filter(
            category=category,
            status='approved',
            date__year=year,
            date__month=month
        ).count()
        
        monthly_data.append({
            'month': month,
            'year': year,
            'total_amount': float(monthly_total),
            'transaction_count': transaction_count
        })
    
    return Response({
        'category': {
            'id': category.id,
            'name': category.name,
            'type': category.type
        },
        'year': year,
        'monthly_data': monthly_data
    })

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def toggle_category_status(request, category_id):
    """Toggle category active status"""
    try:
        category = Category.objects.get(id=category_id)
    except Category.DoesNotExist:
        return Response(
            {'error': 'Category not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check permissions
    user = request.user
    if user.role not in ['admin_desa', 'bendahara']:
        raise permissions.PermissionDenied(
            "Hanya admin dan bendahara yang dapat mengubah status kategori"
        )
    
    category.is_active = not category.is_active
    category.save()
    
    return Response({
        'message': f"Kategori {'diaktifkan' if category.is_active else 'dinonaktifkan'}",
        'is_active': category.is_active
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def category_options(request):
    """Get category options for forms"""
    category_type = request.GET.get('type')
    
    queryset = Category.objects.filter(is_active=True)
    if category_type in ['pendapatan', 'pengeluaran']:
        queryset = queryset.filter(type=category_type)
    
    categories = queryset.values('id', 'name', 'type').order_by('type', 'name')
    
    return Response({
        'categories': list(categories)
    })
