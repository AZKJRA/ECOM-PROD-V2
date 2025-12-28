from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Product(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField(help_text="Prix en FCFA")
    stock_qty = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="products_created")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "En attente"),
        ("CONFIRMED", "Confirmée"),
        ("CANCELLED", "Annulée"),
    ]

    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    qty = models.PositiveIntegerField(default=1)
    unit_price = models.PositiveIntegerField(help_text="Copie du prix au moment de la commande")
    total_price = models.PositiveIntegerField(default=0)

    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=30)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    is_validated = models.BooleanField(default=False)
    is_delivered = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    confirmed_at = models.DateTimeField(blank=True, null=True)
    confirmed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_confirmed")

    validated_at = models.DateTimeField(blank=True, null=True)
    validated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_validated")

    delivered_at = models.DateTimeField(blank=True, null=True)
    delivered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_delivered")

    cancelled_at = models.DateTimeField(blank=True, null=True)
    cancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders_cancelled")

    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.product.price
        self.total_price = int(self.unit_price) * int(self.qty)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"CMD#{self.id} - {self.product.name} ({self.customer_phone})"


class Shipment(models.Model):
    # Colis en expéditions (achat fournisseur)
    vendor_name = models.CharField(max_length=200)
    parcel_name = models.CharField(max_length=200)
    parcel_image = models.ImageField(upload_to="shipments/", blank=True, null=True)

    unit_price = models.PositiveIntegerField(help_text="Prix unitaire en FCFA")
    qty = models.PositiveIntegerField(default=1)
    total_goods_price = models.PositiveIntegerField(default=0)

    weight_kg = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    transport_per_kg = models.PositiveIntegerField(default=0, help_text="FCFA/kg")
    total_to_pay = models.PositiveIntegerField(default=0)

    is_received = models.BooleanField(default=False)

    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="shipments_created")
    created_at = models.DateTimeField(auto_now_add=True)

    cancelled = models.BooleanField(default=False)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    cancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="shipments_cancelled")

    def save(self, *args, **kwargs):
        self.total_goods_price = int(self.unit_price) * int(self.qty)
        transport_cost = float(self.weight_kg) * float(self.transport_per_kg)
        self.total_to_pay = int(self.total_goods_price + transport_cost)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Colis#{self.id} - {self.parcel_name}"


class Expense(models.Model):
    description = models.CharField(max_length=255)
    amount = models.PositiveIntegerField(help_text="Montant en FCFA")
    reference_name = models.CharField(max_length=200, help_text="Nom de la personne/structure qui référence la dépense")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="expenses_created")
    created_at = models.DateTimeField(auto_now_add=True)
    expense_date = models.DateField(default=timezone.now)

    def __str__(self):
        return f"Dépense#{self.id} - {self.description}"
