"""Prueba de la solución del capítulo 12 sin levantar uvicorn (usa el cliente de pruebas de FastAPI).

Con la OLT-NORTE-1 levantada, desde gestor-olt-ejemplo:

    python soluciones/cap12/probar_api.py

Manda la misma alta dos veces con la misma clave, después con la misma clave y
otro contenido, después sin clave; corre el trabajador y consulta el seguimiento.
Usa una base temporal (no toca gestor.db).
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
BASE = Path(tempfile.gettempdir()) / "gestor-cap12.db"
os.environ["GESTOR_DB"] = str(BASE)

from fastapi.testclient import TestClient  # noqa: E402

from gestor import configurar_registros, modelo, trabajador  # noqa: E402
from soluciones.cap12.api import app  # noqa: E402

ALTA = {"orden": "OS-90002", "tipo": "alta", "serie": "EJMP0003A0F1", "olt": "OLT-NORTE-1",
        "puerto": "0/5/3", "plan": "hogar-500", "descripcion": "Casa 240"}


def main() -> None:
    configurar_registros()
    httpx.post("http://127.0.0.1:8081/control/reiniciar", timeout=10).raise_for_status()
    for extra in ("", "-wal", "-shm"):
        Path(f"{BASE}{extra}").unlink(missing_ok=True)
    con = modelo.conectar()
    modelo.inicializar(con)

    api = TestClient(app)
    clave = {"Idempotency-Key": "clave-de-prueba-1"}
    r1 = api.post("/ordenes", json=ALTA, headers=clave)
    print("1) primera vez:              ", r1.status_code, r1.json())
    r2 = api.post("/ordenes", json=ALTA, headers=clave)
    print("2) misma clave, mismo cuerpo:", r2.status_code, r2.json(), "| repetida:", r2.headers.get("Idempotent-Replayed"))
    r3 = api.post("/ordenes", json={**ALTA, "plan": "hogar-200"}, headers=clave)
    print("3) misma clave, otro cuerpo: ", r3.status_code, r3.json())
    r4 = api.post("/ordenes", json=ALTA)
    print("4) sin clave:                ", r4.status_code, r4.json()["detail"])
    trabajos = api.get("/trabajos").json()
    print(f"   trabajos en la cola: {len(trabajos)} (uno solo, aunque la orden llegó dos veces)")

    print("\n5) el trabajador procesa la cola:")
    trabajador.ejecutar(con)
    seguimiento = r1.json()["seguimiento"]
    t = api.get(f"/trabajos/{seguimiento}").json()
    print(f"   GET /trabajos/{seguimiento} -> estado {t['estado']}: {t['resultado']}")
    print(f"   GET /ordenes/OS-90002 -> {api.get('/ordenes/OS-90002').json()['estado']}")
    con.close()


if __name__ == "__main__":
    main()
