from rest_framework import status, generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

from .serializers import (
    CustomTokenObtainPairSerializer,
    UserRegistrationSerializer,
    UserProfileSerializer,
    ChangePasswordSerializer,
    UserListSerializer
)

User = get_user_model()

class CustomTokenObtainPairView(TokenObtainPairView):
    """Custom JWT login view"""
    serializer_class = CustomTokenObtainPairSerializer
    
    def post(self, request, *args, **kwargs):
        logger.info(f"Login attempt from {request.META.get('REMOTE_ADDR')} with data: {request.data}")
        logger.info(f"Request headers: {dict(request.headers)}")
        
        try:
            response = super().post(request, *args, **kwargs)
            if response.status_code == 200:
                logger.info("Login successful")
            else:
                logger.error(f"Login failed with status {response.status_code}: {response.data}")
            return response
        except Exception as e:
            logger.error(f"Login exception: {str(e)}")
            raise

class CustomTokenRefreshView(TokenRefreshView):
    """Custom JWT refresh view"""
    pass

class LogoutView(APIView):
    """Logout view that blacklists the refresh token"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(
                {"message": "Logout berhasil"}, 
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": "Token tidak valid"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

class UserRegistrationView(generics.CreateAPIView):
    """User registration view (admin only)"""
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def perform_create(self, serializer):
        # Only admin can create users
        if not self.request.user.role == 'admin_desa':
            raise permissions.PermissionDenied("Hanya admin yang dapat membuat user baru")
        serializer.save()

class UserProfileView(generics.RetrieveUpdateAPIView):
    """User profile view"""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user

class ChangePasswordView(APIView):
    """Change password view"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, 
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": "Password berhasil diubah"}, 
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserListView(generics.ListAPIView):
    """User list view (admin only)"""
    queryset = User.objects.all().order_by('-date_joined')
    serializer_class = UserListSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        # Only admin can view all users
        if self.request.user.role != 'admin_desa':
            raise permissions.PermissionDenied("Hanya admin yang dapat melihat daftar user")
        return super().get_queryset()

class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """User detail view (admin only)"""
    queryset = User.objects.all()
    serializer_class = UserListSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        # Only admin can manage users
        if self.request.user.role != 'admin_desa':
            raise permissions.PermissionDenied("Hanya admin yang dapat mengelola user")
        return super().get_queryset()
    
    def perform_destroy(self, instance):
        # Prevent admin from deleting themselves
        if instance == self.request.user:
            raise permissions.PermissionDenied("Tidak dapat menghapus akun sendiri")
        instance.delete()

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_permissions(request):
    """Get user permissions based on role"""
    user = request.user
    permissions_map = {
        'admin_desa': {
            'can_manage_users': True,
            'can_approve_transactions': True,
            'can_view_all_reports': True,
            'can_manage_categories': True,
            'can_export_reports': True,
        },
        'bendahara': {
            'can_manage_users': False,
            'can_approve_transactions': True,
            'can_view_all_reports': True,
            'can_manage_categories': True,
            'can_export_reports': True,
        },
        'perangkat_desa': {
            'can_manage_users': False,
            'can_approve_transactions': False,
            'can_view_all_reports': True,
            'can_manage_categories': False,
            'can_export_reports': False,
        }
    }
    
    user_permissions = permissions_map.get(user.role, {})
    
    return Response({
        'user': {
            'id': user.id,
            'username': user.username,
            'full_name': user.full_name,
            'role': user.role,
            'email': user.email,
        },
        'permissions': user_permissions
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats(request):
    """Get dashboard statistics"""
    from transactions.models import Transaction
    from categories.models import Category
    from django.db.models import Sum, Count
    from django.utils import timezone
    from datetime import datetime, timedelta
    
    # Current month stats
    now = timezone.now()
    current_month = now.month
    current_year = now.year
    
    # Get monthly summary
    monthly_summary = Transaction.get_monthly_summary(current_year, current_month)
    
    # Get yearly summary
    yearly_summary = Transaction.get_yearly_summary(current_year)
    
    # Recent transactions
    recent_transactions = Transaction.objects.select_related('category', 'created_by').order_by('-date')[:5]
    
    recent_transactions_data = []
    for transaction in recent_transactions:
        recent_transactions_data.append({
            'id': transaction.id,
            'title': transaction.title,
            'amount': float(transaction.amount),
            'type': transaction.type,
            'date': transaction.date,
            'category': transaction.category.name,
            'created_by': transaction.created_by.full_name if transaction.created_by else None
        })
    
    # Total transactions count
    total_transactions_count = Transaction.objects.count()
    
    # Categories count
    categories_count = Category.objects.filter(is_active=True).count()
    
    # Users count (admin only)
    users_count = None
    if request.user.role == 'admin_desa':
        users_count = User.objects.filter(is_active=True).count()
    
    return Response({
        'monthly_summary': monthly_summary,
        'yearly_summary': yearly_summary,
        'recent_transactions': recent_transactions_data,
        'total_transactions_count': total_transactions_count,
        'categories_count': categories_count,
        'users_count': users_count,
        'current_month': current_month,
        'current_year': current_year,
    })

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def reset_all_data(request):
    """Reset all data except users (admin only)"""
    # Only admin can reset data
    if request.user.role != 'admin_desa':
        return Response(
            {"error": "Hanya admin yang dapat mereset data"}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        from transactions.models import Transaction
        from categories.models import Category
        from django.db import transaction
        
        with transaction.atomic():
            # Delete all transactions
            transactions_count = Transaction.objects.count()
            Transaction.objects.all().delete()
            
            # Delete all categories
            categories_count = Category.objects.count()
            Category.objects.all().delete()
            
        return Response({
             "message": "Data berhasil direset",
             "deleted_counts": {
                 "transactions": transactions_count,
                 "categories": categories_count
             }
         }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {"error": f"Gagal mereset data: {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
