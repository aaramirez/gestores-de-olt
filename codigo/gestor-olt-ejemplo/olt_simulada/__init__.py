"""Una OLT falsa para practicar: responde por consola SSH, SNMP, NETCONF y REST.

No es una OLT de verdad ni imita a ningún fabricante: las marcas A y B son
inventadas para el curso «Gestores de OLT». Se levanta con:

    python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 \
        --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081

Piezas:
    estado.py      lo que «tiene» la OLT: puertos, ONT, perfiles y ONT sin configurar
    acacias.py     los datos de ejemplo (Las Acacias en OLT-NORTE-1, etc.)
    consola_a.py   la consola de la marca A (display ..., ont add ...)
    consola_b.py   la consola de la marca B (show pon ..., onu set ...)
    ssh.py         el servidor SSH: sesiones, prompt, paginación --More--
    snmp.py        el agente SNMP (MIB inventada bajo 1.3.6.1.4.1.32473) y los traps
    netconf.py     NETCONF como subsistema SSH, con almacén candidate y commit
    rest.py        la API REST (/api/onts) y el control para los laboratorios (/control)
    control.py     python -m olt_simulada.control: conectar/apagar ONT, cortar, firmware
    flota.py       python -m olt_simulada.flota: muchas OLT de consola a la vez
"""

USUARIO = "gestor"
CLAVE = "gestor123"
COMUNIDAD = "publico"
