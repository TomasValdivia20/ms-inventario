from django.contrib import admin


from inventario.models import Producto, MovimientoStock


# Register your models here.

admin.site.register(Producto)
admin.site.register(MovimientoStock)
