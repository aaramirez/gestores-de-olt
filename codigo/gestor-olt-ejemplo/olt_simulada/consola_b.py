"""La consola de la marca B (inventada, con otra sintaxis que la A).

    OLT-NORTE-3$ show pon onu all 1/1/3
    OLT-NORTE-3$ configure
    OLT-NORTE-3(config)$ onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500 name Casa_306
    OLT-NORTE-3(config)$ no onu 1/1/3:6

Diferencias con la marca A que el driver tiene que traducir:
- La posición se escribe marco/ranura/puerto y el número de ONT va después de «:».
- El nombre (descripción) es una sola palabra: los espacios se escriben con «_».
- Los errores empiezan con «%Error <código>:».
- Borrar no pide confirmación.
- La configuración (show running-config) escribe los perfiles en mayúsculas.
"""
from __future__ import annotations

import re
import time

from .consola_base import ConsolaBase, Respuesta, partir, tabla
from .estado import ErrorOLT

CODIGOS = {"ont-existe": 20302, "serie-existe": 20303, "sin-ont": 20304, "perfil": 20110,
           "serie": 20111, "numero": 20112, "puerto": 20113, "fuera-de-linea": 20401,
           "nombre": 20114}

AYUDA = [
    "Comandos de la consola (marca B):",
    "  configure | exit | end | terminal length 0 | terminal length 24",
    "  show version",
    "  show pon onu all 1/1/3",
    "  show pon onu uncfg",
    "  show pon power onu 1/1/3:5      (o 1/1/3 para todo el puerto)",
    "  show running-config",
    "  onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500 [name Casa_306]  (en configure)",
    "  onu modify 1/1/3:6 service-profile hogar-200 | onu modify 1/1/3:6 name Texto   (en configure)",
    "  no onu 1/1/3:6                                                   (en configure)",
]

PUERTO = re.compile(r"^(\d+)/(\d+)/(\d+)$")
POSICION = re.compile(r"^(\d+)/(\d+)/(\d+):(\d+)$")
NOMBRE = re.compile(r"^[A-Za-z0-9_.-]{0,32}$")


class ConsolaB(ConsolaBase):
    lineas_por_pagina = 24

    def prompt(self) -> str:
        return f"{self.olt.nombre}(config)$" if self.modo == "config" else f"{self.olt.nombre}$"

    def bienvenida(self) -> list[str]:
        return [f"*** {self.olt.nombre} - OLT simulada marca B - {self.olt.firmware} ***", ""]

    def ejecutar(self, linea: str) -> Respuesta:
        palabras = partir(linea.strip())
        if not palabras:
            return Respuesta()
        try:
            return self._ejecutar(palabras, linea.strip())
        except ErrorOLT as e:
            return Respuesta([f"%Error {CODIGOS.get(e.codigo, 20000)}: {e.mensaje}"])

    def _ejecutar(self, p: list[str], linea: str) -> Respuesta:
        if p[0] in ("help", "?"):
            return Respuesta(AYUDA)
        if p[0] in ("configure", "config"):
            self.modo = "config"
            return Respuesta()
        if p[0] in ("end",):
            self.modo = "usuario"
            return Respuesta()
        if p[0] in ("exit", "quit", "logout"):
            if self.modo == "config":
                self.modo = "usuario"
                return Respuesta()
            return Respuesta(["bye"], salir=True)
        if p[:2] == ["terminal", "length"] and len(p) == 3 and p[2].isdigit():
            self.paginar = int(p[2]) != 0
            if self.paginar:
                self.lineas_por_pagina = int(p[2])
            return Respuesta()
        if p[:2] == ["show", "version"]:
            return Respuesta([f"Model    : OLT simulada marca B", f"Hostname : {self.olt.nombre}",
                              f"Version  : {self.olt.firmware}",
                              f"Uptime   : {int(time.time() - self.olt.arranque)} seconds"])
        if p[:4] == ["show", "pon", "onu", "all"] and len(p) == 5:
            return self._onus(p[4])
        if p[:4] == ["show", "pon", "onu", "uncfg"]:
            return self._uncfg()
        if p[:4] == ["show", "pon", "power", "onu"] and len(p) == 5:
            return self._potencia(p[4])
        if p[:2] == ["show", "running-config"]:
            return self._running()
        if p[0] == "onu" or (p[0] == "no" and len(p) > 1 and p[1] == "onu"):
            if self.modo != "config":
                return Respuesta(["%Error 10002: command allowed only in configure mode"])
            if p[0] == "no":
                return self._no_onu(p)
            if len(p) > 1 and p[1] == "set":
                return self._onu_set(p)
            if len(p) > 1 and p[1] == "modify":
                return self._onu_modify(p)
        return Respuesta([f"%Error 10001: unknown command: {linea}"])

    # ----------------------------------------------------------- textos
    def _puerto(self, texto: str):
        m = PUERTO.match(texto)
        if not m:
            raise ErrorOLT("puerto", f"invalid pon port {texto} (use rack/slot/port, e.g. 1/1/3)")
        puerto = tuple(int(x) for x in m.groups())
        self.olt.validar_puerto(puerto)
        return puerto

    def _posicion(self, texto: str):
        m = POSICION.match(texto)
        if not m:
            raise ErrorOLT("numero", f"invalid onu index {texto} (use rack/slot/port:onu, e.g. 1/1/3:5)")
        pos = tuple(int(x) for x in m.groups())
        self.olt.validar_puerto(pos[:3])
        return pos

    @staticmethod
    def _indice(o) -> str:
        return f"{o.marco}/{o.ranura}/{o.puerto}:{o.numero}"

    # --------------------------------------------------------- lecturas
    def _onus(self, puerto_txt: str) -> Respuesta:
        onts = self.olt.onts_del_puerto(self._puerto(puerto_txt))
        filas = [["OnuIndex", "Serial", "Profile", "Phase", "Name"],
                 ["-" * 12, "-" * 14, "-" * 16, "-" * 10, "-" * 20]]
        for o in onts:
            filas.append([self._indice(o), o.serie, o.perfil,
                          "working" if o.en_linea else "los", o.descripcion.replace(" ", "_")])
        return Respuesta(tabla(filas, [13, 15, 17, 11], sangria="") + [f"ONU count: {len(onts)}"])

    def _uncfg(self) -> Respuesta:
        if not self.olt.sin_configurar:
            return Respuesta(["No unconfigured onu."])
        filas = [["PonPort", "Serial", "State"]]
        for s in self.olt.sin_configurar:
            filas.append([f"{s.marco}/{s.ranura}/{s.puerto}", s.serie, "unknown"])
        return Respuesta(tabla(filas, [13, 15], sangria=""))

    def _potencia(self, texto: str) -> Respuesta:
        if ":" in texto:
            onts = [self.olt.buscar_ont(self._posicion(texto))]
        else:
            onts = self.olt.onts_del_puerto(self._puerto(texto))
        filas = [["OnuIndex", "Rx(dBm)", "Tx(dBm)", "OltRx(dBm)"]]
        for o in onts:
            if o.en_linea:
                filas.append([self._indice(o), f"{o.rx_dbm:.2f}", f"{o.tx_dbm:.2f}", f"{o.olt_rx_dbm:.2f}"])
            else:
                filas.append([self._indice(o), "N/A", "N/A", "N/A"])
        return Respuesta(tabla(filas, [13, 10, 10], sangria=""))

    def _running(self) -> Respuesta:
        lineas = [f"! {self.olt.nombre} running configuration", f"hostname {self.olt.nombre}",
                  f"version {self.olt.firmware}", "!"]
        for perfil in self.olt.perfiles:
            lineas.append(f"service-profile {perfil.upper()}")
        lineas.append("!")
        for o in sorted(self.olt.onts.values(), key=lambda o: o.posicion):
            nombre = o.descripcion.replace(" ", "_")
            lineas.append(f"onu {self._indice(o)} serial {o.serie} service-profile {o.perfil.upper()}"
                          + (f" name {nombre}" if nombre else ""))
        lineas += ["!", "end"]
        return Respuesta(lineas)

    # ---------------------------------------------------------- cambios
    def _nombre(self, texto: str) -> str:
        if not NOMBRE.match(texto):
            raise ErrorOLT("nombre", "invalid name (one word, letters, digits, _ . -, max 32)")
        return texto.replace("_", " ")

    def _onu_set(self, p) -> Respuesta:
        # onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500 [name Casa_306]
        if len(p) < 7 or p[3] != "serial" or p[5] != "service-profile":
            return Respuesta(["%Error 10003: incomplete command: onu set R/S/P:N serial SN service-profile NAME [name TEXT]"])
        nombre = self._nombre(p[8]) if len(p) >= 9 and p[7] == "name" else ""
        self.olt.agregar_ont(self._posicion(p[2]), p[4], p[6].lower(), nombre)
        return Respuesta([f"%Info: onu {p[2]} created"])

    def _onu_modify(self, p) -> Respuesta:
        if len(p) != 5 or p[3] not in ("service-profile", "name"):
            return Respuesta(["%Error 10003: incomplete command: onu modify R/S/P:N service-profile NAME | name TEXT"])
        pos = self._posicion(p[2])
        if p[3] == "service-profile":
            self.olt.modificar_ont(pos, perfil=p[4].lower())
        else:
            self.olt.modificar_ont(pos, descripcion=self._nombre(p[4]))
        return Respuesta([f"%Info: onu {p[2]} modified"])

    def _no_onu(self, p) -> Respuesta:
        if len(p) != 3:
            return Respuesta(["%Error 10003: incomplete command: no onu R/S/P:N"])
        self.olt.borrar_ont(self._posicion(p[2]))
        return Respuesta([f"%Info: onu {p[2]} deleted"])
