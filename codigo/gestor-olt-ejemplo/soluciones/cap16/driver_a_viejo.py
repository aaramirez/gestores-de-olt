"""Un driver de la marca A que NO sabe del firmware A-5.3 (usa siempre la plantilla de A-5.2).

Sirve para la práctica del capítulo 16: ¿qué pruebas dependen del firmware?

    python -m pytest tests/contrato -k "A-5" --driver-a soluciones.cap16.driver_a_viejo

Con A-5.2 pasa todo; con A-5.3 fallan las pruebas que leen «display ont info»
(listar, verificar después de autorizar o de cambiar el plan). Las que leen
potencias, configuración o autofind no dependen de esa tabla y siguen pasando.
Ojo con test_borrar: también pasa, pero por error (la ONT «no aparece» porque el
driver no reconoce ninguna fila). Una prueba que solo mira ausencias engaña.
"""
from gestor.drivers.marca_a import DriverMarcaA as DriverOriginal


class DriverMarcaA(DriverOriginal):
    def plantilla_ont_info(self) -> str:
        return "marca_a_A-5.2_display_ont_info.textfsm"  # el error: ignora self.firmware
