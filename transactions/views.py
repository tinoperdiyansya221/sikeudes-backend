from rest_framework import generics, permissions, status, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from datetime import datetime, timedelta
from decimal import Decimal

from .models import Transaction
from .serializers import (
    TransactionSerializer,
    TransactionListSerializer,
    TransactionCreateSerializer,
    TransactionUpdateSerializer,
    TransactionApprovalSerializer,
    TransactionStatsSerializer,
    MonthlyTransactionSerializer,
    TransactionSummarySerializer
)
from categories.models import Category

class TransactionListCreateView(generics.ListCreateAPIView):
    """List all transactions or create a new transaction"""
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['type', 'status', 'category', 'created_by']
    search_fields = ['title', 'description', 'reference_number']
    ordering_fields = ['date', 'amount', 'created_at']
    ordering = ['-date', '-created_at']
    
    def get_queryset(self):
        queryset = Transaction.objects.select_related(
            'category', 'created_by', 'approved_by'
        ).all()
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                queryset = queryset.filter(date__gte=start_date)
            except ValueError:
                pass
        
        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                queryset = queryset.filter(date__lte=end_date)
            except ValueError:
                pass
        
        # Filter by amount range
        min_amount = self.request.query_params.get('min_amount')
        max_amount = self.request.query_params.get('max_amount')
        
        if min_amount:
            try:
                min_amount = Decimal(min_amount)
                queryset = queryset.filter(amount__gte=min_amount)
            except (ValueError, TypeError):
                pass
        
        if max_amount:
            try:
                max_amount = Decimal(max_amount)
                queryset = queryset.filter(amount__lte=max_amount)
            except (ValueError, TypeError):
                pass
        
        # Role-based filtering
        user = self.request.user
        if user.role == 'perangkat_desa':
            # Perangkat desa can only see their own transactions
            queryset = queryset.filter(created_by=user)
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TransactionCreateSerializer
        return TransactionListSerializer
    
    def perform_create(self, serializer):
        serializer.save()

class TransactionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a transaction"""
    queryset = Transaction.objects.select_related(
        'category', 'created_by', 'approved_by'
    ).all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return TransactionUpdateSerializer
        return TransactionSerializer
    
    def get_object(self):
        obj = super().get_object()
        user = self.request.user
        
        # Check permissions for viewing
        if user.role == 'perangkat_desa' and obj.created_by != user:
            raise PermissionDenied(
                "Anda hanya dapat melihat transaksi yang Anda buat"
            )
        
        return obj
    
    def perform_update(self, serializer):
        transaction_obj = self.get_object()
        user = self.request.user
        
        # Check permissions for updating
        if user.role == 'perangkat_desa' and transaction_obj.created_by != user:
            raise PermissionDenied(
                "Anda hanya dapat mengubah transaksi yang Anda buat"
            )
        
        # Admin and bendahara can update any transaction (if not approved)
        # Perangkat desa can only update their own transactions
        if transaction_obj.status == 'approved':
            raise PermissionDenied(
                "Transaksi yang sudah disetujui tidak dapat diubah"
            )
        
        serializer.save()
    
    def perform_destroy(self, instance):
        user = self.request.user
        
        # Check permissions for deleting
        if user.role == 'perangkat_desa' and instance.created_by != user:
            raise PermissionDenied(
                "Anda hanya dapat menghapus transaksi yang Anda buat"
            )
        
        # Only admin_desa can delete approved transactions
        if instance.status == 'approved' and user.role != 'admin_desa':
            raise PermissionDenied(
                "Transaksi yang sudah disetujui hanya dapat dihapus oleh admin"
            )
        
        instance.delete()

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def approve_transaction(request, transaction_id):
    """Approve or reject a transaction"""
    try:
        transaction_obj = Transaction.objects.get(id=transaction_id)
    except Transaction.DoesNotExist:
        return Response(
            {'error': 'Transaction not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )
    
    serializer = TransactionApprovalSerializer(
        data=request.data,
        context={'transaction': transaction_obj, 'request': request}
    )
    
    if serializer.is_valid():
        action = serializer.validated_data['action']
        notes = serializer.validated_data.get('notes', '')
        
        if action == 'approve':
            transaction_obj.approve(request.user)
            # Save notes separately if needed
            if notes:
                transaction_obj.notes = notes
                transaction_obj.save()
            message = 'Transaksi berhasil disetujui'
        else:
            transaction_obj.reject()
            # Save notes separately if needed
            if notes:
                transaction_obj.notes = notes
                transaction_obj.save()
            message = 'Transaksi berhasil ditolak'
        
        return Response({
            'message': message,
            'status': transaction_obj.status,
            'approved_by': transaction_obj.approved_by.get_full_name() if transaction_obj.approved_by else None,
            'approved_at': transaction_obj.approved_at
        })
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def transaction_stats(request):
    """Get transaction statistics"""
    # Get query parameters
    year = request.GET.get('year', timezone.now().year)
    month = request.GET.get('month')
    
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
    queryset = Transaction.objects.filter(
        status='approved',
        date__year=year
    )
    
    if month:
        queryset = queryset.filter(date__month=month)
    
    # Role-based filtering
    user = request.user
    if user.role == 'perangkat_desa':
        queryset = queryset.filter(created_by=user)
    
    # Calculate statistics
    pendapatan = queryset.filter(type='pendapatan').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')
    
    pengeluaran = queryset.filter(type='pengeluaran').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')
    
    saldo = pendapatan - pengeluaran
    
    # Transaction counts
    all_transactions = Transaction.objects.filter(date__year=year)
    if month:
        all_transactions = all_transactions.filter(date__month=month)
    if user.role == 'perangkat_desa':
        all_transactions = all_transactions.filter(created_by=user)
    
    total_transactions = all_transactions.count()
    pending_transactions = all_transactions.filter(status='draft').count()
    approved_transactions = all_transactions.filter(status='approved').count()
    rejected_transactions = all_transactions.filter(status='rejected').count()
    
    stats_data = {
        'total_pendapatan': pendapatan,
        'total_pengeluaran': pengeluaran,
        'saldo': saldo,
        'total_transactions': total_transactions,
        'pending_transactions': pending_transactions,
        'approved_transactions': approved_transactions,
        'rejected_transactions': rejected_transactions
    }
    
    serializer = TransactionStatsSerializer(stats_data)
    return Response({
        'year': year,
        'month': month,
        'stats': serializer.data
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def monthly_summary(request):
    """Get monthly transaction summary for the year"""
    year = request.GET.get('year', timezone.now().year)
    
    try:
        year = int(year)
    except ValueError:
        return Response(
            {'error': 'Invalid year parameter'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user = request.user
    monthly_data = []
    
    for month in range(1, 13):
        # Base queryset for approved transactions
        queryset = Transaction.objects.filter(
            status='approved',
            date__year=year,
            date__month=month
        )
        
        # Role-based filtering
        if user.role == 'perangkat_desa':
            queryset = queryset.filter(created_by=user)
        
        # Calculate monthly totals
        pendapatan = queryset.filter(type='pendapatan').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        
        pengeluaran = queryset.filter(type='pengeluaran').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        
        saldo = pendapatan - pengeluaran
        transaction_count = queryset.count()
        
        monthly_data.append({
            'month': month,
            'year': year,
            'total_pendapatan': pendapatan,
            'total_pengeluaran': pengeluaran,
            'saldo': saldo,
            'transaction_count': transaction_count
        })
    
    serializer = MonthlyTransactionSerializer(monthly_data, many=True)
    return Response({
        'year': year,
        'monthly_data': serializer.data
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def transaction_summary(request):
    """Get comprehensive transaction summary"""
    year = request.GET.get('year', timezone.now().year)
    month = request.GET.get('month')
    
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
    queryset = Transaction.objects.filter(
        status='approved',
        date__year=year
    )
    
    if month:
        queryset = queryset.filter(date__month=month)
        period = f"{year}-{month:02d}"
    else:
        period = str(year)
    
    # Role-based filtering
    user = request.user
    if user.role == 'perangkat_desa':
        queryset = queryset.filter(created_by=user)
    
    # Calculate totals
    pendapatan = queryset.filter(type='pendapatan').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')
    
    pengeluaran = queryset.filter(type='pengeluaran').aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')
    
    saldo = pendapatan - pengeluaran
    transaction_count = queryset.count()
    
    # Category breakdown
    category_stats = queryset.values(
        'category__id',
        'category__name',
        'category__type'
    ).annotate(
        total_amount=Sum('amount'),
        transaction_count=Count('id')
    ).order_by('-total_amount')
    
    categories = []
    for stat in category_stats:
        categories.append({
            'category_id': stat['category__id'],
            'category_name': stat['category__name'],
            'category_type': stat['category__type'],
            'total_amount': stat['total_amount'],
            'transaction_count': stat['transaction_count']
        })
    
    summary_data = {
        'period': period,
        'total_pendapatan': pendapatan,
        'total_pengeluaran': pengeluaran,
        'saldo': saldo,
        'transaction_count': transaction_count,
        'categories': categories
    }
    
    # Add monthly data if yearly summary
    if not month:
        monthly_data = []
        for m in range(1, 13):
            monthly_queryset = queryset.filter(date__month=m)
            
            monthly_pendapatan = monthly_queryset.filter(type='pendapatan').aggregate(
                total=Sum('amount')
            )['total'] or Decimal('0')
            
            monthly_pengeluaran = monthly_queryset.filter(type='pengeluaran').aggregate(
                total=Sum('amount')
            )['total'] or Decimal('0')
            
            monthly_data.append({
                'month': m,
                'year': year,
                'total_pendapatan': monthly_pendapatan,
                'total_pengeluaran': monthly_pengeluaran,
                'saldo': monthly_pendapatan - monthly_pengeluaran,
                'transaction_count': monthly_queryset.count()
            })
        
        summary_data['monthly_data'] = monthly_data
    
    serializer = TransactionSummarySerializer(summary_data)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def pending_transactions(request):
    """Get transactions pending approval"""
    user = request.user
    
    # Only admin and bendahara can see pending transactions for approval
    if user.role not in ['admin_desa', 'bendahara']:
        return Response(
            {'error': 'Permission denied'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get pending transactions (exclude user's own transactions)
    queryset = Transaction.objects.filter(
        status='draft'
    ).exclude(
        created_by=user
    ).select_related(
        'category', 'created_by'
    ).order_by('-created_at')
    
    serializer = TransactionListSerializer(queryset, many=True)
    return Response({
        'pending_transactions': serializer.data,
        'count': queryset.count()
    })
