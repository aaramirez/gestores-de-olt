"""Los drivers por marca y la fábrica que elige el que corresponde a cada OLT del inventario."""
from __future__ import annotations

import importlib
import os

from .base import Driver, ErrorConexion, ErrorDriver, ErrorOLT, SinCapacidad  # noqa: F401
from .marca_a import DriverMarcaA

# GESTOR_DRIVER_B=soluciones.cap06.marca_b  hace que el gestor use otro driver para la marca B.
_MODULO_B = os.environ.get("GESTOR_DRIVER_B", "gestor.drivers.marca_b")


def clase_para(marca: str) -> type[Driver]:
    if marca == "A":
        return DriverMarcaA
    if marca == "B":
        return importlib.import_module(_MODULO_B).DriverMarcaB
    raise ValueError(f"no hay driver para la marca {marca!r}")


def crear_driver(olt) -> Driver:
    """Un driver (sin conectar) para una fila de la tabla olt. Se usa con `with`."""
    clase = clase_para(olt["marca"])
    return clase(olt["host"], olt["puerto_ssh"], tiempo_espera=float(os.environ.get("GESTOR_TIEMPO_ESPERA", 15)))
