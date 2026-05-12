from rest_framework import serializers
from .models import Producto, MovimientoStock, TipoCarga

#Serializer permite pasar los datos complejos en tipos de datos nativos de Python, que luego pueden ser renderizados a JSON o XML para la respuesta HTTP. También se utilizan para validar los datos de entrada en las solicitudes POST/PATCH.

# SALIDA


class ProductoSerializer(serializers.ModelSerializer):
    estado             = serializers.CharField(read_only=True)   # propiedad del modelo
    tipo_carga_display = serializers.CharField(
                                source='get_tipo_carga_display',
                                read_only=True)

    class Meta:
        model  = Producto
        fields = [
            'id', 'sku', 'nombre', 'descripcion',
            'tipo_carga', 'tipo_carga_display',
            'bodega_id',
            'stock_actual', 'umbral_critico', 'umbral_bajo',
            'estado',
            'precio_costo', 'precio_venta',
            'activo', 'fecha_creacion', 'fecha_actualizacion',
        ]
        read_only_fields = [
            'id', 'estado', 'tipo_carga_display',
            'stock_actual', 'fecha_creacion', 'fecha_actualizacion',
        ]


class StockConsultaSerializer(serializers.Serializer):
    sku        = serializers.CharField()
    nombre     = serializers.CharField()
    cantidad   = serializers.IntegerField()
    estado     = serializers.CharField()
    disponible = serializers.BooleanField()


class MovimientoStockSerializer(serializers.ModelSerializer):
    producto_sku    = serializers.CharField(source='producto.sku',    read_only=True)
    producto_nombre = serializers.CharField(source='producto.nombre', read_only=True)
    tipo_display    = serializers.CharField(source='get_tipo_display', read_only=True)

    class Meta:
        model  = MovimientoStock
        fields = [
            'id', 'producto_sku', 'producto_nombre',
            'tipo', 'tipo_display', 'cantidad',
            'stock_antes', 'stock_despues',
            'pedido_id_referencia', 'notas', 'fecha',
        ]



# ENTRADA (validación)


class CrearProductoSerializer(serializers.Serializer):
    sku            = serializers.CharField(max_length=100)
    nombre         = serializers.CharField(max_length=300)
    descripcion    = serializers.CharField(required=False, allow_blank=True, default=None)
    tipo_carga     = serializers.ChoiceField(choices=TipoCarga.choices)
    bodega_id      = serializers.UUIDField()
    precio_costo   = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01)
    precio_venta   = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01)
    stock_inicial  = serializers.IntegerField(min_value=0, default=0)
    umbral_critico = serializers.IntegerField(min_value=0, required=False)
    umbral_bajo    = serializers.IntegerField(min_value=1, required=False)

    def validate(self, data):
        critico = data.get('umbral_critico')
        bajo    = data.get('umbral_bajo')
        if critico is not None and bajo is not None:
            if critico >= bajo:
                raise serializers.ValidationError(
                    "umbral_critico debe ser menor que umbral_bajo."
                )
        return data


class ActualizarProductoSerializer(serializers.Serializer):
    nombre         = serializers.CharField(max_length=300, required=False)
    descripcion    = serializers.CharField(required=False, allow_blank=True)
    tipo_carga     = serializers.ChoiceField(choices=TipoCarga.choices, required=False)
    bodega_id      = serializers.UUIDField(required=False)
    precio_costo   = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01, required=False)
    precio_venta   = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01, required=False)
    umbral_critico = serializers.IntegerField(min_value=0, required=False)
    umbral_bajo    = serializers.IntegerField(min_value=1, required=False)
    activo         = serializers.BooleanField(required=False)

    def validate(self, data):
        critico = data.get('umbral_critico')
        bajo    = data.get('umbral_bajo')
        if critico is not None and bajo is not None and critico >= bajo:
            raise serializers.ValidationError(
                "umbral_critico debe ser menor que umbral_bajo."
            )
        return data


class AgregarStockSerializer(serializers.Serializer):
    cantidad = serializers.IntegerField(min_value=1)
    notas    = serializers.CharField(required=False, allow_blank=True, default=None)