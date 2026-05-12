from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/inventario/', include('inventario.urls')),  # Incluye las URLs de la app inventario
]
