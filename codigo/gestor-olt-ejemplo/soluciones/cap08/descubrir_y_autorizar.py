"""Solución del capítulo 08: recorrer la OLT, encontrar ONT sin configurar y autorizar las que tienen orden.

Con las OLT levantadas y el inventario creado (python -m gestor init):

    python soluciones/cap08/descubrir_y_autorizar.py

Qué hace:
  1. corre la tarea de descubrimiento DOS VECES SEGUIDAS (sin trabajador en el medio);
  2. por cada ONT que «coincide» con una orden, encola un alta con la clave
     «alta:<orden>» y marca la orden como en_cola; lo que no coincide solo se informa;
  3. corre el trabajador;
  4. vuelve a descubrir: la ONT autorizada ya no está en la lista de autofind.

Qué observar: la segunda corrida no encola nada nuevo. La orden ya no está
«pendiente» y, aunque lo estuviera, la clave de la cola no deja duplicar el trabajo.
Sin esas dos defensas, cada corrida mandaría otra alta para la misma ONT.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gestor import cola, configurar_registros, modelo, registro, trabajador  # noqa: E402
from gestor.descubrimiento import descubrir  # noqa: E402

log = registro("descubrir-y-autorizar")


def descubrir_y_autorizar(con, olt: str | None = None) -> int:
    """Devuelve cuántos trabajos nuevos encoló."""
    nuevos = 0
    for h in descubrir(con, olt):
        if h.clase != "coincide":
            log.warning("%s %s %s: %s %s (se muestra, no se adivina)", h.olt, h.puerto, h.serie, h.clase, h.detalle)
            continue
        orden = con.execute("SELECT * FROM orden WHERE codigo = ?", (h.orden,)).fetchone()
        datos = {"orden": orden["codigo"], "serie": orden["serie"], "olt": orden["olt"], "puerto": orden["puerto"],
                 "plan": orden["plan"], "descripcion": orden["descripcion"]}
        antes = len(cola.listar(con))
        trabajo = cola.encolar(con, "alta", orden["olt"], datos, clave=f"alta:{orden['codigo']}")
        con.execute("UPDATE orden SET estado = 'en_cola', trabajo_id = ? WHERE codigo = ?", (trabajo, orden["codigo"]))
        if len(cola.listar(con)) > antes:
            nuevos += 1
            log.info("%s coincide con %s: alta encolada (trabajo %d)", h.serie, h.orden, trabajo)
    return nuevos


def main() -> None:
    configurar_registros()
    con = modelo.conectar()
    cola.preparar(con)
    for vez in (1, 2):
        print(f"\n=== Descubrimiento, corrida {vez} ===", flush=True)
        print(f"trabajos nuevos: {descubrir_y_autorizar(con)}", flush=True)
    print("\n=== Trabajador ===", flush=True)
    trabajador.ejecutar(con)
    print("\n=== Descubrimiento después del alta ===", flush=True)
    for h in descubrir(con):
        print(f"  {h.olt} {h.puerto} {h.serie} {h.clase} {h.orden or ''}")


if __name__ == "__main__":
    main()
