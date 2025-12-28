from django import forms
from .models import Product, Expense, Shipment, Order

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "description", "price", "stock_qty", "image"]

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["description", "amount", "reference_name", "expense_date"]

class ShipmentForm(forms.ModelForm):
    class Meta:
        model = Shipment
        fields = [
            "vendor_name", "parcel_name", "parcel_image",
            "unit_price", "qty",
            "weight_kg", "transport_per_kg",
            "is_received",
        ]

class PublicOrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["qty", "customer_name", "customer_phone"]

        widgets = {
            "qty": forms.NumberInput(attrs={"min": 1}),
            "customer_phone": forms.TextInput(attrs={"placeholder": "Ex: 70 00 00 00"}),
        }
