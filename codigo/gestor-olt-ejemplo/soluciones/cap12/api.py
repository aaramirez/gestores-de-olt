"""Solución del capítulo 12: POST /ordenes con clave de idempotencia.

Se levanta en lugar de la API del esqueleto (incluye todo lo que ella tiene):

    uvicorn soluciones.cap12.api:app --port 8000

y se prueba, por ejemplo, con curl (en una sola línea):

    curl -i -X POST http://127.0.0.1:8000/ordenes -H "Content-Type: application/json"
         -H "Idempotency-Key: 6f1c2a" -d "{\"orden\": \"OS-90002\", \"tipo\": \"alta\",
         \"serie\": \"EJMP0003A0F1\", \"olt\": \"OLT-NORTE-1\", \"puerto\": \"0/5/3\",
         \"plan\": \"hogar-500\", \"descripcion\": \"Casa 240\"}"

Reglas:
  - Sin cabecera Idempotency-Key                  → 422 (la clave es obligatoria).
  - Clave nueva                                   → 202 Accepted con el número de seguimiento.
  - Misma clave y mismo contenido                 → 202 con el MISMO seguimiento (no se encola otra vez).
  - Misma clave con otro contenido                → 422 (la clave ya se usó para otra orden).
El seguimiento es el número de trabajo: GET /trabajos/{seguimiento} dice cómo va.
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Literal

from fastapi import Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from gestor import cola, modelo, planes
from gestor.api import _con, app  # la API del esqueleto: se le agrega un recurso

ESQUEMA = """
CREATE TABLE IF NOT EXISTS idempotencia (
    clave      TEXT PRIMARY KEY,
    huella     TEXT NOT NULL,      -- SHA-256 del contenido de la orden
    respuesta  TEXT NOT NULL,      -- lo que se contestó la primera vez
    creada     REAL NOT NULL
);
"""


class Orden(BaseModel):
    orden: str
    tipo: Literal["alta", "cambio_plan", "baja"] = "alta"
    serie: str
    olt: str | None = None
    puerto: str | None = None
    plan: str | None = None
    descripcion: str = ""


def _validar(con, o: Orden) -> str:
    """Errores que el negocio entiende, antes de encolar nada. Devuelve la OLT del trabajo."""
    if o.tipo == "alta":
        faltan = [c for c in ("olt", "puerto", "plan") if not getattr(o, c)]
        if faltan:
            raise HTTPException(422, f"para un alta faltan: {', '.join(faltan)}")
    if o.plan:
        try:
            planes.leer(o.plan)
        except planes.PlanDesconocido as e:
            raise HTTPException(422, str(e).strip('"')) from None
    if o.tipo == "alta":
        try:
            modelo.buscar_olt(con, o.olt)
        except KeyError:
            raise HTTPException(422, f"la OLT {o.olt} no existe en el inventario") from None
        return o.olt
    ont = modelo.buscar_ont_por_serie(con, o.serie)
    if ont is None:
        raise HTTPException(422, f"la ONT {o.serie} no está en el inventario")
    return con.execute("SELECT nombre FROM olt WHERE id = ?", (ont["olt_id"],)).fetchone()["nombre"]


@app.post("/ordenes", status_code=202)
def crear_orden(o: Orden, idempotency_key: str | None = Header(default=None)):
    if not idempotency_key:
        raise HTTPException(422, "falta la cabecera Idempotency-Key")
    con = _con()
    con.executescript(ESQUEMA)
    huella = hashlib.sha256(json.dumps(o.model_dump(), sort_keys=True).encode()).hexdigest()

    with modelo.transaccion(con):  # nadie más usa la clave mientras decidimos
        previa = con.execute("SELECT * FROM idempotencia WHERE clave = ?", (idempotency_key,)).fetchone()
        if previa is not None:
            if previa["huella"] != huella:
                raise HTTPException(422, f"la clave {idempotency_key} ya se usó con otra orden")
            return JSONResponse(json.loads(previa["respuesta"]), status_code=202,
                                headers={"Idempotent-Replayed": "true"})
        olt = _validar(con, o)
        if con.execute("SELECT 1 FROM orden WHERE codigo = ?", (o.orden,)).fetchone():
            raise HTTPException(422, f"la orden {o.orden} ya existe con otra clave")
        con.execute("INSERT INTO orden (codigo, tipo, serie, olt, puerto, plan, descripcion, estado, creada)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, 'en_cola', ?)",
                    (o.orden, o.tipo, o.serie, olt, o.puerto, o.plan, o.descripcion, time.time()))
        datos = {"orden": o.orden, "serie": o.serie, "olt": olt, "puerto": o.puerto, "plan": o.plan,
                 "descripcion": o.descripcion}
        ahora = time.time()
        trabajo = con.execute(
            "INSERT INTO trabajo (tipo, olt, datos, clave, max_intentos, proximo_intento, creado, actualizado)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (o.tipo, olt, json.dumps(datos, ensure_ascii=False), f"api:{idempotency_key}",
             cola.MAX_INTENTOS, ahora, ahora, ahora)).lastrowid
        con.execute("UPDATE orden SET trabajo_id = ? WHERE codigo = ?", (trabajo, o.orden))
        respuesta = {"seguimiento": trabajo, "orden": o.orden, "estado": "en_cola",
                     "consultar": f"/trabajos/{trabajo}"}
        con.execute("INSERT INTO idempotencia VALUES (?, ?, ?, ?)",
                    (idempotency_key, huella, json.dumps(respuesta), time.time()))
    return respuesta
