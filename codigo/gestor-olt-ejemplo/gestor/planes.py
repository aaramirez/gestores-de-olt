"""Las plantillas de planes (planes/*.yaml): el plan se escribe una vez y cada marca lo traduce."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from . import RAIZ

CARPETA = RAIZ / "planes"


class PlanDesconocido(KeyError):
    pass


@lru_cache(maxsize=None)
def todos() -> dict[str, dict]:
    planes = {}
    for archivo in sorted(Path(CARPETA).glob("*.yaml")):
        plan = yaml.safe_load(archivo.read_text(encoding="utf-8"))
        planes[plan["nombre"]] = plan
    return planes


def leer(nombre: str) -> dict:
    try:
        return todos()[nombre]
    except KeyError:
        raise PlanDesconocido(f"el plan {nombre!r} no existe (hay: {', '.join(todos())})") from None


def perfil_para(nombre: str, marca: str) -> str:
    """De «hogar-500» al nombre del perfil que tiene la OLT de esa marca."""
    plan = leer(nombre)
    try:
        return plan["marcas"][marca]["perfil"]
    except KeyError:
        raise PlanDesconocido(f"el plan {nombre!r} no tiene traducción para la marca {marca}") from None


def plan_de_perfil(perfil: str, marca: str) -> str | None:
    """El camino de vuelta: del perfil que dice la OLT al plan del gestor (None si no hay)."""
    for nombre, plan in todos().items():
        if plan.get("marcas", {}).get(marca, {}).get("perfil", "").lower() == perfil.lower():
            return nombre
    return None
