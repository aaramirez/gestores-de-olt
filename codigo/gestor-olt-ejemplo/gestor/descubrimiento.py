"""Descubrimiento (capítulo 08): buscar ONT sin configurar y emparejarlas con órdenes.

    python -m gestor descubrir [--olt OLT-NORTE-1]

Para cada ONT que la OLT ve sin configurar (autofind), la clasifica:
  - en-curso             su orden ya tiene un trabajo en la cola (no se vuelve a pedir);
  - coincide             hay una orden de alta pendiente con esa serie, en esa OLT y ese puerto;
  - puerto-equivocado    hay orden, pero la ONT apareció en otra OLT o en otro puerto;
  - autorizada-en-otra   el inventario ya la tiene autorizada en otro lugar;
  - sin-orden            nadie pidió esa ONT.

Este módulo solo MIRA y arma la lista. Autorizar las que coinciden es la práctica
del capítulo 08 (solución en soluciones/cap08/). La regla: lo que no coincide se
muestra, no se adivina.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import modelo, registro
from .drivers import ErrorDriver, crear_driver

log = registro("descubrimiento")


@dataclass
class Hallazgo:
    olt: str
    puerto: str
    serie: str
    clase: str          # coincide | en-curso | puerto-equivocado | autorizada-en-otra | sin-orden
    orden: str | None = None
    detalle: str = ""


def clasificar(con, olt: str, puerto: str, serie: str) -> Hallazgo:
    orden = con.execute("SELECT * FROM orden WHERE serie = ? AND tipo = 'alta' AND estado IN ('pendiente', 'en_cola')",
                        (serie,)).fetchone()
    if orden is not None and orden["estado"] == "en_cola":
        return Hallazgo(olt, puerto, serie, "en-curso", orden["codigo"], f"ya hay un trabajo ({orden['trabajo_id']})")
    if orden is not None:
        if orden["olt"] == olt and orden["puerto"] == puerto:
            return Hallazgo(olt, puerto, serie, "coincide", orden["codigo"], f"plan {orden['plan']}")
        return Hallazgo(olt, puerto, serie, "puerto-equivocado", orden["codigo"],
                        f"la orden la espera en {orden['olt']} {orden['puerto']}")
    ont = modelo.buscar_ont_por_serie(con, serie)
    if ont is not None:
        donde = con.execute("SELECT nombre FROM olt WHERE id = ?", (ont["olt_id"],)).fetchone()["nombre"]
        return Hallazgo(olt, puerto, serie, "autorizada-en-otra", None,
                        f"el inventario la tiene en {donde} {ont['puerto']}/{ont['numero']}")
    return Hallazgo(olt, puerto, serie, "sin-orden")


def descubrir(con, olt: str | None = None, fabrica=crear_driver) -> list[Hallazgo]:
    olts = [modelo.buscar_olt(con, olt)] if olt else modelo.listar_olts(con, "lab")
    hallazgos = []
    for fila in olts:
        driver = fabrica(fila)
        if not driver.tiene("autofind"):
            log.info("%s no tiene autofind: habría que esperar el trap o sondear puerto por puerto", fila["nombre"])
            continue
        try:
            with driver:
                sin_configurar = driver.listar_sin_configurar()
        except (ErrorDriver, NotImplementedError) as e:
            log.error("%s: no se pudo leer la lista de ONT sin configurar: %s", fila["nombre"], e)
            continue
        log.info("%s: %d ONT sin configurar", fila["nombre"], len(sin_configurar))
        for s in sin_configurar:
            hallazgos.append(clasificar(con, fila["nombre"], s["puerto"], s["serie"]))
    return hallazgos
