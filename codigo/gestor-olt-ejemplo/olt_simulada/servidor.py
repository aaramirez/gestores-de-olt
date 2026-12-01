"""Levanta todas las puertas de una OLT simulada en un mismo bucle de asyncio."""
from __future__ import annotations

import asyncio
import threading
import time

import asyncssh
import httpx
import uvicorn

from .estado import OLT
from .netconf import levantar_netconf
from .rest import crear_app
from .snmp import levantar_snmp
from .ssh import levantar_consola


async def levantar(olt: OLT, host: str = "127.0.0.1", ssh: int = 0, snmp: int = 0,
                   netconf: int = 0, rest: int = 0, traps: tuple[str, int] | None = None,
                   avisar: bool = True) -> list:
    """Abre las puertas pedidas (un puerto 0 la deja cerrada). Devuelve lo que hay que cerrar."""
    clave_host = asyncssh.generate_private_key("ssh-ed25519")
    abiertos = []
    if ssh:
        abiertos.append(await levantar_consola(olt, host, ssh, clave_host))
    if netconf:
        abiertos.append(await levantar_netconf(olt, host, netconf, clave_host))
    if snmp:
        await levantar_snmp(olt, host, snmp, traps)
    if rest:
        servidor = uvicorn.Server(uvicorn.Config(crear_app(olt), host=host, port=rest,
                                                 log_level="warning", lifespan="off"))
        abiertos.append(servidor)
        asyncio.get_running_loop().create_task(servidor.serve())
        while not servidor.started:
            await asyncio.sleep(0.02)
    if avisar:
        puertas = [f"consola SSH {host}:{ssh}" if ssh else None,
                   f"SNMP udp/{snmp}" if snmp else None,
                   f"NETCONF {netconf}" if netconf else None,
                   f"REST http://{host}:{rest}" if rest else None]
        print(f"[{olt.nombre}] marca {olt.marca}, firmware {olt.firmware}, "
              f"{len(olt.onts)} ONT y {len(olt.sin_configurar)} sin configurar. "
              + ", ".join(p for p in puertas if p)
              + (f". Traps a {traps[0]}:{traps[1]}" if traps else ""), flush=True)
    return abiertos


class OLTEnHilo:
    """Una OLT simulada corriendo en un hilo aparte (para pruebas y soluciones).

        with OLTEnHilo("A", "OLT-NORTE-1", "A-5.2", ssh=2201, rest=8081) as olt:
            ...  # olt.olt es el estado; olt.ssh y olt.rest son los puertos
    """

    def __init__(self, marca: str, nombre: str, firmware: str, host: str = "127.0.0.1",
                 ssh: int = 0, snmp: int = 0, netconf: int = 0, rest: int = 0,
                 traps=None, max_sesiones: int = 5, latencia: float = 0.0):
        self.olt = OLT(marca, nombre, firmware, max_sesiones=max_sesiones, latencia=latencia)
        self.host, self.ssh, self.snmp, self.netconf, self.rest = host, ssh, snmp, netconf, rest
        self.traps = traps
        self._bucle: asyncio.AbstractEventLoop | None = None
        self._listo = threading.Event()
        self._error: BaseException | None = None

    def __enter__(self):
        self._hilo = threading.Thread(target=self._correr, daemon=True)
        self._hilo.start()
        if not self._listo.wait(15):
            raise RuntimeError("la OLT simulada no arrancó a tiempo")
        if self._error:
            raise self._error
        return self

    def _correr(self) -> None:
        self._bucle = asyncio.new_event_loop()
        asyncio.set_event_loop(self._bucle)
        try:
            self._abiertos = self._bucle.run_until_complete(
                levantar(self.olt, self.host, self.ssh, self.snmp, self.netconf, self.rest,
                         self.traps, avisar=False))
        except BaseException as e:  # noqa: BLE001 - se informa al hilo principal
            self._error = e
            self._listo.set()
            return
        self._listo.set()
        self._bucle.run_forever()

    def en_bucle(self, funcion, *args):
        """Corre `funcion(*args)` dentro del bucle de la OLT y devuelve su resultado."""
        listo = threading.Event()
        caja = {}

        def correr():
            try:
                caja["r"] = funcion(*args)
            except BaseException as e:  # noqa: BLE001
                caja["e"] = e
            listo.set()

        self._bucle.call_soon_threadsafe(correr)
        listo.wait(10)
        if "e" in caja:
            raise caja["e"]
        return caja.get("r")

    def __exit__(self, *exc):
        async def cerrar():
            for a in self._abiertos:
                if isinstance(a, uvicorn.Server):
                    a.should_exit = True
                else:
                    a.close()
            await asyncio.sleep(0.2)

        if self._bucle and self._bucle.is_running():
            asyncio.run_coroutine_threadsafe(cerrar(), self._bucle).result(5)
            self._bucle.call_soon_threadsafe(self._bucle.stop)
            self._hilo.join(5)


def esperar_rest(host: str, puerto: int, segundos: float = 15) -> None:
    """Espera a que una OLT (por ejemplo, en otro proceso) conteste en su REST."""
    fin = time.time() + segundos
    while True:
        try:
            httpx.get(f"http://{host}:{puerto}/control/estado", timeout=1)
            return
        except httpx.HTTPError:
            if time.time() > fin:
                raise
            time.sleep(0.3)
