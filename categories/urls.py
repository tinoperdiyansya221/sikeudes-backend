from django.urls import path
from . import views

app_name = 'categories'

urlpatterns = [
    # Category CRUD
    path('', views.CategoryListCreateView.as_view(), name='category-list-create'),
    path('<int:pk>/', views.CategoryDetailView.as_view(), name='category-detail'),
    
    # Category statistics and analytics
    path('stats/', views.category_stats, name='category-stats'),
    path('<int:category_id>/trend/', views.category_monthly_trend, name='category-monthly-trend'),
    
    # Category utilities
    path('<int:category_id>/toggle-status/', views.toggle_category_status, name='toggle-category-status'),
    path('options/', views.category_options, name='category-options'),
]