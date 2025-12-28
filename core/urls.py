from django.urls import path
from . import views

urlpatterns = [
    # PUBLIC
    path("", views.product_list, name="product_list"),
    path("produit/<int:pk>/", views.product_detail, name="product_detail"),

    # ADMIN
    path("admin/dashboard/", views.admin_dashboard, name="admin_dashboard"),

    path("admin/produits/", views.products_admin_list, name="products_admin_list"),
    path("admin/produits/ajouter/", views.product_create, name="product_create"),
    path("admin/produits/<int:pk>/modifier/", views.product_update, name="product_update"),
    path("admin/produits/<int:pk>/supprimer/", views.product_delete, name="product_delete"),

    path("admin/commandes/", views.orders_all, name="orders_all"),
    path("admin/commandes/<str:key>/", views.orders_by_status, name="orders_by_status"),

    path("admin/commande/<int:pk>/confirmer/", views.order_confirm, name="order_confirm"),
    path("admin/commande/<int:pk>/valider/", views.order_validate, name="order_validate"),
    path("admin/commande/<int:pk>/livrer/", views.order_deliver, name="order_deliver"),
    path("admin/commande/<int:pk>/annuler/", views.order_cancel, name="order_cancel"),

    path("admin/expeditions/", views.shipments_list, name="shipments_list"),
    path("admin/expeditions/ajouter/", views.shipment_create, name="shipment_create"),
    path("admin/expeditions/<int:pk>/modifier/", views.shipment_update, name="shipment_update"),
    path("admin/expeditions/<int:pk>/annuler/", views.shipment_cancel, name="shipment_cancel"),
    path("admin/expeditions/<int:pk>/recu-toggle/", views.shipment_toggle_received, name="shipment_toggle_received"),
    path("admin/expeditions/<int:pk>/supprimer/", views.shipment_delete, name="shipment_delete"),

    path("admin/depenses/", views.expenses_list, name="expenses_list"),
    path("admin/depenses/ajouter/", views.expense_create, name="expense_create"),
    path("admin/depenses/<int:pk>/modifier/", views.expense_update, name="expense_update"),
    path("admin/depenses/<int:pk>/supprimer/", views.expense_delete, name="expense_delete"),

    path("admin/cashflow/", views.cashflow_view, name="cashflow"),
    path("admin/confirmations/", views.confirmations_view, name="confirmations"),
    path("admin/analytics/", views.analytics_view, name="analytics"),
]
