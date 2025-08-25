from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from django.http import HttpResponse
import csv
import json
from io import BytesIO

from transactions.models import Transaction
from categories.models import Category
from users.models import User
from .serializers import (
    ReportPeriodSerializer,
    FinancialSummarySerializer,
    CategoryReportSerializer,
    MonthlyReportSerializer,
    TransactionReportSerializer,
    UserActivityReportSerializer,
    CashFlowReportSerializer,
    ExportRequestSerializer
)

# Helper function to get month name in Indonesian
def get_month_name(month):
    month_names = {
        1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April',
        5: 'Mei', 6: 'Juni', 7: 'Juli', 8: 'Agustus',
        9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember'
    }
    return month_names.get(month, '')

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def financial_summary(request):
    """Get financial summary report"""
    # Get query parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Default to current month if no dates provided
    if not start_date or not end_date:
        today = timezone.now().date()
        start_date = today.replace(day=1)
        end_date = today
    else:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Validate dates
    if start_date > end_date:
        return Response(
            {'error': 'Start date cannot be greater than end date'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Base queryset for approved transactions
    queryset = Transaction.objects.filter(
        status='approved',
        date__gte=start_date,
        date__lte=end_date
    )
    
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
    
    # Format period
    if start_date.month == end_date.month and start_date.year == end_date.year:
        period = f"{get_month_name(start_date.month)} {start_date.year}"
    else:
        period = f"{start_date.strftime('%d %B %Y')} - {end_date.strftime('%d %B %Y')}"
    
    summary_data = {
        'period': period,
        'start_date': start_date,
        'end_date': end_date,
        'total_pendapatan': pendapatan,
        'total_pengeluaran': pengeluaran,
        'saldo': saldo,
        'transaction_count': transaction_count
    }
    
    serializer = FinancialSummarySerializer(summary_data)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def category_report(request):
    """Get category-wise financial report"""
    # Get query parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    category_type = request.GET.get('type')  # 'pendapatan' or 'pengeluaran'
    
    # Default to current month if no dates provided
    if not start_date or not end_date:
        today = timezone.now().date()
        start_date = today.replace(day=1)
        end_date = today
    else:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Base queryset for approved transactions
    queryset = Transaction.objects.filter(
        status='approved',
        date__gte=start_date,
        date__lte=end_date
    )
    
    # Filter by category type if specified
    if category_type in ['pendapatan', 'pengeluaran']:
        queryset = queryset.filter(type=category_type)
    
    # Role-based filtering
    user = request.user
    if user.role == 'perangkat_desa':
        queryset = queryset.filter(created_by=user)
    
    # Get category statistics
    category_stats = queryset.values(
        'category__id',
        'category__name',
        'category__type'
    ).annotate(
        total_amount=Sum('amount'),
        transaction_count=Count('id')
    ).order_by('-total_amount')
    
    # Calculate total for percentage calculation
    total_amount = sum(stat['total_amount'] for stat in category_stats)
    
    # Add percentage to each category
    categories = []
    for stat in category_stats:
        percentage = (stat['total_amount'] / total_amount * 100) if total_amount > 0 else 0
        categories.append({
            'category_id': stat['category__id'],
            'category_name': stat['category__name'],
            'category_type': stat['category__type'],
            'total_amount': stat['total_amount'],
            'transaction_count': stat['transaction_count'],
            'percentage': round(percentage, 2)
        })
    
    serializer = CategoryReportSerializer(categories, many=True)
    return Response({
        'period': f"{start_date.strftime('%d %B %Y')} - {end_date.strftime('%d %B %Y')}",
        'category_type': category_type or 'all',
        'total_amount': total_amount,
        'categories': serializer.data
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def monthly_report(request):
    """Get monthly financial report for the year"""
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
    previous_month_data = None
    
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
        
        # Calculate growth compared to previous month
        pendapatan_growth = None
        pengeluaran_growth = None
        
        if previous_month_data:
            if previous_month_data['total_pendapatan'] > 0:
                pendapatan_growth = (
                    (pendapatan - previous_month_data['total_pendapatan']) / 
                    previous_month_data['total_pendapatan'] * 100
                )
            
            if previous_month_data['total_pengeluaran'] > 0:
                pengeluaran_growth = (
                    (pengeluaran - previous_month_data['total_pengeluaran']) / 
                    previous_month_data['total_pengeluaran'] * 100
                )
        
        month_data = {
            'month': month,
            'year': year,
            'month_name': get_month_name(month),
            'total_pendapatan': pendapatan,
            'total_pengeluaran': pengeluaran,
            'saldo': saldo,
            'transaction_count': transaction_count,
            'pendapatan_growth': round(pendapatan_growth, 2) if pendapatan_growth is not None else None,
            'pengeluaran_growth': round(pengeluaran_growth, 2) if pengeluaran_growth is not None else None
        }
        
        monthly_data.append(month_data)
        previous_month_data = month_data
    
    serializer = MonthlyReportSerializer(monthly_data, many=True)
    return Response({
        'year': year,
        'monthly_data': serializer.data
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def transaction_detail_report(request):
    """Get detailed transaction report"""
    # Get query parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    transaction_type = request.GET.get('type')
    category_id = request.GET.get('category')
    status_filter = request.GET.get('status', 'approved')
    
    # Default to current month if no dates provided
    if not start_date or not end_date:
        today = timezone.now().date()
        start_date = today.replace(day=1)
        end_date = today
    else:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Base queryset
    queryset = Transaction.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    ).select_related('category', 'created_by', 'approved_by')
    
    # Apply filters
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    
    if transaction_type in ['pendapatan', 'pengeluaran']:
        queryset = queryset.filter(type=transaction_type)
    
    if category_id:
        try:
            category_id = int(category_id)
            queryset = queryset.filter(category_id=category_id)
        except ValueError:
            pass
    
    # Role-based filtering
    user = request.user
    if user.role == 'perangkat_desa':
        queryset = queryset.filter(created_by=user)
    
    # Order by date descending
    queryset = queryset.order_by('-date', '-created_at')
    
    # Prepare data for serializer
    transactions = []
    for transaction in queryset:
        transactions.append({
            'id': transaction.id,
            'title': transaction.title,
            'description': transaction.description,
            'type': transaction.type,
            'amount': transaction.amount,
            'date': transaction.date,
            'category_name': transaction.category.name,
            'status': transaction.status,
            'reference_number': transaction.reference_number,
            'created_by_name': transaction.created_by.get_full_name(),
            'approved_by_name': transaction.approved_by.get_full_name() if transaction.approved_by else None,
            'approved_at': transaction.approved_at
        })
    
    serializer = TransactionReportSerializer(transactions, many=True)
    return Response({
        'period': f"{start_date.strftime('%d %B %Y')} - {end_date.strftime('%d %B %Y')}",
        'filters': {
            'type': transaction_type,
            'category': category_id,
            'status': status_filter
        },
        'total_transactions': len(transactions),
        'transactions': serializer.data
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_activity_report(request):
    """Get user activity report"""
    # Only admin and bendahara can access this report
    user = request.user
    if user.role not in ['admin_desa', 'bendahara']:
        return Response(
            {'error': 'Permission denied'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get query parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Default to current month if no dates provided
    if not start_date or not end_date:
        today = timezone.now().date()
        start_date = today.replace(day=1)
        end_date = today
    else:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Get user activity statistics
    users = User.objects.filter(is_active=True)
    user_activities = []
    
    for user_obj in users:
        # Get user's transactions in the period
        user_transactions = Transaction.objects.filter(
            created_by=user_obj,
            date__gte=start_date,
            date__lte=end_date
        )
        
        total_transactions = user_transactions.count()
        total_amount = user_transactions.filter(
            status='approved'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        approved_transactions = user_transactions.filter(status='approved').count()
        pending_transactions = user_transactions.filter(status='draft').count()
        rejected_transactions = user_transactions.filter(status='rejected').count()
        
        user_activities.append({
            'user_id': user_obj.id,
            'username': user_obj.username,
            'full_name': user_obj.get_full_name(),
            'role': user_obj.role,
            'total_transactions': total_transactions,
            'total_amount': total_amount,
            'approved_transactions': approved_transactions,
            'pending_transactions': pending_transactions,
            'rejected_transactions': rejected_transactions
        })
    
    # Sort by total transactions descending
    user_activities.sort(key=lambda x: x['total_transactions'], reverse=True)
    
    serializer = UserActivityReportSerializer(user_activities, many=True)
    return Response({
        'period': f"{start_date.strftime('%d %B %Y')} - {end_date.strftime('%d %B %Y')}",
        'user_activities': serializer.data
    })

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def export_report(request):
    """Export report to various formats"""
    serializer = ExportRequestSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    report_type = data['report_type']
    format_type = data['format']
    start_date = data['start_date']
    end_date = data['end_date']
    include_details = data['include_details']
    
    # Generate filename
    filename = f"{report_type}_{start_date}_{end_date}.{format_type}"
    
    if format_type == 'csv':
        return export_csv_report(request, report_type, start_date, end_date, filename)
    elif format_type == 'excel':
        return export_excel_report(request, report_type, start_date, end_date, filename)
    elif format_type == 'pdf':
        return export_pdf_report(request, report_type, start_date, end_date, filename)
    
    return Response(
        {'error': 'Unsupported format'}, 
        status=status.HTTP_400_BAD_REQUEST
    )

def export_csv_report(request, report_type, start_date, end_date, filename):
    """Export report as CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    writer = csv.writer(response)
    
    if report_type == 'transaction_detail':
        # Get transactions
        queryset = Transaction.objects.filter(
            status='approved',
            date__gte=start_date,
            date__lte=end_date
        ).select_related('category', 'created_by', 'approved_by')
        
        # Role-based filtering
        user = request.user
        if user.role == 'perangkat_desa':
            queryset = queryset.filter(created_by=user)
        
        # Write header
        writer.writerow([
            'Tanggal', 'Judul', 'Deskripsi', 'Tipe', 'Jumlah', 
            'Kategori', 'Status', 'No. Referensi', 'Dibuat Oleh', 'Disetujui Oleh'
        ])
        
        # Write data
        for transaction in queryset:
            writer.writerow([
                transaction.date.strftime('%Y-%m-%d'),
                transaction.title,
                transaction.description,
                transaction.type,
                str(transaction.amount),
                transaction.category.name,
                transaction.status,
                transaction.reference_number,
                transaction.created_by.get_full_name(),
                transaction.approved_by.get_full_name() if transaction.approved_by else ''
            ])
    
    return response

def export_excel_report(request, report_type, start_date, end_date, filename):
    """Export report as Excel using openpyxl"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from io import BytesIO
    
    # Create a new workbook and select the active worksheet
    wb = Workbook()
    ws = wb.active
    
    # Set worksheet title
    if report_type == 'transaction_detail':
        ws.title = "Detail Transaksi"
        sheet_title = "Laporan Detail Transaksi"
    elif report_type == 'financial_summary':
        ws.title = "Ringkasan Keuangan"
        sheet_title = "Ringkasan Keuangan"
    elif report_type == 'category_report':
        ws.title = "Laporan Kategori"
        sheet_title = "Laporan per Kategori"
    elif report_type == 'monthly_report':
        ws.title = "Laporan Bulanan"
        sheet_title = "Laporan Bulanan"
    elif report_type == 'user_activity':
        ws.title = "Aktivitas Pengguna"
        sheet_title = "Laporan Aktivitas Pengguna"
    else:
        ws.title = "Laporan"
        sheet_title = "Laporan Keuangan"
    
    # Define styles
    title_font = Font(name='Arial', size=16, bold=True)
    header_font = Font(name='Arial', size=12, bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
    data_font = Font(name='Arial', size=10)
    center_alignment = Alignment(horizontal='center', vertical='center')
    left_alignment = Alignment(horizontal='left', vertical='center')
    right_alignment = Alignment(horizontal='right', vertical='center')
    
    # Border style
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Add title
    ws['A1'] = sheet_title
    ws['A1'].font = title_font
    ws['A1'].alignment = center_alignment
    
    # Add period
    period_text = f"Periode: {start_date.strftime('%d %B %Y')} - {end_date.strftime('%d %B %Y')}"
    ws['A2'] = period_text
    ws['A2'].font = Font(name='Arial', size=11)
    ws['A2'].alignment = center_alignment
    
    # Start data from row 4
    start_row = 4
    
    if report_type == 'transaction_detail':
        # Get transactions
        queryset = Transaction.objects.filter(
            status='approved',
            date__gte=start_date,
            date__lte=end_date
        ).select_related('category', 'created_by', 'approved_by')
        
        # Role-based filtering
        user = request.user
        if user.role == 'perangkat_desa':
            queryset = queryset.filter(created_by=user)
        
        # Headers
        headers = ['Tanggal', 'Judul', 'Deskripsi', 'Tipe', 'Jumlah', 'Kategori', 'Status', 'No. Referensi', 'Dibuat Oleh']
        
        # Write headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_alignment
            cell.border = thin_border
        
        # Write data
        row = start_row + 1
        total_income = Decimal('0')
        total_expense = Decimal('0')
        
        for transaction in queryset:
            ws.cell(row=row, column=1, value=transaction.date.strftime('%d/%m/%Y')).alignment = center_alignment
            ws.cell(row=row, column=2, value=transaction.title).alignment = left_alignment
            ws.cell(row=row, column=3, value=transaction.description).alignment = left_alignment
            ws.cell(row=row, column=4, value='Pemasukan' if transaction.type == 'income' else 'Pengeluaran').alignment = center_alignment
            ws.cell(row=row, column=5, value=float(transaction.amount)).alignment = right_alignment
            ws.cell(row=row, column=6, value=transaction.category.name).alignment = left_alignment
            ws.cell(row=row, column=7, value=transaction.status.title()).alignment = center_alignment
            ws.cell(row=row, column=8, value=transaction.reference_number).alignment = center_alignment
            ws.cell(row=row, column=9, value=transaction.created_by.get_full_name()).alignment = left_alignment
            
            # Apply border to all cells in the row
            for col in range(1, len(headers) + 1):
                ws.cell(row=row, column=col).border = thin_border
                ws.cell(row=row, column=col).font = data_font
            
            if transaction.type == 'income':
                total_income += transaction.amount
            else:
                total_expense += transaction.amount
            
            row += 1
        
        # Add summary
        row += 1
        ws.cell(row=row, column=1, value='RINGKASAN').font = Font(name='Arial', size=12, bold=True)
        row += 1
        ws.cell(row=row, column=1, value='Total Pemasukan')
        ws.cell(row=row, column=5, value=float(total_income)).alignment = right_alignment
        row += 1
        ws.cell(row=row, column=1, value='Total Pengeluaran')
        ws.cell(row=row, column=5, value=float(total_expense)).alignment = right_alignment
        row += 1
        ws.cell(row=row, column=1, value='Saldo')
        ws.cell(row=row, column=5, value=float(total_income - total_expense)).alignment = right_alignment
        
        # Format currency columns
        for row_num in range(start_row + 1, row + 1):
            cell = ws.cell(row=row_num, column=5)
            cell.number_format = '#,##0'
    
    elif report_type == 'financial_summary':
        # Get financial summary data
        transactions = Transaction.objects.filter(
            status='approved',
            date__gte=start_date,
            date__lte=end_date
        )
        
        # Role-based filtering
        user = request.user
        if user.role == 'perangkat_desa':
            transactions = transactions.filter(created_by=user)
        
        total_income = transactions.filter(type='income').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        
        total_expense = transactions.filter(type='expense').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        
        balance = total_income - total_expense
        
        # Headers
        headers = ['Keterangan', 'Jumlah']
        
        # Write headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_alignment
            cell.border = thin_border
        
        # Write data
        data_rows = [
            ['Total Pemasukan', float(total_income)],
            ['Total Pengeluaran', float(total_expense)],
            ['Saldo', float(balance)]
        ]
        
        for row_idx, (label, amount) in enumerate(data_rows, start_row + 1):
            ws.cell(row=row_idx, column=1, value=label).alignment = left_alignment
            ws.cell(row=row_idx, column=2, value=amount).alignment = right_alignment
            ws.cell(row=row_idx, column=2).number_format = '#,##0'
            
            # Apply border
            for col in range(1, 3):
                ws.cell(row=row_idx, column=col).border = thin_border
                ws.cell(row=row_idx, column=col).font = data_font
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Save to BytesIO
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    # Create response
    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response

def export_pdf_report(request, report_type, start_date, end_date, filename):
    """Export report as PDF using reportlab"""
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from io import BytesIO
    import locale
    
    # Set locale for Indonesian formatting
    try:
        locale.setlocale(locale.LC_ALL, 'id_ID.UTF-8')
    except:
        try:
            locale.setlocale(locale.LC_ALL, 'Indonesian_Indonesia.1252')
        except:
            pass
    
    # Create a BytesIO buffer to receive PDF data
    buffer = BytesIO()
    
    # Create the PDF object
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Get styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    # Add title
    if report_type == 'transaction_detail':
        title = "Laporan Detail Transaksi"
    elif report_type == 'financial_summary':
        title = "Ringkasan Keuangan"
    elif report_type == 'category_report':
        title = "Laporan per Kategori"
    elif report_type == 'monthly_report':
        title = "Laporan Bulanan"
    elif report_type == 'user_activity':
        title = "Laporan Aktivitas Pengguna"
    else:
        title = "Laporan Keuangan"
    
    elements.append(Paragraph(title, title_style))
    
    # Add period
    period_text = f"Periode: {start_date.strftime('%d %B %Y')} - {end_date.strftime('%d %B %Y')}"
    elements.append(Paragraph(period_text, styles['Normal']))
    elements.append(Spacer(1, 20))
    
    if report_type == 'transaction_detail':
        # Get transactions
        queryset = Transaction.objects.filter(
            status='approved',
            date__gte=start_date,
            date__lte=end_date
        ).select_related('category', 'created_by', 'approved_by')
        
        # Role-based filtering
        user = request.user
        if user.role == 'perangkat_desa':
            queryset = queryset.filter(created_by=user)
        
        # Prepare table data
        data = [['Tanggal', 'Judul', 'Tipe', 'Jumlah', 'Kategori']]
        
        total_income = Decimal('0')
        total_expense = Decimal('0')
        
        for transaction in queryset:
            amount_str = f"Rp {transaction.amount:,.0f}".replace(',', '.')
            data.append([
                transaction.date.strftime('%d/%m/%Y'),
                transaction.title[:30] + '...' if len(transaction.title) > 30 else transaction.title,
                'Pemasukan' if transaction.type == 'income' else 'Pengeluaran',
                amount_str,
                transaction.category.name[:20] + '...' if len(transaction.category.name) > 20 else transaction.category.name
            ])
            
            if transaction.type == 'income':
                total_income += transaction.amount
            else:
                total_expense += transaction.amount
        
        # Add summary row
        data.append(['', '', '', '', ''])
        data.append(['RINGKASAN', '', '', '', ''])
        data.append(['Total Pemasukan', '', '', f"Rp {total_income:,.0f}".replace(',', '.'), ''])
        data.append(['Total Pengeluaran', '', '', f"Rp {total_expense:,.0f}".replace(',', '.'), ''])
        data.append(['Saldo', '', '', f"Rp {(total_income - total_expense):,.0f}".replace(',', '.'), ''])
        
    elif report_type == 'financial_summary':
        # Get financial summary data
        transactions = Transaction.objects.filter(
            status='approved',
            date__gte=start_date,
            date__lte=end_date
        )
        
        # Role-based filtering
        user = request.user
        if user.role == 'perangkat_desa':
            transactions = transactions.filter(created_by=user)
        
        total_income = transactions.filter(type='income').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        
        total_expense = transactions.filter(type='expense').aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0')
        
        balance = total_income - total_expense
        
        data = [
            ['Keterangan', 'Jumlah'],
            ['Total Pemasukan', f"Rp {total_income:,.0f}".replace(',', '.')],
            ['Total Pengeluaran', f"Rp {total_expense:,.0f}".replace(',', '.')],
            ['Saldo', f"Rp {balance:,.0f}".replace(',', '.')]
        ]
    
    else:
        # Default empty table
        data = [['Tidak ada data untuk ditampilkan']]
    
    # Create table
    table = Table(data)
    
    # Style the table
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    elements.append(table)
    
    # Build PDF
    doc.build(elements)
    
    # Get the value of the BytesIO buffer and return it as response
    pdf = buffer.getvalue()
    buffer.close()
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write(pdf)
    
    return response
