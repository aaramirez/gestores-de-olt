"""Lo que «tiene» una OLT simulada, sin importar por qué puerta se le pregunte.

La consola, SNMP, NETCONF y REST leen y escriben este mismo estado. Así, una ONT
que se autoriza por NETCONF aparece en la consola, y una ONT que se apaga desde
el control manda un trap por SNMP.

Una posición es una tupla (marco, ranura, puerto, numero). Cómo se escribe en
texto depende de la marca: la marca A escribe 0/5/3 y el número aparte; la
marca B escribe 1/1/3:5.
"""
from __future__ import annotations

import random
import re
import time
from dataclasses import dataclass, field

# Los perfiles que ya existen en la OLT (los crea el instalador; el gestor los usa).
PERFILES = ["hogar-200", "hogar-500", "hogar-500-voz", "hogar-1000", "hogar-1000-voz"]

SERIE_VALIDA = re.compile(r"^EJMP[0-9A-F]{8}$")
NUMERO_MAXIMO = 128  # ONT por puerto GPON


class ErrorOLT(Exception):
    """La OLT rechaza una operación. Cada consola lo escribe a su manera."""

    def __init__(self, codigo: str, mensaje: str):
        super().__init__(mensaje)
        self.codigo = codigo  # ont-existe, serie-existe, sin-ont, perfil, ...
        self.mensaje = mensaje


@dataclass
class ONT:
    marco: int
    ranura: int
    puerto: int
    numero: int
    serie: str
    perfil: str
    descripcion: str = ""
    en_linea: bool = True
    rx_dbm: float = -21.0  # lo que recibe la ONT (bajada)
    tx_dbm: float = 2.0  # lo que emite la ONT (subida)
    olt_rx_dbm: float = -23.0  # lo que le llega a la OLT desde esta ONT

    @property
    def posicion(self) -> tuple[int, int, int, int]:
        return (self.marco, self.ranura, self.puerto, self.numero)

    @property
    def puerto_pon(self) -> tuple[int, int, int]:
        return (self.marco, self.ranura, self.puerto)


@dataclass
class SinConfigurar:
    """Una ONT conectada a la fibra que la OLT ve pero que nadie autorizó (autofind)."""

    marco: int
    ranura: int
    puerto: int
    serie: str
    desde: float = field(default_factory=time.time)


class OLT:
    """El estado de una OLT simulada."""

    def __init__(self, marca: str, nombre: str, firmware: str,
                 max_sesiones: int = 5, latencia: float = 0.05):
        self.marca = marca.upper()
        self.nombre = nombre
        self.firmware = firmware
        self.max_sesiones = max_sesiones
        self.latencia = latencia
        self.arranque = time.time()
        self.perfiles = list(PERFILES)
        self.puertos: list[tuple[int, int, int]] = []
        self.onts: dict[tuple[int, int, int, int], ONT] = {}
        self.sin_configurar: list[SinConfigurar] = []
        self.version = 0  # sube con cada cambio (SNMP y NETCONF lo usan como caché)
        # Sesiones abiertas (consola y NETCONF). Cada una deja una función para cortarla.
        self.sesiones: dict[int, object] = {}
        self._siguiente_sesion = 1
        # Para los laboratorios: cortar todas las sesiones después de N cambios.
        self.cortar_tras_cambios: int | None = None
        # Funciones que se llaman con (evento, datos) cuando pasa algo (los traps).
        self.observadores: list = []
        self.cargar_datos_iniciales()

    # ------------------------------------------------------------------ datos
    def cargar_datos_iniciales(self) -> None:
        from . import acacias  # importación tardía para evitar un ciclo

        self.puertos, onts, sin_configurar = acacias.datos_para(self.marca, self.nombre)
        self.onts = {o.posicion: o for o in onts}
        self.sin_configurar = sin_configurar
        self.version += 1

    def reiniciar(self) -> None:
        """Vuelve a los datos de fábrica del curso (lo usan las pruebas)."""
        self.cortar_tras_cambios = None
        self.cargar_datos_iniciales()

    # --------------------------------------------------------------- consultas
    def onts_del_puerto(self, puerto: tuple[int, int, int]) -> list[ONT]:
        self.validar_puerto(puerto)
        return sorted((o for o in self.onts.values() if o.puerto_pon == puerto),
                      key=lambda o: o.numero)

    def buscar_ont(self, posicion: tuple[int, int, int, int]) -> ONT:
        ont = self.onts.get(posicion)
        if ont is None:
            raise ErrorOLT("sin-ont", "the ONT does not exist")
        return ont

    def validar_puerto(self, puerto: tuple[int, int, int]) -> None:
        if puerto not in self.puertos:
            raise ErrorOLT("puerto", "the port does not exist")

    # ---------------------------------------------------------------- cambios
    def agregar_ont(self, posicion, serie: str, perfil: str, descripcion: str = "") -> ONT:
        marco, ranura, puerto, numero = posicion
        self.validar_puerto((marco, ranura, puerto))
        serie = serie.upper()
        if not SERIE_VALIDA.match(serie):
            raise ErrorOLT("serie", "the serial number is not valid")
        if not 1 <= numero <= NUMERO_MAXIMO:
            raise ErrorOLT("numero", f"the ONT ID must be between 1 and {NUMERO_MAXIMO}")
        if perfil not in self.perfiles:
            raise ErrorOLT("perfil", f"the profile {perfil} does not exist")
        if posicion in self.onts:
            raise ErrorOLT("ont-existe", "the ONT ID already exists")
        for otra in self.onts.values():
            if otra.serie == serie:
                raise ErrorOLT("serie-existe", "the serial number already exists")
        # Si la ONT estaba esperando en la lista de autofind de ese puerto, ya está
        # conectada a la fibra: queda en línea. Si no, se autoriza «por adelantado»
        # y queda fuera de línea hasta que alguien la conecte.
        conectada = None
        for s in self.sin_configurar:
            if s.serie == serie:
                conectada = s
        rng = random.Random(serie)
        rx = round(rng.uniform(-22.8, -19.6), 2)
        ont = ONT(marco, ranura, puerto, numero, serie, perfil, descripcion,
                  en_linea=bool(conectada and (conectada.marco, conectada.ranura, conectada.puerto) == (marco, ranura, puerto)),
                  rx_dbm=rx, tx_dbm=round(rng.uniform(1.8, 2.4), 2), olt_rx_dbm=round(rx - 1.6, 2))
        if conectada:
            self.sin_configurar.remove(conectada)
        self.onts[posicion] = ont
        self._cambio()
        return ont

    def modificar_ont(self, posicion, perfil: str | None = None, descripcion: str | None = None) -> ONT:
        ont = self.buscar_ont(posicion)
        if perfil is not None:
            if perfil not in self.perfiles:
                raise ErrorOLT("perfil", f"the profile {perfil} does not exist")
            ont.perfil = perfil
        if descripcion is not None:
            ont.descripcion = descripcion
        self._cambio()
        return ont

    def borrar_ont(self, posicion) -> ONT:
        ont = self.buscar_ont(posicion)
        del self.onts[posicion]
        # La ONT sigue enchufada a la fibra: vuelve a aparecer sin configurar.
        if ont.en_linea:
            self.sin_configurar.append(SinConfigurar(ont.marco, ont.ranura, ont.puerto, ont.serie))
        self._cambio()
        return ont

    def _cambio(self) -> None:
        """Cuenta un cambio de configuración (para el corte de los laboratorios)."""
        self.version += 1
        if self.cortar_tras_cambios is not None:
            self.cortar_tras_cambios -= 1

    def toca_cortar(self) -> bool:
        """¿Hay que cortar las conexiones ahora? (después de aplicar el cambio)."""
        if self.cortar_tras_cambios is not None and self.cortar_tras_cambios <= 0:
            self.cortar_tras_cambios = None
            return True
        return False

    # ---------------------------------------------- eventos físicos (control)
    def conectar_ont(self, puerto: tuple[int, int, int], serie: str) -> str:
        """Alguien enchufa una ONT en un puerto. Devuelve qué pasó."""
        self.validar_puerto(puerto)
        serie = serie.upper()
        if not SERIE_VALIDA.match(serie):
            raise ErrorOLT("serie", "the serial number is not valid")
        for ont in self.onts.values():
            if ont.serie == serie:
                if ont.puerto_pon == puerto:
                    ont.en_linea = True
                    self.version += 1
                    self.avisar("ont-en-linea", ont=ont)
                    return "autorizada: queda en línea"
                # Está autorizada en otro puerto: aquí aparece como sin configurar.
                break
        if any(s.serie == serie for s in self.sin_configurar):
            return "ya estaba en la lista de ONT sin configurar"
        nueva = SinConfigurar(*puerto, serie)
        self.sin_configurar.append(nueva)
        self.version += 1
        self.avisar("ont-sin-configurar", sin_configurar=nueva)
        return "aparece sin configurar (autofind)"

    def apagar_ont(self, posicion) -> None:
        ont = self.buscar_ont(posicion)
        ont.en_linea = False
        self.version += 1
        self.avisar("ont-caida", ont=ont)

    def encender_ont(self, posicion) -> None:
        ont = self.buscar_ont(posicion)
        ont.en_linea = True
        self.version += 1
        self.avisar("ont-en-linea", ont=ont)

    # -------------------------------------------------------------- sesiones
    def abrir_sesion(self, cortar) -> int:
        """Registra una sesión. `cortar` es una función que la cierra a la fuerza."""
        if len(self.sesiones) >= self.max_sesiones:
            raise ErrorOLT("sesiones", f"too many sessions (max {self.max_sesiones})")
        numero = self._siguiente_sesion
        self._siguiente_sesion += 1
        self.sesiones[numero] = cortar
        return numero

    def cerrar_sesion(self, numero: int) -> None:
        self.sesiones.pop(numero, None)

    def cortar_conexiones(self) -> int:
        """Corta todas las sesiones abiertas, como un corte de la red de gestión."""
        cortes = list(self.sesiones.values())
        self.sesiones.clear()
        for cortar in cortes:
            try:
                cortar()
            except Exception:  # la sesión ya se estaba cerrando
                pass
        return len(cortes)

    def demora(self) -> float:
        """Cuánto tarda en responder: la CPU de la tarjeta de control es poca."""
        return self.latencia * (1 + 0.5 * max(len(self.sesiones) - 1, 0))

    # -------------------------------------------------------------- eventos
    def avisar(self, evento: str, **datos) -> None:
        for observador in list(self.observadores):
            try:
                observador(evento, datos)
            except Exception as e:  # un observador roto no debe tumbar la OLT
                print(f"[{self.nombre}] error al avisar {evento}: {e}", flush=True)
