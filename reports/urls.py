from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    # Financial Summary Report
    path('financial-summary/', views.financial_summary, name='financial_summary'),
    
    # Category Report
    path('category-report/', views.category_report, name='category_report'),
    
    # Monthly Report
    path('monthly-report/', views.monthly_report, name='monthly_report'),
    
    # Transaction Detail Report
    path('transaction-detail/', views.transaction_detail_report, name='transaction_detail_report'),
    
    # User Activity Report
    path('user-activity/', views.user_activity_report, name='user_activity_report'),
    
    # Export Report
    path('export/', views.export_report, name='export_report'),
]