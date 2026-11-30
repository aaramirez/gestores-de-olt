"""Solución del capítulo 14: el colector contra diez OLT con concurrencia 1, 5 y 20.

Primero, en otra terminal, la flota de diez OLT simuladas:

    python -m olt_simulada.flota --cantidad 10 --ssh-desde 2301 --max-sesiones 4

Después, desde gestor-olt-ejemplo:

    python soluciones/cap14/colector_concurrencia.py
    python soluciones/cap14/colector_concurrencia.py --concurrencias 1 2 4 8 20

Cada OLT tiene 8 puertos; cada lectura abre una sesión, lee un puerto
(display ont optical-info 0/5/N all) y la cierra. Todas las OLT se leen a la vez;
la concurrencia es el límite de sesiones POR OLT (un asyncio.Semaphore por OLT).

Qué observar: con 1 el tiempo total es el de 8 lecturas seguidas; al subir,
baja, hasta que la concurrencia pasa el máximo de sesiones de la OLT (4 en el
comando de arriba): ahí aparecen los errores «too many sessions» y además la OLT
responde más lento (su CPU es poca), así que 20 no es más rápido que 4.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gestor.colector import colectar  # noqa: E402
from olt_simulada.flota import nombres_flota  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--cantidad", type=int, default=10)
    p.add_argument("--ssh-desde", type=int, default=2301)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--concurrencias", type=int, nargs="+", default=[1, 5, 20])
    a = p.parse_args()

    olts = [{"nombre": n, "marca": "A", "host": a.host, "puerto_ssh": a.ssh_desde + i}
            for i, n in enumerate(nombres_flota(a.cantidad))]
    puertos = {o["nombre"]: [f"0/5/{p}" for p in range(8)] for o in olts}
    print(f"{a.cantidad} OLT × 8 puertos = {a.cantidad * 8} lecturas\n")
    print(f"{'concurrencia':>12} {'segundos':>9} {'lecturas ok':>12} {'potencias':>10} {'errores':>8}")
    for c in a.concurrencias:
        r = asyncio.run(colectar(olts, puertos, concurrencia=c))
        print(f"{c:>12} {r.segundos:>9.2f} {r.lecturas:>12} {r.potencias:>10} {sum(r.errores.values()):>8}", flush=True)
        for error, n in r.errores.most_common(2):
            print(f"{'':>14}{n} x {error}")


if __name__ == "__main__":
    main()
