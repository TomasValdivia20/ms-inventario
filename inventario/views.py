#Vistas — MS-Inventario  orquestradoras HTTP únicamente. Validan con serializadores → delegan al servicio → retornan respuesta.


import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .services import InventarioService
from .serializers import (
    ProductoSerializer,
    CrearProductoSerializer,
    ActualizarProductoSerializer,
    AgregarStockSerializer,
    StockConsultaSerializer,
    MovimientoStockSerializer,
)

logger = logging.getLogger(__name__)



# Productos — Listado y Creación


class ProductoListCreateView(APIView):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = InventarioService()

    def get(self, request):
        bodega_id  = request.query_params.get('bodega_id')
        tipo_carga = request.query_params.get('tipo_carga')
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        print(f"[DEBUG GET] HTTP_X_TENANT_RUT='{rut_empresa}'")
        try:
            productos = self.service.listar_productos(
                bodega_id=bodega_id,
                tipo_carga=tipo_carga,
                rut_empresa=rut_empresa,
            )
            return Response(ProductoSerializer(productos, many=True).data)
        except Exception as e:
            logger.error(f"[ProductoListCreate.get] {e}")
            return Response({'error': 'Error al listar productos.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        serializer = CrearProductoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        print(f"[DEBUG POST] HTTP_X_TENANT_RUT='{rut_empresa}'")
        try:
            producto = self.service.crear_producto(
                sku=data['sku'],
                nombre=data['nombre'],
                tipo_carga=data['tipo_carga'],
                bodega_id=str(data['bodega_id']),
                precio_costo=float(data['precio_costo']),
                precio_venta=float(data['precio_venta']),
                descripcion=data.get('descripcion'),
                stock_inicial=data.get('stock_inicial', 0),
                umbral_critico=data.get('umbral_critico'),
                umbral_bajo=data.get('umbral_bajo'),
                rut_empresa=rut_empresa,
            )
            return Response(ProductoSerializer(producto).data, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"[ProductoListCreate.post] {e}")
            return Response({'error': 'Error interno al crear el producto.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



# Productos — Detalle, Actualización y Eliminación


class ProductoDetailView(APIView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = InventarioService()

    def get(self, request, sku):
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        try:
            producto = self.service.obtener_producto(sku, rut_empresa=rut_empresa)
            return Response(ProductoSerializer(producto).data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, sku):
        return self._actualizar(request, sku)

    def patch(self, request, sku):
        return self._actualizar(request, sku)

    def _actualizar(self, request, sku):
        serializer = ActualizarProductoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        try:
            datos = {}
            for k, v in serializer.validated_data.items():
                if hasattr(v, 'as_tuple'):   # Es Decimal
                    datos[k] = float(v)
                elif hasattr(v, 'hex'):       # Es UUID
                    datos[k] = str(v)
                else:
                    datos[k] = v
            producto = self.service.actualizar_producto(sku, datos, rut_empresa=rut_empresa)
            return Response(ProductoSerializer(producto).data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, sku):
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        try:
            self.service.eliminar_producto(sku, rut_empresa=rut_empresa)
            return Response({'mensaje': f"Producto '{sku}' desactivado correctamente."})
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# Stock

class AgregarStockView(APIView):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = InventarioService()

    def post(self, request, sku):
        serializer = AgregarStockSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        try:
            producto = self.service.agregar_stock(
                sku=sku,
                cantidad=data['cantidad'],
                notas=data.get('notas'),
                rut_empresa=rut_empresa,
            )
            return Response(ProductoSerializer(producto).data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ConsultaStockView(APIView):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = InventarioService()

    def get(self, request, sku):
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        try:
            datos = self.service.consultar_stock_para_pedidos(sku, rut_empresa=rut_empresa)
            return Response(StockConsultaSerializer(datos).data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)


# Alertas


class AlertasStockView(APIView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = InventarioService()

    def get(self, request):
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        alertas = self.service.listar_alertas(rut_empresa=rut_empresa)
        return Response({
            'criticos': ProductoSerializer(alertas['criticos'], many=True).data,
            'bajos':    ProductoSerializer(alertas['bajos'],    many=True).data,
        })



# Movimientos de Stock (historial)
class MovimientoListView(APIView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = InventarioService()

    def get(self, request):
        sku = request.query_params.get('sku')
        rut_empresa = request.META.get('HTTP_X_TENANT_RUT')
        movimientos = self.service.listar_movimientos(sku=sku, rut_empresa=rut_empresa)
        return Response(MovimientoStockSerializer(movimientos, many=True).data)