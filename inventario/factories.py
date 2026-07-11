#PATTERN: Factory Method tiene el proposito de crear productos con configuraciones por defecto según su tipo de carga, sin que el servicio tenga que conocer los detalles de cada tipo. 
# Esto resuelve el problema de tener un bloque if/elif en el servicio para asignar umbrales por defecto, lo que violaría el Principio Abierto/Cerrado. 
# Con Factory Method, cada tipo de producto tiene su propia clase con sus defaults, y agregar un tipo nuevo implica solo agregar una subclase y registrarla en el Provider, sin cambiar el servicio.

import uuid
from abc import ABC, abstractmethod

from .models import Producto, TipoCarga
from .repositories import ProductoRepository


# Creator abstracto


class ProductoFactory(ABC):

    def __init__(self, repository: ProductoRepository):
        self.repository = repository

    @abstractmethod
    def defaults(self) -> dict:

        pass

    def crear_producto(
        self,
        sku: str,
        nombre: str,
        bodega_id: uuid.UUID,
        precio_costo: float,
        precio_venta: float,
        descripcion: str = None,
        stock_inicial: int = 0,
        rut_empresa: str = None,
        **overrides,
    ) -> Producto:
        config = {**self.defaults(), **overrides}
        return self.repository.crear(
            sku=sku,
            nombre=nombre,
            tipo_carga=self.tipo_carga,
            bodega_id=bodega_id,
            precio_costo=precio_costo,
            precio_venta=precio_venta,
            umbral_critico=config['umbral_critico'],
            umbral_bajo=config['umbral_bajo'],
            descripcion=descripcion,
            stock_inicial=stock_inicial,
            rut_empresa=rut_empresa,
        )

    @property
    @abstractmethod
    def tipo_carga(self) -> str:
        pass


# Concrete Creators


class ProductoGeneralFactory(ProductoFactory):
    tipo_carga = TipoCarga.GENERAL

    def defaults(self):
        return {'umbral_critico': 5, 'umbral_bajo': 15}


class ProductoFragilFactory(ProductoFactory):
    tipo_carga = TipoCarga.FRAGIL

    def defaults(self):
        # Umbrales más altos: manipuleo incorrecto genera pérdidas rápido
        return {'umbral_critico': 10, 'umbral_bajo': 25}


class ProductoDuroFactory(ProductoFactory):
    tipo_carga = TipoCarga.DURO

    def defaults(self):
        return {'umbral_critico': 5, 'umbral_bajo': 15}


class ProductoPeligrosaFactory(ProductoFactory):
    tipo_carga = TipoCarga.PELIGROSA

    def defaults(self):
        # Conservadores: normativa exige control estricto de stock peligroso
        return {'umbral_critico': 8, 'umbral_bajo': 20}


class ProductoPerecederaFactory(ProductoFactory):
    tipo_carga = TipoCarga.PERECEDERA

    def defaults(self):
        # Muy altos: el tiempo es crítico, hay que reponer rápido
        return {'umbral_critico': 15, 'umbral_bajo': 40}


class ProductoVoluminosaFactory(ProductoFactory):
    tipo_carga = TipoCarga.VOLUMINOSA

    def defaults(self):
        # Bajos: ocupan mucho espacio, no conviene sobre-stockear
        return {'umbral_critico': 2, 'umbral_bajo': 8}



# Provider


class ProductoFactoryProvider:
    _registro: dict[str, type[ProductoFactory]] = {
        TipoCarga.GENERAL:    ProductoGeneralFactory,
        TipoCarga.FRAGIL:     ProductoFragilFactory,
        TipoCarga.DURO:       ProductoDuroFactory,
        TipoCarga.PELIGROSA:  ProductoPeligrosaFactory,
        TipoCarga.PERECEDERA: ProductoPerecederaFactory,
        TipoCarga.VOLUMINOSA: ProductoVoluminosaFactory,
    }

    @classmethod
    def obtener_factory(
        cls,
        tipo_carga: str,
        repository: ProductoRepository
    ) -> ProductoFactory:
        factory_class = cls._registro.get(tipo_carga)
        if not factory_class:
            raise ValueError(
                f"Tipo de carga '{tipo_carga}' no reconocido. "
                f"Disponibles: {list(cls._registro.keys())}"
            )
        return factory_class(repository)