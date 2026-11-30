"""Solución del capítulo 06: el driver de la marca B completo.

Para probarlo sin tocar el esqueleto:
    python -m pytest tests/contrato --driver-b soluciones.cap06.marca_b
O cópialo encima de gestor/drivers/marca_b.py y corre python -m pytest tests/contrato.

Lo que cambia respecto de la marca A (todo eso es traducción, y vive solo aquí):
  - posición: el gestor dice "1/1/3/6" y la marca B escribe "1/1/3:6";
  - prompt «$» en lugar de «>»/«#», y un solo nivel de configuración (configure);
  - el nombre (descripción) es una sola palabra: "Casa 306" se escribe Casa_306;
  - errores «%Error 20302: ...»;
  - borrar no pide confirmación;
  - la configuración escribe los perfiles en MAYÚSCULAS.
"""
from __future__ import annotations

import re

from gestor import planes, registro
from gestor.drivers.base import Driver, ErrorOLT, partir_posicion, validar_puerto
from gestor.drivers.consola import Consola
from gestor.drivers.marca_a import parsear

PROMPT = r"[\w.-]+(\(config\))?\$"
ERROR = re.compile(r"^\s*(%Error \d+:.*)$", re.MULTILINE)
NOMBRE_VALIDO = re.compile(r"^[A-Za-z0-9 .-]{0,32}$")
ONU_EN_CONFIG = re.compile(r"^onu (\d+/\d+/\d+):(\d+) serial (\S+) service-profile (\S+)(?: name (\S+))?")


def a_marca_b(posicion: str) -> str:
    """"1/1/3/6" (neutral) → "1/1/3:6" (marca B)."""
    puerto, numero = partir_posicion(posicion)
    return f"{puerto}:{numero}"


def de_marca_b(indice: str) -> str:
    """"1/1/3:6" (marca B) → "1/1/3/6" (neutral)."""
    return indice.replace(":", "/")


class DriverMarcaB(Driver):
    marca = "B"
    capacidades = {"autofind", "potencias"}  # sin NETCONF ni TV en este modelo

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.consola: Consola | None = None
        self.log = registro("driver B")

    # ------------------------------------------------------------ sesión
    def conectar(self) -> None:
        self.consola = Consola(self.host, self.puerto, self.usuario, self.clave, PROMPT,
                               self.tiempo_espera, nombre="driver B")
        self.consola.abrir()
        self._enviar("terminal length 0")
        m = re.search(r"Version\s*:\s*(\S+)", self._enviar("show version"))
        self.firmware = m.group(1) if m else None

    def cerrar(self) -> None:
        if self.consola:
            self.consola.cerrar()
            self.consola = None

    def _enviar(self, comando: str) -> str:
        salida = self.consola.enviar(comando)
        m = ERROR.search(salida)
        if m:
            raise ErrorOLT(f"la OLT marca B rechazó «{comando}»: {m.group(1).strip()}", salida)
        return salida

    def _modo_config(self) -> None:
        if "(config)" not in self.consola.ultimo_prompt:
            self._enviar("configure")

    @staticmethod
    def _nombre(descripcion: str) -> str:
        if not NOMBRE_VALIDO.match(descripcion):
            raise ErrorOLT(f"la marca B no acepta la descripción {descripcion!r} "
                           "(letras, números, espacios, . y -; hasta 32)")
        return descripcion.replace(" ", "_")

    # ---------------------------------------------------------- lecturas
    def listar_ont(self, puerto: str) -> list[dict]:
        validar_puerto(puerto)
        texto = self._enviar(f"show pon onu all {puerto}")
        return [{
            "posicion": de_marca_b(f["INDICE"]), "puerto": puerto,
            "numero": int(f["INDICE"].split(":")[1]), "serie": f["SERIE"],
            "plan": planes.plan_de_perfil(f["PERFIL"], "B") or f["PERFIL"],
            "estado": "en-linea" if f["FASE"] == "working" else "fuera-de-linea",
            "descripcion": f["NOMBRE"].replace("_", " "),
        } for f in parsear("marca_b_show_pon_onu_all.textfsm", texto)]

    def listar_sin_configurar(self) -> list[dict]:
        texto = self._enviar("show pon onu uncfg")
        if "No unconfigured onu" in texto:
            return []
        return [{"puerto": f["PUERTO"], "serie": f["SERIE"]}
                for f in parsear("marca_b_show_pon_onu_uncfg.textfsm", texto)]

    def leer_potencias(self, puerto: str) -> list[dict]:
        validar_puerto(puerto)
        texto = self._enviar(f"show pon power onu {puerto}")
        potencias = []
        for linea in texto.splitlines():
            m = re.match(r"^(\d+/\d+/\d+:\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s*$", linea)
            if m:
                valor = lambda x: None if x == "N/A" else float(x)  # noqa: E731
                potencias.append({"posicion": de_marca_b(m.group(1)), "rx_dbm": valor(m.group(2)),
                                  "tx_dbm": valor(m.group(3)), "olt_rx_dbm": valor(m.group(4))})
        return potencias

    def leer_configuracion(self) -> dict:
        texto = self._enviar("show running-config")
        onts = []
        for linea in texto.splitlines():
            m = ONU_EN_CONFIG.match(linea.strip())
            if m:
                puerto, numero, serie, perfil, nombre = m.groups()
                onts.append({"posicion": f"{puerto}/{numero}", "serie": serie,
                             "perfil": perfil, "descripcion": nombre or ""})
        return {"texto": texto, "onts": onts}

    # ----------------------------------------------------------- cambios
    def autorizar(self, puerto: str, numero: int, serie: str, plan: str, descripcion: str = "") -> None:
        validar_puerto(puerto)
        perfil = self.perfil_de(plan)
        nombre = self._nombre(descripcion)
        self._modo_config()
        comando = f"onu set {puerto}:{numero} serial {serie} service-profile {perfil}"
        self._enviar(comando + (f" name {nombre}" if nombre else ""))
        self._verificar(puerto, numero, serie=serie, plan=plan)

    def aplicar_plan(self, posicion: str, plan: str) -> None:
        perfil = self.perfil_de(plan)
        self._modo_config()
        self._enviar(f"onu modify {a_marca_b(posicion)} service-profile {perfil}")
        puerto, numero = partir_posicion(posicion)
        self._verificar(puerto, numero, plan=plan)

    def cambiar_descripcion(self, posicion: str, descripcion: str) -> None:
        nombre = self._nombre(descripcion)
        self._modo_config()
        self._enviar(f"onu modify {a_marca_b(posicion)} name {nombre}")

    def borrar(self, posicion: str) -> None:
        self._modo_config()
        self._enviar(f"no onu {a_marca_b(posicion)}")
        puerto, numero = partir_posicion(posicion)
        if any(o["numero"] == numero for o in self.listar_ont(puerto)):
            raise ErrorOLT(f"la ONT {posicion} sigue en la OLT después de borrarla")

    def _verificar(self, puerto: str, numero: int, **esperado) -> None:
        ont = next((o for o in self.listar_ont(puerto) if o["numero"] == numero), None)
        if ont is None:
            raise ErrorOLT(f"la ONT {puerto}/{numero} no aparece después de escribirla")
        for campo, valor in esperado.items():
            if ont[campo] != valor:
                raise ErrorOLT(f"la ONT {puerto}/{numero} quedó con {campo}={ont[campo]!r}, se pidió {valor!r}")
