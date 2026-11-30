"""Reconciliación (capítulo 11): ¿dicen lo mismo el inventario y la OLT?

    python -m gestor reconciliar --olt OLT-NORTE-1

Lee la configuración completa de la OLT (driver.leer_configuracion) y la compara,
ONT por ONT, con lo que el inventario quiere (las columnas *_deseado). Tipos de
diferencia:
  - falta-en-olt   el inventario la tiene y la OLT no (una tarea que murió, un respaldo viejo);
  - sobra-en-olt   la OLT la tiene y el inventario no (alguien entró por consola);
  - distinta       está en los dos, pero algún campo no coincide.

ESTA VERSIÓN COMPARA AL PIE DE LA LETRA. La OLT escribe los datos a su manera
(la marca A pone la serie en hexadecimal; la marca B, los perfiles en mayúsculas
y los nombres con «_»), así que aparecen muchas diferencias que no son de verdad.
La práctica del capítulo 11 es mejorar las funciones normalizar_*; la solución
está en soluciones/cap11/.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import modelo, registro
from .drivers import crear_driver

log = registro("reconciliacion")


@dataclass
class Diferencia:
    tipo: str                     # falta-en-olt | sobra-en-olt | distinta
    posicion: str
    campos: dict = field(default_factory=dict)   # campo -> (inventario, olt)


# ------------------------------------------------- lo que hay que mejorar (cap. 11)
def normalizar_serie(valor: str, marca: str) -> str:
    return (valor or "").strip()


def normalizar_perfil(valor: str, marca: str) -> str:
    return (valor or "").strip()


def normalizar_descripcion(valor: str, marca: str) -> str:
    return (valor or "").strip()


NORMALIZADORES = {"serie": normalizar_serie, "perfil": normalizar_perfil, "descripcion": normalizar_descripcion}


def comparar(inventario: list[dict], olt: list[dict], marca: str) -> list[Diferencia]:
    """inventario y olt: listas de {"posicion", "serie", "perfil", "descripcion"}."""
    en_inventario = {o["posicion"]: o for o in inventario}
    en_olt = {o["posicion"]: o for o in olt}
    diferencias = []
    for posicion in sorted(set(en_inventario) | set(en_olt), key=_orden):
        i, o = en_inventario.get(posicion), en_olt.get(posicion)
        if o is None:
            diferencias.append(Diferencia("falta-en-olt", posicion))
        elif i is None:
            diferencias.append(Diferencia("sobra-en-olt", posicion, {"serie": (None, o["serie"])}))
        else:
            campos = {}
            for campo, normalizar in NORMALIZADORES.items():
                a, b = normalizar(i[campo], marca), normalizar(o[campo], marca)
                if a != b:
                    campos[campo] = (i[campo], o[campo])
            if campos:
                diferencias.append(Diferencia("distinta", posicion, campos))
    return diferencias


def _orden(posicion: str):
    return tuple(int(x) for x in posicion.split("/"))


def inventario_de(con, olt_id: int, marca: str) -> list[dict]:
    """Lo que el inventario quiere, con el plan traducido al perfil de la marca."""
    from . import planes

    resultado = []
    for o in modelo.onts_de(con, olt_id):
        try:
            perfil = planes.perfil_para(o["plan_deseado"], marca)
        except planes.PlanDesconocido:
            perfil = o["plan_deseado"]
        resultado.append({"posicion": f"{o['puerto']}/{o['numero']}", "serie": o["serie"],
                          "perfil": perfil, "descripcion": o["descripcion_deseada"]})
    return resultado


def reconciliar(con, olt: str, fabrica=crear_driver) -> list[Diferencia]:
    fila = modelo.buscar_olt(con, olt)
    with fabrica(fila) as driver:
        config = driver.leer_configuracion()
    diferencias = comparar(inventario_de(con, fila["id"], fila["marca"]), config["onts"], fila["marca"])
    log.info("%s: %d ONT en el inventario, %d en la OLT, %d diferencia(s)", olt,
             len(modelo.onts_de(con, fila["id"])), len(config["onts"]), len(diferencias))
    return diferencias


def resumen(diferencias: list[Diferencia]) -> dict:
    cuenta: dict[str, int] = {}
    for d in diferencias:
        clave = d.tipo if d.tipo != "distinta" else "distinta: " + ", ".join(sorted(d.campos))
        cuenta[clave] = cuenta.get(clave, 0) + 1
    return cuenta
