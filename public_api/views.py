from django.http import JsonResponse
from django.db.models import Sum, Count
from transactions.models import Transaction
from categories.models import Category
from django.utils import timezone
from datetime import datetime, timedelta
import calendar

def public_stats(request):
    """Public endpoint untuk statistik dasar tanpa autentikasi"""
    try:
        # Hitung total pendapatan dan pengeluaran
        total_income = Transaction.objects.filter(
            type='pendapatan',
            status='approved'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        total_expense = Transaction.objects.filter(
            type='pengeluaran',
            status='approved'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        net_balance = total_income - total_expense
        
        # Hitung transaksi bulan ini
        current_month = timezone.now().replace(day=1)
        next_month = (current_month.replace(day=28) + timedelta(days=4)).replace(day=1)
        
        monthly_income = Transaction.objects.filter(
            type='pendapatan',
            status='approved',
            date__gte=current_month,
            date__lt=next_month
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        monthly_expense = Transaction.objects.filter(
            type='pengeluaran',
            status='approved',
            date__gte=current_month,
            date__lt=next_month
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        return JsonResponse({
            'total_income': float(total_income),
            'total_expense': float(total_expense),
            'net_balance': float(net_balance),
            'monthly_income': float(monthly_income),
            'monthly_expense': float(monthly_expense),
            'total_transactions': Transaction.objects.filter(status='approved').count()
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def public_categories(request):
    """Public endpoint untuk distribusi kategori pengeluaran"""
    try:
        # Ambil distribusi pengeluaran per kategori
        categories = Transaction.objects.filter(
            type='pengeluaran',
            status='approved'
        ).values('category__name').annotate(
            total=Sum('amount')
        ).order_by('-total')
        
        # Hitung total pengeluaran untuk persentase
        total_expense = sum(cat['total'] for cat in categories) if categories else 0
        
        # Format data untuk chart
        category_data = []
        colors = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#F97316']
        
        if total_expense > 0:
            for i, cat in enumerate(categories[:6]):  # Ambil 6 kategori teratas
                percentage = (cat['total'] / total_expense * 100)
                category_data.append({
                    'name': cat['category__name'] or 'Lainnya',
                    'value': round(percentage, 1),
                    'amount': float(cat['total']),
                    'color': colors[i % len(colors)]
                })
        else:
            # Data fallback jika tidak ada transaksi
            fallback_categories = [
                {'name': 'Infrastruktur', 'value': 40, 'amount': 0, 'color': '#3B82F6'},
                {'name': 'Pendidikan', 'value': 25, 'amount': 0, 'color': '#10B981'},
                {'name': 'Kesehatan', 'value': 20, 'amount': 0, 'color': '#F59E0B'},
                {'name': 'Sosial', 'value': 15, 'amount': 0, 'color': '#EF4444'}
            ]
            category_data = fallback_categories
        
        return JsonResponse({'categories': category_data})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def public_monthly_report(request):
    """Public endpoint untuk laporan bulanan - 12 bulan terakhir"""
    try:
        # Ambil data 12 bulan terakhir
        end_date = timezone.now().date()
        # Mulai dari 12 bulan yang lalu
        start_date = end_date.replace(day=1) - timedelta(days=365)
        
        monthly_data = []
        current_date = start_date.replace(day=1)
        
        # Generate data untuk 12 bulan
        for i in range(12):
            # Hitung bulan berikutnya
            if current_date.month == 12:
                next_month = current_date.replace(year=current_date.year + 1, month=1)
            else:
                next_month = current_date.replace(month=current_date.month + 1)
            
            # Hitung pendapatan dan pengeluaran bulan ini
            monthly_income = Transaction.objects.filter(
                type='pendapatan',
                status='approved',
                date__gte=current_date,
                date__lt=next_month
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            monthly_expense = Transaction.objects.filter(
                type='pengeluaran',
                status='approved',
                date__gte=current_date,
                date__lt=next_month
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            # Format bulan dalam bahasa Indonesia singkat
            month_names = {
                1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr',
                5: 'Mei', 6: 'Jun', 7: 'Jul', 8: 'Agu',
                9: 'Sep', 10: 'Okt', 11: 'Nov', 12: 'Des'
            }
            
            monthly_data.append({
                'month': month_names[current_date.month],
                'month_name': month_names[current_date.month],
                'year': current_date.year,
                'pendapatan': float(monthly_income),
                'pengeluaran': float(monthly_expense),
                'income': float(monthly_income),
                'expense': float(monthly_expense),
                'net': float(monthly_income - monthly_expense)
            })
            
            current_date = next_month
        
        return JsonResponse({'monthly_data': monthly_data})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def public_transactions(request):
    """Public endpoint untuk transaksi terbaru (data terbatas)"""
    try:
        # Ambil 10 transaksi terbaru yang sudah disetujui
        recent_transactions = Transaction.objects.filter(
            status='approved'
        ).select_related('category').order_by('-date')[:10]
        
        transactions_data = []
        for transaction in recent_transactions:
            transactions_data.append({
                'id': transaction.id,
                'description': transaction.description,
                'amount': float(transaction.amount),
                'type': transaction.type,
                'category': transaction.category.name if transaction.category else 'Tidak ada kategori',
                'date': transaction.date.strftime('%Y-%m-%d'),
                'status': transaction.status
            })
        
        return JsonResponse({'transactions': transactions_data})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)