"""El «robot que escribe en el teclado del técnico y lee la pantalla» (capítulo 03).

Una sesión SSH interactiva (paramiko) que:
  1. escribe un comando;
  2. lee hasta ver el prompt, apretando la barra espaciadora en cada --More--;
  3. contesta «y» si la OLT pregunta algo que esperábamos;
  4. quita el eco del comando, los restos del --More-- y el prompt;
  5. se rinde con ErrorConexion si la OLT no contesta a tiempo o corta la sesión.

Netmiko y Scrapli hacen esto mismo (y mucho más); aquí está a mano para que se
vea cada paso. Las soluciones del capítulo 03 lo hacen con Netmiko y con Scrapli.
"""
from __future__ import annotations

import re
import socket
import time

import paramiko

from .. import registro
from .base import ErrorConexion

MAS = re.compile(r"--More--\s*$")
RESTO_MAS = re.compile(r" *--More-- *\r *\r?")


class Consola:
    def __init__(self, host: str, puerto: int, usuario: str, clave: str, prompt: str,
                 tiempo_espera: float = 15.0, nombre: str = "consola"):
        self.host, self.puerto, self.usuario, self.clave = host, puerto, usuario, clave
        self.prompt = re.compile(prompt)  # se compara contra la última línea, sin salto
        self.tiempo_espera = tiempo_espera
        self.log = registro(nombre)
        self.cliente: paramiko.SSHClient | None = None
        self.canal = None
        self.ultimo_prompt = ""

    # ------------------------------------------------------------- sesión
    def abrir(self) -> str:
        """Conecta y devuelve el texto de bienvenida."""
        self.cliente = paramiko.SSHClient()
        # OLT simulada: la clave del equipo cambia en cada arranque. Con una OLT real,
        # las claves de host se verifican (capítulo 15).
        self.cliente.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            self.cliente.connect(self.host, self.puerto, self.usuario, self.clave, timeout=self.tiempo_espera,
                                 banner_timeout=self.tiempo_espera, auth_timeout=self.tiempo_espera,
                                 look_for_keys=False, allow_agent=False)
            self.canal = self.cliente.invoke_shell(width=250, height=1000)
            self.canal.settimeout(0.2)
        except (paramiko.SSHException, OSError) as e:
            self.cerrar()
            raise ErrorConexion(f"no se pudo conectar a {self.host}:{self.puerto}: {e}") from e
        return self._leer_hasta_prompt()

    def cerrar(self) -> None:
        if self.cliente is not None:
            try:
                self.cliente.close()
            except Exception:  # noqa: BLE001 - ya estaba cerrada
                pass
        self.cliente = self.canal = None

    # ----------------------------------------------------------- comandos
    def enviar(self, comando: str, confirmar: str | None = None) -> str:
        """Escribe `comando` y devuelve la respuesta limpia.

        `confirmar`: expresión regular de una pregunta esperada; si aparece, se contesta «y».
        """
        if self.canal is None:
            raise ErrorConexion("la sesión no está abierta")
        self.log.debug(">> %s", comando)
        try:
            self.canal.send(comando + "\n")
        except (OSError, paramiko.SSHException) as e:
            raise ErrorConexion(f"se cortó la sesión al escribir {comando!r}: {e}") from e
        texto = self._leer_hasta_prompt(re.compile(confirmar) if confirmar else None)
        lineas = texto.split("\n")
        if lineas and lineas[0].strip() == comando.strip():
            lineas = lineas[1:]  # el eco de lo que escribimos
        salida = "\n".join(lineas).strip("\n")
        self.log.debug("<< %d línea(s)", len(lineas))
        return salida

    def _leer_hasta_prompt(self, pregunta: re.Pattern | None = None) -> str:
        crudo = ""
        fin = time.monotonic() + self.tiempo_espera
        while True:
            try:
                trozo = self.canal.recv(65535)
                if not trozo:  # la OLT cerró la sesión
                    raise ErrorConexion(self._cerrada(crudo))
                crudo += trozo.decode("utf-8", errors="replace")
                fin = time.monotonic() + self.tiempo_espera  # mientras llegue algo, seguimos
            except socket.timeout:
                pass
            except (OSError, paramiko.SSHException) as e:
                raise ErrorConexion(f"se cortó la sesión: {e}") from e
            if self.canal.closed or self.canal.exit_status_ready():
                while self.canal.recv_ready():  # lo último que alcanzó a decir
                    crudo += self.canal.recv(65535).decode("utf-8", errors="replace")
                raise ErrorConexion(self._cerrada(crudo))
            ultima = crudo.rsplit("\n", 1)[-1].replace("\r", "")
            if MAS.search(ultima):
                self.canal.send(" ")  # siguiente página
                crudo = crudo[: crudo.rfind("\n") + 1]  # el --More-- no es parte de la respuesta
                continue
            if pregunta is not None and pregunta.search(ultima):
                self.log.debug(">> y   (confirmando: %s)", ultima.strip())
                self.canal.send("y\n")
                pregunta = None
                continue
            if self.prompt.fullmatch(ultima.strip()):
                self.ultimo_prompt = ultima.strip()
                cuerpo = crudo[: len(crudo) - len(crudo.rsplit("\n", 1)[-1])]
                return self._limpiar(cuerpo)
            if time.monotonic() > fin:
                raise ErrorConexion(f"la OLT no mostró el prompt en {self.tiempo_espera} s; "
                                    f"lo último que dijo fue: {ultima[-80:]!r}")

    @staticmethod
    def _cerrada(crudo: str) -> str:
        ultima = next((l.strip() for l in reversed(crudo.splitlines()) if l.strip()), "")
        if ultima.lower().startswith("error"):
            return f"la OLT cerró la sesión: {ultima}"  # por ejemplo, demasiadas sesiones
        return "la OLT cerró la sesión (¿corte de conexión?)"

    @staticmethod
    def _limpiar(texto: str) -> str:
        texto = RESTO_MAS.sub("", texto)
        texto = re.sub(r"\r +\r", "", texto)  # lo que borra el --More-- en pantalla
        texto = texto.replace("\r\n", "\n").replace("\r", "")
        return texto
