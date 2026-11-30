"""Solución del capítulo 03 (con Scrapli): lo mismo que netmiko_listar.py, con asyncio.

    python soluciones/cap03/scrapli_listar.py --puerto 0/5/3

Scrapli necesita que le digamos cómo es el prompt de esta OLT (comms_prompt_pattern)
y qué transporte usar. En Windows no hay «ssh» del sistema para Scrapli, así que se
usa asyncssh (ya viene en requirements.txt). Scrapli espera el prompt: si la OLT
pagina, se queda esperando hasta el tiempo límite. Por eso lo primero es apagar
la paginación.
"""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from scrapli.driver.generic import AsyncGenericDriver

RAIZ = Path(__file__).resolve().parents[2]


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--ssh", type=int, default=2201)
    p.add_argument("--puerto", default="0/5/3")
    a = p.parse_args()

    olt = AsyncGenericDriver(
        host=a.host, port=a.ssh, auth_username="gestor", auth_password="gestor123",
        auth_strict_key=False, transport="asyncssh",
        comms_prompt_pattern=r"^OLT-[\w-]+(\(config\))?[>#]\s*$",
        timeout_ops=10,
    )
    await olt.open()
    await olt.send_command("enable")
    await olt.send_command("screen-length 0")
    version = await olt.send_command("display version")
    firmware = "A-5.3" if "A-5.3" in version.result else "A-5.2"
    respuesta = await olt.send_command(f"display ont info {a.puerto}")
    await olt.close()

    plantilla = RAIZ / "plantillas" / "textfsm" / f"marca_a_{firmware}_display_ont_info.textfsm"
    onts = respuesta.textfsm_parse_output(template=str(plantilla))
    print(f"Firmware {firmware}: {len(onts)} ONT en {a.puerto} ({respuesta.elapsed_time:.2f} s)")
    for ont in onts[:3]:
        print(" ", ont)


if __name__ == "__main__":
    asyncio.run(main())
