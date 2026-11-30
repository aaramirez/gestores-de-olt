"""El esqueleto del gestor de OLT que el curso va completando.

    modelo.py          inventario en SQLite (deseado y observado)
    planes.py          lee las plantillas de planes (planes/*.yaml)
    drivers/           la interfaz común y un driver por marca
    cola.py            cola de trabajos con reintentos y trabajos muertos
    trabajador.py      toma trabajos de la cola y llama al driver
    descubrimiento.py  ONT sin configurar contra órdenes de instalación
    reconciliacion.py  inventario contra OLT: el reporte de deriva
    colector.py        potencias con asyncio y límite de sesiones por OLT
    api.py             la API (FastAPI)
    __main__.py        python -m gestor ...
"""
import logging
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent  # la carpeta gestor-olt-ejemplo


def registro(nombre: str) -> logging.Logger:
    """Un registro por pieza: [cola], [trabajador], [driver A]... para ver el viaje de una orden."""
    return logging.getLogger(f"gestor.{nombre}")


def configurar_registros(nivel: int = logging.INFO) -> None:
    class Formato(logging.Formatter):
        def format(self, r):
            r.pieza = r.name.removeprefix("gestor.")
            return super().format(r)

    manejador = logging.StreamHandler()
    manejador.setFormatter(Formato("%(asctime)s.%(msecs)03d [%(pieza)s] %(message)s", "%H:%M:%S"))
    raiz = logging.getLogger("gestor")
    raiz.handlers[:] = [manejador]
    raiz.setLevel(nivel)
    raiz.propagate = False
