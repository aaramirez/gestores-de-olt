# Gestores de OLT: el software que administra la red de fibra

Cómo se diseña y se construye el software que administra muchas OLT de varias marcas: la arquitectura, las formas de hablar con cada equipo (consola, SNMP, NETCONF/YANG y APIs), los traductores por marca, el modelo de datos, el autodescubrimiento de ONT, las plantillas de planes, las tareas idempotentes, la reconciliación, la API hacia los demás sistemas, la seguridad, la escala y las pruebas, con Python.

**Ver en línea:** https://aaramirez.github.io/gestores-de-olt/

Este repositorio solo tiene el sitio generado. Curso completo: 16 capítulos con laboratorios interactivos, diagramas, prácticas y el proyecto de ejemplo `gestor-olt-ejemplo.zip`.

| # | Capítulo |
|---|---|
| 01 | Qué hace un gestor de OLT y qué no |
| 02 | Las piezas de un gestor: del clic al comando en la OLT |
| 03 | La consola por SSH: comandos, pantallas y *screen scraping* |
| 04 | SNMP: leer estados y potencias, y escuchar *traps* |
| 05 | NETCONF, YANG, APIs REST y VOLTHA: las puertas modernas |
| 06 | El *driver* por marca: una interfaz, muchas traducciones |
| 07 | El modelo de datos: OLT, tarjeta, puerto, ONT y servicio |
| 08 | Autodescubrimiento y autorización de ONT |
| 09 | Plantillas de planes: de «500 Mbps» a los comandos de cada marca |
| 10 | Tareas idempotentes, transacciones y vuelta atrás |
| 11 | Reconciliación: cuando el inventario y la OLT no dicen lo mismo |
| 12 | La API: altas, bajas, cambios de plan y mudanzas |
| 13 | Con el ACS y el BNG: el alta completa entre sistemas |
| 14 | Colectar potencias, estados y alarmas sin saturar las OLT |
| 15 | Seguridad: credenciales, roles, auditoría y varios clientes |
| 16 | Escala, alta disponibilidad, pruebas y el día a día del gestor |
