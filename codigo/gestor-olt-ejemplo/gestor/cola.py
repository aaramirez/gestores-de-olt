"""La cola de trabajos en SQLite (capítulos 02 y 10).

Estados de un trabajo:

    pendiente ──tomar──▶ en_proceso ──completar──▶ hecho
        ▲                    │
        └── fallar (reintentable y quedan intentos; espera creciente)
                             │
                             └── fallar (no reintentable o sin intentos) ──▶ muerto

- Espera creciente: después del intento n se espera ESPERA_BASE * 2^(n-1) segundos
  (2, 4, 8, 16... con la base por omisión). Variable GESTOR_ESPERA_BASE.
- Una OLT, una fila: no se toma un trabajo de una OLT que ya tiene otro en_proceso.
- Clave: si se encola dos veces con la misma clave, se devuelve el trabajo que ya estaba.

Celery, RQ o Dramatiq hacen esto con Redis o RabbitMQ; aquí cabe en una tabla.
"""
from __future__ import annotations

import json
import os
import random
import sqlite3
import time

from . import registro
from .modelo import transaccion

log = registro("cola")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS trabajo (
    id          INTEGER PRIMARY KEY,
    tipo        TEXT NOT NULL,               -- alta | cambio_plan | baja
    olt         TEXT NOT NULL,               -- para el bloqueo «una OLT, una fila»
    datos       TEXT NOT NULL,               -- JSON con lo que necesita la tarea
    clave       TEXT UNIQUE,                 -- clave de idempotencia (puede ser NULL)
    estado      TEXT NOT NULL DEFAULT 'pendiente',
    intentos    INTEGER NOT NULL DEFAULT 0,
    max_intentos INTEGER NOT NULL DEFAULT 5,
    proximo_intento REAL NOT NULL,
    ultimo_error TEXT,
    resultado   TEXT,
    creado      REAL NOT NULL,
    actualizado REAL NOT NULL
);
"""

MAX_INTENTOS = 5


def espera_base() -> float:
    return float(os.environ.get("GESTOR_ESPERA_BASE", "2"))


def preparar(con: sqlite3.Connection) -> None:
    con.executescript(ESQUEMA)


def encolar(con, tipo: str, olt: str, datos: dict, clave: str | None = None,
            max_intentos: int = MAX_INTENTOS) -> int:
    preparar(con)
    ahora = time.time()
    with transaccion(con):
        if clave:
            fila = con.execute("SELECT id FROM trabajo WHERE clave = ?", (clave,)).fetchone()
            if fila:
                log.info("trabajo %d ya estaba en la cola con la clave %s: no se duplica", fila["id"], clave)
                return fila["id"]
        trabajo_id = con.execute(
            "INSERT INTO trabajo (tipo, olt, datos, clave, max_intentos, proximo_intento, creado, actualizado)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (tipo, olt, json.dumps(datos, ensure_ascii=False), clave, max_intentos, ahora, ahora, ahora)).lastrowid
    log.info("trabajo %d encolado: %s en %s", trabajo_id, tipo, olt)
    return trabajo_id


def tomar(con) -> sqlite3.Row | None:
    """Toma el trabajo pendiente más viejo cuya hora llegó y cuya OLT está libre."""
    preparar(con)
    with transaccion(con):
        fila = con.execute(
            "SELECT * FROM trabajo WHERE estado = 'pendiente' AND proximo_intento <= ? "
            "AND olt NOT IN (SELECT olt FROM trabajo WHERE estado = 'en_proceso') "
            "ORDER BY id LIMIT 1", (time.time(),)).fetchone()
        if fila is None:
            return None
        con.execute("UPDATE trabajo SET estado = 'en_proceso', intentos = intentos + 1, actualizado = ? "
                    "WHERE id = ?", (time.time(), fila["id"]))
    fila = obtener(con, fila["id"])
    log.info("trabajo %d tomado (intento %d de %d)", fila["id"], fila["intentos"], fila["max_intentos"])
    return fila


def completar(con, trabajo_id: int, resultado: str = "") -> None:
    con.execute("UPDATE trabajo SET estado = 'hecho', resultado = ?, ultimo_error = NULL, actualizado = ? "
                "WHERE id = ?", (resultado, time.time(), trabajo_id))
    log.info("trabajo %d hecho: %s", trabajo_id, resultado)


def fallar(con, trabajo_id: int, error: str, reintentable: bool) -> str:
    """Anota la falla. Devuelve el nuevo estado: pendiente (se reintenta) o muerto."""
    t = obtener(con, trabajo_id)
    if reintentable and t["intentos"] < t["max_intentos"]:
        espera = espera_base() * 2 ** (t["intentos"] - 1)
        espera *= random.uniform(0.9, 1.1)  # un poco de azar para que no reintenten todos a la vez
        con.execute("UPDATE trabajo SET estado = 'pendiente', ultimo_error = ?, proximo_intento = ?, "
                    "actualizado = ? WHERE id = ?", (error, time.time() + espera, time.time(), trabajo_id))
        log.warning("trabajo %d falló (%s); se reintenta en %.1f s", trabajo_id, error, espera)
        return "pendiente"
    con.execute("UPDATE trabajo SET estado = 'muerto', ultimo_error = ?, actualizado = ? WHERE id = ?",
                (error, time.time(), trabajo_id))
    motivo = "no tiene sentido reintentar" if not reintentable else "se acabaron los intentos"
    log.error("trabajo %d MUERTO (%s): %s", trabajo_id, motivo, error)
    return "muerto"


def obtener(con, trabajo_id: int) -> sqlite3.Row | None:
    preparar(con)
    return con.execute("SELECT * FROM trabajo WHERE id = ?", (trabajo_id,)).fetchone()


def listar(con, estado: str | None = None) -> list[sqlite3.Row]:
    preparar(con)
    if estado:
        return con.execute("SELECT * FROM trabajo WHERE estado = ? ORDER BY id", (estado,)).fetchall()
    return con.execute("SELECT * FROM trabajo ORDER BY id").fetchall()


def quedan(con) -> bool:
    """¿Hay trabajos que algún día se van a procesar (pendientes o en proceso)?"""
    preparar(con)
    return con.execute("SELECT count(*) FROM trabajo WHERE estado IN ('pendiente', 'en_proceso')").fetchone()[0] > 0


def recuperar_colgados(con, segundos: float = 300) -> int:
    """Si un trabajador murió con un trabajo en_proceso, ese trabajo vuelve a pendiente."""
    preparar(con)
    n = con.execute("UPDATE trabajo SET estado = 'pendiente', actualizado = ? "
                    "WHERE estado = 'en_proceso' AND actualizado < ?",
                    (time.time(), time.time() - segundos)).rowcount
    if n:
        log.warning("%d trabajo(s) colgado(s) vuelven a la cola", n)
    return n


def reanimar(con, trabajo_id: int) -> None:
    """Devuelve un trabajo muerto a la cola (después de que una persona revisó el problema)."""
    con.execute("UPDATE trabajo SET estado = 'pendiente', intentos = 0, proximo_intento = ?, actualizado = ? "
                "WHERE id = ? AND estado = 'muerto'", (time.time(), time.time(), trabajo_id))
