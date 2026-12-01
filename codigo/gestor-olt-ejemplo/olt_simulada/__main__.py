"""python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081

Un puerto en 0 deja esa puerta cerrada. Ctrl+C la apaga.
"""
from __future__ import annotations

import argparse
import asyncio

from .estado import OLT
from .servidor import levantar


def destino(texto: str):
    if texto.lower() in ("no", "0", ""):
        return None
    host, _, puerto = texto.rpartition(":")
    return (host or "127.0.0.1", int(puerto))


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m olt_simulada", description="OLT simulada del curso Gestores de OLT")
    p.add_argument("--marca", choices=["A", "B"], required=True)
    p.add_argument("--nombre", required=True, help="por ejemplo OLT-NORTE-1")
    p.add_argument("--firmware", help="A-5.2, A-5.3, B-21.4 ... (por omisión, A-5.2 o B-21.4)")
    p.add_argument("--host", default="127.0.0.1", help="dirección donde escuchar (0.0.0.0 para recibir desde otra máquina)")
    p.add_argument("--ssh", type=int, default=0, help="puerto de la consola SSH")
    p.add_argument("--snmp", type=int, default=0, help="puerto UDP del agente SNMP")
    p.add_argument("--netconf", type=int, default=0, help="puerto de NETCONF (SSH)")
    p.add_argument("--rest", type=int, default=0, help="puerto de la API REST y del control")
    p.add_argument("--traps", type=destino, default=("127.0.0.1", 1620),
                   help="a dónde mandar los traps SNMP, host:puerto (por omisión 127.0.0.1:1620; «no» los apaga)")
    p.add_argument("--max-sesiones", type=int, default=5, help="sesiones de consola/NETCONF a la vez")
    p.add_argument("--latencia", type=float, default=0.05, help="segundos que tarda cada respuesta")
    a = p.parse_args()
    firmware = a.firmware or ("A-5.2" if a.marca == "A" else "B-21.4")
    olt = OLT(a.marca, a.nombre, firmware, max_sesiones=a.max_sesiones, latencia=a.latencia)

    async def correr():
        await levantar(olt, a.host, a.ssh, a.snmp, a.netconf, a.rest, a.traps if a.snmp else None)
        await asyncio.Event().wait()  # hasta Ctrl+C

    try:
        asyncio.run(correr())
    except KeyboardInterrupt:
        print(f"[{olt.nombre}] apagada")


if __name__ == "__main__":
    main()
