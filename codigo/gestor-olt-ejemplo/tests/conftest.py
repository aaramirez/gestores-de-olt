"""Opciones de la línea de comandos para la batería (van aquí, en la raíz de tests/, para
que funcionen tanto con «pytest tests» como con «pytest tests/contrato»)."""


def pytest_addoption(parser):
    parser.addoption("--driver-a", default="gestor.drivers.marca_a",
                     help="módulo con la clase DriverMarcaA (ej. soluciones.cap16.driver_a_viejo)")
    parser.addoption("--driver-b", default="gestor.drivers.marca_b",
                     help="módulo con la clase DriverMarcaB (ej. soluciones.cap06.marca_b)")
