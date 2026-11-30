"""Solución del capítulo 10: correr el alta tres veces, cortando la conexión en la segunda.

Con la OLT-NORTE-1 levantada (SSH 2201, REST 8081), desde gestor-olt-ejemplo:

    python soluciones/cap10/probar.py

La ONT de la práctica es EJMP0003A0F1, que espera en autofind en 0/5/3 y tiene
la orden OS-95001 (plan hogar-500, «Casa 240»). El inventario le da el número 9.

Corre dos escenarios con la tarea ORIGINAL y con la IDEMPOTENTE. Antes de cada
escenario la OLT vuelve a fábrica y el inventario se crea de nuevo (en una base
temporal, no toca gestor.db).

  Escenario 1, como dice la práctica: tres corridas seguidas y
      «cortar-conexiones --tras-cambios 1» armado antes de la segunda.
  Escenario 2, el corte que muerde: el corte armado antes de la PRIMERA corrida,
      así la conexión se cae entre «ont add» y la descripción.

Qué observar: con la tarea idempotente, la ONT 0/5/3/9 termina igual que si el
alta se hubiera corrido una sola vez (serie, plan y descripción). En el escenario
1 el corte ni siquiera llega a dispararse: la tarea no tiene nada que cambiar.
Con la original, las repeticiones fallan («ONT ID already exists») y en el
escenario 2 la ONT queda sin descripción para siempre.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gestor import cola, configurar_registros, modelo, trabajador  # noqa: E402
from gestor.drivers import ErrorDriver  # noqa: E402
from gestor.drivers.marca_a import DriverMarcaA  # noqa: E402
from soluciones.cap10.alta_idempotente import tarea_alta_idempotente  # noqa: E402

HOST, SSH, REST = "127.0.0.1", 2201, 8081
DATOS = {"orden": "OS-95001", "serie": "EJMP0003A0F1", "olt": "OLT-NORTE-1", "puerto": "0/5/3",
         "plan": "hogar-500", "descripcion": "Casa 240"}


def control(ruta: str, **cuerpo) -> None:
    httpx.post(f"http://{HOST}:{REST}/control/{ruta}", json=cuerpo, timeout=10).raise_for_status()


def foto() -> str:
    """Cómo está la ONT 9 de 0/5/3 en la OLT."""
    with DriverMarcaA(HOST, SSH) as d:
        onts = d.listar_ont("0/5/3")
    o = next((o for o in onts if o["numero"] == 9), None)
    return "no existe" if o is None else f"{o['serie']} plan={o['plan']} descripción={o['descripcion']!r}"


def corrida(con, tarea) -> str:
    try:
        with DriverMarcaA(HOST, SSH, tiempo_espera=5) as d:
            return "ok   " + tarea(con, dict(DATOS), d)
    except ErrorDriver as e:
        return f"FALLA ({'reintentable' if e.reintentable else 'no reintentable'}) {e}"


def escenario(nombre: str, tarea, corte_antes_de: int) -> str:
    control("reiniciar")
    base = Path(tempfile.gettempdir()) / "gestor-cap10.db"
    for extra in ("", "-wal", "-shm"):
        Path(f"{base}{extra}").unlink(missing_ok=True)
    con = modelo.conectar(str(base))
    cola.preparar(con)
    modelo.inicializar(con)
    print(f"\n--- {nombre} (corte armado antes de la corrida {corte_antes_de}) ---", flush=True)
    for n in (1, 2, 3):
        if n == corte_antes_de:
            control("cortar-conexiones", tras_cambios=1)
        print(f"  corrida {n}: {corrida(con, tarea)}", flush=True)
        control("cortar-conexiones", tras_cambios=None)  # desarma el corte si no se disparó
        print(f"             OLT: {foto()}", flush=True)
    con.close()
    return foto()


def main() -> None:
    configurar_registros()
    print("Referencia: el alta corrida UNA vez, sin cortes", flush=True)
    control("reiniciar")
    base = Path(tempfile.gettempdir()) / "gestor-cap10.db"
    for extra in ("", "-wal", "-shm"):
        Path(f"{base}{extra}").unlink(missing_ok=True)
    con = modelo.conectar(str(base))
    cola.preparar(con)
    modelo.inicializar(con)
    print("  ", corrida(con, trabajador.tarea_alta))
    referencia = foto()
    con.close()
    print("   OLT:", referencia)

    finales = {}
    for corte in (2, 1):
        for nombre, tarea in (("ORIGINAL", trabajador.tarea_alta), ("IDEMPOTENTE", tarea_alta_idempotente)):
            finales[(corte, nombre)] = escenario(f"Escenario {1 if corte == 2 else 2}, tarea {nombre}", tarea, corte)

    print("\n=== ¿Quedó igual que con una sola corrida? ===")
    for (corte, nombre), final in finales.items():
        print(f"  escenario {1 if corte == 2 else 2}, {nombre:<11}: {'SÍ' if final == referencia else 'NO'}  ({final})")
    os.environ.pop("GESTOR_DB", None)


if __name__ == "__main__":
    main()
