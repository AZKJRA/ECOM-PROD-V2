from django.contrib import admin
from .models import Product, Order, Expense, Shipment

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "stock_qty", "created_by", "created_at")
    search_fields = ("name",)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "qty", "total_price", "customer_name", "customer_phone", "status", "is_validated", "is_delivered", "created_at")
    list_filter = ("status", "is_validated", "is_delivered")
    search_fields = ("customer_name", "customer_phone", "product__name")

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("id", "description", "amount", "reference_name", "created_by", "expense_date", "created_at")

@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ("id", "parcel_name", "vendor_name", "total_to_pay", "is_received", "cancelled", "created_by", "created_at")
