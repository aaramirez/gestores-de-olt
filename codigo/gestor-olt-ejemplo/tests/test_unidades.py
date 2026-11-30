"""Pruebas de unidad: no necesitan ninguna OLT (la base de la pirámide, capítulo 16).

- Grabar y reproducir: tests/grabaciones/ guarda la salida real de la consola de
  cada firmware; las plantillas TextFSM se prueban contra esas grabaciones.
- La cola: reintentos con espera creciente y trabajos muertos.
- La reconciliación: la comparación con datos de ejemplo.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from gestor import cola, modelo, planes, reconciliacion
from gestor.drivers.marca_a import parsear

GRABACIONES = Path(__file__).parent / "grabaciones"


def _grabacion(nombre: str) -> str:
    return (GRABACIONES / nombre).read_text(encoding="utf-8")


# ------------------------------------------------------ plantillas y firmware
@pytest.mark.parametrize("firmware", ["A-5.2", "A-5.3"])
def test_plantilla_de_cada_firmware(firmware):
    filas = parsear(f"marca_a_{firmware}_display_ont_info.textfsm",
                    _grabacion(f"marca_a_{firmware}_display_ont_info.txt"))
    assert len(filas) == 26
    carmen = next(f for f in filas if f["NUMERO"] == "5")
    assert (carmen["SERIE"], carmen["ESTADO"], carmen["PERFIL"]) == ("EJMP0002D214", "online", "hogar-500-voz")


def test_plantilla_vieja_con_firmware_nuevo_no_encuentra_nada():
    """La trampa del capítulo 03: con A-5.3 la plantilla de A-5.2 no reconoce ninguna fila."""
    filas = parsear("marca_a_A-5.2_display_ont_info.textfsm", _grabacion("marca_a_A-5.3_display_ont_info.txt"))
    assert filas == []


def test_plantilla_marca_b():
    filas = parsear("marca_b_show_pon_onu_all.textfsm", _grabacion("marca_b_B-21.4_show_pon_onu_all.txt"))
    assert [f["INDICE"] for f in filas] == [f"1/1/3:{n}" for n in range(1, 6)]


def test_planes():
    assert planes.perfil_para("hogar-500", "A") == "hogar-500"
    assert planes.plan_de_perfil("HOGAR-500", "B") == "hogar-500"
    with pytest.raises(planes.PlanDesconocido):
        planes.leer("hogar-9000")


# ------------------------------------------------------------------- cola
@pytest.fixture
def con(tmp_path, monkeypatch):
    monkeypatch.setenv("GESTOR_ESPERA_BASE", "10")
    c = modelo.conectar(str(tmp_path / "prueba.db"))
    cola.preparar(c)
    yield c
    c.close()


def test_cola_reintenta_con_espera_creciente(con):
    t = cola.encolar(con, "alta", "OLT-NORTE-1", {"serie": "EJMP0003A001"}, max_intentos=3)
    esperas = []
    for _ in range(2):
        tomado = cola.tomar(con)
        assert tomado["id"] == t
        assert cola.fallar(con, t, "se cortó", reintentable=True) == "pendiente"
        fila = cola.obtener(con, t)
        esperas.append(fila["proximo_intento"] - fila["actualizado"])
        assert cola.tomar(con) is None  # todavía no es la hora
        con.execute("UPDATE trabajo SET proximo_intento = 0 WHERE id = ?", (t,))
    assert esperas[1] > esperas[0] * 1.5  # 10 s y después 20 s (con un poco de azar)
    cola.tomar(con)
    assert cola.fallar(con, t, "se cortó", reintentable=True) == "muerto"  # tercer intento: se acabaron


def test_cola_error_no_reintentable_muere_enseguida(con):
    t = cola.encolar(con, "alta", "OLT-NORTE-1", {})
    cola.tomar(con)
    assert cola.fallar(con, t, "número ocupado", reintentable=False) == "muerto"


def test_cola_una_olt_una_fila(con):
    a = cola.encolar(con, "alta", "OLT-NORTE-1", {})
    cola.encolar(con, "alta", "OLT-NORTE-1", {})
    c = cola.encolar(con, "alta", "OLT-NORTE-3", {})
    assert cola.tomar(con)["id"] == a
    assert cola.tomar(con)["id"] == c  # el segundo de NORTE-1 espera a que termine el primero


def test_cola_clave_no_duplica(con):
    assert cola.encolar(con, "alta", "OLT-NORTE-1", {}, clave="OS-1") == cola.encolar(con, "alta", "OLT-NORTE-1", {}, clave="OS-1")


# ---------------------------------------------------------- reconciliación
def test_comparar_clasifica_las_diferencias():
    inventario = [{"posicion": "0/5/3/1", "serie": "EJMP0001A2B3", "perfil": "hogar-200", "descripcion": "x"},
                  {"posicion": "0/5/3/2", "serie": "EJMP00013170", "perfil": "hogar-200", "descripcion": "y"}]
    olt = [{"posicion": "0/5/3/1", "serie": "EJMP0001A2B3", "perfil": "hogar-500", "descripcion": "x"},
           {"posicion": "0/5/3/9", "serie": "EJMP0003A001", "perfil": "hogar-500", "descripcion": ""}]
    tipos = {d.posicion: d.tipo for d in reconciliacion.comparar(inventario, olt, "A")}
    assert tipos == {"0/5/3/1": "distinta", "0/5/3/2": "falta-en-olt", "0/5/3/9": "sobra-en-olt"}
