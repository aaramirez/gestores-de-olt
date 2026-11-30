"""La consola de la marca A (inventada). Así la ve un técnico:

    OLT-NORTE-1> enable
    OLT-NORTE-1# display ont info 0/5/3
    OLT-NORTE-1# config
    OLT-NORTE-1(config)# ont add 0/5/3 9 sn EJMP0003A001 profile hogar-500 desc "Casa 240"
    OLT-NORTE-1(config)# ont delete 0/5/3 9
    Are you sure to delete ONT 0/5/3/9? (y/n)[n]: y

Los modos: «>» usuario, «#» privilegiado (enable) y «(config)#» configuración.
Los errores empiezan con «Failure:» o con «% » (comando que no existe).

El firmware A-5.3 cambia el orden de las columnas de `display ont info`: la
columna Run-state pasa antes del número de serie. Es la trampa del capítulo 03.
"""
from __future__ import annotations

import re
import time

from .consola_base import ConsolaBase, Respuesta, partir, tabla
from .estado import ErrorOLT

AYUDA = [
    "  Comandos de la consola (marca A):",
    "    enable | config | quit | end | screen-length 0 | screen-length 20",
    "    display version",
    "    display board 0/5",
    "    display ont info 0/5/3 [5]",
    "    display ont autofind",
    "    display ont optical-info 0/5/3 <5|all>",
    "    display current-configuration                    (en modo #)",
    "    ont add 0/5/3 9 sn EJMP0003A001 profile hogar-500 [desc \"Casa 240\"]   (en config)",
    "    ont modify 0/5/3 9 profile hogar-200 | ont modify 0/5/3 9 desc \"texto\" (en config)",
    "    ont delete 0/5/3 9                                (en config, pide confirmar)",
]

PUERTO = re.compile(r"^(\d+)/(\d+)/(\d+)$")


def serie_hex(serie: str) -> str:
    """La marca A escribe la serie en su configuración como hexadecimal: EJMP → 454A4D50."""
    return serie[:4].encode().hex().upper() + serie[4:]


class ConsolaA(ConsolaBase):
    lineas_por_pagina = 20

    def prompt(self) -> str:
        sufijo = {"usuario": ">", "privilegiado": "#", "config": "(config)#"}[self.modo]
        return f"{self.olt.nombre}{sufijo}"

    def bienvenida(self) -> list[str]:
        return ["", f"  Bienvenido a {self.olt.nombre} (OLT simulada marca A, firmware {self.olt.firmware})",
                "  Escriba help para ver los comandos.", ""]

    # ----------------------------------------------------------- despacho
    def ejecutar(self, linea: str) -> Respuesta:
        palabras = partir(linea.strip())
        if not palabras:
            return Respuesta()
        try:
            return self._ejecutar(palabras, linea.strip())
        except ErrorOLT as e:
            return Respuesta([f"  Failure: {e.mensaje}"])

    def _ejecutar(self, p: list[str], linea: str) -> Respuesta:
        cmd = " ".join(p[:2]).lower()
        if p[0] in ("help", "?"):
            return Respuesta(AYUDA)
        if p[0] == "enable":
            self.modo = "privilegiado" if self.modo == "usuario" else self.modo
            return Respuesta()
        if p[0] in ("config", "configure"):
            if self.modo == "usuario":
                return self._falta_modo()
            self.modo = "config"
            return Respuesta()
        if p[0] in ("quit", "exit"):
            if self.modo == "config":
                self.modo = "privilegiado"
                return Respuesta()
            return Respuesta(["  Chau."], salir=True)
        if p[0] in ("end", "return"):
            if self.modo == "config":
                self.modo = "privilegiado"
            return Respuesta()
        if p[0] == "screen-length" and len(p) == 2 and p[1].isdigit():
            self.paginar = int(p[1]) != 0
            if self.paginar:
                self.lineas_por_pagina = int(p[1])
            return Respuesta()
        if cmd == "display version":
            return self._version()
        if cmd == "display board":
            return self._board(p)
        if p[:3] == ["display", "ont", "info"] and len(p) in (4, 5):
            return self._ont_info(p[3], p[4] if len(p) == 5 else None)
        if p[:3] == ["display", "ont", "autofind"]:
            return self._autofind()
        if p[:3] == ["display", "ont", "optical-info"] and len(p) == 5:
            return self._optica(p[3], p[4])
        if cmd == "display current-configuration":
            if self.modo == "usuario":
                return self._falta_modo()
            return self._configuracion()
        if p[0] == "ont" and len(p) >= 2 and p[1] in ("add", "modify", "delete"):
            if self.modo != "config":
                return Respuesta(["  % Command is only available in config mode (use: enable, config)"])
            return {"add": self._ont_add, "modify": self._ont_modify, "delete": self._ont_delete}[p[1]](p)
        return Respuesta([f"  % Unknown command, the error locates at '^': {linea}"])

    def _falta_modo(self) -> Respuesta:
        return Respuesta(["  % Command is not available in user mode (use: enable)"])

    # ---------------------------------------------------------- lecturas
    def _puerto(self, texto: str):
        m = PUERTO.match(texto)
        if not m:
            raise ErrorOLT("puerto", f"the port {texto} is not valid (use F/S/P, e.g. 0/5/3)")
        puerto = tuple(int(x) for x in m.groups())
        self.olt.validar_puerto(puerto)
        return puerto

    def _numero(self, texto: str) -> int:
        if not texto.isdigit():
            raise ErrorOLT("numero", f"the ONT ID {texto} is not valid")
        return int(texto)

    def _version(self) -> Respuesta:
        segundos = int(time.time() - self.olt.arranque)
        return Respuesta([f"  Product   : OLT simulada marca A",
                          f"  Name      : {self.olt.nombre}",
                          f"  Firmware  : {self.olt.firmware}",
                          f"  Uptime    : {segundos} s"])

    def _board(self, p) -> Respuesta:
        filas = [["Port", "Type", "ONTs", "Online"]]
        for puerto in self.olt.puertos:
            onts = self.olt.onts_del_puerto(puerto)
            filas.append([f"{puerto[0]}/{puerto[1]}/{puerto[2]}", "GPON", str(len(onts)),
                          str(sum(o.en_linea for o in onts))])
        return Respuesta(["  Board 0/5: GPON 8 ports (clase C+)"] + tabla(filas, [10, 8, 8]))

    def _ont_info(self, puerto_txt: str, numero_txt: str | None) -> Respuesta:
        puerto = self._puerto(puerto_txt)
        if numero_txt is not None:
            o = self.olt.buscar_ont((*puerto, self._numero(numero_txt)))
            return Respuesta([
                f"  F/S/P                   : {puerto_txt}",
                f"  ONT-ID                  : {o.numero}",
                f"  SN                      : {o.serie}",
                f"  Run state               : {'online' if o.en_linea else 'offline'}",
                f"  Profile                 : {o.perfil}",
                f"  Description             : {o.descripcion}",
            ])
        onts = self.olt.onts_del_puerto(puerto)
        raya = "  " + "-" * 76
        # A-5.2: F/S/P ONT-ID SN Run-state Profile Description
        # A-5.3: F/S/P ONT-ID Run-state SN Profile Description   (la columna se mueve)
        nueva = tuple(int(x) for x in re.findall(r"\d+", self.olt.firmware)) >= (5, 3)
        if nueva:
            encabezado = ["F/S/P", "ONT-ID", "Run-state", "SN", "Profile", "Description"]
            anchos = [8, 8, 11, 16, 16]
        else:
            encabezado = ["F/S/P", "ONT-ID", "SN", "Run-state", "Profile", "Description"]
            anchos = [8, 8, 16, 11, 16]
        filas = []
        for o in onts:
            estado = "online" if o.en_linea else "offline"
            if nueva:
                filas.append([puerto_txt, o.numero, estado, o.serie, o.perfil, o.descripcion])
            else:
                filas.append([puerto_txt, o.numero, o.serie, estado, o.perfil, o.descripcion])
        en_linea = sum(o.en_linea for o in onts)
        return Respuesta([raya] + tabla([encabezado], anchos) + [raya] + tabla(filas, anchos)
                         + [raya, f"  Total: {len(onts)}, online: {en_linea}"])

    def _autofind(self) -> Respuesta:
        if not self.olt.sin_configurar:
            return Respuesta(["  Failure: there is no ONT in the autofind list"])
        filas = [["Number", "F/S/P", "SN", "Found-time"]]
        for i, s in enumerate(self.olt.sin_configurar, 1):
            hora = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(s.desde))
            filas.append([i, f"{s.marco}/{s.ranura}/{s.puerto}", s.serie, hora])
        return Respuesta(tabla(filas, [8, 8, 16]) + [f"  Total: {len(self.olt.sin_configurar)}"])

    def _optica(self, puerto_txt: str, cual: str) -> Respuesta:
        puerto = self._puerto(puerto_txt)
        if cual == "all":
            filas = [["ONT-ID", "Rx(dBm)", "Tx(dBm)", "OLT-Rx(dBm)"]]
            for o in self.olt.onts_del_puerto(puerto):
                if o.en_linea:
                    filas.append([o.numero, f"{o.rx_dbm:.2f}", f"{o.tx_dbm:.2f}", f"{o.olt_rx_dbm:.2f}"])
                else:
                    filas.append([o.numero, "-", "-", "-"])
            return Respuesta([f"  F/S/P: {puerto_txt}"] + tabla(filas, [8, 10, 10]))
        o = self.olt.buscar_ont((*puerto, self._numero(cual)))
        if not o.en_linea:
            raise ErrorOLT("fuera-de-linea", "the ONT is not online")
        return Respuesta([
            f"  ONT {puerto_txt}/{o.numero}  SN: {o.serie}",
            f"  Rx optical power(dBm)          : {o.rx_dbm:.2f}",
            f"  Tx optical power(dBm)          : {o.tx_dbm:.2f}",
            f"  OLT Rx ONT optical power(dBm)  : {o.olt_rx_dbm:.2f}",
            f"  Temperature(C)                 : 41",
        ])

    def _configuracion(self) -> Respuesta:
        lineas = ["#", f"# OLT simulada marca A, firmware {self.olt.firmware}",
                  f"sysname {self.olt.nombre}", "#"]
        for vlan in (30, 40, 50, 100):
            lineas.append(f"vlan {vlan} smart")
        lineas.append("#")
        for perfil in self.olt.perfiles:
            lineas.append(f'ont-profile name "{perfil}"')
        tarjetas = sorted({(m, r) for m, r, _ in self.olt.puertos})
        for marco, ranura in tarjetas:
            lineas += ["#", f"interface gpon {marco}/{ranura}"]
            for o in sorted(self.olt.onts.values(), key=lambda o: o.posicion):
                if (o.marco, o.ranura) == (marco, ranura):
                    lineas.append(f' ont add {o.puerto} {o.numero} sn-auth {serie_hex(o.serie)} '
                                  f'profile-name "{o.perfil}" desc "{o.descripcion}"')
            lineas.append(" quit")
        lineas += ["#", "return"]
        return Respuesta(lineas)

    # ---------------------------------------------------------- cambios
    def _ont_add(self, p) -> Respuesta:
        # ont add 0/5/3 9 sn EJMP0003A001 profile hogar-500 [desc "Casa 240"]
        if len(p) < 8 or p[4] != "sn" or p[6] != "profile":
            return Respuesta(["  % Incomplete command: ont add F/S/P ONT-ID sn SN profile NAME [desc TEXT]"])
        puerto = self._puerto(p[2])
        desc = p[9] if len(p) >= 10 and p[8] == "desc" else ""
        self.olt.agregar_ont((*puerto, self._numero(p[3])), p[5], p[7], desc)
        return Respuesta([f"  Number of ONTs that can be added: 1, success: 1"])

    def _ont_modify(self, p) -> Respuesta:
        # ont modify 0/5/3 9 profile hogar-200   |   ont modify 0/5/3 9 desc "texto"
        if len(p) != 6 or p[4] not in ("profile", "desc"):
            return Respuesta(["  % Incomplete command: ont modify F/S/P ONT-ID profile NAME | desc TEXT"])
        pos = (*self._puerto(p[2]), self._numero(p[3]))
        if p[4] == "profile":
            self.olt.modificar_ont(pos, perfil=p[5])
        else:
            self.olt.modificar_ont(pos, descripcion=p[5])
        return Respuesta()

    def _ont_delete(self, p) -> Respuesta:
        if len(p) != 4:
            return Respuesta(["  % Incomplete command: ont delete F/S/P ONT-ID"])
        pos = (*self._puerto(p[2]), self._numero(p[3]))
        self.olt.buscar_ont(pos)  # si no existe, falla antes de preguntar

        def borrar():
            try:
                self.olt.borrar_ont(pos)
            except ErrorOLT as e:
                return [f"  Failure: {e.mensaje}"]
            return ["  Number of ONTs that can be deleted: 1, success: 1"]

        return Respuesta(pregunta=f"  Are you sure to delete ONT {p[2]}/{p[3]}? (y/n)[n]:",
                         si_confirma=borrar)
