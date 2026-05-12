from django.urls import path
from .views import (
    ProductoListCreateView,
    ProductoDetailView,
    AgregarStockView,
    ConsultaStockView,
    AlertasStockView,
    MovimientoListView,
)

urlpatterns = [
    #  Productos (CRUD) 
    path('productos/',            ProductoListCreateView.as_view(), name='producto-list-create'),
    path('productos/<str:sku>/',  ProductoDetailView.as_view(),     name='producto-detail'),

    # Stock 
    path('productos/<str:sku>/agregar-stock/', AgregarStockView.as_view(), name='agregar-stock'),

    # ENDPOINT CRÍTICO — Consumido por el Circuit Breaker 
    # URL: /api/inventario/stock/<sku>/
    path('stock/<str:sku>/', ConsultaStockView.as_view(), name='consulta-stock'),

    # Dashboard 
    path('alertas/',       AlertasStockView.as_view(), name='alertas-stock'),
    path('movimientos/',   MovimientoListView.as_view(), name='movimientos'),
]