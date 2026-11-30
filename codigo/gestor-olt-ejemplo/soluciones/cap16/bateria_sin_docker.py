"""Solución del capítulo 16 para quien no tiene Docker: las tres OLT y la batería, en procesos.

    python soluciones/cap16/bateria_sin_docker.py

Hace lo mismo que el docker-compose.yml: levanta OLT-NORTE-1 con A-5.2, la misma
OLT con A-5.3 y OLT-NORTE-3 (marca B) como procesos aparte, apunta las pruebas a
ellas con las variables OLT_A52, OLT_A53 y OLT_B, y corre la batería completa
(python -m pytest tests -q) tres veces:

  1. con el esqueleto tal cual (el driver B está a medio hacer: sus pruebas fallan);
  2. con la solución del driver B (soluciones.cap06.marca_b): pasa todo;
  3. con un driver A que no sabe del firmware nuevo (soluciones.cap16.driver_a_viejo):
     así se ve qué pruebas dependen del firmware de la OLT simulada.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[2]
OLTS = [  # (variable, argumentos, puerto ssh, puerto rest)
    ("OLT_A52", ["--marca", "A", "--nombre", "OLT-NORTE-1", "--firmware", "A-5.2"], 2241, 8141),
    ("OLT_A53", ["--marca", "A", "--nombre", "OLT-NORTE-1", "--firmware", "A-5.3"], 2243, 8143),
    ("OLT_B", ["--marca", "B", "--nombre", "OLT-NORTE-3", "--firmware", "B-21.4"], 2242, 8142),
]


def main() -> int:
    procesos, entorno = [], dict(os.environ)
    try:
        for variable, argumentos, ssh, rest in OLTS:
            procesos.append(subprocess.Popen(
                [sys.executable, "-m", "olt_simulada", *argumentos, "--ssh", str(ssh), "--rest", str(rest),
                 "--latencia", "0", "--max-sesiones", "10"], cwd=RAIZ))
            entorno[variable] = f"127.0.0.1:{ssh}:{rest}"
        for _, _, _, rest in OLTS:
            for _ in range(120):
                try:
                    httpx.get(f"http://127.0.0.1:{rest}/control/estado", timeout=1)
                    break
                except httpx.HTTPError:
                    time.sleep(0.5)
        corridas = [
            ("1) el esqueleto tal cual", []),
            ("2) con la solución del driver B", ["--driver-b", "soluciones.cap06.marca_b"]),
            ("3) driver A que no conoce A-5.3", ["--driver-b", "soluciones.cap06.marca_b",
                                                 "--driver-a", "soluciones.cap16.driver_a_viejo"]),
        ]
        for titulo, extra in corridas:
            print(f"\n===== {titulo} =====", flush=True)
            r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-rf", "--tb=no", *extra],
                               cwd=RAIZ, env=entorno, capture_output=True, text=True)
            lineas = [l for l in r.stdout.splitlines() if l.startswith("FAILED") or " passed" in l or " failed" in l]
            print("\n".join(lineas), flush=True)
    finally:
        for p in procesos:
            p.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
