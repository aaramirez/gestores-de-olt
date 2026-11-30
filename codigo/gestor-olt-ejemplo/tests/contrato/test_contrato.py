"""La batería de contrato: lo que todo driver debe cumplir, sea de la marca que sea.

Cada prueba corre tres veces: contra la marca A con firmware A-5.2, contra la
marca A con A-5.3 (la columna movida) y contra la marca B. Antes de cada prueba
la OLT vuelve a sus datos de fábrica.

    python -m pytest tests/contrato -v
    python -m pytest tests/contrato -k B-21.4                       solo la marca B
    python -m pytest tests/contrato --driver-b soluciones.cap06.marca_b
"""
from __future__ import annotations

import pytest

from gestor.drivers.base import ErrorDriver, ErrorOLT

CLAVES_ONT = {"posicion", "puerto", "numero", "serie", "plan", "estado", "descripcion"}


def _en(driver, puerto: str, numero: int):
    return next((o for o in driver.listar_ont(puerto) if o["numero"] == numero), None)


# ------------------------------------------------------------------ lecturas
def test_capacidades(driver):
    assert isinstance(driver.capacidades, set)
    assert all(isinstance(c, str) for c in driver.capacidades)


def test_firmware(driver, caso):
    assert driver.firmware == caso["firmware"]


def test_listar_ont(driver, caso):
    onts = driver.listar_ont(caso["puerto"])
    assert onts, "listar_ont no devolvió nada"
    assert set(onts[0]) >= CLAVES_ONT
    conocida = next(o for o in onts if o["posicion"] == caso["conocida"])
    assert conocida["serie"] == caso["serie_conocida"]
    assert conocida["plan"] == caso["plan_conocido"]
    assert conocida["estado"] in ("en-linea", "fuera-de-linea")


def test_listar_ont_trae_todo_el_puerto(driver, caso):
    assert len(driver.listar_ont(caso["puerto"])) == caso["total_puerto"]


def test_posiciones_neutrales(driver, caso):
    """El driver devuelve 0/5/3/5 o 1/1/3/5, nunca la forma de su marca (1/1/3:5)."""
    for o in driver.listar_ont(caso["puerto"]):
        assert o["posicion"] == f"{caso['puerto']}/{o['numero']}"


def test_leer_potencias(driver, caso):
    potencias = driver.leer_potencias(caso["puerto"])
    assert len(potencias) == caso["total_puerto"]
    conocida = next(p for p in potencias if p["posicion"] == caso["conocida"])
    assert -30 < conocida["rx_dbm"] < -8
    assert all(p["rx_dbm"] is None or isinstance(p["rx_dbm"], float) for p in potencias)


def test_leer_configuracion(driver, caso):
    config = driver.leer_configuracion()
    assert isinstance(config["texto"], str) and config["texto"]
    assert len(config["onts"]) == caso["total_olt"]
    assert {"posicion", "serie", "perfil", "descripcion"} <= set(config["onts"][0])
    assert caso["conocida"] in {o["posicion"] for o in config["onts"]}


def test_listar_sin_configurar(driver, caso):
    if "autofind" not in driver.capacidades:
        pytest.skip("esta marca no tiene lista de ONT sin configurar")
    puerto, serie = caso["sin_configurar"]
    assert {"puerto": puerto, "serie": serie} in driver.listar_sin_configurar()


# ------------------------------------------------------------------- cambios
def test_autorizar(driver, caso):
    driver.autorizar(caso["puerto"], caso["libre"], caso["nueva"], "hogar-500", "Casa nueva")
    ont = _en(driver, caso["puerto"], caso["libre"])
    assert ont is not None
    assert (ont["serie"], ont["plan"], ont["descripcion"]) == (caso["nueva"], "hogar-500", "Casa nueva")


def test_autorizar_numero_ocupado_falla(driver, caso):
    with pytest.raises(ErrorOLT):
        driver.autorizar(caso["puerto"], caso["ocupado"], caso["nueva"], "hogar-500")


def test_autorizar_serie_repetida_falla(driver, caso):
    with pytest.raises(ErrorOLT):
        driver.autorizar(caso["puerto"], caso["libre"], caso["serie_conocida"], "hogar-500")


def test_plan_desconocido_falla(driver, caso):
    with pytest.raises(ErrorDriver):
        driver.autorizar(caso["puerto"], caso["libre"], caso["otra_nueva"], "hogar-9000")
    assert _en(driver, caso["puerto"], caso["libre"]) is None


def test_aplicar_plan(driver, caso):
    driver.aplicar_plan(caso["conocida"], "hogar-200")
    numero = int(caso["conocida"].rsplit("/", 1)[1])
    assert _en(driver, caso["puerto"], numero)["plan"] == "hogar-200"


def test_cambiar_descripcion(driver, caso):
    driver.cambiar_descripcion(caso["conocida"], "Casa 214 nueva")
    numero = int(caso["conocida"].rsplit("/", 1)[1])
    assert _en(driver, caso["puerto"], numero)["descripcion"] == "Casa 214 nueva"


def test_borrar(driver, caso):
    driver.borrar(caso["conocida"])
    numero = int(caso["conocida"].rsplit("/", 1)[1])
    assert _en(driver, caso["puerto"], numero) is None


def test_borrar_inexistente_falla(driver, caso):
    with pytest.raises(ErrorOLT):
        driver.borrar(f"{caso['puerto']}/{caso['libre']}")
