"""La API del gestor (FastAPI). Se levanta con:

    uvicorn gestor.api:app --port 8000

y se explora en http://127.0.0.1:8000/docs. Por ahora solo LEE:

    GET /salud                    ¿está vivo y cuántos trabajos hay en cada estado?
    GET /olts                     las OLT del inventario
    GET /olts/{nombre}/onts       las ONT de una OLT, con deseado y observado
    GET /onts/{serie}             una ONT y su historia
    GET /ordenes/{codigo}         una orden y su trabajo
    GET /trabajos?estado=muerto   los trabajos de la cola
    GET /trabajos/{id}            un trabajo: el «número de seguimiento»

El recurso POST /ordenes (aceptar una alta, encolarla y devolver un número de
seguimiento, con clave de idempotencia) es la práctica del capítulo 12; la
solución está en soluciones/cap12/api.py.

La base es gestor.db (o la variable GESTOR_DB). Esta API no tiene usuarios ni
roles: eso es el capítulo 15.
"""
from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException

from . import cola, modelo

app = FastAPI(title="Gestor de OLT (ejemplo del curso)", version="1.0")


def _con():
    con = modelo.conectar()
    cola.preparar(con)
    return con


def _trabajo(fila) -> dict:
    datos = dict(fila)
    datos["datos"] = json.loads(datos["datos"])
    return datos


@app.get("/salud")
def salud():
    con = _con()
    estados = {f["estado"]: f["n"] for f in con.execute("SELECT estado, count(*) AS n FROM trabajo GROUP BY estado")}
    return {"ok": True, "olts": con.execute("SELECT count(*) FROM olt").fetchone()[0], "trabajos": estados}


@app.get("/olts")
def olts():
    return [dict(f) for f in modelo.listar_olts(_con())]


@app.get("/olts/{nombre}/onts")
def onts_de_olt(nombre: str, puerto: str | None = None):
    con = _con()
    try:
        olt = modelo.buscar_olt(con, nombre)
    except KeyError as e:
        raise HTTPException(404, str(e)) from None
    onts = [dict(o) for o in modelo.onts_de(con, olt["id"])]
    return [o for o in onts if puerto is None or o["puerto"] == puerto]


@app.get("/onts/{serie}")
def ont(serie: str):
    con = _con()
    fila = modelo.buscar_ont_por_serie(con, serie)
    if fila is None:
        raise HTTPException(404, f"la ONT {serie} no está en el inventario")
    historia = [dict(h) for h in con.execute("SELECT * FROM historial WHERE ont_id = ? ORDER BY id", (fila["id"],))]
    servicios = [dict(s) for s in con.execute("SELECT tipo, vlan FROM servicio WHERE ont_id = ?", (fila["id"],))]
    return {**dict(fila), "servicios": servicios, "historia": historia}


@app.get("/ordenes/{codigo}")
def orden(codigo: str):
    con = _con()
    fila = con.execute("SELECT * FROM orden WHERE codigo = ?", (codigo,)).fetchone()
    if fila is None:
        raise HTTPException(404, f"la orden {codigo} no existe")
    trabajo = cola.obtener(con, fila["trabajo_id"]) if fila["trabajo_id"] else None
    return {**dict(fila), "trabajo": _trabajo(trabajo) if trabajo else None}


@app.get("/trabajos")
def trabajos(estado: str | None = None):
    return [_trabajo(t) for t in cola.listar(_con(), estado)]


@app.get("/trabajos/{trabajo_id}")
def trabajo(trabajo_id: int):
    fila = cola.obtener(_con(), trabajo_id)
    if fila is None:
        raise HTTPException(404, f"el trabajo {trabajo_id} no existe")
    return _trabajo(fila)
