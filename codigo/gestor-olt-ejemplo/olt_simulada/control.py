"""Control de la OLT simulada para los laboratorios y las prácticas.

    python -m olt_simulada.control --olt 8081 estado
    python -m olt_simulada.control --olt 8081 conectar-ont 0/5/3 EJMP0003A001
    python -m olt_simulada.control --olt 8081 apagar-ont 0/5/3/5
    python -m olt_simulada.control --olt 8081 encender-ont 0/5/3/5
    python -m olt_simulada.control --olt 8081 cortar-conexiones
    python -m olt_simulada.control --olt 8081 cortar-conexiones --tras-cambios 1
    python -m olt_simulada.control --olt 8081 firmware A-5.3
    python -m olt_simulada.control --olt 8081 latencia 0.3
    python -m olt_simulada.control --olt 8081 reiniciar

--olt es el puerto REST de la OLT (8081 para OLT-NORTE-1, 8082 para OLT-NORTE-3)
o host:puerto si la OLT está en otra máquina o en Docker.
"""
from __future__ import annotations

import argparse
import json
import sys

import httpx


def url_de(olt: str) -> str:
    return f"http://127.0.0.1:{olt}" if olt.isdigit() else f"http://{olt}"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m olt_simulada.control")
    p.add_argument("--olt", required=True, help="puerto REST de la OLT (8081) o host:puerto")
    sub = p.add_subparsers(dest="accion", required=True)
    sub.add_parser("estado")
    c = sub.add_parser("conectar-ont", help="enchufa una ONT en un puerto (aparece sin configurar)")
    c.add_argument("puerto")
    c.add_argument("serie")
    for nombre in ("apagar-ont", "encender-ont"):
        s = sub.add_parser(nombre)
        s.add_argument("posicion", help="0/5/3/5 (marca A) o 1/1/3/5 (marca B)")
    c = sub.add_parser("cortar-conexiones", help="corta las sesiones abiertas (ya o tras N cambios)")
    c.add_argument("--tras-cambios", type=int, default=None)
    f = sub.add_parser("firmware")
    f.add_argument("version")
    l = sub.add_parser("latencia")
    l.add_argument("segundos", type=float)
    sub.add_parser("reiniciar", help="vuelve a los datos de fábrica del curso")
    a = p.parse_args(argv)

    base = url_de(a.olt)
    rutas = {
        "estado": ("GET", "/control/estado", None),
        "conectar-ont": ("POST", "/control/conectar-ont", lambda: {"puerto": a.puerto, "serie": a.serie}),
        "apagar-ont": ("POST", "/control/apagar-ont", lambda: {"posicion": a.posicion}),
        "encender-ont": ("POST", "/control/encender-ont", lambda: {"posicion": a.posicion}),
        "cortar-conexiones": ("POST", "/control/cortar-conexiones", lambda: {"tras_cambios": a.tras_cambios}),
        "firmware": ("POST", "/control/firmware", lambda: {"version": a.version}),
        "latencia": ("POST", "/control/latencia", lambda: {"segundos": a.segundos}),
        "reiniciar": ("POST", "/control/reiniciar", lambda: {}),
    }
    metodo, ruta, cuerpo = rutas[a.accion]
    try:
        r = httpx.request(metodo, base + ruta, json=cuerpo() if cuerpo else None, timeout=10)
    except httpx.HTTPError as e:
        print(f"No se pudo hablar con la OLT en {base}: {e}", file=sys.stderr)
        return 2
    datos = r.json()
    if r.status_code >= 400:
        print(f"Error {r.status_code}: {json.dumps(datos.get('detail', datos), ensure_ascii=False)}", file=sys.stderr)
        return 1
    print(datos.get("resultado") if isinstance(datos, dict) and "resultado" in datos
          else json.dumps(datos, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
