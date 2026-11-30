"""La API REST de la OLT simulada y el control de los laboratorios.

API (pide usuario y clave con HTTP Basic: gestor / gestor123):
    GET    /api/onts?puerto=0/5/3      las ONT (de un puerto o de toda la OLT)
    GET    /api/onts/{posicion}        una ONT: 0/5/3/5 (marca A) o 1/1/3/5 (marca B; también 1/1/3:5)
    POST   /api/onts                   autoriza: {"puerto": "0/5/3", "numero": 9, "serie": ..., "perfil": ..., "descripcion": ...}
    PATCH  /api/onts/{posicion}        cambia perfil o descripción
    DELETE /api/onts/{posicion}        borra
    GET    /api/sin-configurar         la lista de autofind

Control (sin clave; es para los laboratorios, una OLT real no lo tiene):
    GET  /control/estado
    POST /control/conectar-ont      {"puerto": "0/5/3", "serie": "EJMP0003A001"}
    POST /control/apagar-ont        {"posicion": "0/5/3/5"}
    POST /control/encender-ont      {"posicion": "0/5/3/5"}
    POST /control/cortar-conexiones {"tras_cambios": null | 1 | 2 ...}
    POST /control/firmware          {"version": "A-5.3"}
    POST /control/latencia          {"segundos": 0.2}
    POST /control/reiniciar
"""
from __future__ import annotations

import re
import secrets

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from . import CLAVE, USUARIO
from .estado import OLT, ErrorOLT

POSICION = re.compile(r"^(\d+)/(\d+)/(\d+)[/:](\d+)$")
PUERTO = re.compile(r"^(\d+)/(\d+)/(\d+)$")
ESTADO_HTTP = {"sin-ont": 404, "ont-existe": 409, "serie-existe": 409, "sesiones": 503}


class NuevaONT(BaseModel):
    puerto: str
    numero: int
    serie: str
    perfil: str
    descripcion: str = ""


class CambioONT(BaseModel):
    perfil: str | None = None
    descripcion: str | None = None


class Conectar(BaseModel):
    puerto: str
    serie: str


class Posicion(BaseModel):
    posicion: str


class Corte(BaseModel):
    tras_cambios: int | None = None


class Firmware(BaseModel):
    version: str


class Latencia(BaseModel):
    segundos: float


def _posicion(texto: str) -> tuple[int, int, int, int]:
    m = POSICION.match(texto)
    if not m:
        raise HTTPException(422, {"error": "posicion", "mensaje": f"posición no válida: {texto} (ej. 0/5/3/5)"})
    return tuple(int(x) for x in m.groups())


def _puerto(texto: str) -> tuple[int, int, int]:
    m = PUERTO.match(texto)
    if not m:
        raise HTTPException(422, {"error": "puerto", "mensaje": f"puerto no válido: {texto} (ej. 0/5/3)"})
    return tuple(int(x) for x in m.groups())


def _como_dict(o) -> dict:
    return {"posicion": f"{o.marco}/{o.ranura}/{o.puerto}/{o.numero}",
            "puerto": f"{o.marco}/{o.ranura}/{o.puerto}", "numero": o.numero,
            "serie": o.serie, "perfil": o.perfil, "descripcion": o.descripcion,
            "estado": "en-linea" if o.en_linea else "fuera-de-linea",
            "rx_dbm": o.rx_dbm if o.en_linea else None}


def crear_app(olt: OLT) -> FastAPI:
    # Los endpoints son «async def» a propósito: así corren en el mismo bucle que la consola,
    # SNMP y NETCONF, y nadie toca el estado de la OLT desde otro hilo.
    app = FastAPI(title=f"{olt.nombre} (OLT simulada marca {olt.marca})")
    seguridad = HTTPBasic()

    def autenticar(cred: HTTPBasicCredentials = Depends(seguridad)) -> None:
        ok = secrets.compare_digest(cred.username, USUARIO) and secrets.compare_digest(cred.password, CLAVE)
        if not ok:
            raise HTTPException(401, "usuario o clave incorrectos", headers={"WWW-Authenticate": "Basic"})

    def fallar(e: ErrorOLT):
        raise HTTPException(ESTADO_HTTP.get(e.codigo, 422), {"error": e.codigo, "mensaje": e.mensaje})

    # ------------------------------------------------------------------ API
    @app.get("/api/onts", dependencies=[Depends(autenticar)])
    async def listar(puerto: str | None = None):
        try:
            onts = olt.onts_del_puerto(_puerto(puerto)) if puerto else sorted(olt.onts.values(), key=lambda o: o.posicion)
        except ErrorOLT as e:
            fallar(e)
        return [_como_dict(o) for o in onts]

    @app.get("/api/onts/{posicion:path}", dependencies=[Depends(autenticar)])
    async def una(posicion: str):
        try:
            return _como_dict(olt.buscar_ont(_posicion(posicion)))
        except ErrorOLT as e:
            fallar(e)

    @app.post("/api/onts", status_code=201, dependencies=[Depends(autenticar)])
    async def autorizar(datos: NuevaONT):
        try:
            o = olt.agregar_ont((*_puerto(datos.puerto), datos.numero), datos.serie, datos.perfil, datos.descripcion)
        except ErrorOLT as e:
            fallar(e)
        return _como_dict(o)

    @app.patch("/api/onts/{posicion:path}", dependencies=[Depends(autenticar)])
    async def cambiar(posicion: str, datos: CambioONT):
        try:
            return _como_dict(olt.modificar_ont(_posicion(posicion), datos.perfil, datos.descripcion))
        except ErrorOLT as e:
            fallar(e)

    @app.delete("/api/onts/{posicion:path}", status_code=204, dependencies=[Depends(autenticar)])
    async def borrar(posicion: str):
        try:
            olt.borrar_ont(_posicion(posicion))
        except ErrorOLT as e:
            fallar(e)
        return Response(status_code=204)

    @app.get("/api/sin-configurar", dependencies=[Depends(autenticar)])
    async def sin_configurar():
        return [{"puerto": f"{s.marco}/{s.ranura}/{s.puerto}", "serie": s.serie} for s in olt.sin_configurar]

    # -------------------------------------------------------------- control
    @app.get("/control/estado")
    async def estado():
        return {"nombre": olt.nombre, "marca": olt.marca, "firmware": olt.firmware,
                "sesiones": len(olt.sesiones), "max_sesiones": olt.max_sesiones,
                "onts": len(olt.onts), "sin_configurar": len(olt.sin_configurar),
                "latencia": olt.latencia, "cortar_tras_cambios": olt.cortar_tras_cambios}

    @app.post("/control/conectar-ont")
    async def conectar(datos: Conectar):
        try:
            return {"resultado": olt.conectar_ont(_puerto(datos.puerto), datos.serie)}
        except ErrorOLT as e:
            fallar(e)

    @app.post("/control/apagar-ont")
    async def apagar(datos: Posicion):
        try:
            olt.apagar_ont(_posicion(datos.posicion))
        except ErrorOLT as e:
            fallar(e)
        return {"resultado": f"ONT {datos.posicion} apagada (fuera de línea)"}

    @app.post("/control/encender-ont")
    async def encender(datos: Posicion):
        try:
            olt.encender_ont(_posicion(datos.posicion))
        except ErrorOLT as e:
            fallar(e)
        return {"resultado": f"ONT {datos.posicion} encendida (en línea)"}

    @app.post("/control/cortar-conexiones")
    async def cortar(datos: Corte):
        if datos.tras_cambios:
            olt.cortar_tras_cambios = datos.tras_cambios
            return {"resultado": f"se cortarán las conexiones después de {datos.tras_cambios} cambio(s)"}
        return {"resultado": f"{olt.cortar_conexiones()} sesión(es) cortada(s)"}

    @app.post("/control/firmware")
    async def firmware(datos: Firmware):
        if not datos.version.startswith(olt.marca + "-"):
            raise HTTPException(422, {"error": "firmware", "mensaje": f"la marca {olt.marca} usa versiones {olt.marca}-x.y"})
        antes, olt.firmware = olt.firmware, datos.version
        olt.version += 1
        return {"resultado": f"firmware {antes} -> {datos.version}"}

    @app.post("/control/latencia")
    async def latencia(datos: Latencia):
        olt.latencia = max(0.0, datos.segundos)
        return {"resultado": f"latencia por comando: {olt.latencia} s"}

    @app.post("/control/reiniciar")
    async def reiniciar():
        olt.reiniciar()
        if getattr(olt, "netconf", None):
            olt.netconf.candidato = None
            olt.netconf.dueno_bloqueo = None
        return {"resultado": "datos de fábrica del curso cargados"}

    return app
