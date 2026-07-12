#Models nos permite definir la estructura de datos y las reglas de negocio a nivel de base de datos. 
# Aquí se encuentran las definiciones de los modelos Producto y MovimientoStock, junto con sus atributos, validaciones y relaciones. 
# Este archivo es fundamental para garantizar la integridad de los datos y la lógica de negocio relacionada con el inventario.




import uuid
from django.db import models


# ENUMERACIONES


class TipoCarga(models.TextChoices):

    FRAGIL     = 'Fragil',     'Frágil'
    DURO       = 'Duro',       'Duro/Resistente'
    PELIGROSA  = 'Peligrosa',  'Carga Peligrosa'
    PERECEDERA = 'Perecedera', 'Carga Perecedera'
    GENERAL    = 'General',    'Carga General'
    VOLUMINOSA = 'Voluminosa', 'Carga Voluminosa'


class EstadoStock(models.TextChoices):

    CRITICO = 'Critico', 'Crítico'
    BAJO    = 'Bajo',    'Bajo'
    NORMAL  = 'Normal',  'Normal'


class TipoMovimiento(models.TextChoices):

    ENTRADA        = 'Entrada',        'Entrada de stock'
    SALIDA_PEDIDO  = 'SalidaPedido',   'Salida por pedido'
    AJUSTE_MANUAL  = 'AjusteManual',   'Ajuste manual'
    DEVOLUCION     = 'Devolucion',     'Devolución'



# PRODUCTO con sus atributos y validaciones

class Producto(models.Model):

    # Identificación 
    id     = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rut_empresa = models.CharField(max_length=12, db_index=True, null=True, blank=True, default=None)
    sku    = models.CharField(
                max_length=100,
                help_text="Identificador único del producto por empresa. "
                "MS-Pedidos lo usa para consultar stock vía HTTP.")
    nombre = models.CharField(max_length=300)
    descripcion = models.TextField(blank=True, null=True)

    # Clasificación logística
    tipo_carga = models.CharField(
                    max_length=20,
                    choices=TipoCarga.choices,
                    default=TipoCarga.GENERAL)

    # Bodega de almacenamiento 
    bodega_id = models.UUIDField(
                    help_text="UUID de la Bodega en MS-Pedidos. "
                            "Referencia lógica, sin FK directa entre microservicios.")

    #  Stock y umbrales 
    stock_actual   = models.IntegerField(
                        default=0,
                        help_text="Cantidad actual disponible en bodega.")
    umbral_critico = models.IntegerField(
                        default=5,
                        help_text="Si stock_actual <= este valor, el estado pasa a CRITICO.")
    umbral_bajo    = models.IntegerField(
                        default=15,
                        help_text="Si stock_actual <= este valor (y > umbral_critico), "
                                "el estado pasa a BAJO.")

    #  Precios
    precio_costo = models.DecimalField(
                        max_digits=12,
                        decimal_places=2,
                    help_text="Precio de adquisición o costo del producto.")
    precio_venta = models.DecimalField(
                        max_digits=12,
                        decimal_places=2,
                        help_text="Precio de venta al cliente. "
                                "ES el precio que MS-Pedidos usa en DetallePedido.")

    #  Control 
    activo              = models.BooleanField(default=True)
    fecha_creacion      = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'producto'
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(
                fields=['sku', 'rut_empresa'],
                name='unique_sku_per_tenant'
            ),
        ]

    def __str__(self):
        return f"[{self.sku}] {self.nombre} | Stock: {self.stock_actual} | {self.estado}"

    #  Estado calculado (propiedad, no campo de BD para que calcule dinamicamente cada vez que se accede a el evitando inconcistencias)
    @property
    def estado(self) -> str:
        if self.stock_actual <= self.umbral_critico:
            return EstadoStock.CRITICO
        if self.stock_actual <= self.umbral_bajo:
            return EstadoStock.BAJO
        return EstadoStock.NORMAL

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.umbral_critico >= self.umbral_bajo:
            raise ValidationError(
                f"Recibido: umbral_critico={self.umbral_critico}, umbral_bajo={self.umbral_bajo}."
            )
        if self.precio_costo and self.precio_venta:
            if self.precio_costo > self.precio_venta:
                raise ValidationError(
                    "El precio de venta no puede ser menor que el precio de costo. "
                    "Revisar márgenes del producto."
                )



# MOVIMIENTO DE STOCK (Auditoría inmutable )
class MovimientoStock(models.Model):

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    producto   = models.ForeignKey(
                    Producto,
                    on_delete=models.PROTECT,
                    related_name='movimientos',
                    help_text="PROTECT: no se puede eliminar un producto con historial de stock.")

    tipo       = models.CharField(max_length=20, choices=TipoMovimiento.choices)
    cantidad   = models.IntegerField(
                    help_text="Positivo para entradas, negativo para salidas.")
    stock_antes = models.IntegerField(
                    help_text="Snapshot del stock ANTES de aplicar este movimiento.")
    stock_despues = models.IntegerField(
                    help_text="Snapshot del stock DESPUÉS de aplicar este movimiento.")

    pedido_id_referencia = models.UUIDField(
                            blank=True,
                            null=True,
                            help_text="UUID del pedido en MS-Pedidos que generó este movimiento. "
                                        "Null si el movimiento es manual o una entrada.")
    notas         = models.TextField(blank=True, null=True)
    fecha         = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'movimiento_stock'
        ordering = ['-fecha']

    def __str__(self):
        signo = '+' if self.cantidad >= 0 else ''
        return (
            f"{self.get_tipo_display()} | "
            f"SKU:{self.producto.sku} | "
            f"{signo}{self.cantidad} | "
            f"{self.stock_antes} → {self.stock_despues}"
        )