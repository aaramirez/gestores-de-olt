"""Solución del capítulo 03 (con Netmiko): listar las ONT de un puerto y convertirlas en datos.

Con la OLT-NORTE-1 levantada (puerto SSH 2201), desde la carpeta gestor-olt-ejemplo:

    python soluciones/cap03/netmiko_listar.py
    python soluciones/cap03/netmiko_listar.py --puerto 0/5/3 --ssh 2201

Muestra tres cosas:
  1. La paginación: con la paginación encendida, la salida llega cortada por
     --More-- y hay que apretar la barra espaciadora (aquí lo hacemos a mano).
  2. La forma prolija: apagar la paginación (screen-length 0) y pedir la salida entera.
  3. TextFSM: la tabla de texto convertida en una lista de diccionarios, y qué
     pasa con una línea inesperada (TextFSM la ignora; una expresión regular
     ingenua la convierte en una ONT falsa).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import textfsm
from netmiko import ConnectHandler

RAIZ = Path(__file__).resolve().parents[2]
PROMPT = r"OLT-[\w-]+(?:\(config\))?[>#]"  # (?:...) sin grupo: Netmiko parte el texto con este patrón


def leer_paginado(conexion, comando: str) -> str:
    """Envía el comando y aprieta la barra espaciadora en cada --More--."""
    conexion.write_channel(comando + "\n")
    salida, paginas = "", 1
    while True:
        trozo = conexion.read_until_pattern(pattern=rf"--More--|{PROMPT}", read_timeout=10)
        salida += trozo
        if trozo.rstrip().endswith("--More--"):
            paginas += 1
            conexion.write_channel(" ")  # la barra espaciadora: siguiente página
            continue
        break
    print(f"   la respuesta llegó en {paginas} página(s); quedan restos del --More-- en el texto: "
          f"{'--More--' in salida}")
    return salida


def plantilla_para(firmware: str) -> Path:
    nombre = "A-5.3" if firmware >= "A-5.3" else "A-5.2"
    return RAIZ / "plantillas" / "textfsm" / f"marca_a_{nombre}_display_ont_info.textfsm"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--ssh", type=int, default=2201)
    p.add_argument("--puerto", default="0/5/3")
    a = p.parse_args()

    olt = ConnectHandler(device_type="generic", host=a.host, port=a.ssh, username="gestor",
                         password="gestor123", fast_cli=False)
    print("Prompt:", olt.find_prompt())
    olt.send_command("enable", expect_string=PROMPT)
    firmware = re.search(r"Firmware\s*:\s*(\S+)", olt.send_command("display version", expect_string=PROMPT)).group(1)
    print("Firmware:", firmware)

    print("\n1) Con paginación (la OLT corta cada 20 líneas):")
    leer_paginado(olt, f"display ont info {a.puerto}")

    print("\n2) Sin paginación (screen-length 0) y con TextFSM:")
    olt.send_command("screen-length 0", expect_string=PROMPT)
    texto = olt.send_command(f"display ont info {a.puerto}", expect_string=PROMPT)
    olt.disconnect()

    with open(plantilla_para(firmware), encoding="utf-8") as f:
        fsm = textfsm.TextFSM(f)
    onts = [dict(zip(fsm.header, fila)) for fila in fsm.ParseText(texto)]
    print(f"   {len(onts)} ONT; las tres primeras:")
    for ont in onts[:3]:
        print("  ", ont)

    print("\n3) Una línea inesperada (un aviso que la OLT escribe en medio de la tabla):")
    aviso = "  0/5/3   ALARM   ONT 21 dying-gasp received          at 03:12:40"
    con_aviso = texto.replace("\n", "\n" + aviso + "\n", 3)
    with open(plantilla_para(firmware), encoding="utf-8") as f:
        fsm = textfsm.TextFSM(f)
    print(f"   TextFSM: {len(fsm.ParseText(con_aviso))} ONT (la línea rara no coincide con la plantilla)")
    ingenua = re.findall(r"^\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", con_aviso, re.MULTILINE)
    falsas = [fila for fila in ingenua if not fila[1].isdigit()]
    print(f"   Expresión regular ingenua: {len(ingenua)} filas; {len(falsas)} no son ONT, por ejemplo {falsas[0]}")


if __name__ == "__main__":
    sys.exit(main())
