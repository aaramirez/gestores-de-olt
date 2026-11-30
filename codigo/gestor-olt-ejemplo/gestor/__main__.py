"""La línea de comandos del gestor: python -m gestor <comando> ...

    init         crea gestor.db con Las Acacias y las dos OLT (--flota 10 suma la flota del cap. 14)
    alta         python -m gestor alta --orden OS-90001 --serie EJMP0003A001 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500
    cambio-plan  python -m gestor cambio-plan --orden OS-80455 --serie EJMP0001A2B3 --plan hogar-500
    baja         python -m gestor baja --orden OS-95020 --serie EJMP0003A001
    trabajador   procesa la cola (--continuo para quedarse esperando)
    cola         muestra los trabajos (--estado muerto)
    onts         muestra el inventario de una OLT (--olt OLT-NORTE-1 [--puerto 0/5/3])
    descubrir    ONT sin configurar contra órdenes (--olt opcional)
    reconciliar  inventario contra OLT (--olt OLT-NORTE-1)
    colectar     potencias con asyncio (--olts 10 --concurrencia 4 --grupo flota)
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time

from . import cola, configurar_registros, modelo, registro

log = registro("cli")


def _orden(con, codigo: str, tipo: str, serie: str, olt: str | None, puerto: str | None,
           plan: str | None, descripcion: str, forzar: bool) -> None:
    """Registra la orden y encola su trabajo. La misma orden dos veces no se encola dos veces."""
    fila = con.execute("SELECT * FROM orden WHERE codigo = ?", (codigo,)).fetchone()
    if fila and fila["estado"] in ("en_cola", "hecha") and not forzar:
        log.info("la orden %s ya existe (estado %s, trabajo %s): no se encola otra vez "
                 "(usa --forzar para repetirla)", codigo, fila["estado"], fila["trabajo_id"])
        return
    if tipo == "alta" and not forzar:
        ya = modelo.buscar_ont_por_serie(con, serie)
        if ya is not None:
            donde = con.execute("SELECT nombre FROM olt WHERE id = ?", (ya["olt_id"],)).fetchone()["nombre"]
            log.info("la ONT %s ya está en el inventario (%s %s/%s, plan %s): nada que encolar",
                     serie, donde, ya["puerto"], ya["numero"], ya["plan_deseado"])
            return
    if fila is None:
        con.execute("INSERT INTO orden (codigo, tipo, serie, olt, puerto, plan, descripcion, creada) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (codigo, tipo, serie, olt, puerto, plan, descripcion, time.time()))
    log.info("orden %s recibida: %s de %s", codigo, tipo, serie)
    if olt is None:  # cambio de plan o baja: la OLT sale del inventario
        ont = modelo.buscar_ont_por_serie(con, serie)
        if ont is None:
            sys.exit(f"la serie {serie} no está en el inventario")
        olt = con.execute("SELECT nombre FROM olt WHERE id = ?", (ont["olt_id"],)).fetchone()["nombre"]
    datos = {"orden": codigo, "serie": serie, "olt": olt, "puerto": puerto, "plan": plan, "descripcion": descripcion}
    trabajo = cola.encolar(con, tipo, olt, datos)
    con.execute("UPDATE orden SET estado = 'en_cola', trabajo_id = ? WHERE codigo = ?", (trabajo, codigo))
    log.info("listo: el trabajador hará el cambio en la OLT (python -m gestor trabajador)")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m gestor", description="Gestor de OLT de ejemplo")
    p.add_argument("--db", help="ruta de la base (por omisión gestor.db o GESTOR_DB)")
    p.add_argument("-v", "--detalle", action="store_true", help="muestra cada comando que se envía a la OLT")
    sub = p.add_subparsers(dest="comando", required=True)

    s = sub.add_parser("init")
    s.add_argument("--flota", type=int, default=0, help="suma N OLT de la flota (capítulo 14)")
    s.add_argument("--borrar", action="store_true", help="borra la base antes de crearla")

    s = sub.add_parser("alta")
    s.add_argument("--orden", required=True)
    s.add_argument("--serie", required=True)
    s.add_argument("--olt", required=True)
    s.add_argument("--puerto", required=True)
    s.add_argument("--plan", required=True)
    s.add_argument("--descripcion", default="")
    s.add_argument("--forzar", action="store_true")

    s = sub.add_parser("cambio-plan")
    s.add_argument("--orden", required=True)
    s.add_argument("--serie", required=True)
    s.add_argument("--plan", required=True)
    s.add_argument("--forzar", action="store_true")

    s = sub.add_parser("baja")
    s.add_argument("--orden", required=True)
    s.add_argument("--serie", required=True)
    s.add_argument("--forzar", action="store_true")

    s = sub.add_parser("trabajador")
    s.add_argument("--continuo", action="store_true")

    s = sub.add_parser("cola")
    s.add_argument("--estado")

    s = sub.add_parser("onts")
    s.add_argument("--olt", required=True)
    s.add_argument("--puerto")

    s = sub.add_parser("descubrir")
    s.add_argument("--olt")

    s = sub.add_parser("reconciliar")
    s.add_argument("--olt", required=True)
    s.add_argument("--todas", action="store_true", help="lista todas las diferencias, no solo las primeras 15")

    s = sub.add_parser("colectar")
    s.add_argument("--olts", type=int, help="solo las primeras N OLT (del grupo, si se da)")
    s.add_argument("--grupo", choices=["lab", "flota"], help="lab: las dos del curso; flota: las del cap. 14")
    s.add_argument("--concurrencia", type=int, default=None, help="sesiones a la vez por OLT")

    a = p.parse_args(argv)
    configurar_registros(logging.DEBUG if a.detalle else logging.INFO)
    if a.db:
        os.environ["GESTOR_DB"] = a.db

    if a.comando == "init" and a.borrar and os.path.exists(modelo.ruta_base()):
        os.remove(modelo.ruta_base())
    con = modelo.conectar()
    cola.preparar(con)

    if a.comando == "init":
        modelo.inicializar(con, a.flota)
    elif a.comando == "alta":
        _orden(con, a.orden, "alta", a.serie, a.olt, a.puerto, a.plan, a.descripcion, a.forzar)
    elif a.comando == "cambio-plan":
        _orden(con, a.orden, "cambio_plan", a.serie, None, None, a.plan, "", a.forzar)
    elif a.comando == "baja":
        _orden(con, a.orden, "baja", a.serie, None, None, None, "", a.forzar)
    elif a.comando == "trabajador":
        from . import trabajador

        try:
            trabajador.ejecutar(con, continuo=a.continuo)
        except KeyboardInterrupt:
            log.info("trabajador detenido")
    elif a.comando == "cola":
        for t in cola.listar(con, a.estado):
            error = f"  error: {t['ultimo_error']}" if t["ultimo_error"] else ""
            print(f"{t['id']:>4}  {t['tipo']:<12} {t['olt']:<12} {t['estado']:<10} intentos {t['intentos']}/"
                  f"{t['max_intentos']}  {t['resultado'] or ''}{error}")
    elif a.comando == "onts":
        olt = modelo.buscar_olt(con, a.olt)
        print(f"{'posición':<10} {'serie':<13} {'plan deseado':<15} {'plan observado':<15} {'estado obs.':<15} descripción")
        for o in modelo.onts_de(con, olt["id"]):
            if a.puerto and o["puerto"] != a.puerto:
                continue
            print(f"{o['puerto'] + '/' + str(o['numero']):<10} {o['serie']:<13} {o['plan_deseado']:<15} "
                  f"{o['plan_observado'] or '-':<15} {o['estado_observado'] or '-':<15} {o['descripcion_deseada']}")
    elif a.comando == "descubrir":
        from .descubrimiento import descubrir

        for h in descubrir(con, a.olt):
            print(f"{h.olt:<12} {h.puerto:<7} {h.serie}  {h.clase:<19} {h.orden or '':<9} {h.detalle}")
    elif a.comando == "reconciliar":
        from .reconciliacion import reconciliar, resumen

        diferencias = reconciliar(con, a.olt)
        for d in diferencias if a.todas else diferencias[:15]:
            campos = "; ".join(f"{c}: inventario={i!r} olt={o!r}" for c, (i, o) in d.campos.items())
            print(f"{d.tipo:<13} {d.posicion:<10} {campos}")
        if len(diferencias) > 15 and not a.todas:
            print(f"... y {len(diferencias) - 15} más (--todas para verlas)")
        print("Resumen:", resumen(diferencias) or "sin diferencias")
    elif a.comando == "colectar":
        from .colector import SESIONES_POR_OLT, colectar_inventario

        r = colectar_inventario(con, a.olts, a.grupo, a.concurrencia or SESIONES_POR_OLT)
        print(f"{r.lecturas} lecturas de puerto ({r.potencias} potencias) en {r.segundos:.1f} s; "
              f"errores: {sum(r.errores.values())}")
        for error, n in r.errores.most_common(5):
            print(f"  {n} × {error}")
    return 0


def principal() -> int:
    from .drivers import ErrorDriver

    try:
        return main()
    except NotImplementedError as e:
        print(f"Falta completar un driver (capítulo 06): {e}", file=sys.stderr)
    except (ErrorDriver, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(principal())
