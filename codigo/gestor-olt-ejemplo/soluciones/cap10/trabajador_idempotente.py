"""El trabajador del gestor, pero con la tarea de alta idempotente (capítulo 10).

    python -m olt_simulada.control --olt 8081 cortar-conexiones --tras-cambios 1
    python -m gestor alta --orden OS-95001 --serie EJMP0003A0F1 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500 --descripcion "Casa 240"
    python soluciones/cap10/trabajador_idempotente.py

Qué observar: el primer intento se corta después de «ont add» (ErrorConexion,
reintentable); la cola espera y reintenta; el segundo intento ve que la ONT ya
está y solo le pone la descripción. Con «python -m gestor trabajador» (la tarea
original) el mismo trabajo termina MUERTO con «the ONT ID already exists».
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gestor import cola, configurar_registros, modelo, trabajador  # noqa: E402
from soluciones.cap10.alta_idempotente import tarea_alta_idempotente  # noqa: E402

if __name__ == "__main__":
    configurar_registros()
    trabajador.TAREAS["alta"] = tarea_alta_idempotente
    con = modelo.conectar()
    cola.preparar(con)
    trabajador.ejecutar(con, continuo="--continuo" in sys.argv)
