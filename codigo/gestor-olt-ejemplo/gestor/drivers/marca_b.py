"""Driver de la marca B: A MEDIO HACER. Lo completas tú en el capítulo 06.

Ya funciona: conectar, cerrar y listar_ont. Todo lo demás lanza NotImplementedError
con la pista de qué comando usar. La batería de contrato te dice qué falta:

    python -m pytest tests/contrato -k B-21.4

La solución está en soluciones/cap06/marca_b.py.

Recuerda lo que hay que traducir en la marca B:
  - posición: el gestor dice "1/1/3/6" y la marca B escribe "1/1/3:6" (usa a_marca_b);
  - el nombre (descripción) es una sola palabra: "Casa 306" se escribe Casa_306;
  - los errores empiezan con «%Error <código>:» (ya los convierte _enviar en ErrorOLT);
  - los cambios van en modo configuración: «configure» (usa _modo_config);
  - la marca B escribe los perfiles en MAYÚSCULAS en show running-config.

La consola de la marca B (escribe «help» en ella para verla):
    show pon onu all 1/1/3
    show pon onu uncfg
    show pon power onu 1/1/3          (todo el puerto) o 1/1/3:5 (una ONT)
    show running-config
    onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500 [name Casa_306]
    onu modify 1/1/3:6 service-profile hogar-200
    onu modify 1/1/3:6 name Casa_306
    no onu 1/1/3:6
"""
from __future__ import annotations

import re

from .. import planes, registro
from .base import Driver, ErrorOLT, partir_posicion, validar_puerto
from .consola import Consola
from .marca_a import parsear

PROMPT = r"[\w.-]+(\(config\))?\$"
ERROR = re.compile(r"^\s*(%Error \d+:.*)$", re.MULTILINE)


def a_marca_b(posicion: str) -> str:
    """"1/1/3/6" (neutral) → "1/1/3:6" (marca B)."""
    puerto, numero = partir_posicion(posicion)
    return f"{puerto}:{numero}"


def de_marca_b(indice: str) -> str:
    """"1/1/3:6" (marca B) → "1/1/3/6" (neutral)."""
    return indice.replace(":", "/")


class DriverMarcaB(Driver):
    marca = "B"
    capacidades = {"autofind", "potencias"}  # la marca B no tiene NETCONF ni TV en este modelo

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.consola: Consola | None = None
        self.log = registro("driver B")

    # ------------------------------------------------------- ya está hecho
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

    # -------------------------------------------------- te toca completar
    def listar_sin_configurar(self) -> list[dict]:
        raise NotImplementedError(
            "marca B: listar_sin_configurar. Usa «show pon onu uncfg» y la plantilla "
            "plantillas/textfsm/marca_b_show_pon_onu_uncfg.textfsm; si responde «No unconfigured onu.», devuelve []")

    def autorizar(self, puerto: str, numero: int, serie: str, plan: str, descripcion: str = "") -> None:
        raise NotImplementedError(
            "marca B: autorizar. En modo configure: «onu set 1/1/3:6 serial SERIE service-profile PERFIL "
            "name Casa_306» (el perfil sale de self.perfil_de(plan); los espacios del nombre van con _). "
            "Después, lee el puerto para verificar")

    def aplicar_plan(self, posicion: str, plan: str) -> None:
        raise NotImplementedError(
            "marca B: aplicar_plan. En modo configure: «onu modify 1/1/3:6 service-profile PERFIL» "
            "(usa a_marca_b(posicion) y self.perfil_de(plan))")

    def cambiar_descripcion(self, posicion: str, descripcion: str) -> None:
        raise NotImplementedError(
            "marca B: cambiar_descripcion. En modo configure: «onu modify 1/1/3:6 name Casa_306»")

    def leer_potencias(self, puerto: str) -> list[dict]:
        raise NotImplementedError(
            "marca B: leer_potencias. Usa «show pon power onu 1/1/3»; las ONT fuera de línea dicen N/A "
            "(devuelve None). Las posiciones vuelven a la forma neutral con de_marca_b")

    def borrar(self, posicion: str) -> None:
        raise NotImplementedError(
            "marca B: borrar. En modo configure: «no onu 1/1/3:6» (no pide confirmación)")

    def leer_configuracion(self) -> dict:
        raise NotImplementedError(
            "marca B: leer_configuracion. Usa «show running-config»; cada ONT es una línea "
            "«onu 1/1/3:1 serial ... service-profile HOGAR-500 name Casa_301». "
            "Devuelve {'texto': ..., 'onts': [{'posicion', 'serie', 'perfil', 'descripcion'}]}")
