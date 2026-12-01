"""El inventario del gestor en SQLite: OLT, tarjeta, puerto, ONT, plantilla y servicio.

La idea central del capítulo 07: para cada dato que importa hay DOS columnas.
  - *_deseado:  lo que el gestor quiere que haya (lo escriben las órdenes);
  - *_observado: lo que la OLT dijo la última vez que se le preguntó.
Comparar las dos es la base del descubrimiento, la reconciliación y las alarmas.

La base se llama gestor.db (o lo que diga la variable GESTOR_DB).
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager

from . import planes, registro

log = registro("inventario")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS olt (
    id            INTEGER PRIMARY KEY,
    nombre        TEXT UNIQUE NOT NULL,       -- OLT-NORTE-1
    marca         TEXT NOT NULL,              -- A o B
    central       TEXT NOT NULL,
    grupo         TEXT NOT NULL DEFAULT 'lab',-- lab (las del curso) o flota (capítulo 14)
    host          TEXT NOT NULL,
    puerto_ssh    INTEGER NOT NULL,
    puerto_snmp   INTEGER,
    puerto_netconf INTEGER,
    puerto_rest   INTEGER,
    firmware_observado TEXT
);
CREATE TABLE IF NOT EXISTS tarjeta (
    id      INTEGER PRIMARY KEY,
    olt_id  INTEGER NOT NULL REFERENCES olt(id),
    marco   INTEGER NOT NULL,
    ranura  INTEGER NOT NULL,
    tipo    TEXT NOT NULL DEFAULT 'GPON-8',
    UNIQUE (olt_id, marco, ranura)
);
CREATE TABLE IF NOT EXISTS puerto (
    id          INTEGER PRIMARY KEY,
    tarjeta_id  INTEGER NOT NULL REFERENCES tarjeta(id),
    nombre      TEXT NOT NULL,                -- 0/5/3 (neutral: marco/ranura/puerto)
    numero      INTEGER NOT NULL,
    UNIQUE (tarjeta_id, numero)
);
CREATE TABLE IF NOT EXISTS plantilla (
    nombre    TEXT PRIMARY KEY,               -- hogar-500
    version   INTEGER NOT NULL,
    contenido TEXT NOT NULL                   -- el YAML como JSON
);
CREATE TABLE IF NOT EXISTS ont (
    id          INTEGER PRIMARY KEY,          -- identificador interno: no cambia nunca
    olt_id      INTEGER NOT NULL REFERENCES olt(id),
    puerto      TEXT NOT NULL,                -- 0/5/3
    numero      INTEGER NOT NULL,             -- 5  → posición 0/5/3/5
    serie       TEXT NOT NULL UNIQUE,
    estado_deseado     TEXT NOT NULL DEFAULT 'autorizada',  -- autorizada | borrada
    estado_observado   TEXT,                  -- en-linea | fuera-de-linea | ausente | NULL (no se sabe)
    plan_deseado       TEXT NOT NULL,
    plan_observado     TEXT,
    descripcion_deseada   TEXT NOT NULL DEFAULT '',
    descripcion_observada TEXT,
    rx_dbm      REAL,                         -- última potencia leída
    observado_en REAL,                        -- cuándo se miró la OLT por última vez
    UNIQUE (olt_id, puerto, numero)
);
CREATE TABLE IF NOT EXISTS servicio (
    id      INTEGER PRIMARY KEY,
    ont_id  INTEGER NOT NULL REFERENCES ont(id),
    tipo    TEXT NOT NULL,                    -- internet | voz | tv
    vlan    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS orden (
    codigo   TEXT PRIMARY KEY,                -- OS-77120
    tipo     TEXT NOT NULL,                   -- alta | cambio_plan | baja
    serie    TEXT NOT NULL,
    olt      TEXT,
    puerto   TEXT,
    plan     TEXT,
    descripcion TEXT NOT NULL DEFAULT '',
    estado   TEXT NOT NULL DEFAULT 'pendiente', -- pendiente | en_cola | hecha | fallida
    trabajo_id INTEGER,
    creada   REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS historial (
    id      INTEGER PRIMARY KEY,
    ont_id  INTEGER,
    campo   TEXT NOT NULL,
    antes   TEXT,
    despues TEXT,
    quien   TEXT NOT NULL,
    cuando  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS medicion (
    id       INTEGER PRIMARY KEY,
    olt      TEXT NOT NULL,
    posicion TEXT NOT NULL,
    rx_dbm   REAL,
    tx_dbm   REAL,
    cuando   REAL NOT NULL
);
"""


def ruta_base() -> str:
    return os.environ.get("GESTOR_DB", "gestor.db")


def conectar(ruta: str | None = None) -> sqlite3.Connection:
    """Abre la base. isolation_level=None: cada sentencia se confirma sola, salvo
    dentro de `transaccion()`, que bloquea la base mientras dura."""
    con = sqlite3.connect(ruta or ruta_base(), timeout=30, isolation_level=None,
                          check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    con.executescript(ESQUEMA)
    return con


@contextmanager
def transaccion(con: sqlite3.Connection):
    """BEGIN IMMEDIATE: nadie más escribe hasta el COMMIT (así no se reparte dos veces el mismo número)."""
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.execute("ROLLBACK")
        raise
    con.execute("COMMIT")


# --------------------------------------------------------------------- carga
def _host(nombre: str, por_omision: str = "127.0.0.1") -> str:
    """Si una OLT corre en otra máquina, su dirección va en una variable: OLT_NORTE_1_HOST=192.0.2.10."""
    return os.environ.get(nombre.replace("-", "_") + "_HOST", por_omision)


def inicializar(con: sqlite3.Connection, flota: int = 0) -> None:
    """Carga las dos OLT del curso, Las Acacias, los planes y tres órdenes de ejemplo.

    El inventario de arranque sale de la misma «planilla» con que se cargó la OLT
    simulada (olt_simulada/acacias.py): en un operador real vendría de migrar las
    planillas y de leer las OLT una primera vez.
    """
    from olt_simulada import acacias

    with transaccion(con):
        for plan in planes.todos().values():
            con.execute("INSERT OR REPLACE INTO plantilla VALUES (?, ?, ?)",
                        (plan["nombre"], plan["version"], json.dumps(plan, ensure_ascii=False)))
        lab = [("OLT-NORTE-1", "A", 2201, 1161, 8301, 8081),
               ("OLT-NORTE-3", "B", 2202, 1162, 8302, 8082)]
        for nombre, marca, ssh, snmp, netconf, rest in lab:
            if con.execute("SELECT 1 FROM olt WHERE nombre = ?", (nombre,)).fetchone():
                continue
            olt_id = con.execute(
                "INSERT INTO olt (nombre, marca, central, grupo, host, puerto_ssh, puerto_snmp, "
                "puerto_netconf, puerto_rest) VALUES (?, ?, 'NORTE', 'lab', ?, ?, ?, ?, ?)",
                (nombre, marca, _host(nombre), ssh, snmp, netconf, rest)).lastrowid
            puertos, onts, _ = acacias.datos_para(marca, nombre)
            _cargar_puertos(con, olt_id, puertos)
            for o in onts:
                _cargar_ont(con, olt_id, o)
        # Órdenes de instalación de las ONT que esperan en autofind (capítulo 08):
        # una coincide, otra se conectó en el puerto equivocado y la tercera no tiene orden.
        ordenes = [("OS-95001", "EJMP0003A0F1", "OLT-NORTE-1", "0/5/3", "hogar-500", "Casa 240"),
                   ("OS-95002", "EJMP0003A0F2", "OLT-NORTE-1", "0/5/2", "hogar-200", "Casa 150"),
                   ("OS-95003", "EJMP0003B0F1", "OLT-NORTE-3", "1/1/2", "hogar-500", "Norte 3 casa 213")]
        for codigo, serie, olt, puerto, plan, desc in ordenes:
            con.execute("INSERT OR IGNORE INTO orden (codigo, tipo, serie, olt, puerto, plan, descripcion, creada)"
                        " VALUES (?, 'alta', ?, ?, ?, ?, ?, ?)", (codigo, serie, olt, puerto, plan, desc, time.time()))
        if flota:
            from olt_simulada.flota import nombres_flota
            for i, nombre in enumerate(nombres_flota(flota)):
                if con.execute("SELECT 1 FROM olt WHERE nombre = ?", (nombre,)).fetchone():
                    continue
                olt_id = con.execute(
                    "INSERT INTO olt (nombre, marca, central, grupo, host, puerto_ssh) VALUES (?, 'A', ?, 'flota', ?, ?)",
                    (nombre, nombre.split("-")[1], _host("FLOTA", "127.0.0.1"), 2301 + i)).lastrowid
                _cargar_puertos(con, olt_id, [(0, 5, p) for p in range(8)])
    log.info("inventario listo: %d OLT, %d ONT, %d órdenes",
             con.execute("SELECT count(*) FROM olt").fetchone()[0],
             con.execute("SELECT count(*) FROM ont").fetchone()[0],
             con.execute("SELECT count(*) FROM orden").fetchone()[0])


def _cargar_puertos(con, olt_id: int, puertos) -> None:
    for marco, ranura in sorted({(m, r) for m, r, _ in puertos}):
        tarjeta_id = con.execute("INSERT INTO tarjeta (olt_id, marco, ranura) VALUES (?, ?, ?)",
                                 (olt_id, marco, ranura)).lastrowid
        for m, r, p in puertos:
            if (m, r) == (marco, ranura):
                con.execute("INSERT INTO puerto (tarjeta_id, nombre, numero) VALUES (?, ?, ?)",
                            (tarjeta_id, f"{m}/{r}/{p}", p))


def _cargar_ont(con, olt_id: int, o) -> None:
    ont_id = con.execute(
        "INSERT INTO ont (olt_id, puerto, numero, serie, plan_deseado, descripcion_deseada) VALUES (?, ?, ?, ?, ?, ?)",
        (olt_id, f"{o.marco}/{o.ranura}/{o.puerto}", o.numero, o.serie, o.perfil, o.descripcion)).lastrowid
    _crear_servicios(con, ont_id, o.perfil)


def _crear_servicios(con, ont_id: int, plan: str) -> None:
    con.execute("DELETE FROM servicio WHERE ont_id = ?", (ont_id,))
    for s in planes.leer(plan)["servicios"]:
        con.execute("INSERT INTO servicio (ont_id, tipo, vlan) VALUES (?, ?, ?)", (ont_id, s["tipo"], s["vlan"]))


# ------------------------------------------------------------------ consultas
def buscar_olt(con, nombre: str) -> sqlite3.Row:
    fila = con.execute("SELECT * FROM olt WHERE nombre = ?", (nombre,)).fetchone()
    if fila is None:
        raise KeyError(f"la OLT {nombre} no está en el inventario (¿corriste python -m gestor init?)")
    return fila


def listar_olts(con, grupo: str | None = None) -> list[sqlite3.Row]:
    if grupo:
        return con.execute("SELECT * FROM olt WHERE grupo = ? ORDER BY id", (grupo,)).fetchall()
    return con.execute("SELECT * FROM olt ORDER BY id").fetchall()


def puertos_de(con, olt_id: int) -> list[str]:
    return [f["nombre"] for f in con.execute(
        "SELECT p.nombre FROM puerto p JOIN tarjeta t ON t.id = p.tarjeta_id WHERE t.olt_id = ? ORDER BY p.nombre",
        (olt_id,))]


def onts_de(con, olt_id: int, solo_autorizadas: bool = True) -> list[sqlite3.Row]:
    filtro = "AND estado_deseado = 'autorizada'" if solo_autorizadas else ""
    return con.execute(f"SELECT * FROM ont WHERE olt_id = ? {filtro} ORDER BY puerto, numero", (olt_id,)).fetchall()


def buscar_ont_por_serie(con, serie: str) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM ont WHERE serie = ?", (serie,)).fetchone()


# -------------------------------------------------------------------- cambios
def numero_libre(con, olt_id: int, puerto: str) -> int:
    """El primer número de ONT libre del puerto según el inventario (llámala dentro de una transacción)."""
    usados = {f["numero"] for f in con.execute(
        "SELECT numero FROM ont WHERE olt_id = ? AND puerto = ?", (olt_id, puerto))}
    for n in range(1, 129):
        if n not in usados:
            return n
    raise RuntimeError(f"el puerto {puerto} no tiene números libres")


def reservar_ont(con, olt_id: int, puerto: str, serie: str, plan: str, descripcion: str, quien: str) -> sqlite3.Row:
    """Anota en el inventario la ONT deseada con un número libre. Si la serie ya estaba, la devuelve."""
    with transaccion(con):
        fila = buscar_ont_por_serie(con, serie)
        if fila is None:
            numero = numero_libre(con, olt_id, puerto)
            ont_id = con.execute(
                "INSERT INTO ont (olt_id, puerto, numero, serie, plan_deseado, descripcion_deseada) VALUES (?, ?, ?, ?, ?, ?)",
                (olt_id, puerto, numero, serie, plan, descripcion)).lastrowid
            _crear_servicios(con, ont_id, plan)
            anotar(con, ont_id, "alta", None, f"{puerto}/{numero} {serie} {plan}", quien)
            fila = con.execute("SELECT * FROM ont WHERE id = ?", (ont_id,)).fetchone()
    return fila


def cambiar_deseado(con, ont_id: int, quien: str, **campos) -> None:
    """Cambia columnas *_deseado(a) y deja la historia de cada cambio."""
    actual = con.execute("SELECT * FROM ont WHERE id = ?", (ont_id,)).fetchone()
    for campo, valor in campos.items():
        if actual[campo] != valor:
            con.execute(f"UPDATE ont SET {campo} = ? WHERE id = ?", (valor, ont_id))
            anotar(con, ont_id, campo, actual[campo], valor, quien)
            if campo == "plan_deseado":
                _crear_servicios(con, ont_id, valor)


def marcar_observado(con, ont_id: int, **campos) -> None:
    """Guarda lo que la OLT dijo (plan_observado, estado_observado, rx_dbm...)."""
    campos["observado_en"] = time.time()
    asignaciones = ", ".join(f"{c} = ?" for c in campos)
    con.execute(f"UPDATE ont SET {asignaciones} WHERE id = ?", (*campos.values(), ont_id))


def anotar(con, ont_id, campo: str, antes, despues, quien: str) -> None:
    con.execute("INSERT INTO historial (ont_id, campo, antes, despues, quien, cuando) VALUES (?, ?, ?, ?, ?, ?)",
                (ont_id, campo, None if antes is None else str(antes), None if despues is None else str(despues),
                 quien, time.time()))
