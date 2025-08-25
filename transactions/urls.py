from django.urls import path
from . import views

app_name = 'transactions'

urlpatterns = [
    # Transaction CRUD
    path('', views.TransactionListCreateView.as_view(), name='transaction-list-create'),
    path('<int:pk>/', views.TransactionDetailView.as_view(), name='transaction-detail'),
    
    # Transaction approval
    path('<int:transaction_id>/approve/', views.approve_transaction, name='approve-transaction'),
    
    # Transaction statistics and reports
    path('stats/', views.transaction_stats, name='transaction-stats'),
    path('monthly-summary/', views.monthly_summary, name='monthly-summary'),
    path('summary/', views.transaction_summary, name='transaction-summary'),
    
    # Pending transactions for approval
    path('pending/', views.pending_transactions, name='pending-transactions'),
]