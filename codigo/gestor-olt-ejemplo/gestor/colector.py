"""El colector (capítulo 14): lee las potencias de muchas OLT sin saturarlas.

    python -m gestor colectar                         todas las OLT del inventario
    python -m gestor colectar --grupo flota --olts 10 --concurrencia 5

La analogía del inspector: no puede estar en todos los pisos a la vez. Aquí:
  - todas las OLT se leen a la vez (asyncio);
  - pero en cada OLT hay como mucho SESIONES_POR_OLT sesiones abiertas (un semáforo
    por OLT), porque la CPU de la tarjeta de control es poca y la OLT acepta pocas
    sesiones (la simulada, 5 por omisión; --max-sesiones en la flota);
  - cada lectura es «un puerto»: abrir sesión, display ont optical-info ... all, cerrar.

Los drivers de consola son síncronos (paramiko), así que cada lectura corre en un
hilo; asyncio reparte el trabajo y los semáforos ponen el límite.
"""
from __future__ import annotations

import asyncio
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from . import modelo, registro
from .drivers import ErrorDriver, crear_driver

log = registro("colector")

SESIONES_POR_OLT = 4  # el límite que se respeta si no se pide otro con --concurrencia


@dataclass
class Resultado:
    segundos: float = 0.0
    lecturas: int = 0
    potencias: int = 0
    errores: Counter = field(default_factory=Counter)
    por_olt: dict = field(default_factory=dict)


async def colectar(olts: list, puertos: dict[str, list[str]], concurrencia: int = SESIONES_POR_OLT,
                   fabrica=crear_driver, guardar=None) -> Resultado:
    """Lee las potencias de todos los puertos de todas las OLT.

    olts: filas del inventario. puertos: nombre de OLT → lista de puertos.
    concurrencia: sesiones a la vez POR OLT. guardar(olt, potencias): opcional.
    """
    resultado = Resultado()
    bucle = asyncio.get_running_loop()
    hilos = ThreadPoolExecutor(max_workers=max(1, len(olts) * concurrencia))
    semaforos = {o["nombre"]: asyncio.Semaphore(concurrencia) for o in olts}

    def leer_puerto(olt, puerto: str) -> list[dict]:
        with fabrica(olt) as driver:  # una sesión por lectura
            return driver.leer_potencias(puerto)

    async def una_lectura(olt, puerto: str) -> None:
        async with semaforos[olt["nombre"]]:  # nunca más de `concurrencia` sesiones en esta OLT
            try:
                potencias = await bucle.run_in_executor(hilos, leer_puerto, olt, puerto)
            except (ErrorDriver, NotImplementedError) as e:
                resultado.errores[f"{type(e).__name__}: {str(e)[:70]}"] += 1
                resultado.por_olt.setdefault(olt["nombre"], Counter())["errores"] += 1
                return
        resultado.lecturas += 1
        resultado.potencias += len(potencias)
        resultado.por_olt.setdefault(olt["nombre"], Counter())["lecturas"] += 1
        if guardar:
            guardar(olt["nombre"], potencias)

    inicio = time.perf_counter()
    try:
        await asyncio.gather(*(una_lectura(o, p) for o in olts for p in puertos[o["nombre"]]))
    finally:
        hilos.shutdown(wait=False)
    resultado.segundos = time.perf_counter() - inicio
    return resultado


def colectar_inventario(con, olts: int | None = None, grupo: str | None = None,
                        concurrencia: int = SESIONES_POR_OLT) -> Resultado:
    filas = modelo.listar_olts(con, grupo)[:olts] if olts else modelo.listar_olts(con, grupo)
    puertos = {o["nombre"]: modelo.puertos_de(con, o["id"]) for o in filas}
    log.info("leyendo %d puertos de %d OLT, %d sesión(es) por OLT",
             sum(len(p) for p in puertos.values()), len(filas), concurrencia)

    filas_medicion: list[tuple] = []

    def guardar(olt: str, potencias: list[dict]) -> None:
        ahora = time.time()
        filas_medicion.extend((olt, p["posicion"], p["rx_dbm"], p["tx_dbm"], ahora) for p in potencias)

    resultado = asyncio.run(colectar(filas, puertos, concurrencia, guardar=guardar))
    # Se guarda todo junto al final: una transacción en lugar de una por puerto.
    with modelo.transaccion(con):
        con.executemany("INSERT INTO medicion (olt, posicion, rx_dbm, tx_dbm, cuando) VALUES (?, ?, ?, ?, ?)",
                        filas_medicion)
    return resultado
