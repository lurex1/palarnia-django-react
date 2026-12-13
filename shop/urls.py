from django.urls import path

from .fake_warehouse import FakeWarehouseOrdersView
from .views import OrderListCreateView, ProductDetailView, ProductListView

urlpatterns = [
    path("products/", ProductListView.as_view(), name="product-list"),
    path("products/<slug:slug>/", ProductDetailView.as_view(), name="product-detail"),
    path("orders/", OrderListCreateView.as_view(), name="orders"),
    path("fake-warehouse/orders", FakeWarehouseOrdersView.as_view(), name="fake-warehouse-orders"),
]
