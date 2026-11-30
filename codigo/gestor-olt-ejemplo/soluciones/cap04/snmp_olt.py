"""Solución del capítulo 04: leer estados y potencias por SNMP y recibir un trap.

Con la OLT-NORTE-1 levantada (SNMP en udp/1161, traps hacia 127.0.0.1:1620):

    python soluciones/cap04/snmp_olt.py leer --puerto 0/5/3            SNMPv2c, comunidad «publico»
    python soluciones/cap04/snmp_olt.py leer --puerto 0/5/3 --v3       SNMPv3, usuario «gestor»
    python soluciones/cap04/snmp_olt.py leer --marca B --snmp 1162 --puerto 1/1/3
    python soluciones/cap04/snmp_olt.py traps                          escucha traps (Ctrl+C para salir)
    python soluciones/cap04/snmp_olt.py prueba-trap --apagar 0/5/3/5   escucha, apaga la ONT y mide

La MIB del curso (inventada, bajo 1.3.6.1.4.1.32473, el número para documentación):
  marca A: .1.1.1.1.<col>.<índice>, índice = marco*2^24 + ranura*2^16 + puerto*2^8 + ont
           col 1 serie, 3 estado (1 en línea, 2 caída), 4 rx en centésimas de dBm
  marca B: .2.1.1.1.<col>.<índice>, índice = ranura*1000 + puerto*100 + ont
           col 1 serie, 2 fase (1 working, 2 los), 3 rx en DÉCIMAS de dBm

Nota para Windows: con pysnmp 7 hay que ligar el socket a una dirección local
(set_local_address) o las consultas no salen. En Linux y macOS no molesta.
"""
from __future__ import annotations

import argparse
import asyncio
import time

import httpx
from pysnmp.carrier.asyncio.dgram import udp
from pysnmp.entity import config, engine
from pysnmp.entity.rfc3413 import ntfrcv
from pysnmp.hlapi.v3arch.asyncio import (CommunityData, ContextData, ObjectIdentity, ObjectType, SnmpEngine,
                                         UdpTransportTarget, UsmUserData, bulk_walk_cmd, get_cmd,
                                         usmAesCfb128Protocol, usmHMACSHAAuthProtocol)

EMPRESA = "1.3.6.1.4.1.32473"
COLUMNAS = {"A": {"serie": 1, "estado": 3, "rx": 4}, "B": {"serie": 1, "estado": 2, "rx": 3}}
ESCALA_RX = {"A": 100, "B": 10}  # centésimas en la marca A, décimas en la B


def decodificar(marca: str, indice: int) -> str:
    """Del índice de la fila a la posición marco/ranura/puerto/ont."""
    if marca == "A":
        return f"{indice >> 24}/{(indice >> 16) & 0xFF}/{(indice >> 8) & 0xFF}/{indice & 0xFF}"
    ranura, resto = divmod(indice, 1000)
    puerto, ont = divmod(resto, 100)
    return f"1/{ranura}/{puerto}/{ont}"


def credenciales(v3: bool):
    if v3:
        return UsmUserData("gestor", "gestor123", "gestor123",
                           authProtocol=usmHMACSHAAuthProtocol, privProtocol=usmAesCfb128Protocol)
    return CommunityData("publico")


async def leer(a) -> None:
    motor = SnmpEngine()
    destino = await UdpTransportTarget.create((a.host, a.snmp), timeout=2, retries=1)
    destino.set_local_address(("127.0.0.1" if a.host == "127.0.0.1" else "0.0.0.0", 0))
    cred = credenciales(a.v3)

    error, estado, _, filas = await get_cmd(motor, cred, destino, ContextData(),
                                            ObjectType(ObjectIdentity("1.3.6.1.2.1.1.5.0")),
                                            ObjectType(ObjectIdentity("1.3.6.1.2.1.1.1.0")))
    if error or estado:
        raise SystemExit(f"Sin respuesta SNMP: {error or estado}")
    print(f"sysName = {filas[0][1]}  |  sysDescr = {filas[1][1]}  ({'SNMPv3' if a.v3 else 'SNMPv2c'})")

    base = f"{EMPRESA}.{1 if a.marca == 'A' else 2}.1.1.1"
    tabla: dict[int, dict] = {}
    paquetes = 0
    inicio = time.perf_counter()
    for nombre, col in COLUMNAS[a.marca].items():
        async for error, estado, _, filas in bulk_walk_cmd(motor, cred, destino, ContextData(), 0, 25,
                                                           ObjectType(ObjectIdentity(f"{base}.{col}")),
                                                           lexicographicMode=False):
            paquetes += 1
            if error or estado:
                raise SystemExit(f"Error SNMP: {error or estado}")
            for oid, valor in filas:
                indice = int(oid[-1])
                tabla.setdefault(indice, {})[nombre] = valor
    segundos = time.perf_counter() - inicio

    print(f"{'índice':>10}  {'posición':<10} {'serie':<13} {'estado':<15} rx (dBm)")
    for indice in sorted(tabla):
        posicion = decodificar(a.marca, indice)
        if not posicion.startswith(a.puerto + "/"):
            continue
        fila = tabla[indice]
        en_linea = int(fila["estado"]) == 1
        rx = int(fila["rx"]) / ESCALA_RX[a.marca] if en_linea else None
        print(f"{indice:>10}  {posicion:<10} {str(fila['serie']):<13} "
              f"{'en línea' if en_linea else 'fuera de línea':<15} {rx if rx is not None else '-'}")
    print(f"\nToda la tabla ({len(tabla)} ONT, 3 columnas) con getbulk: {paquetes} respuestas en {segundos:.2f} s")


def receptor(host: str, puerto: int, al_recibir) -> engine.SnmpEngine:
    """Un receptor de traps SNMPv2c (comunidad «publico») en host:puerto."""
    motor = engine.SnmpEngine()
    config.add_transport(motor, udp.DOMAIN_NAME, udp.UdpTransport().open_server_mode((host, puerto)))
    config.add_v1_system(motor, "receptor", "publico")

    def recibido(snmp_engine, referencia, contexto_id, contexto, var_binds, extra):
        al_recibir({str(oid): valor.prettyPrint() for oid, valor in var_binds})

    ntfrcv.NotificationReceiver(motor, recibido)
    return motor


def mostrar_trap(datos: dict) -> None:
    trap = datos.get("1.3.6.1.6.3.1.1.4.1.0", "?")
    nombres = {f"{EMPRESA}.1.2.0.1": "ONT caída (marca A)", f"{EMPRESA}.1.2.0.2": "ONT sin configurar (marca A)",
               f"{EMPRESA}.2.2.0.1": "ONT caída (marca B)", f"{EMPRESA}.2.2.0.2": "ONT sin configurar (marca B)"}
    print(f"{time.strftime('%H:%M:%S')} TRAP {nombres.get(trap, trap)}")
    for oid, valor in datos.items():
        if oid.startswith(EMPRESA):
            marca = "A" if oid.startswith(f"{EMPRESA}.1.") else "B"
            extra = f"  -> posición {decodificar(marca, int(oid.rsplit('.', 1)[1]))}" if ".1.1.1." in oid else ""
            print(f"    {oid} = {valor}{extra}")


async def escuchar(a) -> None:
    receptor(a.host, a.traps, mostrar_trap)
    print(f"Escuchando traps en {a.host}:{a.traps} (Ctrl+C para salir)...")
    await asyncio.Event().wait()


async def prueba_trap(a) -> None:
    llego = asyncio.Event()
    hora = {}

    def al_recibir(datos):
        hora["trap"] = time.perf_counter()
        mostrar_trap(datos)
        llego.set()

    receptor(a.host, a.traps, al_recibir)
    await asyncio.sleep(0.3)
    hora["apagado"] = time.perf_counter()
    r = httpx.post(f"http://{a.host}:{a.rest}/control/apagar-ont", json={"posicion": a.apagar}, timeout=5)
    print("control:", r.json().get("resultado", r.text))
    try:
        await asyncio.wait_for(llego.wait(), 10)
        print(f"\nEntre el apagado y el aviso pasaron {(hora['trap'] - hora['apagado']) * 1000:.0f} ms")
    except asyncio.TimeoutError:
        print("No llegó ningún trap en 10 s (¿la OLT manda los traps a otro puerto?)")
    httpx.post(f"http://{a.host}:{a.rest}/control/encender-ont", json={"posicion": a.apagar}, timeout=5)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("accion", choices=["leer", "traps", "prueba-trap"])
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--marca", choices=["A", "B"], default="A")
    p.add_argument("--snmp", type=int, default=1161)
    p.add_argument("--rest", type=int, default=8081)
    p.add_argument("--traps", type=int, default=1620)
    p.add_argument("--puerto", default="0/5/3")
    p.add_argument("--apagar", default="0/5/3/5")
    p.add_argument("--v3", action="store_true")
    a = p.parse_args()
    accion = {"leer": leer, "traps": escuchar, "prueba-trap": prueba_trap}[a.accion]
    try:
        asyncio.run(accion(a))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
