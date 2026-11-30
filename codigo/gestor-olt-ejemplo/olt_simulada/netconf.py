"""NETCONF como subsistema SSH (RFC 6241 y RFC 6242), en versión de curso.

Lo que hay:
- almacenes `running` (lo que la OLT está usando) y `candidate` (el borrador);
- operaciones get, get-config, edit-config (solo sobre candidate), commit,
  discard-changes, lock, unlock y close-session;
- el modelo del curso, espacio de nombres urn:ejemplo:gestores-de-olt:acceso
  (está en yang/ejemplo-acceso.yang): puertos PON con sus ONT (id, serie,
  perfil, descripcion). Inspirado en la idea de TR-385, pero propio y simple;
- validación contra el modelo: si un dato no cumple, la OLT responde rpc-error
  y el candidato queda como estaba.

Para simplificar se usa solo el marco de NETCONF 1.0 (cada mensaje termina en
]]>]]>). El filtro de get-config entiende lo básico: nombres de puerto y id de ONT.
"""
from __future__ import annotations

import asyncio
import copy
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import asyncssh

from .estado import OLT, SERIE_VALIDA, ErrorOLT

NC = "urn:ietf:params:xml:ns:netconf:base:1.0"
NS = "urn:ejemplo:gestores-de-olt:acceso"
FIN = "]]>]]>"
PUERTO = re.compile(r"^(\d+)/(\d+)/(\d+)$")

CAPACIDADES = [
    "urn:ietf:params:netconf:base:1.0",
    "urn:ietf:params:netconf:capability:candidate:1.0",
    f"{NS}?module=ejemplo-acceso&revision=2026-11-01",
]


class ErrorRPC(Exception):
    def __init__(self, etiqueta: str, mensaje: str, ruta: str = ""):
        super().__init__(mensaje)
        self.etiqueta, self.mensaje, self.ruta = etiqueta, mensaje, ruta


def _t(elemento, nombre: str) -> str | None:
    hijo = elemento.find(f"{{{NS}}}{nombre}")
    return None if hijo is None or hijo.text is None else hijo.text.strip()


def _local(etiqueta: str) -> str:
    return etiqueta.split("}", 1)[-1]


def _hijo(elemento, nombre: str):
    """Busca un hijo por su nombre local: algunos clientes mandan <config> sin espacio de nombres."""
    for hijo in elemento:
        if _local(hijo.tag) == nombre:
            return hijo
    return None


class Almacenes:
    """El running sale del estado de la OLT; el candidate es una copia que se edita."""

    def __init__(self, olt: OLT):
        self.olt = olt
        self.candidato: dict | None = None  # None = igual al running
        self.dueno_bloqueo: int | None = None

    def running(self) -> dict:
        return {o.posicion: {"serie": o.serie, "perfil": o.perfil, "descripcion": o.descripcion}
                for o in self.olt.onts.values()}

    def candidate(self) -> dict:
        return copy.deepcopy(self.candidato) if self.candidato is not None else self.running()

    # ------------------------------------------------------------- edit-config
    def editar(self, config, operacion_defecto: str) -> None:
        nuevo = self.candidate()
        for acceso in config.iter(f"{{{NS}}}acceso"):
            for pp in acceso.iter(f"{{{NS}}}puerto-pon"):
                nombre = _t(pp, "nombre")
                if not nombre:
                    raise ErrorRPC("data-missing", "puerto-pon needs <nombre> (e.g. 0/5/3)", "/acceso/puertos-pon/puerto-pon")
                m = PUERTO.match(nombre)
                if not m or tuple(int(x) for x in m.groups()) not in self.olt.puertos:
                    raise ErrorRPC("invalid-value", f"puerto-pon {nombre} does not exist", "/acceso/puertos-pon/puerto-pon/nombre")
                puerto = tuple(int(x) for x in m.groups())
                for ont in pp.findall(f"{{{NS}}}ont"):
                    self._editar_ont(nuevo, puerto, nombre, ont, operacion_defecto)
        self.candidato = nuevo

    def _editar_ont(self, nuevo: dict, puerto, nombre: str, ont, operacion_defecto: str) -> None:
        ruta = f"/acceso/puertos-pon/puerto-pon[nombre='{nombre}']/ont"
        operacion = ont.get(f"{{{NC}}}operation", operacion_defecto)
        texto_id = _t(ont, "id")
        if texto_id is None:
            raise ErrorRPC("data-missing", "ont needs <id>", ruta)
        if not texto_id.isdigit() or not 1 <= int(texto_id) <= 128:
            raise ErrorRPC("invalid-value", f"id {texto_id}: must be an integer between 1 and 128", ruta + "/id")
        clave = (*puerto, int(texto_id))
        ruta = f"{ruta}[id='{texto_id}']"
        if operacion in ("delete", "remove"):
            if clave not in nuevo:
                if operacion == "delete":
                    raise ErrorRPC("data-missing", f"ont {nombre}/{texto_id} does not exist", ruta)
                return
            del nuevo[clave]
            return
        if operacion == "create" and clave in nuevo:
            raise ErrorRPC("data-exists", f"ont {nombre}/{texto_id} already exists", ruta)
        base = {} if operacion in ("create", "replace") or clave not in nuevo else dict(nuevo[clave])
        for campo in ("serie", "perfil", "descripcion"):
            valor = _t(ont, campo)
            if valor is not None or ont.find(f"{{{NS}}}{campo}") is not None:
                base[campo] = valor or ""
        base.setdefault("descripcion", "")
        for campo in ("serie", "perfil"):
            if not base.get(campo):
                raise ErrorRPC("data-missing", f"ont needs <{campo}>", ruta)
        if not SERIE_VALIDA.match(base["serie"]):
            raise ErrorRPC("invalid-value", f"serie {base['serie']}: must match EJMP[0-9A-F]{{8}}", ruta + "/serie")
        if base["perfil"] not in self.olt.perfiles:
            raise ErrorRPC("invalid-value", f"perfil {base['perfil']}: not one of {', '.join(self.olt.perfiles)}", ruta + "/perfil")
        if len(base["descripcion"]) > 64:
            raise ErrorRPC("invalid-value", "descripcion: longer than 64 characters (model: length 0..64)", ruta + "/descripcion")
        nuevo[clave] = base

    # ------------------------------------------------------------------ commit
    def confirmar(self) -> None:
        if self.candidato is None:
            return
        series = {}
        for clave, datos in self.candidato.items():
            if datos["serie"] in series:
                otra = series[datos["serie"]]
                raise ErrorRPC("operation-failed", f"serie {datos['serie']} is used by two ONT ({otra} and {clave})")
            series[datos["serie"]] = clave
        actual = self.running()
        deseado = self.candidato
        try:
            # Primero lo que se borra o cambia de serie, después lo que cambia y al final lo nuevo.
            for clave in actual:
                if clave not in deseado or deseado[clave]["serie"] != actual[clave]["serie"]:
                    self.olt.borrar_ont(clave)
            for clave, datos in deseado.items():
                if clave in self.olt.onts:
                    if datos != actual[clave]:
                        self.olt.modificar_ont(clave, perfil=datos["perfil"], descripcion=datos["descripcion"])
                else:
                    self.olt.agregar_ont(clave, datos["serie"], datos["perfil"], datos["descripcion"])
        except ErrorOLT as e:
            raise ErrorRPC("operation-failed", f"commit failed: {e.mensaje}") from e
        self.candidato = None

    # ------------------------------------------------------------------- XML
    def xml_datos(self, datos: dict, filtro=None, con_estado: bool = False) -> str:
        puertos_pedidos, ids_pedidos = set(), set()
        if filtro is not None:
            for pp in filtro.iter(f"{{{NS}}}puerto-pon"):
                if _t(pp, "nombre"):
                    puertos_pedidos.add(_t(pp, "nombre"))
                for ont in pp.findall(f"{{{NS}}}ont"):
                    if _t(ont, "id"):
                        ids_pedidos.add(int(_t(ont, "id")))
        partes = [f'<acceso xmlns="{NS}"><puertos-pon>']
        for puerto in self.olt.puertos:
            nombre = "/".join(str(x) for x in puerto)
            if puertos_pedidos and nombre not in puertos_pedidos:
                continue
            partes.append(f"<puerto-pon><nombre>{nombre}</nombre>")
            for clave in sorted(k for k in datos if k[:3] == puerto):
                if ids_pedidos and clave[3] not in ids_pedidos:
                    continue
                d = datos[clave]
                partes.append(f"<ont><id>{clave[3]}</id><serie>{escape(d['serie'])}</serie>"
                              f"<perfil>{escape(d['perfil'])}</perfil>"
                              f"<descripcion>{escape(d['descripcion'])}</descripcion>")
                if con_estado and clave in self.olt.onts:
                    o = self.olt.onts[clave]
                    partes.append(f"<estado>{'en-linea' if o.en_linea else 'fuera-de-linea'}</estado>")
                    if o.en_linea:
                        partes.append(f"<rx-dbm>{o.rx_dbm:.2f}</rx-dbm>")
                partes.append("</ont>")
            partes.append("</puerto-pon>")
        partes.append("</puertos-pon></acceso>")
        return "".join(partes)


def _respuesta(rpc, cuerpo: str) -> str:
    atributos = "".join(f' {k}="{escape(v)}"' for k, v in rpc.attrib.items() if "}" not in k)
    return f'<?xml version="1.0" encoding="UTF-8"?><rpc-reply xmlns="{NC}"{atributos}>{cuerpo}</rpc-reply>'


def _error(e: ErrorRPC) -> str:
    ruta = f"<error-path>{escape(e.ruta)}</error-path>" if e.ruta else ""
    return (f"<rpc-error><error-type>application</error-type><error-tag>{e.etiqueta}</error-tag>"
            f"<error-severity>error</error-severity>{ruta}"
            f'<error-message xml:lang="en">{escape(e.mensaje)}</error-message></rpc-error>')


def atender(almacenes: Almacenes, sesion: int, texto: str) -> tuple[str, bool]:
    """Procesa un <rpc>. Devuelve (respuesta, cerrar_sesion)."""
    try:
        rpc = ET.fromstring(texto)
    except ET.ParseError as e:
        return _respuesta(ET.Element("rpc"), _error(ErrorRPC("malformed-message", str(e)))), False
    if len(rpc) == 0:
        return _respuesta(rpc, _error(ErrorRPC("missing-element", "empty rpc"))), False
    op = rpc[0]
    nombre = _local(op.tag)
    try:
        if nombre in ("get-config", "get"):
            fuente = "running"
            origen = _hijo(op, "source")
            if origen is not None and len(origen):
                fuente = _local(origen[0].tag)
            if fuente not in ("running", "candidate"):
                raise ErrorRPC("invalid-value", f"unknown datastore {fuente}")
            datos = almacenes.running() if fuente == "running" else almacenes.candidate()
            filtro = _hijo(op, "filter")
            return _respuesta(rpc, f"<data>{almacenes.xml_datos(datos, filtro, nombre == 'get')}</data>"), False
        if nombre == "edit-config":
            destino = _hijo(op, "target")
            destino = _local(destino[0].tag) if destino is not None and len(destino) else ""
            if destino != "candidate":
                raise ErrorRPC("operation-not-supported",
                               "this OLT only accepts edit-config on <candidate/>, then <commit/>")
            if almacenes.dueno_bloqueo not in (None, sesion):
                raise ErrorRPC("in-use", f"candidate is locked by session {almacenes.dueno_bloqueo}")
            defecto = _hijo(op, "default-operation")
            defecto = defecto.text.strip() if defecto is not None and defecto.text else "merge"
            config = _hijo(op, "config")
            if config is None:
                raise ErrorRPC("missing-element", "edit-config needs <config>")
            almacenes.editar(config, defecto)
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "commit":
            almacenes.confirmar()
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "discard-changes":
            almacenes.candidato = None
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "lock":
            if almacenes.dueno_bloqueo not in (None, sesion):
                raise ErrorRPC("lock-denied", f"locked by session {almacenes.dueno_bloqueo}")
            almacenes.dueno_bloqueo = sesion
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "unlock":
            if almacenes.dueno_bloqueo == sesion:
                almacenes.dueno_bloqueo = None
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "close-session":
            return _respuesta(rpc, "<ok/>"), True
        raise ErrorRPC("operation-not-supported", f"operation {nombre} is not supported")
    except ErrorRPC as e:
        return _respuesta(rpc, _error(e)), False


def _hola(sesion: int) -> str:
    capacidades = "".join(f"<capability>{escape(c)}</capability>" for c in CAPACIDADES)
    return (f'<?xml version="1.0" encoding="UTF-8"?><hello xmlns="{NC}"><capabilities>{capacidades}'
            f"</capabilities><session-id>{sesion}</session-id></hello>{FIN}")


def _crear_sesion(olt: OLT, almacenes: Almacenes):
    async def sesion(proceso: asyncssh.SSHServerProcess) -> None:
        if proceso.subsystem != "netconf":
            proceso.stdout.write("Este puerto solo habla NETCONF (subsistema netconf).\n")
            proceso.exit(1)
            return
        try:
            numero = olt.abrir_sesion(proceso.channel.get_connection().abort)
        except ErrorOLT:
            proceso.exit(1)
            return
        try:
            proceso.stdout.write(_hola(numero))
            buffer = ""
            saludado = False
            while True:
                trozo = await proceso.stdin.read(65536)
                if not trozo:
                    break
                buffer += trozo
                while FIN in buffer:
                    mensaje, buffer = buffer.split(FIN, 1)
                    if not saludado:  # el primer mensaje del cliente es su <hello>
                        saludado = True
                        continue
                    await asyncio.sleep(olt.demora())
                    respuesta, cerrar = atender(almacenes, numero, mensaje.strip())
                    proceso.stdout.write(respuesta + FIN)
                    if cerrar:
                        proceso.exit(0)
                        return
            proceso.exit(0)
        except (asyncssh.Error, ConnectionError, BrokenPipeError):
            pass
        finally:
            if almacenes.dueno_bloqueo == numero:
                almacenes.dueno_bloqueo = None
            olt.cerrar_sesion(numero)

    return sesion


async def levantar_netconf(olt: OLT, host: str, puerto: int, clave_host):
    from .ssh import _Autenticacion

    almacenes = Almacenes(olt)
    olt.netconf = almacenes  # para que el control pueda reiniciar el candidato
    return await asyncssh.create_server(
        _Autenticacion, host, puerto, server_host_keys=[clave_host],
        process_factory=_crear_sesion(olt, almacenes), encoding="utf-8",
        line_editor=False,
        gss_host=None,  # sin Kerberos/GSSAPI: en Windows demora cada conexión casi un segundo
    )
