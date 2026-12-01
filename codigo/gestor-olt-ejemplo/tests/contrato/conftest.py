"""Lo que necesita la batería de contrato: tres OLT simuladas y un driver para cada una.

Por omisión levanta las OLT dentro del mismo proceso, en puertos libres:
    A-5.2   marca A, firmware A-5.2 (Las Acacias)
    A-5.3   marca A, firmware A-5.3 (la misma OLT con el firmware que mueve una columna)
    B-21.4  marca B (OLT-NORTE-3)

Si existen las variables OLT_A52, OLT_A53 y OLT_B (host:puerto_ssh:puerto_rest),
usa esas OLT en lugar de levantarlas (así las usa soluciones/cap16/bateria_completa.py,
que las arranca en procesos aparte, capítulo 16).

Opciones:
    --driver-b soluciones.cap06.marca_b    prueba otro driver para la marca B
    --driver-a soluciones.cap16.driver_a_viejo   prueba otro driver para la marca A
"""
from __future__ import annotations

import importlib
import os
import socket
from contextlib import ExitStack

import httpx
import pytest

from olt_simulada.servidor import OLTEnHilo, esperar_rest

CASOS = {
    "A-5.2": dict(marca="A", nombre="OLT-NORTE-1", entorno="OLT_A52", puerto="0/5/3", conocida="0/5/3/5",
                  serie_conocida="EJMP0002D214", plan_conocido="hogar-500-voz", total_puerto=26, libre=9,
                  ocupado=6, nueva="EJMP0003A001", otra_nueva="EJMP0003A002", total_olt=200,
                  sin_configurar=("0/5/3", "EJMP0003A0F1")),
    "B-21.4": dict(marca="B", nombre="OLT-NORTE-3", entorno="OLT_B", puerto="1/1/3", conocida="1/1/3/5",
                   serie_conocida="EJMP0003C01D", plan_conocido="hogar-500-voz", total_puerto=5, libre=6,
                   ocupado=1, nueva="EJMP0003B001", otra_nueva="EJMP0003B002", total_olt=41,
                   sin_configurar=("1/1/2", "EJMP0003B0F1")),
}
CASOS["A-5.3"] = dict(CASOS["A-5.2"], entorno="OLT_A53")


def _libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def olts():
    """firmware → (host, puerto_ssh, puerto_rest)."""
    with ExitStack() as pila:
        direcciones = {}
        for firmware, caso in CASOS.items():
            if os.environ.get(caso["entorno"]):
                host, ssh, rest = os.environ[caso["entorno"]].split(":")
                esperar_rest(host, int(rest), 60)
                direcciones[firmware] = (host, int(ssh), int(rest))
            else:
                olt = pila.enter_context(OLTEnHilo(caso["marca"], caso["nombre"], firmware,
                                                   ssh=_libre(), rest=_libre(), max_sesiones=10))
                direcciones[firmware] = ("127.0.0.1", olt.ssh, olt.rest)
        yield direcciones


@pytest.fixture(params=list(CASOS), ids=list(CASOS))
def caso(request, olts):
    firmware = request.param
    host, ssh, rest = olts[firmware]
    httpx.post(f"http://{host}:{rest}/control/reiniciar", timeout=10).raise_for_status()
    return dict(CASOS[firmware], firmware=firmware, host=host, ssh=ssh, rest=rest)


@pytest.fixture
def driver(caso, request):
    if caso["marca"] == "A":
        clase = importlib.import_module(request.config.getoption("--driver-a")).DriverMarcaA
    else:
        clase = importlib.import_module(request.config.getoption("--driver-b")).DriverMarcaB
    d = clase(caso["host"], caso["ssh"], tiempo_espera=10)
    d.conectar()
    yield d
    d.cerrar()
