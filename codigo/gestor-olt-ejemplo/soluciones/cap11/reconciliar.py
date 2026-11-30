"""Solución del capítulo 11: comparar inventario y OLT sin confundir formatos con diferencias.

Con las dos OLT levantadas, desde gestor-olt-ejemplo:

    python soluciones/cap11/reconciliar.py

Qué hace:
  1. vuelve las OLT a fábrica y crea un inventario nuevo (base temporal);
  2. hace tres cambios «a mano» en la consola de la OLT-NORTE-1, como un técnico:
     cambia el plan de Carmen (0/5/3/5), borra la ONT 0/5/3/7 y autoriza una ONT
     que el inventario no conoce (0/5/3/17);
  3. compara con la versión ingenua (gestor/reconciliacion.py) y con estas
     funciones normalizar_*, para las dos marcas.

Qué observar: la versión ingenua informa más de 200 diferencias en la marca A
(la serie viene en hexadecimal) y 41 en la marca B (perfiles en mayúsculas y «_»
en los nombres). Normalizando quedan solo las 3 de verdad en la marca A y 0 en la B.

Para usarlas en el gestor (python -m gestor reconciliar), copia las tres funciones
normalizar_* encima de las de gestor/reconciliacion.py.
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gestor import modelo, reconciliacion  # noqa: E402
from gestor.drivers.marca_a import DriverMarcaA  # noqa: E402
from soluciones.cap06.marca_b import DriverMarcaB  # noqa: E402

HEX = re.compile(r"^[0-9A-F]{16}$")


def normalizar_serie(valor: str, marca: str) -> str:
    """La marca A escribe EJMP0001A2B3 como 454A4D500001A2B3 (los 4 primeros caracteres en hex)."""
    valor = (valor or "").strip().upper()
    if HEX.match(valor):
        valor = bytes.fromhex(valor[:8]).decode("ascii") + valor[8:]
    return valor


def normalizar_perfil(valor: str, marca: str) -> str:
    """La marca B escribe los perfiles en mayúsculas en su configuración."""
    return (valor or "").strip().lower()


def normalizar_descripcion(valor: str, marca: str) -> str:
    """La marca B no admite espacios en el nombre: «Casa 306» llega como Casa_306."""
    valor = (valor or "").strip()
    if marca == "B":
        valor = valor.replace("_", " ")
    return " ".join(valor.split())


BUENOS = {"serie": normalizar_serie, "perfil": normalizar_perfil, "descripcion": normalizar_descripcion}


def fabrica(olt):
    clase = DriverMarcaA if olt["marca"] == "A" else DriverMarcaB
    return clase(olt["host"], olt["puerto_ssh"])


def main() -> None:
    for rest in (8081, 8082):
        httpx.post(f"http://127.0.0.1:{rest}/control/reiniciar", timeout=10).raise_for_status()
    base = Path(tempfile.gettempdir()) / "gestor-cap11.db"
    for extra in ("", "-wal", "-shm"):
        Path(f"{base}{extra}").unlink(missing_ok=True)
    con = modelo.conectar(str(base))
    modelo.inicializar(con)

    print("Cambios a mano en la consola de OLT-NORTE-1 (como un técnico):")
    with DriverMarcaA("127.0.0.1", 2201) as olt:
        olt.aplicar_plan("0/5/3/5", "hogar-200")
        olt.borrar("0/5/3/7")
        olt.autorizar("0/5/3", 17, "EJMP0003A0AA", "hogar-500", "Instalada a mano")
    print("  plan de 0/5/3/5 a hogar-200, borrada 0/5/3/7, autorizada 0/5/3/17\n")

    original = dict(reconciliacion.NORMALIZADORES)
    for nombre_olt in ("OLT-NORTE-1", "OLT-NORTE-3"):
        for etiqueta, normalizadores in (("ingenua", original), ("normalizando", BUENOS)):
            reconciliacion.NORMALIZADORES.clear()
            reconciliacion.NORMALIZADORES.update(normalizadores)
            diferencias = reconciliacion.reconciliar(con, nombre_olt, fabrica=fabrica)
            print(f"{nombre_olt}, comparación {etiqueta}: {len(diferencias)} diferencia(s) "
                  f"{reconciliacion.resumen(diferencias)}")
            if etiqueta == "normalizando":
                for d in diferencias:
                    campos = "; ".join(f"{c}: inventario={i!r} olt={o!r}" for c, (i, o) in d.campos.items())
                    print(f"     {d.tipo:<13} {d.posicion:<9} {campos}")
    reconciliacion.NORMALIZADORES.clear()
    reconciliacion.NORMALIZADORES.update(original)
    con.close()


if __name__ == "__main__":
    main()
