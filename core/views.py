from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django_filters.views import FilterView
import django_filters

from .models import Product, Order, Expense, Shipment
from .forms import ProductForm, ExpenseForm, ShipmentForm, PublicOrderForm
from .permissions import admin_required


# ---------------------------
# PUBLIC
# ---------------------------
class ProductFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte", label="Prix min")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte", label="Prix max")
    created_after = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte", label="Après")
    created_before = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte", label="Avant")

    q = django_filters.CharFilter(method="filter_q", label="Recherche")

    class Meta:
        model = Product
        fields = []

    def filter_q(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(name__icontains=value)


def product_list(request):
    f = ProductFilter(request.GET, queryset=Product.objects.all().order_by("-id"))
    return render(request, "public/product_list.html", {"filter": f, "products": f.qs})


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = PublicOrderForm(request.POST)
        if form.is_valid():
            qty = form.cleaned_data["qty"]
            if qty > product.stock_qty:
                messages.error(request, "Stock insuffisant pour cette quantité.")
            else:
                order = form.save(commit=False)
                order.product = product
                order.unit_price = product.price
                order.status = "PENDING"
                order.is_validated = False
                order.is_delivered = False
                order.save()

                # Option: réserver le stock dès la commande (si tu veux)
                # product.stock_qty = max(product.stock_qty - qty, 0)
                # product.save()

                messages.success(request, "Commande envoyée ✅ Un administrateur va vous appeler.")
                return redirect("product_detail", pk=product.pk)
    else:
        form = PublicOrderForm()

    return render(request, "public/product_detail.html", {"product": product, "form": form})


# ---------------------------
# ADMIN (plateforme interne)
# ---------------------------
@login_required
def admin_dashboard(request):
    total_orders = Order.objects.count()
    total_products = Product.objects.count()

    pending_orders = Order.objects.filter(status="PENDING").count()
    confirmed_orders = Order.objects.filter(status="CONFIRMED").count()
    cancelled_orders = Order.objects.filter(status="CANCELLED").count()
    validated_orders = Order.objects.filter(status="CONFIRMED", is_validated=True).count()
    delivered_orders = Order.objects.filter(status="CONFIRMED", is_delivered=True).count()

    shipments_total = Shipment.objects.count()
    shipments_received = Shipment.objects.filter(is_received=True, cancelled=False).count()
    shipments_cancelled = Shipment.objects.filter(cancelled=True).count()

    total_validated_amount = Order.objects.filter(status="CONFIRMED", is_validated=True).aggregate(s=Sum("total_price"))["s"] or 0
    total_expenses_amount = Expense.objects.aggregate(s=Sum("amount"))["s"] or 0
    cashflow = int(total_validated_amount) - int(total_expenses_amount)

    total_confirmed_and_validated_amount = Order.objects.filter(status="CONFIRMED", is_validated=True).aggregate(s=Sum("total_price"))["s"] or 0

    context = {
        "cashflow": cashflow,
        "total_confirmed_and_validated_amount": total_confirmed_and_validated_amount,
        "total_expenses_amount": total_expenses_amount,
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "confirmed_orders": confirmed_orders,
        "validated_orders": validated_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,
        "shipments_total": shipments_total,
        "shipments_received": shipments_received,
        "shipments_cancelled": shipments_cancelled,
        "total_products": total_products,
    }
    return render(request, "admin/dashboard.html", context)


# ----- Produits (admin) -----
@admin_required
def products_admin_list(request):
    products = Product.objects.all().order_by("-id")
    return render(request, "admin/products_admin_list.html", {"products": products})


@admin_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            p = form.save(commit=False)
            p.created_by = request.user
            p.save()
            messages.success(request, "Produit ajouté ✅")
            return redirect("products_admin_list")
    else:
        form = ProductForm()
    return render(request, "admin/product_form.html", {"form": form, "title": "Ajouter un produit"})


@admin_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Produit modifié ✅")
            return redirect("products_admin_list")
    else:
        form = ProductForm(instance=product)
    return render(request, "admin/product_form.html", {"form": form, "title": "Modifier le produit"})


@admin_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
        messages.success(request, "Produit supprimé ✅")
        return redirect("products_admin_list")
    return render(request, "admin/confirm_delete.html", {"obj": product, "title": "Supprimer le produit"})


# ----- Commandes -----
@login_required
def orders_all(request):
    # filtres rapides
    status = request.GET.get("status", "").strip()
    delivered = request.GET.get("delivered", "").strip()
    validated = request.GET.get("validated", "").strip()

    qs = Order.objects.select_related("product", "confirmed_by").order_by("-id")

    if status in ["PENDING", "CONFIRMED", "CANCELLED"]:
        qs = qs.filter(status=status)

    if delivered in ["0", "1"]:
        qs = qs.filter(is_delivered=(delivered == "1"))

    if validated in ["0", "1"]:
        qs = qs.filter(is_validated=(validated == "1"))

    total = qs.count()
    return render(request, "admin/orders_all.html", {"orders": qs, "total": total})


@login_required
def orders_by_status(request, key):
    # key: pending / confirmed / validated / delivered / cancelled
    qs = Order.objects.select_related("product", "confirmed_by").order_by("-id")
    title = ""

    if key == "pending":
        qs = qs.filter(status="PENDING")
        title = "Commandes en attente"
    elif key == "confirmed":
        qs = qs.filter(status="CONFIRMED")
        title = "Commandes confirmées"
    elif key == "validated":
        qs = qs.filter(status="CONFIRMED", is_validated=True)
        title = "Commandes validées"
    elif key == "delivered":
        qs = qs.filter(status="CONFIRMED", is_delivered=True)
        title = "Commandes livrées"
    elif key == "cancelled":
        qs = qs.filter(status="CANCELLED")
        title = "Commandes annulées"
    else:
        return redirect("orders_all")

    return render(request, "admin/orders_status.html", {"orders": qs, "title": title})


@login_required
def order_confirm(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.status != "PENDING":
        messages.warning(request, "Cette commande n'est pas en attente.")
        return redirect("orders_all")

    order.status = "CONFIRMED"
    order.confirmed_by = request.user
    order.confirmed_at = timezone.now()
    order.save()
    messages.success(request, "Commande confirmée ✅")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))


@login_required
def order_validate(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.status != "CONFIRMED":
        messages.warning(request, "La commande doit être confirmée d'abord.")
        return redirect("orders_all")

    order.is_validated = True
    order.validated_by = request.user
    order.validated_at = timezone.now()
    order.save()
    messages.success(request, "Commande validée ✅")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))


@login_required
def order_deliver(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.status != "CONFIRMED":
        messages.warning(request, "La commande doit être confirmée d'abord.")
        return redirect("orders_all")

    order.is_delivered = True
    order.delivered_by = request.user
    order.delivered_at = timezone.now()
    order.save()
    messages.success(request, "Livraison mise à jour ✅ (Livré)")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))


@login_required
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.status == "CANCELLED":
        messages.warning(request, "Commande déjà annulée.")
        return redirect("orders_all")

    order.status = "CANCELLED"
    order.cancelled_by = request.user
    order.cancelled_at = timezone.now()
    order.save()
    messages.success(request, "Commande annulée ✅")
    return redirect(request.META.get("HTTP_REFERER", "orders_all"))


# ----- Expéditions (colis) -----
@admin_required
def shipments_list(request):
    shipments = Shipment.objects.select_related("created_by").order_by("-id")
    return render(request, "admin/shipments_list.html", {"shipments": shipments})


@admin_required
def shipment_create(request):
    if request.method == "POST":
        form = ShipmentForm(request.POST, request.FILES)
        if form.is_valid():
            s = form.save(commit=False)
            s.created_by = request.user
            s.save()
            messages.success(request, "Colis ajouté ✅")
            return redirect("shipments_list")
    else:
        form = ShipmentForm()
    return render(request, "admin/shipment_form.html", {"form": form, "title": "Ajouter un colis"})


@admin_required
def shipment_update(request, pk):
    shipment = get_object_or_404(Shipment, pk=pk)
    if request.method == "POST":
        form = ShipmentForm(request.POST, request.FILES, instance=shipment)
        if form.is_valid():
            form.save()
            messages.success(request, "Colis modifié ✅")
            return redirect("shipments_list")
    else:
        form = ShipmentForm(instance=shipment)
    return render(request, "admin/shipment_form.html", {"form": form, "title": "Modifier le colis"})


@admin_required
def shipment_cancel(request, pk):
    shipment = get_object_or_404(Shipment, pk=pk)
    shipment.cancelled = True
    shipment.cancelled_by = request.user
    shipment.cancelled_at = timezone.now()
    shipment.save()
    messages.success(request, "Commande du colis annulée ✅")
    return redirect(request.META.get("HTTP_REFERER", "shipments_list"))


@admin_required
def shipment_toggle_received(request, pk):
    shipment = get_object_or_404(Shipment, pk=pk)
    shipment.is_received = not shipment.is_received
    shipment.save()
    messages.success(request, "Statut d'expédition mis à jour ✅")
    return redirect(request.META.get("HTTP_REFERER", "shipments_list"))


@admin_required
def shipment_delete(request, pk):
    shipment = get_object_or_404(Shipment, pk=pk)
    if request.method == "POST":
        shipment.delete()
        messages.success(request, "Colis supprimé ✅")
        return redirect("shipments_list")
    return render(request, "admin/confirm_delete.html", {"obj": shipment, "title": "Supprimer le colis"})


# ----- Dépenses -----
@admin_required
def expenses_list(request):
    expenses = Expense.objects.select_related("created_by").order_by("-id")
    total = Expense.objects.aggregate(s=Sum("amount"))["s"] or 0
    return render(request, "admin/expenses_list.html", {"expenses": expenses, "total": total})


@admin_required
def expense_create(request):
    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            e = form.save(commit=False)
            e.created_by = request.user
            e.save()
            messages.success(request, "Dépense ajoutée ✅")
            return redirect("expenses_list")
    else:
        form = ExpenseForm()
    return render(request, "admin/expense_form.html", {"form": form, "title": "Ajouter une dépense"})


@admin_required
def expense_update(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, "Dépense modifiée ✅")
            return redirect("expenses_list")
    else:
        form = ExpenseForm(instance=expense)
    return render(request, "admin/expense_form.html", {"form": form, "title": "Modifier la dépense"})


@admin_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Dépense supprimée ✅")
        return redirect("expenses_list")
    return render(request, "admin/confirm_delete.html", {"obj": expense, "title": "Supprimer la dépense"})


# ----- Cashflow & Confirmations -----
@login_required
def cashflow_view(request):
    total_validated_amount = Order.objects.filter(status="CONFIRMED", is_validated=True).aggregate(s=Sum("total_price"))["s"] or 0
    total_expenses_amount = Expense.objects.aggregate(s=Sum("amount"))["s"] or 0
    cashflow = int(total_validated_amount) - int(total_expenses_amount)

    expenses = Expense.objects.select_related("created_by").order_by("-id")
    validated_orders = Order.objects.select_related("product", "confirmed_by").filter(status="CONFIRMED", is_validated=True).order_by("-id")

    return render(request, "admin/cashflow.html", {
        "cashflow": cashflow,
        "total_validated_amount": total_validated_amount,
        "total_expenses_amount": total_expenses_amount,
        "expenses": expenses,
        "validated_orders": validated_orders,
    })


@login_required
def confirmations_view(request):
    total_confirmations = Order.objects.filter(status="CONFIRMED").count()
    total_validations = Order.objects.filter(status="CONFIRMED", is_validated=True).count()
    total_pending = Order.objects.filter(status="PENDING").count()

    return render(request, "admin/confirmations.html", {
        "total_confirmations": total_confirmations,
        "total_validations": total_validations,
        "total_pending": total_pending,
    })


# ----- Analytics (par mois / année) -----
@login_required
def analytics_view(request):
    # On agrège par année-mois via created_at__year/month
    orders = Order.objects.all()
    expenses = Expense.objects.all()
    shipments = Shipment.objects.filter(cancelled=False)

    # Encaissement = total commandes validées
    encaissements = (
        orders.filter(status="CONFIRMED", is_validated=True)
        .values("created_at__year", "created_at__month")
        .annotate(total=Sum("total_price"))
        .order_by("created_at__year", "created_at__month")
    )

    depenses = (
        expenses.values("expense_date__year", "expense_date__month")
        .annotate(total=Sum("amount"))
        .order_by("expense_date__year", "expense_date__month")
    )

    # commandes par statut
    commandes_all = (
        orders.values("created_at__year", "created_at__month")
        .annotate(total=Count("id"))
        .order_by("created_at__year", "created_at__month")
    )
    commandes_pending = (
        orders.filter(status="PENDING").values("created_at__year", "created_at__month")
        .annotate(total=Count("id"))
        .order_by("created_at__year", "created_at__month")
    )
    commandes_cancelled = (
        orders.filter(status="CANCELLED").values("created_at__year", "created_at__month")
        .annotate(total=Count("id"))
        .order_by("created_at__year", "created_at__month")
    )

    expeditions = (
        shipments.values("created_at__year", "created_at__month")
        .annotate(total=Count("id"))
        .order_by("created_at__year", "created_at__month")
    )

    # transformer en listes JSON-friendly
    def to_series(qs, year_key, month_key):
        labels = []
        values = []
        for row in qs:
            y = row[year_key]
            m = row[month_key]
            labels.append(f"{m:02d}/{y}")
            values.append(int(row["total"] or 0))
        return labels, values

    enc_labels, enc_vals = to_series(encaissements, "created_at__year", "created_at__month")
    dep_labels, dep_vals = to_series(depenses, "expense_date__year", "expense_date__month")
    all_labels, all_vals = to_series(commandes_all, "created_at__year", "created_at__month")
    pend_labels, pend_vals = to_series(commandes_pending, "created_at__year", "created_at__month")
    canc_labels, canc_vals = to_series(commandes_cancelled, "created_at__year", "created_at__month")
    exp_labels, exp_vals = to_series(expeditions, "created_at__year", "created_at__month")

    return render(request, "admin/analytics.html", {
        "enc_labels": enc_labels, "enc_vals": enc_vals,
        "dep_labels": dep_labels, "dep_vals": dep_vals,
        "all_labels": all_labels, "all_vals": all_vals,
        "pend_labels": pend_labels, "pend_vals": pend_vals,
        "canc_labels": canc_labels, "canc_vals": canc_vals,
        "exp_labels": exp_labels, "exp_vals": exp_vals,
    })
