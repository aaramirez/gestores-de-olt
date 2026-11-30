"""El agente SNMP de la OLT simulada: una MIB inventada y los traps.

La MIB está bajo 1.3.6.1.4.1.32473, el número de empresa reservado para
documentación (RFC 5612). Ninguna OLT real la usa.

Marca A (1.3.6.1.4.1.32473.1)
  .1.1.1.<col>.<índice>   tabla de ONT. Índice = marco*2^24 + ranura*2^16 + puerto*2^8 + ont
        col 1 serie   2 perfil   3 estado (1 en línea, 2 fuera de línea)
        col 4 rx de la ONT, 5 tx de la ONT, 6 rx en la OLT  (en centésimas de dBm: -2140 = -21,40 dBm)
        col 7 descripción
  .1.2.1.<col>.<n>        ONT sin configurar: col 1 índice del puerto, col 2 serie
  .2.0.1                  trap «ONT caída»           (con la serie y el estado)
  .2.0.2                  trap «ONT sin configurar»  (con el índice del puerto y la serie)

Marca B (1.3.6.1.4.1.32473.2): otra tabla, otro orden de columnas y otras unidades
  .1.1.1.<col>.<índice>   tabla de ONU. Índice = ranura*1000 + puerto*100 + ont (1/1/3:5 → 1305)
        col 1 serie   2 fase (1 working, 2 los)   3 rx (décimas de dBm: -214)   4 tx (décimas)
        col 5 nombre  6 perfil
  .1.2.1.<col>.<n>        sin configurar: col 1 índice del puerto (ranura*1000+puerto*100), col 2 serie
  .2.0.1 / .2.0.2         los mismos dos traps

También responde sysDescr (1.3.6.1.2.1.1.1.0), sysUpTime (.3.0) y sysName (.5.0).

Acceso: SNMPv2c con la comunidad «publico» o SNMPv3 con el usuario «gestor»
(autenticación SHA y cifrado AES, las dos claves «gestor123»).
"""
from __future__ import annotations

import asyncio
import bisect
import time

from pysnmp.carrier.asyncio.dgram import udp
from pysnmp.entity import config, engine
from pysnmp.entity.rfc3413 import cmdrsp, context
from pysnmp.proto.api import v2c
from pysnmp.smi import instrum

from . import CLAVE, COMUNIDAD, USUARIO
from .estado import OLT

EMPRESA = (1, 3, 6, 1, 4, 1, 32473)
BASE = {"A": EMPRESA + (1,), "B": EMPRESA + (2,)}
SYS = (1, 3, 6, 1, 2, 1, 1)


def indice_a(marco: int, ranura: int, puerto: int, ont: int = 0) -> int:
    return (marco << 24) + (ranura << 16) + (puerto << 8) + ont


def indice_b(marco: int, ranura: int, puerto: int, ont: int = 0) -> int:
    return ranura * 1000 + puerto * 100 + ont


def oid_trap(marca: str, cual: int) -> tuple:
    return BASE[marca] + (2, 0, cual)


class ArbolMIB:
    """Arma la lista ordenada de (OID, valor) a partir del estado de la OLT."""

    def __init__(self, olt: OLT):
        self.olt = olt
        self._version = -1
        self._oids: list[tuple] = []
        self._valores: dict[tuple, object] = {}

    def _armar(self) -> None:
        olt = self.olt
        v: dict[tuple, object] = {
            SYS + (1, 0): v2c.OctetString(f"OLT simulada marca {olt.marca}, firmware {olt.firmware}"),
            SYS + (5, 0): v2c.OctetString(olt.nombre),
        }
        base = BASE[olt.marca]
        for o in olt.onts.values():
            if olt.marca == "A":
                i = indice_a(*o.posicion)
                filas = {1: v2c.OctetString(o.serie), 2: v2c.OctetString(o.perfil),
                         3: v2c.Integer(1 if o.en_linea else 2),
                         4: v2c.Integer(round(o.rx_dbm * 100) if o.en_linea else 0),
                         5: v2c.Integer(round(o.tx_dbm * 100) if o.en_linea else 0),
                         6: v2c.Integer(round(o.olt_rx_dbm * 100) if o.en_linea else 0),
                         7: v2c.OctetString(o.descripcion)}
            else:
                i = indice_b(*o.posicion)
                filas = {1: v2c.OctetString(o.serie), 2: v2c.Integer(1 if o.en_linea else 2),
                         3: v2c.Integer(round(o.rx_dbm * 10) if o.en_linea else 0),
                         4: v2c.Integer(round(o.tx_dbm * 10) if o.en_linea else 0),
                         5: v2c.OctetString(o.descripcion.replace(" ", "_")),
                         6: v2c.OctetString(o.perfil)}
            for col, valor in filas.items():
                v[base + (1, 1, 1, col, i)] = valor
        indice = indice_a if olt.marca == "A" else indice_b
        for n, s in enumerate(olt.sin_configurar, 1):
            v[base + (1, 2, 1, 1, n)] = v2c.Integer(indice(s.marco, s.ranura, s.puerto))
            v[base + (1, 2, 1, 2, n)] = v2c.OctetString(s.serie)
        self._valores = v
        self._oids = sorted(v)
        self._version = olt.version

    def _al_dia(self) -> None:
        if self._version != self.olt.version:
            self._armar()

    def obtener(self, oid: tuple):
        self._al_dia()
        if oid == SYS + (3, 0):
            return v2c.TimeTicks(int((time.time() - self.olt.arranque) * 100))
        return self._valores.get(oid)

    def siguiente(self, oid: tuple):
        self._al_dia()
        todos = self._oids
        # sysUpTime no está en la lista porque cambia solo; se intercala aquí.
        uptime = SYS + (3, 0)
        i = bisect.bisect_right(todos, oid)
        candidato = todos[i] if i < len(todos) else None
        if oid < uptime and (candidato is None or uptime < candidato):
            return uptime, self.obtener(uptime)
        if candidato is None:
            return None, None
        return candidato, self._valores[candidato]


class _Instrumentacion(instrum.AbstractMibInstrumController):
    """Lo que pysnmp llama para responder get, getnext y getbulk."""

    def __init__(self, arbol: ArbolMIB):
        self.arbol = arbol

    def read_variables(self, *var_binds, **contexto):
        respuesta = []
        for oid, _ in var_binds:
            valor = self.arbol.obtener(tuple(oid))
            respuesta.append((oid, valor if valor is not None else v2c.NoSuchInstance()))
        return respuesta

    def read_next_variables(self, *var_binds, **contexto):
        respuesta = []
        for oid, _ in var_binds:
            siguiente, valor = self.arbol.siguiente(tuple(oid))
            if siguiente is None:
                respuesta.append((oid, v2c.EndOfMibView()))
            else:
                respuesta.append((v2c.ObjectIdentifier(siguiente), valor))
        return respuesta

    def write_variables(self, *var_binds, **contexto):
        # SNMP casi nunca se usa para configurar una OLT: esta no acepta set.
        return [(oid, v2c.NoSuchObject()) for oid, _ in var_binds]


async def levantar_snmp(olt: OLT, host: str, puerto: int, destino_traps: tuple[str, int] | None):
    """Abre el agente SNMP en host:puerto (UDP) y conecta los traps."""
    motor = engine.SnmpEngine()
    config.add_transport(motor, udp.DOMAIN_NAME, udp.UdpTransport().open_server_mode((host, puerto)))
    config.add_v1_system(motor, "agente", COMUNIDAD)
    config.add_v3_user(motor, USUARIO, config.USM_AUTH_HMAC96_SHA, CLAVE,
                       config.USM_PRIV_CFB128_AES, CLAVE)
    contexto = context.SnmpContext(motor)
    contexto.unregister_context_name(b"")
    contexto.register_context_name(b"", _Instrumentacion(ArbolMIB(olt)))
    cmdrsp.GetCommandResponder(motor, contexto)
    cmdrsp.NextCommandResponder(motor, contexto)
    cmdrsp.BulkCommandResponder(motor, contexto)
    cmdrsp.SetCommandResponder(motor, contexto)
    if destino_traps:
        _conectar_traps(olt, destino_traps)
    return motor


def _conectar_traps(olt: OLT, destino: tuple[str, int]) -> None:
    """Cada vez que la OLT avisa algo, se manda un trap SNMPv2c a `destino`."""
    from pysnmp.hlapi.v3arch.asyncio import (CommunityData, ContextData, ObjectIdentity, ObjectType,
                                             SnmpEngine, UdpTransportTarget, send_notification)

    motor = SnmpEngine()
    base = BASE[olt.marca]
    indice = indice_a if olt.marca == "A" else indice_b

    async def enviar(evento: str, datos: dict) -> None:
        if evento == "ont-caida":
            o = datos["ont"]
            i = indice(*o.posicion)
            trap = oid_trap(olt.marca, 1)
            columna_estado = 3 if olt.marca == "A" else 2
            extra = [ObjectType(ObjectIdentity(base + (1, 1, 1, 1, i)), v2c.OctetString(o.serie)),
                     ObjectType(ObjectIdentity(base + (1, 1, 1, columna_estado, i)), v2c.Integer(2))]
        elif evento == "ont-sin-configurar":
            s = datos["sin_configurar"]
            trap = oid_trap(olt.marca, 2)
            n = olt.sin_configurar.index(s) + 1 if s in olt.sin_configurar else 0
            extra = [ObjectType(ObjectIdentity(base + (1, 2, 1, 1, n)), v2c.Integer(indice(s.marco, s.ranura, s.puerto))),
                     ObjectType(ObjectIdentity(base + (1, 2, 1, 2, n)), v2c.OctetString(s.serie))]
        else:
            return
        destino_udp = await UdpTransportTarget.create(destino, timeout=1, retries=0)
        # Con pysnmp 7 en Windows, el socket UDP tiene que estar ligado a una dirección local
        # o no sale nada. En Linux y macOS no hace falta, pero tampoco molesta.
        local = "127.0.0.1" if destino[0] in ("127.0.0.1", "localhost") else "0.0.0.0"
        destino_udp.set_local_address((local, 0))
        await send_notification(
            motor, CommunityData(COMUNIDAD), destino_udp, ContextData(), "trap",
            ObjectType(ObjectIdentity("1.3.6.1.2.1.1.3.0"),
                       v2c.TimeTicks(int((time.time() - olt.arranque) * 100))),
            ObjectType(ObjectIdentity("1.3.6.1.6.3.1.1.4.1.0"), v2c.ObjectIdentifier(trap)),
            *extra,
            lookupMib=False,
        )
        print(f"[{olt.nombre}] trap {evento} enviado a {destino[0]}:{destino[1]}", flush=True)

    def observador(evento: str, datos: dict) -> None:
        if evento in ("ont-caida", "ont-sin-configurar"):
            tarea = asyncio.get_running_loop().create_task(enviar(evento, datos))
            tarea.add_done_callback(lambda t: t.exception() and print(
                f"[{olt.nombre}] no se pudo mandar el trap: {t.exception()}", flush=True))

    olt.observadores.append(observador)
