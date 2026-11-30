"""Solución del capítulo 10: la tarea de alta convertida en idempotente.

La tarea original (gestor/trabajador.py, tarea_alta) dice «agrega esta ONT».
Si se repite, la OLT contesta que la ONT ya existe y el trabajo muere; si la
conexión se corta entre «ont add» y la descripción, la ONT queda a medias y
ningún reintento la arregla.

Esta versión dice «que la ONT quede así»: primero LEE la OLT y solo hace lo que
falta. Repetirla no cambia nada; cortarla a la mitad y repetirla la termina.

Para que el trabajador la use en lugar de la original:

    from gestor import trabajador
    from soluciones.cap10.alta_idempotente import tarea_alta_idempotente
    trabajador.TAREAS["alta"] = tarea_alta_idempotente

La prueba de las tres corridas está en soluciones/cap10/probar.py.
"""
from __future__ import annotations

from gestor import modelo, registro
from gestor.drivers import ErrorOLT

log = registro("alta idempotente")


def tarea_alta_idempotente(con, datos: dict, driver) -> str:
    olt = modelo.buscar_olt(con, datos["olt"])
    # 1. El inventario: si la serie ya tenía número, se usa el mismo (no se reserva otro).
    ont = modelo.reservar_ont(con, olt["id"], datos["puerto"], datos["serie"], datos["plan"],
                              datos.get("descripcion", ""), quien=f"orden {datos.get('orden', '?')}")
    puerto, numero, serie = ont["puerto"], ont["numero"], ont["serie"]
    plan, descripcion = ont["plan_deseado"], ont["descripcion_deseada"]
    posicion = f"{puerto}/{numero}"

    # 2. Mirar antes de tocar: ¿qué hay hoy en la OLT?
    en_olt = driver.listar_ont(puerto)
    mia = next((o for o in en_olt if o["serie"] == serie), None)
    ocupante = next((o for o in en_olt if o["numero"] == numero), None)
    hecho = []

    if mia is not None and mia["numero"] != numero:
        # La ONT está, pero en otro número: eso no se arregla solo, lo decide una persona.
        raise ErrorOLT(f"{serie} ya está en {mia['posicion']} y el inventario la espera en {posicion}")
    if mia is None:
        if ocupante is not None:
            raise ErrorOLT(f"el número {posicion} lo ocupa otra ONT ({ocupante['serie']})")
        driver.autorizar(puerto, numero, serie, plan, descripcion)
        hecho.append("autorizada")
    else:
        # 3. Ya existe: solo se corrige lo que difiere.
        if mia["plan"] != plan:
            driver.aplicar_plan(posicion, plan)
            hecho.append(f"plan {mia['plan']} -> {plan}")
        if mia["descripcion"] != descripcion:
            driver.cambiar_descripcion(posicion, descripcion)
            hecho.append(f"descripción {mia['descripcion']!r} -> {descripcion!r}")

    modelo.marcar_observado(con, ont["id"], plan_observado=plan, descripcion_observada=descripcion)
    resumen = ", ".join(hecho) if hecho else "ya estaba así: nada que hacer"
    log.info("%s en %s %s: %s", serie, datos["olt"], posicion, resumen)
    return f"ONT {serie} en {datos['olt']} {posicion}: {resumen}"
