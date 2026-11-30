"""Muchas OLT simuladas de consola en un solo proceso (para el colector, capítulo 14).

    python -m olt_simulada.flota --cantidad 10 --ssh-desde 2301

Levanta OLT-CENTRO-1 en 2301, OLT-CENTRO-2 en 2302 ... (seis por central:
Centro, Sur, Este, Oeste, Puerto, Lago y Valle). Todas son de la marca A con
unas 200 ONT cada una, aceptan --max-sesiones sesiones a la vez (5 por omisión)
y tardan --latencia segundos por comando.
"""
from __future__ import annotations

import argparse
import asyncio

from .estado import OLT
from .servidor import levantar

CENTRALES = ["CENTRO", "SUR", "ESTE", "OESTE", "PUERTO", "LAGO", "VALLE"]


def nombres_flota(cantidad: int) -> list[str]:
    return [f"OLT-{CENTRALES[i // 6]}-{i % 6 + 1}" for i in range(cantidad)]


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m olt_simulada.flota")
    p.add_argument("--cantidad", type=int, default=10)
    p.add_argument("--ssh-desde", type=int, default=2301)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--max-sesiones", type=int, default=5)
    p.add_argument("--latencia", type=float, default=0.1)
    a = p.parse_args()
    if not 1 <= a.cantidad <= 42:
        p.error("la flota va de 1 a 42 OLT")

    async def correr():
        for i, nombre in enumerate(nombres_flota(a.cantidad)):
            olt = OLT("A", nombre, "A-5.2", max_sesiones=a.max_sesiones, latencia=a.latencia)
            await levantar(olt, a.host, ssh=a.ssh_desde + i)
        print(f"Flota lista: {a.cantidad} OLT, puertos {a.ssh_desde} a {a.ssh_desde + a.cantidad - 1}, "
              f"máximo {a.max_sesiones} sesiones por OLT. Ctrl+C para apagar.", flush=True)
        await asyncio.Event().wait()

    try:
        asyncio.run(correr())
    except KeyboardInterrupt:
        print("Flota apagada")


if __name__ == "__main__":
    main()
