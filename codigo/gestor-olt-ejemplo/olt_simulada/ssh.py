"""El servidor SSH de la consola: usuario y clave, eco, prompt, paginación y confirmaciones.

Todo lo que hace difícil a un robot que escribe en la consola está aquí:
- la OLT hace eco de lo que se escribe (el robot lee su propio comando de vuelta);
- la respuesta se corta cada N líneas con «--More--» y espera una tecla;
- algunos comandos preguntan «(y/n)» antes de actuar;
- la OLT acepta pocas sesiones a la vez y responde más lento cuantas más tiene;
- en los laboratorios, la conexión se puede cortar justo después de un cambio.
"""
from __future__ import annotations

import asyncio

import asyncssh

from . import CLAVE, USUARIO
from .consola_a import ConsolaA
from .consola_b import ConsolaB
from .estado import OLT, ErrorOLT

MAS = "--More--"


class _Autenticacion(asyncssh.SSHServer):
    """Acepta solo el usuario y la clave de ejemplo del curso."""

    def begin_auth(self, username: str) -> bool:
        return True  # siempre pide clave

    def password_auth_supported(self) -> bool:
        return True

    def validate_password(self, username: str, password: str) -> bool:
        return username == USUARIO and password == CLAVE


class _Teclado:
    """Lee lo que escribe el cliente, de a un carácter, y le hace eco."""

    def __init__(self, proceso):
        self.proceso = proceso
        self._ignorar_lf = False

    async def tecla(self) -> str | None:
        while True:
            try:
                c = await self.proceso.stdin.read(1)
            except (asyncssh.TerminalSizeChanged, asyncssh.BreakReceived, asyncssh.SignalReceived):
                continue  # el cliente cambió el tamaño de la ventana: no es una tecla
            if not c:
                return None
            if c == "\n" and self._ignorar_lf:  # \r\n cuenta como una sola tecla
                self._ignorar_lf = False
                continue
            self._ignorar_lf = c == "\r"
            return c

    async def linea(self) -> str | None:
        texto = []
        while True:
            c = await self.tecla()
            if c is None:
                return None
            if c in "\r\n":
                self.proceso.stdout.write("\r\n")
                return "".join(texto)
            if c in "\x7f\x08":
                if texto:
                    texto.pop()
                    self.proceso.stdout.write("\b \b")
                continue
            if c == "\x03":  # Ctrl-C: borra la línea
                self.proceso.stdout.write("^C\r\n")
                return ""
            if c.isprintable():
                texto.append(c)
                self.proceso.stdout.write(c)


async def _escribir_paginado(proceso, teclado: _Teclado, consola, lineas: list[str]) -> bool:
    """Escribe las líneas cortando con --More--. Devuelve False si la sesión se cerró."""
    salida = proceso.stdout
    por_pagina = consola.lineas_por_pagina if consola.paginar else 10**9
    i = 0
    while i < len(lineas):
        bloque = lineas[i:i + por_pagina]
        salida.write("".join(linea + "\r\n" for linea in bloque))
        i += len(bloque)
        if i >= len(lineas):
            break
        salida.write(f"  {MAS} ")
        c = await teclado.tecla()
        salida.write("\r" + " " * 14 + "\r")  # borra el --More-- como hacen los equipos
        if c is None:
            return False
        if c in "qQ\x03":
            break
        if c in "\r\n":
            por_pagina_siguiente = 1
        else:
            por_pagina_siguiente = consola.lineas_por_pagina
        por_pagina = por_pagina_siguiente
    return True


def _crear_sesion(olt: OLT):
    Consola = ConsolaA if olt.marca == "A" else ConsolaB

    async def sesion(proceso: asyncssh.SSHServerProcess) -> None:
        conexion = proceso.channel.get_connection()
        try:
            numero = olt.abrir_sesion(conexion.abort)
        except ErrorOLT as e:
            proceso.stdout.write(f"Error: {e.mensaje}\r\n")
            proceso.exit(1)
            return
        consola = Consola(olt)
        teclado = _Teclado(proceso)
        try:
            if proceso.command:  # ssh gestor@... "display version": un solo comando
                consola.modo = "privilegiado" if olt.marca == "A" else "usuario"
                consola.paginar = False
                respuesta = consola.ejecutar(proceso.command)
                proceso.stdout.write("".join(l + "\r\n" for l in respuesta.lineas))
                proceso.exit(0)
                return
            proceso.stdout.write("".join(l + "\r\n" for l in consola.bienvenida()))
            while True:
                proceso.stdout.write(consola.prompt())
                linea = await teclado.linea()
                if linea is None:
                    break
                if not linea.strip():
                    continue
                await asyncio.sleep(olt.demora())
                respuesta = consola.ejecutar(linea)
                if olt.toca_cortar():  # el cambio se aplicó, pero la respuesta nunca llega
                    olt.cortar_conexiones()
                    return
                if not await _escribir_paginado(proceso, teclado, consola, respuesta.lineas):
                    break
                if respuesta.pregunta:
                    proceso.stdout.write(respuesta.pregunta)
                    contestacion = await teclado.linea()
                    if contestacion is None:
                        break
                    if contestacion.strip().lower() in ("y", "yes"):
                        lineas = respuesta.si_confirma()
                        if olt.toca_cortar():
                            olt.cortar_conexiones()
                            return
                        await _escribir_paginado(proceso, teclado, consola, lineas)
                    else:
                        proceso.stdout.write("  Cancelled.\r\n")
                if respuesta.salir:
                    break
            proceso.exit(0)
        except (asyncssh.Error, ConnectionError, BrokenPipeError):
            pass
        finally:
            olt.cerrar_sesion(numero)

    return sesion


async def levantar_consola(olt: OLT, host: str, puerto: int, clave_host) -> asyncssh.SSHAcceptor:
    """Abre el servidor SSH de la consola en host:puerto."""
    return await asyncssh.create_server(
        _Autenticacion, host, puerto,
        server_host_keys=[clave_host],
        process_factory=_crear_sesion(olt),
        line_editor=False,  # la consola maneja el eco y las teclas a mano
        gss_host=None,  # sin Kerberos/GSSAPI: en Windows demora cada conexión casi un segundo
        encoding="utf-8",
        keepalive_interval=0,
    )
