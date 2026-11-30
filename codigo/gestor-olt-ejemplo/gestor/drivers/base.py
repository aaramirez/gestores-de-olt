"""La interfaz común: lo único que el resto del gestor sabe de una OLT.

El gestor habla un solo idioma y cada driver traduce. Las posiciones se escriben
siempre igual, sin importar la marca (la «forma neutral»):

    puerto    "0/5/3"      marco/ranura/puerto
    posicion  "0/5/3/5"    marco/ranura/puerto/número de ONT

El driver de la marca B, por ejemplo, convierte "1/1/3/6" en "1/1/3:6" antes de
escribir en su consola. Los planes también van neutrales ("hogar-500"); el
driver busca el perfil de su marca en planes/*.yaml.

Lo que devuelve cada método (listas de diccionarios):

    listar_ont(puerto)          [{"posicion", "puerto", "numero", "serie", "plan", "estado", "descripcion"}]
                                 estado: "en-linea" o "fuera-de-linea"
    listar_sin_configurar()     [{"puerto", "serie"}]
    leer_potencias(puerto)      [{"posicion", "rx_dbm", "tx_dbm", "olt_rx_dbm"}]  (None si está fuera de línea)
    leer_configuracion()        {"texto": la configuración tal cual,
                                 "onts": [{"posicion", "serie", "perfil", "descripcion"}]}
                                 (con los valores como los escribe la OLT: normalizarlos es
                                  trabajo de la reconciliación, capítulo 11)
    autorizar(...), aplicar_plan(...), cambiar_descripcion(...), borrar(...)  no devuelven nada:
                                 si la OLT se niega, lanzan ErrorOLT.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod


class ErrorDriver(Exception):
    """Algo salió mal al hablar con la OLT. `reintentable` dice si vale la pena probar otra vez."""

    reintentable = False


class ErrorConexion(ErrorDriver):
    """No se pudo conectar, se cortó la sesión o la OLT no respondió a tiempo."""

    reintentable = True


class ErrorOLT(ErrorDriver):
    """La OLT contestó, pero se negó (número ocupado, serie repetida, perfil que no existe...)."""

    def __init__(self, mensaje: str, respuesta: str = ""):
        super().__init__(mensaje)
        self.respuesta = respuesta  # el texto crudo de la consola, para la auditoría


class SinCapacidad(ErrorDriver):
    """Se le pidió al driver algo que su marca no puede hacer."""


POSICION = re.compile(r"^(\d+)/(\d+)/(\d+)/(\d+)$")
PUERTO = re.compile(r"^(\d+)/(\d+)/(\d+)$")


def partir_posicion(posicion: str) -> tuple[str, int]:
    """"0/5/3/5" → ("0/5/3", 5)."""
    m = POSICION.match(posicion)
    if not m:
        raise ErrorDriver(f"posición no válida: {posicion!r} (se escribe marco/ranura/puerto/ont, ej. 0/5/3/5)")
    return "/".join(m.groups()[:3]), int(m.group(4))


def validar_puerto(puerto: str) -> str:
    if not PUERTO.match(puerto):
        raise ErrorDriver(f"puerto no válido: {puerto!r} (se escribe marco/ranura/puerto, ej. 0/5/3)")
    return puerto


class Driver(ABC):
    """La clase madre de todos los drivers. Se usa con `with`:

        with DriverMarcaA("127.0.0.1", 2201) as olt:
            onts = olt.listar_ont("0/5/3")
    """

    marca: str = "?"
    # Lo que esta marca sabe hacer, para que el resto del gestor no tenga que adivinar.
    # Ejemplos: "autofind" (lista de ONT sin configurar), "netconf", "tv", "potencias".
    capacidades: set[str] = set()

    def __init__(self, host: str, puerto: int = 22, usuario: str = "gestor", clave: str = "gestor123",
                 tiempo_espera: float = 15.0):
        self.host, self.puerto = host, puerto
        self.usuario, self.clave = usuario, clave
        self.tiempo_espera = tiempo_espera
        self.firmware: str | None = None  # lo averigua conectar()

    def __enter__(self):
        self.conectar()
        return self

    def __exit__(self, *exc):
        self.cerrar()

    def tiene(self, capacidad: str) -> bool:
        return capacidad in self.capacidades

    def perfil_de(self, plan: str) -> str:
        """El perfil de esta marca para un plan del gestor (planes/*.yaml)."""
        from .. import planes

        try:
            return planes.perfil_para(plan, self.marca)
        except planes.PlanDesconocido as e:
            raise ErrorDriver(str(e).strip('"')) from None

    # --------------------------------------------------------- la interfaz
    @abstractmethod
    def conectar(self) -> None: ...

    @abstractmethod
    def cerrar(self) -> None: ...

    @abstractmethod
    def listar_ont(self, puerto: str) -> list[dict]: ...

    @abstractmethod
    def listar_sin_configurar(self) -> list[dict]: ...

    @abstractmethod
    def autorizar(self, puerto: str, numero: int, serie: str, plan: str, descripcion: str = "") -> None: ...

    @abstractmethod
    def aplicar_plan(self, posicion: str, plan: str) -> None: ...

    @abstractmethod
    def cambiar_descripcion(self, posicion: str, descripcion: str) -> None: ...

    @abstractmethod
    def leer_potencias(self, puerto: str) -> list[dict]: ...

    @abstractmethod
    def borrar(self, posicion: str) -> None: ...

    @abstractmethod
    def leer_configuracion(self) -> dict: ...
