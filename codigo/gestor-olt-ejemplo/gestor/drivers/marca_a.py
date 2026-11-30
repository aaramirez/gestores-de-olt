"""Driver de la marca A (consola por SSH). Completo: pasa toda la batería de contrato.

Traducciones que hace:
  - posición neutral "0/5/3/5"  →  "0/5/3" y "5" por separado (así escribe la marca A);
  - plan "hogar-500"            →  perfil de la marca A según planes/hogar-500.yaml;
  - firmware A-5.2 o A-5.3      →  la plantilla TextFSM que corresponde (la columna se movió);
  - errores «Failure: ...» y «% ...»  →  ErrorOLT.

Cada cambio se verifica leyendo después de escribir: la consola no tiene transacciones.
"""
from __future__ import annotations

import re

import textfsm

from .. import RAIZ, planes, registro
from .base import Driver, ErrorOLT, partir_posicion, validar_puerto
from .consola import Consola

PLANTILLAS = RAIZ / "plantillas" / "textfsm"
PROMPT = r"[\w.-]+(\(config\))?[>#]"
ERROR = re.compile(r"^\s*(Failure:.*|% .*)$", re.MULTILINE)
ONT_EN_CONFIG = re.compile(r'^\s*ont add (\d+) (\d+) sn-auth (\S+) profile-name "([^"]*)" desc "([^"]*)"')


def version(firmware: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", firmware or ""))


def parsear(plantilla: str, texto: str) -> list[dict]:
    """Pasa el texto por una plantilla TextFSM y devuelve una lista de diccionarios."""
    with open(PLANTILLAS / plantilla, encoding="utf-8") as f:
        fsm = textfsm.TextFSM(f)
    return [dict(zip(fsm.header, fila)) for fila in fsm.ParseText(texto)]


class DriverMarcaA(Driver):
    marca = "A"
    capacidades = {"autofind", "potencias", "netconf", "tv"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.consola: Consola | None = None
        self.log = registro("driver A")

    # ------------------------------------------------------------ sesión
    def conectar(self) -> None:
        self.consola = Consola(self.host, self.puerto, self.usuario, self.clave, PROMPT,
                               self.tiempo_espera, nombre="driver A")
        self.consola.abrir()
        self._enviar("enable")
        self._enviar("screen-length 0")  # sin paginación (igual sabemos atravesar --More--)
        m = re.search(r"Firmware\s*:\s*(\S+)", self._enviar("display version"))
        self.firmware = m.group(1) if m else None
        self.log.debug("conectado a %s:%s, firmware %s", self.host, self.puerto, self.firmware)

    def cerrar(self) -> None:
        if self.consola:
            self.consola.cerrar()
            self.consola = None

    def _enviar(self, comando: str, confirmar: str | None = None) -> str:
        salida = self.consola.enviar(comando, confirmar)
        m = ERROR.search(salida)
        if m:
            raise ErrorOLT(f"la OLT marca A rechazó «{comando}»: {m.group(1).strip()}", salida)
        return salida

    def _modo_config(self) -> None:
        if "(config)" not in self.consola.ultimo_prompt:
            self._enviar("config")

    # ---------------------------------------------------------- lecturas
    def plantilla_ont_info(self) -> str:
        """El firmware A-5.3 movió la columna Run-state: cada versión tiene su plantilla."""
        nombre = "A-5.3" if version(self.firmware) >= (5, 3) else "A-5.2"
        return f"marca_a_{nombre}_display_ont_info.textfsm"

    def listar_ont(self, puerto: str) -> list[dict]:
        validar_puerto(puerto)
        texto = self._enviar(f"display ont info {puerto}")
        onts = []
        for fila in parsear(self.plantilla_ont_info(), texto):
            onts.append({
                "posicion": f"{fila['PUERTO']}/{fila['NUMERO']}", "puerto": fila["PUERTO"],
                "numero": int(fila["NUMERO"]), "serie": fila["SERIE"],
                "plan": planes.plan_de_perfil(fila["PERFIL"], "A") or fila["PERFIL"],
                "estado": "en-linea" if fila["ESTADO"] == "online" else "fuera-de-linea",
                "descripcion": fila["DESCRIPCION"],
            })
        return onts

    def listar_sin_configurar(self) -> list[dict]:
        try:
            texto = self._enviar("display ont autofind")
        except ErrorOLT as e:
            if "no ONT in the autofind" in str(e):
                return []
            raise
        return [{"puerto": f["PUERTO"], "serie": f["SERIE"]}
                for f in parsear("marca_a_display_ont_autofind.textfsm", texto)]

    def leer_potencias(self, puerto: str) -> list[dict]:
        validar_puerto(puerto)
        texto = self._enviar(f"display ont optical-info {puerto} all")
        potencias = []
        for linea in texto.splitlines():
            m = re.match(r"^\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$", linea)
            if not m:
                continue  # encabezados y líneas que no son filas
            numero, rx, tx, olt_rx = m.groups()
            valor = lambda x: None if x == "-" else float(x)  # noqa: E731
            potencias.append({"posicion": f"{puerto}/{numero}", "rx_dbm": valor(rx),
                              "tx_dbm": valor(tx), "olt_rx_dbm": valor(olt_rx)})
        return potencias

    def leer_configuracion(self) -> dict:
        texto = self._enviar("display current-configuration")
        onts, tarjeta = [], None
        for linea in texto.splitlines():
            m = re.match(r"^interface gpon (\d+/\d+)", linea)
            if m:
                tarjeta = m.group(1)
                continue
            m = ONT_EN_CONFIG.match(linea)
            if m and tarjeta:
                puerto, numero, serie, perfil, descripcion = m.groups()
                # Ojo: la marca A escribe la serie en hexadecimal (454A4D50... = «EJMP»).
                onts.append({"posicion": f"{tarjeta}/{puerto}/{numero}", "serie": serie,
                             "perfil": perfil, "descripcion": descripcion})
        return {"texto": texto, "onts": onts}

    # ----------------------------------------------------------- cambios
    def autorizar(self, puerto: str, numero: int, serie: str, plan: str, descripcion: str = "") -> None:
        validar_puerto(puerto)
        perfil = self.perfil_de(plan)
        if '"' in descripcion:
            raise ErrorOLT("la descripción no puede llevar comillas")
        self._modo_config()
        # Dos pasos a propósito, como en muchas OLT: primero la ONT, después su descripción.
        # Si la conexión se corta entre los dos, la ONT queda a medias (capítulo 10).
        self._enviar(f"ont add {puerto} {numero} sn {serie} profile {perfil}")
        if descripcion:
            self._enviar(f'ont modify {puerto} {numero} desc "{descripcion}"')
        self._verificar(puerto, numero, serie=serie, plan=plan)

    def aplicar_plan(self, posicion: str, plan: str) -> None:
        puerto, numero = partir_posicion(posicion)
        perfil = self.perfil_de(plan)
        self._modo_config()
        self._enviar(f"ont modify {puerto} {numero} profile {perfil}")
        self._verificar(puerto, numero, plan=plan)

    def cambiar_descripcion(self, posicion: str, descripcion: str) -> None:
        puerto, numero = partir_posicion(posicion)
        if '"' in descripcion:
            raise ErrorOLT("la descripción no puede llevar comillas")
        self._modo_config()
        self._enviar(f'ont modify {puerto} {numero} desc "{descripcion}"')

    def borrar(self, posicion: str) -> None:
        puerto, numero = partir_posicion(posicion)
        self._modo_config()
        self._enviar(f"ont delete {puerto} {numero}", confirmar=r"\(y/n\)")
        if any(o["numero"] == numero for o in self.listar_ont(puerto)):
            raise ErrorOLT(f"la ONT {posicion} sigue en la OLT después de borrarla")

    def _verificar(self, puerto: str, numero: int, **esperado) -> None:
        """Leer después de escribir: ¿la OLT quedó como pedimos?"""
        ont = next((o for o in self.listar_ont(puerto) if o["numero"] == numero), None)
        if ont is None:
            raise ErrorOLT(f"la ONT {puerto}/{numero} no aparece después de escribirla")
        for campo, valor in esperado.items():
            if ont[campo] != valor:
                raise ErrorOLT(f"la ONT {puerto}/{numero} quedó con {campo}={ont[campo]!r}, se pidió {valor!r}")
