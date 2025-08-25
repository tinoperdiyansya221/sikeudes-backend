from django.urls import path
from . import views

urlpatterns = [
    path('stats/', views.public_stats, name='public_stats'),
    path('categories/', views.public_categories, name='public_categories'),
    path('monthly-report/', views.public_monthly_report, name='public_monthly_report'),
    path('transactions/', views.public_transactions, name='public_transactions'),
]