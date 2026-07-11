#repositories permite que services y views interactúen con la base de datos sin acoplarse al ORM. Es la capa de abstracción para consultas y operaciones sobre los modelos.

import uuid
from typing import Optional, List

from .models import Producto, MovimientoStock, TipoMovimiento


class ProductoRepository:

    # Escritura

    def crear(
        self,
        sku: str,
        nombre: str,
        tipo_carga: str,
        bodega_id: uuid.UUID,
        precio_costo: float,
        precio_venta: float,
        umbral_critico: int,
        umbral_bajo: int,
        descripcion: str = None,
        stock_inicial: int = 0,
        rut_empresa: str = None,
    ) -> Producto:
        return Producto.objects.create(
            sku=sku,
            nombre=nombre,
            tipo_carga=tipo_carga,
            bodega_id=bodega_id,
            precio_costo=precio_costo,
            precio_venta=precio_venta,
            umbral_critico=umbral_critico,
            umbral_bajo=umbral_bajo,
            descripcion=descripcion,
            stock_actual=stock_inicial,
            rut_empresa=rut_empresa,
        )

    def actualizar(self, producto: Producto, datos: dict) -> Producto:
        campos_actualizables = [
            'nombre', 'descripcion', 'tipo_carga', 'bodega_id',
            'precio_costo', 'precio_venta', 'umbral_critico', 'umbral_bajo', 'activo'
        ]
        campos_a_guardar = []
        for campo in campos_actualizables:
            if campo in datos:
                setattr(producto, campo, datos[campo])
                campos_a_guardar.append(campo)

        if campos_a_guardar:
            campos_a_guardar.append('fecha_actualizacion')
            producto.save(update_fields=campos_a_guardar)
        return producto

    def actualizar_stock(self, producto: Producto, nuevo_stock: int) -> Producto:
        producto.stock_actual = nuevo_stock
        producto.save(update_fields=['stock_actual', 'fecha_actualizacion'])
        return producto

    def eliminar(self, producto: Producto) -> None:
        producto.activo = False
        producto.save(update_fields=['activo', 'fecha_actualizacion'])


    # Lectura


    def obtener_por_sku(self, sku: str, rut_empresa: str = None) -> Optional[Producto]:
        filtro = {'sku': sku, 'activo': True}
        if rut_empresa:
            filtro['rut_empresa'] = rut_empresa
        try:
            return Producto.objects.get(**filtro)
        except Producto.DoesNotExist:
            return None

    def obtener_por_id(self, producto_id: uuid.UUID) -> Optional[Producto]:
        try:
            return Producto.objects.get(id=producto_id, activo=True)
        except Producto.DoesNotExist:
            return None

    def listar_todos(self, bodega_id: uuid.UUID = None, tipo_carga: str = None, rut_empresa: str = None) -> List[Producto]:
        qs = Producto.objects.filter(activo=True)
        if rut_empresa:
            qs = qs.filter(rut_empresa=rut_empresa)
        if bodega_id:
            qs = qs.filter(bodega_id=bodega_id)
        if tipo_carga:
            qs = qs.filter(tipo_carga=tipo_carga)
        return list(qs)

    def listar_criticos(self, rut_empresa: str = None) -> List[Producto]:
        from django.db.models import F
        filtro = {'activo': True, 'stock_actual__lte': F('umbral_critico')}
        if rut_empresa:
            filtro['rut_empresa'] = rut_empresa
        return list(Producto.objects.filter(**filtro))

    def listar_bajos(self, rut_empresa: str = None) -> List[Producto]:
        from django.db.models import F
        filtro = {
            'activo': True,
            'stock_actual__gt': F('umbral_critico'),
            'stock_actual__lte': F('umbral_bajo'),
        }
        if rut_empresa:
            filtro['rut_empresa'] = rut_empresa
        return list(Producto.objects.filter(**filtro))

    def sku_existe(self, sku: str) -> bool:
        return Producto.objects.filter(sku=sku).exists()


class MovimientoRepository:

    def registrar(
        self,
        producto: Producto,
        tipo: TipoMovimiento,
        cantidad: int,
        stock_antes: int,
        stock_despues: int,
        pedido_id_referencia: uuid.UUID = None,
        notas: str = None,
    ) -> MovimientoStock:
        return MovimientoStock.objects.create(
            producto=producto,
            tipo=tipo,
            cantidad=cantidad,
            stock_antes=stock_antes,
            stock_despues=stock_despues,
            pedido_id_referencia=pedido_id_referencia,
            notas=notas,
        )

    def listar_por_producto(self, sku: str, rut_empresa: str = None) -> List[MovimientoStock]:
        filtro = {'producto__sku': sku}
        if rut_empresa:
            filtro['producto__rut_empresa'] = rut_empresa
        return list(
            MovimientoStock.objects
            .filter(**filtro)
            .select_related('producto')
        )

    def listar_todos(self, rut_empresa: str = None) -> List[MovimientoStock]:
        filtro = {}
        if rut_empresa:
            filtro['producto__rut_empresa'] = rut_empresa
        return list(
            MovimientoStock.objects.filter(**filtro).select_related('producto')
        )