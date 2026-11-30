"""Lo común a las consolas de las dos marcas: la respuesta de un comando y utilidades."""
from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from typing import Callable

from .estado import OLT


@dataclass
class Respuesta:
    """Lo que la consola contesta a una línea.

    - lineas: el texto que se escribe (la sesión lo pagina con --More--).
    - pregunta: si no es None, la consola pregunta algo (por ejemplo «¿seguro?»)
      y espera la respuesta; con «y» corre `si_confirma`, que devuelve más líneas.
    - salir: la sesión se cierra después de escribir las líneas.
    """

    lineas: list[str] = field(default_factory=list)
    pregunta: str | None = None
    si_confirma: Callable[[], list[str]] | None = None
    salir: bool = False


class ConsolaBase:
    """Una sesión de consola: guarda el modo (usuario, privilegiado, configuración)."""

    lineas_por_pagina = 20

    def __init__(self, olt: OLT):
        self.olt = olt
        self.modo = "usuario"
        self.paginar = True

    def prompt(self) -> str:  # pragma: no cover - cada marca lo define
        raise NotImplementedError

    def bienvenida(self) -> list[str]:
        return []

    def ejecutar(self, linea: str) -> Respuesta:  # pragma: no cover
        raise NotImplementedError


def partir(linea: str) -> list[str]:
    """Separa una línea en palabras respetando las comillas: desc "Casa 214"."""
    try:
        return shlex.split(linea)
    except ValueError:  # comillas sin cerrar
        return linea.split()


def tabla(filas: list[list[str]], anchos: list[int], sangria: str = "  ") -> list[str]:
    """Formatea filas en columnas de ancho fijo (la última columna va libre)."""
    salida = []
    for fila in filas:
        celdas = [str(c).ljust(a) for c, a in zip(fila[:-1], anchos)]
        salida.append((sangria + "".join(celdas) + str(fila[-1])).rstrip())
    return salida
