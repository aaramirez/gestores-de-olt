"""Los datos de ejemplo con que arranca cada OLT simulada.

- OLT-NORTE-1 (marca A): Las Acacias. Tarjeta 5 con 8 puertos GPON (0/5/0 a 0/5/7),
  200 ONT autorizadas y 3 sin configurar. En el puerto 0/5/3 están Elena (ONT 1),
  Carmen (ONT 5) y la casa 231 (ONT 6); los números 9 y 17 están libres.
- OLT-NORTE-3 (marca B): tarjeta 1 con 4 puertos (1/1/1 a 1/1/4), 41 ONT y 2 sin
  configurar. En el puerto 1/1/3 están las ONT 1 a 5 (la 6 está libre).
- Cualquier otro nombre (la flota de prácticas): una OLT de la marca que toque,
  con datos al azar pero siempre los mismos para el mismo nombre.

Los números de serie siguen la ficha del curso: EJMP + 8 hexadecimales. Los que
empiezan por EJMP0001 son de Las Acacias; los EJMP0003 son de los laboratorios.
"""
from __future__ import annotations

import random

from .estado import ONT, SinConfigurar

# Las ONT de la ficha de ejemplos (no cambiar: los capítulos las citan).
ELENA = dict(posicion=(0, 5, 3, 1), serie="EJMP0001A2B3", perfil="hogar-200",
             descripcion="Los Sauces 14", rx=-20.95)
CARMEN = dict(posicion=(0, 5, 3, 5), serie="EJMP0002D214", perfil="hogar-500-voz",
              descripcion="Casa 214", rx=-21.40)
CASA_231 = dict(posicion=(0, 5, 3, 6), serie="EJMP0002E531", perfil="hogar-500",
                descripcion="Casa 231", rx=-20.80)

# ONT en la lista de autofind al arrancar (conectadas pero sin autorizar).
SIN_CONFIGURAR_A = [((0, 5, 3), "EJMP0003A0F1"), ((0, 5, 1), "EJMP0003A0F2"),
                    ((0, 5, 6), "EJMP0003A0F3")]
SIN_CONFIGURAR_B = [((1, 1, 2), "EJMP0003B0F1"), ((1, 1, 4), "EJMP0003B0F2")]

# Cuántas ONT tiene cada puerto 0/5/N de Las Acacias (suman 200).
ONT_POR_PUERTO_A = [25, 24, 25, 26, 25, 25, 25, 25]


def datos_para(marca: str, nombre: str):
    if marca == "A" and nombre == "OLT-NORTE-1":
        return _las_acacias()
    if marca == "B" and nombre == "OLT-NORTE-3":
        return _norte_3()
    return _flota(marca, nombre)


def _ont(rng, marco, ranura, puerto, numero, serie, perfil, descripcion, rx=None, en_linea=True):
    rx = rx if rx is not None else round(rng.uniform(-23.2, -19.5), 2)
    return ONT(marco, ranura, puerto, numero, serie, perfil, descripcion, en_linea,
               rx_dbm=rx, tx_dbm=round(rng.uniform(1.8, 2.4), 2),
               olt_rx_dbm=round(rx - rng.uniform(1.2, 2.0), 2))


def _las_acacias():
    rng = random.Random("Las Acacias")
    puertos = [(0, 5, p) for p in range(8)]
    fijas = {f["posicion"]: f for f in (ELENA, CARMEN, CASA_231)}
    usadas = {f["serie"] for f in fijas.values()}
    onts = []
    for p, cantidad in enumerate(ONT_POR_PUERTO_A):
        # Las casas del puerto p son de la 64p+1 a la 64p+64 (4 manzanas de 16).
        casas = rng.sample(range(64 * p + 1, 64 * p + 65), 64)
        casas = [c for c in casas if c not in (214, 231)]
        if p == 3:
            numeros = [n for n in range(1, 29) if n not in (9, 17)]  # 26 ONT, 9 y 17 libres
        else:
            numeros = list(range(1, cantidad + 1))
        for numero in numeros:
            pos = (0, 5, p, numero)
            if pos in fijas:
                f = fijas[pos]
                onts.append(_ont(rng, *pos, f["serie"], f["perfil"], f["descripcion"], rx=f["rx"]))
                continue
            serie = _serie_nueva(rng, "EJMP0001", usadas)
            perfil = "hogar-1000" if p == 7 and numero == 1 else rng.choice(
                ["hogar-200", "hogar-200", "hogar-500", "hogar-500", "hogar-500-voz"])
            descripcion = "Colegio Los Alamos" if p == 7 and numero == 1 else f"Casa {casas.pop()}"
            onts.append(_ont(rng, *pos, serie, perfil, descripcion))
    # Tres ONT apagadas (nunca Elena ni Carmen) para que haya algo que mirar.
    for ont in rng.sample([o for o in onts if o.posicion not in fijas], 3):
        ont.en_linea = False
    sin_configurar = [SinConfigurar(*p, s) for p, s in SIN_CONFIGURAR_A]
    return puertos, onts, sin_configurar


def _norte_3():
    rng = random.Random("OLT-NORTE-3")
    puertos = [(1, 1, p) for p in range(1, 5)]
    onts = []
    serie = 0xC001
    for p, cantidad in zip(range(1, 5), [12, 12, 5, 12]):
        for numero in range(1, cantidad + 1):
            perfil = rng.choice(["hogar-200", "hogar-500", "hogar-500-voz"])
            onts.append(_ont(rng, 1, 1, p, numero, f"EJMP0003{serie:04X}", perfil,
                             f"Norte 3 casa {p}{numero:02d}"))
            serie += 1
    onts[7].en_linea = False
    sin_configurar = [SinConfigurar(*p, s) for p, s in SIN_CONFIGURAR_B]
    return puertos, onts, sin_configurar


def _flota(marca: str, nombre: str):
    """Una OLT cualquiera para la flota del colector: 8 puertos con unas 25 ONT."""
    rng = random.Random(nombre)
    marco, ranura = (0, 5) if marca == "A" else (1, 1)
    primero = 0 if marca == "A" else 1
    puertos = [(marco, ranura, p) for p in range(primero, primero + 8)]
    usadas: set[str] = set()
    onts = []
    for puerto in puertos:
        for numero in range(1, rng.randint(20, 30) + 1):
            onts.append(_ont(rng, *puerto, numero, _serie_nueva(rng, "EJMP0004", usadas),
                             rng.choice(["hogar-200", "hogar-500"]), f"Cliente {numero}"))
    return puertos, onts, []


def _serie_nueva(rng, prefijo: str, usadas: set[str]) -> str:
    while True:
        serie = f"{prefijo}{rng.randrange(0x10000):04X}"
        if serie not in usadas and serie not in ("EJMP0001A2B3",):
            usadas.add(serie)
            return serie
