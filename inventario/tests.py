#Pruebas unitarias ejecutar python manage.py test inventario.tests

import uuid
from decimal import Decimal
from unittest.mock import MagicMock

from django.test import TestCase

from inventario.models import Producto, MovimientoStock, TipoCarga, TipoMovimiento, EstadoStock
from inventario.repositories import ProductoRepository, MovimientoRepository
from inventario.services import InventarioService
from inventario.factories import (
    ProductoFactoryProvider,
    ProductoFragilFactory,
    ProductoPerecederaFactory,
    ProductoVoluminosaFactory,
)



TEST_RUT = '76543210-9'


# FIXTURES comunes


def datos_producto_base() -> dict:
    return {
        'sku':            'TEST-SKU-001',
        'nombre':         'Monitor 4K',
        'tipo_carga':     TipoCarga.FRAGIL,
        'bodega_id':      str(uuid.uuid4()),
        'precio_costo':   150000.0,
        'precio_venta':   220000.0,
        'stock_inicial':  20,
        'umbral_critico': 5,
        'umbral_bajo':    12,
        'rut_empresa':    TEST_RUT,
    }



# TESTS: Modelo — Estado calculado
# verifica que la propiedad .estado del modelo calcule correctamente el estado según los umbrales.

class TestProductoEstado(TestCase):
    def _producto(self, stock, critico=5, bajo=15) -> Producto:
        p = Producto()
        p.stock_actual   = stock
        p.umbral_critico = critico
        p.umbral_bajo    = bajo
        return p

    def test_estado_critico_cuando_stock_menor_o_igual_umbral_critico(self):
        self.assertEqual(self._producto(stock=3).estado,  EstadoStock.CRITICO)
        self.assertEqual(self._producto(stock=5).estado,  EstadoStock.CRITICO)

    def test_estado_bajo_cuando_stock_entre_umbrales(self):
        self.assertEqual(self._producto(stock=6).estado,  EstadoStock.BAJO)
        self.assertEqual(self._producto(stock=15).estado, EstadoStock.BAJO)

    def test_estado_normal_cuando_stock_sobre_umbral_bajo(self):
        self.assertEqual(self._producto(stock=16).estado, EstadoStock.NORMAL)
        self.assertEqual(self._producto(stock=100).estado, EstadoStock.NORMAL)

    def test_stock_cero_es_critico(self):
        self.assertEqual(self._producto(stock=0).estado, EstadoStock.CRITICO)



# TESTS: Repository Pattern


class TestProductoRepository(TestCase):

    def setUp(self):
        self.repo     = ProductoRepository()
        self.bodega_id = uuid.uuid4()

    def _crear(self, sku='SKU-A', stock=10, critico=3, bajo=8) -> Producto:
        return self.repo.crear(
            sku=sku, nombre='Producto Test',
            tipo_carga=TipoCarga.GENERAL,
            bodega_id=self.bodega_id,
            precio_costo=1000.0, precio_venta=1500.0,
            umbral_critico=critico, umbral_bajo=bajo,
            stock_inicial=stock,
            rut_empresa=TEST_RUT,
        )

    def test_crear_producto_persiste_en_bd(self):
        p = self._crear(sku='SKU-REPO-1')
        self.assertIsNotNone(p.id)
        self.assertEqual(p.sku, 'SKU-REPO-1')
        self.assertTrue(p.activo)

    def test_obtener_por_sku_retorna_producto(self):
        self._crear(sku='SKU-REPO-2')
        p = self.repo.obtener_por_sku('SKU-REPO-2', rut_empresa=TEST_RUT)
        self.assertIsNotNone(p)
        self.assertEqual(p.sku, 'SKU-REPO-2')

    def test_obtener_por_sku_inexistente_retorna_none(self):
        self.assertIsNone(self.repo.obtener_por_sku('SKU-NO-EXISTE', rut_empresa=TEST_RUT))

    def test_actualizar_stock_guarda_nuevo_valor(self):
        p = self._crear(sku='SKU-REPO-3', stock=10)
        p = self.repo.actualizar_stock(p, 25)
        self.assertEqual(p.stock_actual, 25)

    def test_eliminar_hace_soft_delete(self):
        p = self._crear(sku='SKU-REPO-4', stock=0)
        self.repo.eliminar(p)
        self.assertIsNone(self.repo.obtener_por_sku('SKU-REPO-4', rut_empresa=TEST_RUT))

    def test_listar_criticos_filtra_correctamente(self):
        self._crear(sku='SKU-CRIT-1', stock=2, critico=5)   # stock(2) <= critico(5) → CRITICO
        self._crear(sku='SKU-CRIT-2', stock=10, critico=5)  # NORMAL
        criticos = self.repo.listar_criticos(rut_empresa=TEST_RUT)
        skus = [p.sku for p in criticos]
        self.assertIn('SKU-CRIT-1', skus)
        self.assertNotIn('SKU-CRIT-2', skus)

    def test_sku_existe_detecta_duplicados(self):
        self._crear(sku='SKU-DUP-1')
        self.assertTrue(self.repo.sku_existe('SKU-DUP-1', rut_empresa=TEST_RUT))
        self.assertFalse(self.repo.sku_existe('SKU-NO-EXISTE', rut_empresa=TEST_RUT))



# TESTS: Factory Method


class TestProductoFactory(TestCase):

    def setUp(self):
        self.repo      = ProductoRepository()
        self.bodega_id = uuid.uuid4()

    def _crear_con_factory(self, tipo_carga) -> Producto:
        factory = ProductoFactoryProvider.obtener_factory(tipo_carga, self.repo)
        return factory.crear_producto(
            sku=f'SKU-FACT-{tipo_carga}',
            nombre=f'Producto {tipo_carga}',
            bodega_id=self.bodega_id,
            precio_costo=1000.0,
            precio_venta=2000.0,
        )

    def test_factory_fragil_tiene_umbrales_mas_altos_que_general(self):
        fragil  = self._crear_con_factory(TipoCarga.FRAGIL)
        general = self._crear_con_factory(TipoCarga.GENERAL)
        self.assertGreater(fragil.umbral_bajo, general.umbral_bajo)

    def test_factory_voluminosa_tiene_umbrales_mas_bajos(self):
        voluminosa = self._crear_con_factory(TipoCarga.VOLUMINOSA)
        general    = self._crear_con_factory(TipoCarga.GENERAL)
        self.assertLess(voluminosa.umbral_bajo, general.umbral_bajo)

    def test_factory_perecedera_tiene_umbral_bajo_mas_alto(self):
        perecedera = self._crear_con_factory(TipoCarga.PERECEDERA)
        self.assertGreaterEqual(perecedera.umbral_bajo, 30)

    def test_factory_asigna_tipo_carga_correcto(self):
        p = self._crear_con_factory(TipoCarga.PELIGROSA)
        self.assertEqual(p.tipo_carga, TipoCarga.PELIGROSA)

    def test_provider_tipo_invalido_lanza_error(self):
        with self.assertRaises(ValueError) as ctx:
            ProductoFactoryProvider.obtener_factory('inexistente', self.repo)
        self.assertIn('inexistente', str(ctx.exception))

    def test_overrides_sobreescriben_defaults(self):
        factory = ProductoFactoryProvider.obtener_factory(TipoCarga.GENERAL, self.repo)
        p = factory.crear_producto(
            sku='SKU-OVR', nombre='Test', bodega_id=self.bodega_id,
            precio_costo=100.0, precio_venta=200.0,
            umbral_critico=99, umbral_bajo=200,
        )
        self.assertEqual(p.umbral_critico, 99)
        self.assertEqual(p.umbral_bajo, 200)


# TESTS: Service Layer (reglas de negocio)


class TestInventarioService(TestCase):

    def setUp(self):
        self.service = InventarioService()

    def test_crear_producto_exitoso(self):
        d = datos_producto_base()
        p = self.service.crear_producto(**d)
        self.assertEqual(p.sku, d['sku'])
        self.assertEqual(p.stock_actual, d['stock_inicial'])

    def test_crear_producto_genera_movimiento_entrada(self):
        d = datos_producto_base()
        d['sku'] = 'SKU-MOV-TEST'
        self.service.crear_producto(**d)
        movimientos = self.service.listar_movimientos(sku='SKU-MOV-TEST', rut_empresa=TEST_RUT)
        self.assertEqual(len(movimientos), 1)
        self.assertEqual(movimientos[0].tipo, TipoMovimiento.ENTRADA)

    def test_crear_producto_sku_duplicado_lanza_error(self):
        self.service.crear_producto(**datos_producto_base())
        with self.assertRaises(ValueError) as ctx:
            self.service.crear_producto(**datos_producto_base())
        self.assertIn('ya existe', str(ctx.exception).lower())

    def test_agregar_stock_aumenta_cantidad(self):
        self.service.crear_producto(**datos_producto_base())
        p = self.service.agregar_stock('TEST-SKU-001', 10, rut_empresa=TEST_RUT)
        self.assertEqual(p.stock_actual, 30)   # 20 inicial + 10

    def test_agregar_stock_negativo_lanza_error(self):
        self.service.crear_producto(**datos_producto_base())
        with self.assertRaises(ValueError):
            self.service.agregar_stock('TEST-SKU-001', -5, rut_empresa=TEST_RUT)

    def test_descontar_stock_reduce_cantidad(self):
        self.service.crear_producto(**datos_producto_base())
        p = self.service.descontar_stock('TEST-SKU-001', 5, rut_empresa=TEST_RUT)
        self.assertEqual(p.stock_actual, 15)   # 20 - 5

    def test_descontar_mas_de_lo_disponible_lanza_error(self):
        self.service.crear_producto(**datos_producto_base())
        with self.assertRaises(ValueError) as ctx:
            self.service.descontar_stock('TEST-SKU-001', 999, rut_empresa=TEST_RUT)
        self.assertIn('insuficiente', str(ctx.exception).lower())

    def test_eliminar_producto_con_stock_lanza_error(self):
        self.service.crear_producto(**datos_producto_base())
        with self.assertRaises(ValueError) as ctx:
            self.service.eliminar_producto('TEST-SKU-001', rut_empresa=TEST_RUT)
        self.assertIn('stock', str(ctx.exception).lower())

    def test_eliminar_producto_sin_stock_es_exitoso(self):
        d = datos_producto_base()
        d['sku'] = 'SKU-ELIMINAR'
        d['stock_inicial'] = 0
        self.service.crear_producto(**d)
        self.service.eliminar_producto('SKU-ELIMINAR', rut_empresa=TEST_RUT)
        with self.assertRaises(ValueError):
            self.service.obtener_producto('SKU-ELIMINAR', rut_empresa=TEST_RUT)



    def test_consulta_stock_retorna_formato_correcto_para_pedidos(self):
        self.service.crear_producto(**datos_producto_base())
        resultado = self.service.consultar_stock_para_pedidos('TEST-SKU-001', rut_empresa=TEST_RUT)
        self.assertIn('sku',        resultado)
        self.assertIn('nombre',     resultado)
        self.assertIn('cantidad',   resultado)
        self.assertIn('estado',     resultado)
        self.assertIn('disponible', resultado)
        self.assertEqual(resultado['cantidad'], 20)
        self.assertTrue(resultado['disponible'])

    def test_producto_sin_stock_no_disponible(self):
        d = datos_producto_base()
        d['sku']           = 'SKU-EMPTY'
        d['stock_inicial'] = 0
        self.service.crear_producto(**d)
        resultado = self.service.consultar_stock_para_pedidos('SKU-EMPTY', rut_empresa=TEST_RUT)
        self.assertFalse(resultado['disponible'])
        self.assertEqual(resultado['estado'], 'Critico')

    def test_alertas_retorna_criticos_y_bajos(self):
        # Producto crítico
        d1 = datos_producto_base()
        d1['sku'] = 'SKU-ALR-1'
        d1['stock_inicial'] = 2   # <= umbral_critico(5) → CRITICO
        self.service.crear_producto(**d1)

        # Producto normal
        d2 = datos_producto_base()
        d2['sku'] = 'SKU-ALR-2'
        d2['stock_inicial'] = 20  # Normal
        self.service.crear_producto(**d2)

        alertas = self.service.listar_alertas(rut_empresa=TEST_RUT)
        skus_criticos = [p.sku for p in alertas['criticos']]
        self.assertIn('SKU-ALR-1', skus_criticos)
        self.assertNotIn('SKU-ALR-2', skus_criticos)

    def test_movimientos_registran_historial_completo(self):
        d = datos_producto_base()
        d['sku'] = 'SKU-HIST'
        self.service.crear_producto(**d)          # 1 movimiento (entrada inicial)
        self.service.agregar_stock('SKU-HIST', 5, rut_empresa=TEST_RUT) # 2do movimiento
        self.service.descontar_stock('SKU-HIST', 3, rut_empresa=TEST_RUT) # 3er movimiento

        movimientos = self.service.listar_movimientos(sku='SKU-HIST', rut_empresa=TEST_RUT)
        self.assertEqual(len(movimientos), 3)