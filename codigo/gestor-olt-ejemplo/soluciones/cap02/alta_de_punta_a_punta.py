"""Solución del capítulo 02: el viaje de un alta, pieza por pieza.

Con las dos OLT simuladas levantadas, desde la carpeta gestor-olt-ejemplo:

    python soluciones/cap02/alta_de_punta_a_punta.py

Hace lo mismo que estos comandos, uno tras otro:

    python -m olt_simulada.control --olt 8081 reiniciar
    python -m gestor init --borrar
    python -m gestor alta --orden OS-90001 --serie EJMP0003A0F1 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500 --descripcion "Casa 240"
    python -m gestor -v trabajador
    python -m gestor onts --olt OLT-NORTE-1 --puerto 0/5/3

Qué observar: el orden de los registros. [cli] recibe la orden, [cola] la encola
(y ahí termina lo que ve quien pidió el alta), [cola] la entrega al [trabajador],
el [inventario] reserva el número, el [driver A] escribe en la consola (con -v se
ve cada comando: enable, screen-length 0, display version, config, ont add...) y
lee después de escribir, y por último [cola] marca el trabajo como hecho.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gestor.__main__ import main as gestor  # noqa: E402
from olt_simulada.control import main as control  # noqa: E402


def paso(titulo: str) -> None:
    print(f"\n=== {titulo} ===", flush=True)


def correr() -> None:
    os.environ.setdefault("GESTOR_DB", str(Path(tempfile.gettempdir()) / "gestor-cap02.db"))
    paso("La OLT vuelve a sus datos de fábrica")
    control(["--olt", "8081", "reiniciar"])
    paso("Inventario nuevo (python -m gestor init)")
    gestor(["init", "--borrar"])
    # La ONT de la casa 240 (EJMP0003A0F1) ya está enchufada: la OLT simulada la trae
    # esperando en la lista de ONT sin configurar (display ont autofind).
    paso("Llega la orden (python -m gestor alta ...)")
    gestor(["alta", "--orden", "OS-90001", "--serie", "EJMP0003A0F1", "--olt", "OLT-NORTE-1",
            "--puerto", "0/5/3", "--plan", "hogar-500", "--descripcion", "Casa 240"])
    paso("El trabajador procesa la cola (con -v: cada comando que va a la OLT)")
    gestor(["-v", "trabajador"])
    paso("El inventario después del alta")
    gestor(["onts", "--olt", "OLT-NORTE-1", "--puerto", "0/5/3"])
    print(f"\n(base de prueba: {os.environ['GESTOR_DB']})")


if __name__ == "__main__":
    correr()
