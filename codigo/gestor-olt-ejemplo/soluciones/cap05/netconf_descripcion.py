"""Solución del capítulo 05: cambiar la descripción de una ONT por NETCONF con ncclient.

Con la OLT-NORTE-1 levantada (NETCONF en el puerto 8301):

    python soluciones/cap05/netconf_descripcion.py
    python soluciones/cap05/netconf_descripcion.py --puerto 0/5/3 --ont 5 --descripcion "Casa 214 - Carmen"

Pasos:
  1. get-config del almacén running, filtrado a una ONT;
  2. edit-config sobre el almacén candidate (el borrador);
  3. se comparan running y candidate: nada cambió en la OLT todavía;
  4. commit: ahora sí;
  5. un dato que no cumple el modelo (descripción de 80 caracteres) → rpc-error,
     y el candidato queda como estaba; también se muestra que running no se edita directo.
"""
from __future__ import annotations

import argparse
import re

from ncclient import manager
from ncclient.operations import RPCError

NS = "urn:ejemplo:gestores-de-olt:acceso"


def filtro(puerto: str, ont: int) -> str:
    return (f'<acceso xmlns="{NS}"><puertos-pon><puerto-pon><nombre>{puerto}</nombre>'
            f"<ont><id>{ont}</id></ont></puerto-pon></puertos-pon></acceso>")


def cambio(puerto: str, ont: int, descripcion: str) -> str:
    return (f'<config><acceso xmlns="{NS}"><puertos-pon><puerto-pon><nombre>{puerto}</nombre>'
            f"<ont><id>{ont}</id><descripcion>{descripcion}</descripcion></ont>"
            f"</puerto-pon></puertos-pon></acceso></config>")


def descripcion_en(olt, almacen: str, puerto: str, ont: int) -> str:
    xml = olt.get_config(source=almacen, filter=("subtree", filtro(puerto, ont))).data_xml
    m = re.search(r"<descripcion>(.*?)</descripcion>", xml)
    return m.group(1) if m else "(sin ONT)"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--netconf", type=int, default=8301)
    p.add_argument("--puerto", default="0/5/3")
    p.add_argument("--ont", type=int, default=5)
    p.add_argument("--descripcion", default="Casa 214 - Carmen")
    a = p.parse_args()

    with manager.connect(host=a.host, port=a.netconf, username="gestor", password="gestor123",
                         hostkey_verify=False, look_for_keys=False, allow_agent=False, timeout=15) as olt:
        print("Capacidades de la OLT:")
        for c in olt.server_capabilities:
            print("  ", c)

        print("\n1) running:", descripcion_en(olt, "running", a.puerto, a.ont))

        olt.edit_config(target="candidate", config=cambio(a.puerto, a.ont, a.descripcion))
        print("2) edit-config en candidate: ok")
        print("3) running:  ", descripcion_en(olt, "running", a.puerto, a.ont), " <- la OLT todavía no cambió")
        print("   candidate:", descripcion_en(olt, "candidate", a.puerto, a.ont))

        olt.commit()
        print("4) commit. running:", descripcion_en(olt, "running", a.puerto, a.ont))

        print("\n5) Datos que no cumplen el modelo:")
        try:
            olt.edit_config(target="candidate", config=cambio(a.puerto, a.ont, "x" * 80))
        except RPCError as e:
            print(f"   rpc-error {e.tag}: {e.message}\n   en {e.path}")
        print("   candidate sigue con:", descripcion_en(olt, "candidate", a.puerto, a.ont))
        try:
            olt.edit_config(target="running", config=cambio(a.puerto, a.ont, "directo"))
        except RPCError as e:
            print(f"   editar running directo -> rpc-error {e.tag}: {e.message}")


if __name__ == "__main__":
    main()
