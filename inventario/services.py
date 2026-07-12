#services.py es la capa de lógica de negocio pura, sin dependencias de Django HTTP ni serializers.
#Es la capa que orquesta los repositories y factories para cumplir las reglas de negocio.


import uuid
import logging
from django.db import transaction

from .models import Producto, MovimientoStock, TipoMovimiento
from .repositories import ProductoRepository, MovimientoRepository
from .factories import ProductoFactoryProvider

logger = logging.getLogger(__name__)


class InventarioService:

    def __init__(self):
        self.producto_repo   = ProductoRepository()
        self.movimiento_repo = MovimientoRepository()


    # Administración de productos (CRUD)


    @transaction.atomic
    def crear_producto(
        self,
        sku: str,
        nombre: str,
        tipo_carga: str,
        bodega_id: str,
        precio_costo: float,
        precio_venta: float,
        descripcion: str = None,
        stock_inicial: int = 0,
        umbral_critico: int = None,
        umbral_bajo: int = None,
        rut_empresa: str = None,
    ) -> Producto:
        if self.producto_repo.sku_existe(sku, rut_empresa=rut_empresa):
            raise ValueError(f"Ya existe un producto con SKU '{sku}'.")

        bodega_uuid = uuid.UUID(bodega_id)
        overrides = {}
        if umbral_critico is not None:
            overrides['umbral_critico'] = umbral_critico
        if umbral_bajo is not None:
            overrides['umbral_bajo'] = umbral_bajo

        factory = ProductoFactoryProvider.obtener_factory(tipo_carga, self.producto_repo)
        producto = factory.crear_producto(
            sku=sku,
            nombre=nombre,
            bodega_id=bodega_uuid,
            precio_costo=precio_costo,
            precio_venta=precio_venta,
            descripcion=descripcion,
            stock_inicial=stock_inicial,
            rut_empresa=rut_empresa,
            **overrides,
        )

        # Si hay stock inicial, registrarlo como movimiento de entrada
        if stock_inicial > 0:
            self.movimiento_repo.registrar(
                producto=producto,
                tipo=TipoMovimiento.ENTRADA,
                cantidad=stock_inicial,
                stock_antes=0,
                stock_despues=stock_inicial,
                notas="Stock inicial al crear el producto.",
            )

        logger.info(f"[InventarioService] Producto creado: SKU={sku}, Stock={stock_inicial}")
        return producto

    def actualizar_producto(self, sku: str, datos: dict, rut_empresa: str = None) -> Producto:
        """
        Actualización parcial (PATCH): solo los campos presentes en 'datos'.
        No permite actualizar el SKU (es el identificador de negocio inmutable).
        No permite actualizar el stock directamente (debe hacerse por agregar_stock).
        """
        producto = self._obtener_o_error(sku, rut_empresa=rut_empresa)

        # Proteger campos que no se pueden actualizar por esta vía
        datos.pop('sku', None)
        datos.pop('stock_actual', None)

        # Convertir bodega_id a UUID si viene como string
        if 'bodega_id' in datos:
            datos['bodega_id'] = uuid.UUID(datos['bodega_id'])

        return self.producto_repo.actualizar(producto, datos)

    def eliminar_producto(self, sku: str, rut_empresa: str = None) -> None:
        producto = self._obtener_o_error(sku, rut_empresa=rut_empresa)
        if producto.stock_actual > 0:
            raise ValueError(
                f"El producto '{sku}' tiene {producto.stock_actual} unidades en stock. "
                f"Agota o reasigna el stock antes de eliminar el producto."
            )
        self.producto_repo.eliminar(producto)
        logger.info(f"[InventarioService] Producto desactivado: SKU={sku}")


    # Control de stock


    @transaction.atomic
    def agregar_stock(
        self,
        sku: str,
        cantidad: int,
        notas: str = None,
        rut_empresa: str = None,
    ) -> Producto:
        if cantidad <= 0:
            raise ValueError("La cantidad a agregar debe ser un número positivo.")

        producto      = self._obtener_o_error(sku, rut_empresa=rut_empresa)
        stock_antes   = producto.stock_actual
        stock_despues = stock_antes + cantidad

        producto = self.producto_repo.actualizar_stock(producto, stock_despues)
        self.movimiento_repo.registrar(
            producto=producto,
            tipo=TipoMovimiento.ENTRADA,
            cantidad=cantidad,
            stock_antes=stock_antes,
            stock_despues=stock_despues,
            notas=notas,
        )

        logger.info(f"[InventarioService] Stock agregado: SKU={sku}, +{cantidad} ({stock_antes}→{stock_despues})")
        return producto

    @transaction.atomic
    def descontar_stock(
        self,
        sku: str,
        cantidad: int,
        pedido_id: str = None,
        notas: str = None,
        rut_empresa: str = None,
    ) -> Producto:
        if cantidad <= 0:
            raise ValueError("La cantidad a descontar debe ser un número positivo.")

        producto = self._obtener_o_error(sku, rut_empresa=rut_empresa)

        if producto.stock_actual < cantidad:
            raise ValueError(
                f"Stock insuficiente para SKU '{sku}'. "
                f"Disponible: {producto.stock_actual}, Solicitado: {cantidad}."
            )

        stock_antes   = producto.stock_actual
        stock_despues = stock_antes - cantidad
        pedido_uuid   = uuid.UUID(pedido_id) if pedido_id else None

        producto = self.producto_repo.actualizar_stock(producto, stock_despues)
        self.movimiento_repo.registrar(
            producto=producto,
            tipo=TipoMovimiento.SALIDA_PEDIDO,
            cantidad=-cantidad,    # Negativo para indicar salida
            stock_antes=stock_antes,
            stock_despues=stock_despues,
            pedido_id_referencia=pedido_uuid,
            notas=notas,
        )

        logger.info(f"[InventarioService] Stock descontado: SKU={sku}, -{cantidad} ({stock_antes}→{stock_despues})")
        return producto

    # Consultas

    def obtener_producto(self, sku: str, rut_empresa: str = None) -> Producto:
        return self._obtener_o_error(sku, rut_empresa=rut_empresa)

    def listar_productos(
        self,
        bodega_id: str = None,
        tipo_carga: str = None,
        rut_empresa: str = None,
    ) -> list:
        bodega_uuid = uuid.UUID(bodega_id) if bodega_id else None
        return self.producto_repo.listar_todos(
            bodega_id=bodega_uuid,
            tipo_carga=tipo_carga,
            rut_empresa=rut_empresa,
        )

    def consultar_stock_para_pedidos(self, sku: str, rut_empresa: str = None) -> dict:
        producto = self._obtener_o_error(sku, rut_empresa=rut_empresa)
        return {
            'sku':        producto.sku,
            'nombre':     producto.nombre,
            'cantidad':   producto.stock_actual,
            'estado':     producto.estado,
            'disponible': producto.stock_actual > 0,
        }

    def listar_alertas(self, rut_empresa: str = None) -> dict:
        return {
            'criticos': self.producto_repo.listar_criticos(rut_empresa=rut_empresa),
            'bajos':    self.producto_repo.listar_bajos(rut_empresa=rut_empresa),
        }

    def listar_movimientos(self, sku: str = None, rut_empresa: str = None) -> list:
        if sku:
            return self.movimiento_repo.listar_por_producto(sku, rut_empresa=rut_empresa)
        return self.movimiento_repo.listar_todos(rut_empresa=rut_empresa)


    # Helpers privados


    def _obtener_o_error(self, sku: str, rut_empresa: str = None) -> Producto:
        producto = self.producto_repo.obtener_por_sku(sku, rut_empresa=rut_empresa)
        if not producto:
            raise ValueError(f"Producto con SKU '{sku}' no encontrado o inactivo.")
        return producto