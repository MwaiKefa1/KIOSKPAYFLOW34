from django.contrib import admin
from .models import Payment, Tank, Expense, LoyaltyPoints

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'litres', 'status', 'transaction_date', 'mpesa_receipt')
    list_filter = ('status', 'transaction_date')
    search_fields = ('user__username', 'phone_number', 'mpesa_receipt')

@admin.register(Tank)
class TankAdmin(admin.ModelAdmin):
    list_display = ('current_level', 'capacity', 'last_filled')

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('category', 'amount', 'date_added')
    list_filter = ('category', 'date_added')

@admin.register(LoyaltyPoints)
class LoyaltyAdmin(admin.ModelAdmin):
    list_display = ('user', 'points')
