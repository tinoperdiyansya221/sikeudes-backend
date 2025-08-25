from rest_framework import serializers
from decimal import Decimal
from datetime import datetime
from django.db.models import Sum, Count
from transactions.models import Transaction
from categories.models import Category
from users.models import User

class ReportPeriodSerializer(serializers.Serializer):
    """Serializer for report period parameters"""
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    
    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError(
                "Tanggal mulai tidak boleh lebih besar dari tanggal akhir"
            )
        return data

class FinancialSummarySerializer(serializers.Serializer):
    """Serializer for financial summary report"""
    period = serializers.CharField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    total_pendapatan = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_pengeluaran = serializers.DecimalField(max_digits=15, decimal_places=2)
    saldo = serializers.DecimalField(max_digits=15, decimal_places=2)
    transaction_count = serializers.IntegerField()
    
    # Formatted amounts for display
    formatted_pendapatan = serializers.SerializerMethodField()
    formatted_pengeluaran = serializers.SerializerMethodField()
    formatted_saldo = serializers.SerializerMethodField()
    
    def get_formatted_pendapatan(self, obj):
        return f"Rp {obj['total_pendapatan']:,.2f}"
    
    def get_formatted_pengeluaran(self, obj):
        return f"Rp {obj['total_pengeluaran']:,.2f}"
    
    def get_formatted_saldo(self, obj):
        return f"Rp {obj['saldo']:,.2f}"

class CategoryReportSerializer(serializers.Serializer):
    """Serializer for category-wise report"""
    category_id = serializers.IntegerField()
    category_name = serializers.CharField()
    category_type = serializers.CharField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    transaction_count = serializers.IntegerField()
    percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    formatted_amount = serializers.SerializerMethodField()
    
    def get_formatted_amount(self, obj):
        return f"Rp {obj['total_amount']:,.2f}"

class MonthlyReportSerializer(serializers.Serializer):
    """Serializer for monthly financial report"""
    month = serializers.IntegerField()
    year = serializers.IntegerField()
    month_name = serializers.CharField()
    total_pendapatan = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_pengeluaran = serializers.DecimalField(max_digits=15, decimal_places=2)
    saldo = serializers.DecimalField(max_digits=15, decimal_places=2)
    transaction_count = serializers.IntegerField()
    
    # Growth compared to previous month
    pendapatan_growth = serializers.DecimalField(max_digits=5, decimal_places=2, required=False)
    pengeluaran_growth = serializers.DecimalField(max_digits=5, decimal_places=2, required=False)
    
    formatted_pendapatan = serializers.SerializerMethodField()
    formatted_pengeluaran = serializers.SerializerMethodField()
    formatted_saldo = serializers.SerializerMethodField()
    
    def get_formatted_pendapatan(self, obj):
        return f"Rp {obj['total_pendapatan']:,.2f}"
    
    def get_formatted_pengeluaran(self, obj):
        return f"Rp {obj['total_pengeluaran']:,.2f}"
    
    def get_formatted_saldo(self, obj):
        return f"Rp {obj['saldo']:,.2f}"

class TransactionReportSerializer(serializers.Serializer):
    """Serializer for detailed transaction report"""
    id = serializers.IntegerField()
    title = serializers.CharField()
    description = serializers.CharField()
    type = serializers.CharField()
    amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    date = serializers.DateField()
    category_name = serializers.CharField()
    status = serializers.CharField()
    reference_number = serializers.CharField()
    created_by_name = serializers.CharField()
    approved_by_name = serializers.CharField(allow_null=True)
    approved_at = serializers.DateTimeField(allow_null=True)
    
    formatted_amount = serializers.SerializerMethodField()
    
    def get_formatted_amount(self, obj):
        return f"Rp {obj['amount']:,.2f}"

class UserActivityReportSerializer(serializers.Serializer):
    """Serializer for user activity report"""
    user_id = serializers.IntegerField()
    username = serializers.CharField()
    full_name = serializers.CharField()
    role = serializers.CharField()
    total_transactions = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    approved_transactions = serializers.IntegerField()
    pending_transactions = serializers.IntegerField()
    rejected_transactions = serializers.IntegerField()
    
    formatted_total_amount = serializers.SerializerMethodField()
    
    def get_formatted_total_amount(self, obj):
        return f"Rp {obj['total_amount']:,.2f}"

class CashFlowReportSerializer(serializers.Serializer):
    """Serializer for cash flow report"""
    date = serializers.DateField()
    opening_balance = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_pendapatan = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_pengeluaran = serializers.DecimalField(max_digits=15, decimal_places=2)
    closing_balance = serializers.DecimalField(max_digits=15, decimal_places=2)
    net_change = serializers.DecimalField(max_digits=15, decimal_places=2)
    
    formatted_opening_balance = serializers.SerializerMethodField()
    formatted_pendapatan = serializers.SerializerMethodField()
    formatted_pengeluaran = serializers.SerializerMethodField()
    formatted_closing_balance = serializers.SerializerMethodField()
    formatted_net_change = serializers.SerializerMethodField()
    
    def get_formatted_opening_balance(self, obj):
        return f"Rp {obj['opening_balance']:,.2f}"
    
    def get_formatted_pendapatan(self, obj):
        return f"Rp {obj['total_pendapatan']:,.2f}"
    
    def get_formatted_pengeluaran(self, obj):
        return f"Rp {obj['total_pengeluaran']:,.2f}"
    
    def get_formatted_closing_balance(self, obj):
        return f"Rp {obj['closing_balance']:,.2f}"
    
    def get_formatted_net_change(self, obj):
        return f"Rp {obj['net_change']:,.2f}"

class BudgetComparisonSerializer(serializers.Serializer):
    """Serializer for budget vs actual comparison"""
    category_id = serializers.IntegerField()
    category_name = serializers.CharField()
    category_type = serializers.CharField()
    budgeted_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    actual_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    variance = serializers.DecimalField(max_digits=15, decimal_places=2)
    variance_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    
    formatted_budgeted = serializers.SerializerMethodField()
    formatted_actual = serializers.SerializerMethodField()
    formatted_variance = serializers.SerializerMethodField()
    
    def get_formatted_budgeted(self, obj):
        return f"Rp {obj['budgeted_amount']:,.2f}"
    
    def get_formatted_actual(self, obj):
        return f"Rp {obj['actual_amount']:,.2f}"
    
    def get_formatted_variance(self, obj):
        return f"Rp {obj['variance']:,.2f}"

class ExportRequestSerializer(serializers.Serializer):
    """Serializer for export request parameters"""
    report_type = serializers.ChoiceField(choices=[
        ('financial_summary', 'Ringkasan Keuangan'),
        ('transaction_detail', 'Detail Transaksi'),
        ('category_report', 'Laporan per Kategori'),
        ('monthly_report', 'Laporan Bulanan'),
        ('user_activity', 'Aktivitas Pengguna'),
        ('cash_flow', 'Arus Kas')
    ])
    format = serializers.ChoiceField(choices=[
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('csv', 'CSV')
    ])
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    include_details = serializers.BooleanField(default=True)
    
    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError(
                "Tanggal mulai tidak boleh lebih besar dari tanggal akhir"
            )
        return data