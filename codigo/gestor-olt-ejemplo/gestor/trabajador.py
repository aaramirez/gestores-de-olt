"""El trabajador: toma trabajos de la cola, abre el driver de la OLT y corre la tarea.

    python -m gestor trabajador              procesa hasta que la cola queda vacía
    python -m gestor trabajador --continuo   se queda esperando trabajos nuevos

Las tareas viven en el diccionario TAREAS (tipo de trabajo → función). Cada tarea
recibe la conexión al inventario, los datos del trabajo y un driver ya conectado.

OJO (capítulo 10): `tarea_alta` NO es idempotente. Si la conexión se corta entre
«agregar la ONT» y «ponerle la descripción», el reintento manda otra vez el alta,
la OLT contesta que esa ONT ya existe y el trabajo muere con la ONT a medias.
La versión idempotente está en soluciones/cap10/.
"""
from __future__ import annotations

import json
import time

from . import cola, modelo, registro
from .drivers import ErrorDriver, crear_driver

log = registro("trabajador")


def tarea_alta(con, datos: dict, driver) -> str:
    """Alta de una ONT: reservar número en el inventario y autorizarla en la OLT."""
    olt = modelo.buscar_olt(con, datos["olt"])
    ont = modelo.reservar_ont(con, olt["id"], datos["puerto"], datos["serie"], datos["plan"],
                              datos.get("descripcion", ""), quien=f"orden {datos.get('orden', '?')}")
    posicion = f"{ont['puerto']}/{ont['numero']}"
    log.info("autorizando %s en %s %s con el plan %s", ont["serie"], datos["olt"], posicion, ont["plan_deseado"])
    driver.autorizar(ont["puerto"], ont["numero"], ont["serie"], ont["plan_deseado"], ont["descripcion_deseada"])
    modelo.marcar_observado(con, ont["id"], plan_observado=ont["plan_deseado"],
                            descripcion_observada=ont["descripcion_deseada"])
    return f"ONT {ont['serie']} autorizada en {datos['olt']} {posicion}"


def tarea_cambio_plan(con, datos: dict, driver) -> str:
    ont = modelo.buscar_ont_por_serie(con, datos["serie"])
    if ont is None:
        raise ErrorDriver(f"la serie {datos['serie']} no está en el inventario")
    modelo.cambiar_deseado(con, ont["id"], f"orden {datos.get('orden', '?')}", plan_deseado=datos["plan"])
    posicion = f"{ont['puerto']}/{ont['numero']}"
    driver.aplicar_plan(posicion, datos["plan"])
    modelo.marcar_observado(con, ont["id"], plan_observado=datos["plan"])
    return f"ONT {ont['serie']} ({posicion}) pasa al plan {datos['plan']}"


def tarea_baja(con, datos: dict, driver) -> str:
    ont = modelo.buscar_ont_por_serie(con, datos["serie"])
    if ont is None:
        raise ErrorDriver(f"la serie {datos['serie']} no está en el inventario")
    posicion = f"{ont['puerto']}/{ont['numero']}"
    modelo.cambiar_deseado(con, ont["id"], f"orden {datos.get('orden', '?')}", estado_deseado="borrada")
    driver.borrar(posicion)
    con.execute("DELETE FROM servicio WHERE ont_id = ?", (ont["id"],))
    con.execute("DELETE FROM ont WHERE id = ?", (ont["id"],))  # el historial conserva lo que pasó
    return f"ONT {ont['serie']} ({posicion}) borrada"


TAREAS = {"alta": tarea_alta, "cambio_plan": tarea_cambio_plan, "baja": tarea_baja}


def procesar_uno(con, fabrica=crear_driver) -> bool:
    """Procesa un trabajo. Devuelve False si no había ninguno listo."""
    trabajo = cola.tomar(con)
    if trabajo is None:
        return False
    datos = json.loads(trabajo["datos"])
    orden = datos.get("orden")
    try:
        olt = modelo.buscar_olt(con, trabajo["olt"])
        with fabrica(olt) as driver:
            resultado = TAREAS[trabajo["tipo"]](con, datos, driver)
    except ErrorDriver as e:
        estado = cola.fallar(con, trabajo["id"], f"{type(e).__name__}: {e}", e.reintentable)
        if estado == "muerto" and orden:
            con.execute("UPDATE orden SET estado = 'fallida' WHERE codigo = ?", (orden,))
        return True
    except Exception as e:  # noqa: BLE001 - un error de programación no se arregla reintentando
        cola.fallar(con, trabajo["id"], f"{type(e).__name__}: {e}", reintentable=False)
        if orden:
            con.execute("UPDATE orden SET estado = 'fallida' WHERE codigo = ?", (orden,))
        return True
    cola.completar(con, trabajo["id"], resultado)
    if orden:
        con.execute("UPDATE orden SET estado = 'hecha' WHERE codigo = ?", (orden,))
    return True


def ejecutar(con, continuo: bool = False, pausa: float = 0.5, fabrica=crear_driver) -> None:
    cola.recuperar_colgados(con)
    log.info("trabajador listo%s", " (continuo; Ctrl+C para salir)" if continuo else "")
    while True:
        if procesar_uno(con, fabrica):
            continue
        if continuo or cola.quedan(con):
            time.sleep(pausa)  # hay trabajos esperando su reintento (o modo continuo)
            continue
        log.info("la cola está vacía")
        return
