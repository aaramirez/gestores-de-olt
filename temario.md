---
titulo: "Tabla de contenido"
curso: "Gestores de OLT: el software que administra la red de fibra"
url: https://aaramirez.github.io/gestores-de-olt/temario.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Tabla de contenido

*Los 16 capítulos con sus secciones y sus laboratorios.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/temario.html.

## Parte 1 · El mapa

Antes del código: qué problema resuelve un gestor de OLT, dónde termina su trabajo y de qué piezas está hecho.

### 01. Qué hace un gestor de OLT y qué no

El programa que pone muchas OLT de varias marcas detrás de una sola pantalla y una sola API, y su frontera con el NMS, el OSS, el BSS, el orquestador y el ACS.

- La OLT en una línea (a fondo en «OLT»): el equipo de la central que enciende la fibra de cientos de casas y se configura con comandos propios de cada marca
- La analogía del control remoto universal: un solo aparato que aprende los códigos de cada televisor
- Lo que hace un gestor: inventario, descubrimiento y alta de ONT, planes, potencias, alarmas y una API
- Lo que no hace: monitorear toda la red (NMS), vender y facturar (BSS), orquestar servicios de punta a punta (OSS y orquestador), configurar el Wi-Fi de la casa (ACS) ni abrir, cortar o cambiar la sesión del cliente (BNG; el software que lo automatiza está en «Automatizar el BNG»)
- Gestores del mercado, como ejemplos públicos: SmartOLT y los sistemas de cada fabricante
- Construir o comprar: marcas soportadas, control del dato, costo por ONT, dependencia del proveedor y equipo para mantenerlo
- Fibra Ejemplo decide construir el suyo: lo que ya tiene en Las Acacias y lo que quiere lograr

**Laboratorios**

- ¿Quién lo hace?: arrastra quince tareas (autorizar una ONT, cambiar el SSID, cortar por falta de pago, ver la potencia de un puerto, facturar un plan…) al sistema que le toca y mira cuáles son del gestor
- Construir o comprar: mueve el número de OLT, de marcas, de ONT y el tamaño del equipo de desarrollo, y mira el costo de cada camino a tres años

**Lo que te llevas:** El gestor de OLT es dueño de la configuración de las OLT y de lo que ellas ven; todo lo demás lo pide o lo entrega por una API.

### 02. Las piezas de un gestor: del clic al comando en la OLT

Inventario, colector, cola de trabajos, traductores por marca, API, interfaz web y base de datos: qué hace cada pieza y cómo viaja una orden entre ellas.

- La analogía de la cocina de un restaurante: el mesero toma el pedido, la comanda espera en la fila y cada cocinero sabe preparar su plato
- El inventario: lo que debería haber en cada OLT
- La cola de trabajos y los trabajadores: por qué nada habla con la OLT directo desde la pantalla
- Los *drivers* o traductores por marca: la única pieza que sabe hablar con cada equipo
- El colector: estados, potencias y alarmas que suben de las OLT
- La API, la interfaz web y la base de datos
- El viaje de un alta: del botón «autorizar» a la ONT en línea, pieza por pieza
- El esqueleto en Python que el curso va completando capítulo a capítulo

**Laboratorios**

- Recorre el alta: aprieta «autorizar» y sigue el mensaje por la API, la cola, el *driver* y la OLT simulada; apaga una pieza y mira dónde se detiene
- Arma la arquitectura: conecta las piezas en un diagrama y mira qué falla si la interfaz web habla directo con la OLT

**Prácticas**

- Clona el esqueleto del gestor (un proyecto Python con una OLT simulada incluida), córrelo en tu computadora y da de alta una ONT ficticia desde la línea de comandos. Qué observar: los registros de cada pieza y el orden en que aparecen

**Lo que te llevas:** Entre quien pide y la OLT siempre hay una cola y un traductor; así la pantalla no espera a la OLT y ninguna otra pieza depende de la marca.

## Parte 2 · Hablar con la OLT

Cada OLT se deja manejar por varias puertas, cada una con sus trampas; el traductor por marca las esconde detrás de una sola interfaz.

### 03. La consola por SSH: comandos, pantallas y *screen scraping*

La puerta que todas las OLT tienen: escribir comandos como un técnico y leer la respuesta como texto, con todo lo que puede salir mal.

- La analogía del robot que escribe en el teclado del técnico y lee la pantalla
- SSH y Telnet: por qué el segundo sigue apareciendo y por qué hay que evitarlo
- Esperar el *prompt*: modos de configuración, paginación (`--More--`) y confirmaciones
- Bibliotecas de Python para esto: Netmiko y Scrapli como ejemplos
- Convertir texto en datos: expresiones regulares y plantillas TextFSM
- Las trampas: un cambio de firmware que mueve una columna, mensajes que llegan a destiempo, sesiones máximas por OLT
- Saber si un comando funcionó: errores en texto libre y leer después de escribir

**Laboratorios**

- OLT simulada: escribe comandos de la marca A en su consola y mira la respuesta; luego deja que el robot los escriba y mira dónde se queda esperando el *prompt*
- Parser frágil: cambia la versión de firmware de la OLT simulada, mira cómo se rompe el *parser* y corrígelo con una plantilla

**Prácticas**

- Con Netmiko o Scrapli, conéctate a la OLT simulada del curso, lista las ONT de un puerto y conviértelas en una lista de diccionarios con TextFSM. Qué observar: la paginación y qué pasa cuando la salida trae una línea inesperada

**Lo que te llevas:** La consola funciona en todas las OLT y se rompe con cualquier cambio: se usa con plantillas probadas, tiempos de espera claros y verificación después de cada cambio.

### 04. SNMP: leer estados y potencias, y escuchar *traps*

El protocolo con que casi todas las OLT cuentan lo que ven: árboles de números, índices que esconden el puerto y avisos que llegan sin pedirlos.

- SNMP a fondo está en «NMS»: aquí, lo que necesita un gestor de OLT
- La analogía de la biblioteca con fichas numeradas: el OID es la signatura de cada dato
- Las MIB del fabricante: dónde está la potencia de cada ONT y su estado
- Índices que codifican marco, ranura, puerto y ONT, y cómo decodificarlos en cada marca
- `get`, `walk` y `bulkwalk`: cuánto cuesta leer un puerto entero
- *Traps*: la ONT que se cae o aparece sin configurar, avisada por la OLT
- SNMPv3 frente a comunidades en texto plano
- Por qué SNMP casi nunca se usa para configurar

**Laboratorios**

- Explorador de MIB: navega el árbol SNMP de una OLT simulada y encuentra la potencia de una ONT; luego decodifica su índice en marco/ranura/puerto/ONT
- *Walk* o *bulkwalk*: lee un puerto de 64 ONT con cada método y mira cuántos paquetes y cuánto tiempo cuesta

**Prácticas**

- Con pysnmp, lee los estados y potencias de un puerto de la OLT simulada y recibe un *trap* cuando apagas una ONT. Qué observar: el índice de cada fila y el tiempo entre el apagado y el aviso

**Lo que te llevas:** SNMP es para leer y escuchar; el índice de cada fila es una dirección que hay que saber decodificar por marca.

### 05. NETCONF, YANG, APIs REST y VOLTHA: las puertas modernas

Configurar con datos estructurados y transacciones en lugar de texto: los modelos YANG del Broadband Forum, las APIs de los fabricantes y la OLT abstraída por software.

- La analogía del formulario frente a la carta: datos con campos fijos en lugar de texto libre
- YANG: el modelo que dice qué se puede configurar y cómo se llama cada cosa
- NETCONF: leer y escribir configuración con `get-config`, `edit-config`, el almacén candidato y `commit`
- Los modelos del Broadband Forum para acceso (TR-383 y TR-385) y las extensiones de cada fabricante
- APIs REST de fabricantes y RESTCONF: más fáciles de usar, menos estándar
- VOLTHA y SEBA: la OLT convertida en un equipo sencillo que maneja un software abierto (proyectos de LF Broadband)
- Qué soporta cada OLT de verdad: la tabla que hay que armar antes de elegir puerta

**Laboratorios**

- La misma alta, tres puertas: autoriza una ONT por consola, por NETCONF y por REST en la OLT simulada, y compara mensajes, errores y qué pasa si falla a la mitad
- Explorador YANG: abre un modelo de acceso, recorre sus ramas y arma el XML de una ONT nueva; el validador te marca lo que falta

**Prácticas**

- Con ncclient, pide la configuración de la OLT simulada por NETCONF, cambia la descripción de una ONT en el almacén candidato y confirma con `commit`. Qué observar: que nada cambia hasta el `commit` y qué devuelve la OLT si el dato no cumple el modelo

**Lo que te llevas:** Cuando la OLT ofrece un modelo de datos y transacciones, se usan; la consola queda para lo que ninguna otra puerta permite.

### 06. El *driver* por marca: una interfaz, muchas traducciones

La pieza que convierte «autorizar esta ONT con este plan» en los comandos exactos de cada marca y firmware, y cómo se prueba sin una OLT real.

- La analogía del intérprete: el gestor habla un solo idioma y cada *driver* traduce
- La interfaz común en Python: `listar_ont`, `autorizar`, `aplicar_plan`, `leer_potencias`, `borrar`
- Capacidades: lo que una marca puede hacer y otra no, y cómo lo sabe el resto del gestor
- Versiones de firmware: el mismo comando que cambia de forma entre versiones
- Pruebas de contrato: cada *driver* pasa la misma batería contra su OLT simulada
- Grabar y reproducir: sesiones reales guardadas como casos de prueba
- Agregar una marca nueva: la lista de trabajo y cuánto cuesta

**Laboratorios**

- Traductor de órdenes: elige una orden («autorizar con plan de 500 Mbps») y mira lo que envía el *driver* de la marca A, el de la marca B y el de una versión vieja de firmware
- Batería de contrato: corre las pruebas sobre un *driver* nuevo, mira cuáles fallan y qué capacidad le falta

**Prácticas**

- Escribe el *driver* de la marca B a partir de la interfaz común y hazlo pasar la batería de pruebas de contrato del curso con pytest. Qué observar: qué pruebas fallan primero y por qué

**Lo que te llevas:** Todo lo que depende de la marca vive en el *driver*, detrás de una interfaz común y de una batería de pruebas que cada *driver* debe pasar.

## Parte 3 · El modelo y el trabajo

Lo que el gestor sabe de la red, cómo encuentra las ONT nuevas y cómo cambia la configuración sin dejarla a medias ni perder la cuenta.

### 07. El modelo de datos: OLT, tarjeta, puerto, ONT y servicio

Las entidades del gestor y sus relaciones, y la diferencia entre lo que debería estar configurado y lo que la OLT dice que tiene.

- La analogía del plano del edificio: pisos, departamentos y quién vive en cada uno
- Las entidades: OLT, tarjeta, puerto PON, ONT, perfil, plantilla de plan y puerto de servicio
- Identificar una ONT: número de serie, posición en el puerto y el identificador interno que no cambia
- Estado deseado y estado observado: dos columnas para el mismo dato
- Recursos que se agotan: números de ONT por puerto, VLAN y puertos de servicio, y cómo asignarlos sin choques
- El esquema en una base relacional (el SQL a fondo está en «Bases de datos») y la historia de cada cambio

**Laboratorios**

- Modelo vivo: haz clic en una OLT de Las Acacias, baja hasta una ONT y mira cada entidad con su estado deseado y observado
- Asignación de recursos: da de alta treinta ONT en el mismo puerto a la vez y mira qué pasa con y sin bloqueo al elegir el número libre

**Lo que te llevas:** El gestor guarda por separado lo que quiere y lo que ve; comparar las dos columnas es la base de todo lo demás.

### 08. Autodescubrimiento y autorización de ONT

La ONT recién conectada aparece sin configurar en algún puerto; el gestor la encuentra, la empareja con su orden de instalación y la autoriza.

- Cómo se autentica la ONT (número de serie o LOID) está en «ONT»; aquí, cómo se entera el gestor
- Encontrar las ONT sin configurar: sondear cada puerto o escuchar el *trap*
- Emparejar con la orden de instalación: número de serie, puerto esperado y lo que hacer si no coincide
- Autorización manual, semiautomática y automática
- Asignar el número de ONT, el perfil y los puertos de servicio
- Casos raros: la ONT en el puerto equivocado, la ONT duplicada y la que estaba autorizada en otra OLT
- Medir la instalación: tiempo desde que se conecta hasta que navega

**Laboratorios**

- Descubrimiento en vivo: conecta ONT en distintos puertos de la OLT simulada y mira cómo aparecen en la lista con sondeo cada minuto y con *traps*
- Emparejar: autoriza diez ONT nuevas contra sus órdenes, incluida una en el puerto equivocado y una que no tiene orden, y decide qué hacer con cada una

**Prácticas**

- Escribe la tarea que recorre los puertos de la OLT simulada, encuentra las ONT sin configurar y autoriza las que tienen orden. Qué observar: qué pasa si la corres dos veces seguidas

**Lo que te llevas:** Una ONT nueva se autoriza solo cuando coincide con una orden; lo que no coincide se muestra, no se adivina.

### 09. Plantillas de planes: de «500 Mbps» a los comandos de cada marca

El plan comercial escrito una sola vez, en el idioma del gestor, y traducido a los perfiles de cada marca y firmware.

- Perfiles de línea, de servicio y de tráfico en una línea (a fondo en «OLT»)
- La plantilla del gestor: servicios, VLAN, canales y velocidades en un formato neutro
- Los planes de 200 y 500 Mbps de Fibra Ejemplo escritos como plantillas
- De la plantilla a la marca: perfiles que ya existen en la OLT o que hay que crear
- Versiones de plantilla: qué pasa con los clientes que tienen la versión anterior
- Cambiar una plantilla para miles de clientes: por lotes, con piloto y verificación
- La velocidad que siente el cliente la limita el BNG (en «BNG»): qué se configura en la OLT y qué no

**Laboratorios**

- Editor de plantillas: arma el plan de 500 Mbps y mira, en vivo, los comandos que genera para la marca A y los que genera para la marca B
- Nueva versión: cambia una VLAN en la plantilla y mira cuántos clientes quedan en la versión vieja y qué lote conviene migrar primero

**Lo que te llevas:** El plan se escribe una vez en el idioma del gestor; los perfiles de cada marca son una traducción generada, no una copia a mano.

### 10. Tareas idempotentes, transacciones y vuelta atrás

Cómo se ejecuta un cambio para que repetirlo no rompa nada, una falla a la mitad no deje basura y siempre se pueda volver al estado anterior.

- La analogía del interruptor y el timbre: apretar dos veces el interruptor no cambia nada, el timbre suena dos veces
- Idempotencia: «que la ONT quede así» en lugar de «agrega esto»
- La cola de trabajos: estados, reintentos con espera creciente y trabajos que mueren
- Una OLT, una fila: bloqueos para que dos trabajos no la configuren a la vez
- Transacciones de verdad (NETCONF con `commit`) y transacciones de mentira (la consola)
- Vuelta atrás: pasos de compensación cuando la OLT no sabe deshacer
- Bibliotecas de colas en Python, como Celery, RQ o Dramatiq, como ejemplos

**Laboratorios**

- Cola con fallas: lanza cincuenta altas, provoca cortes de conexión y tiempos de espera en la OLT simulada, y mira los reintentos, los trabajos muertos y las ONT que quedan a medias con y sin idempotencia
- Vuelta atrás: corta un alta en cada paso posible y mira qué compensación deshace lo hecho

**Prácticas**

- Convierte la tarea de alta en idempotente y córrela tres veces seguidas contra la OLT simulada, cortando la conexión a la mitad de la segunda. Qué observar: que al final la ONT queda igual que si se hubiera corrido una sola vez

**Lo que te llevas:** Cada tarea describe el estado final y puede repetirse sin daño; si la OLT no tiene transacciones, el gestor lleva la cuenta para deshacer.

### 11. Reconciliación: cuando el inventario y la OLT no dicen lo mismo

Los cambios hechos a mano, las tareas fallidas y las OLT reemplazadas hacen que la realidad se aparte del inventario; el gestor la detecta y decide quién tiene razón.

- La analogía del inventario de la bodega: lo que dice la planilla y lo que hay en el estante
- De dónde sale la deriva: el técnico que entra por consola, la tarea que murió, la OLT restaurada de un respaldo viejo
- Leer la configuración completa de una OLT y compararla con el inventario
- Tipos de diferencia: falta en la OLT, sobra en la OLT y está distinta
- Quién gana: corregir la OLT, corregir el inventario o pedir a una persona que decida
- Reconciliar todo el tiempo o cada noche: costo y riesgo
- El reporte de deriva como indicador de salud del proceso

**Laboratorios**

- Detector de deriva: haz cambios a mano en la consola de la OLT simulada y mira cómo aparecen en el reporte del gestor, clasificados por tipo
- Quién gana: para cada diferencia elige corregir la OLT, el inventario o escalar, y mira el resultado y los clientes afectados

**Prácticas**

- Escribe la comparación entre el inventario y la configuración leída de la OLT simulada y genera el reporte de diferencias. Qué observar: cuántas diferencias son de verdad y cuántas son formatos distintos del mismo dato

**Lo que te llevas:** La OLT y el inventario se comparan siempre; cada diferencia tiene una regla de quién gana, y las dudosas las decide una persona.

## Parte 4 · El gestor y los demás sistemas

El gestor recibe órdenes del negocio y comparte la ONT con el ACS y la sesión con el BNG: los contratos entre sistemas valen tanto como el código.

### 12. La API: altas, bajas, cambios de plan y mudanzas

La puerta por la que el BSS, el OSS o el orquestador le piden trabajo al gestor, y cómo se diseña para órdenes que tardan y que a veces fallan.

- El diseño de APIs en general está en «Backend y APIs»: aquí, las órdenes de un gestor de OLT
- Las operaciones del negocio: alta, baja, cambio de plan, suspensión, mudanza y reemplazo de ONT
- Órdenes que tardan: aceptar, devolver un número de seguimiento y avisar al terminar
- Claves de idempotencia: la misma orden enviada dos veces es una sola alta
- Errores que el negocio entiende: «la ONT no apareció» en lugar de un volcado de la consola
- Las APIs abiertas de TM Forum para órdenes de servicio, como referencia
- La mudanza paso a paso: baja en una OLT y alta en otra, sin dejar al cliente sin nada ni con dos

**Laboratorios**

- Consola de la API: manda altas, cambios de plan y mudanzas al gestor simulado, repite una orden y mira cómo responde, cómo avanza y qué aviso llega al final
- Mudanza con falla: corta la conexión con la OLT de destino a la mitad de una mudanza y mira en qué estado queda el cliente y cómo se recupera

**Prácticas**

- Agrega al esqueleto del gestor un recurso `POST /ordenes` con FastAPI que acepte una alta, la ponga en la cola y devuelva un número de seguimiento. Qué observar: qué responde si mandas la misma orden dos veces con la misma clave

**Lo que te llevas:** El negocio pide resultados, no comandos: la API acepta la orden, la sigue y avisa, y repetirla nunca duplica nada.

### 13. Con el ACS y el BNG: el alta completa entre sistemas

La OLT deja la ONT en línea, el ACS configura el equipo de la casa y el BNG abre la sesión: qué dato comparte el gestor con cada uno y en qué orden.

- Las tres mitades del alta: la ONT en la OLT, el equipo en el ACS y la sesión en el BNG
- TR-069 y el ACS en una línea (a fondo en «Gestión remota de equipos»): qué le avisa el gestor y cuándo
- El número de serie como llave común entre el gestor, el ACS y el inventario
- La identificación de línea que la OLT agrega y que el BNG y RADIUS usan para saber de qué casa es (sesiones y RADIUS en «BNG»; su automatización en «Automatizar el BNG»)
- Corte y reconexión: casi siempre en RADIUS y el BNG con CoA (el código está en «Automatizar el BNG»); cuándo un operador lo hace en la OLT y qué cuesta
- Un solo servicio de órdenes, dos destinos: qué parte de un cambio de plan va al gestor de OLT y qué parte va a RADIUS
- Diagnóstico cruzado: la potencia del gestor, la sesión del BNG y el Wi-Fi del ACS en una sola vista

**Laboratorios**

- El alta completa: sigue una orden por el gestor, el ACS y el BNG simulados; cambia el orden de los pasos o rompe la llave común y mira dónde se queda el cliente
- Vista única: un cliente llama sin servicio; junta los datos de los tres sistemas y decide si es la fibra, la sesión o el Wi-Fi

**Lo que te llevas:** Cada sistema configura su parte y comparten una llave: el gestor deja la ONT en línea y avisa, no hace el trabajo del ACS ni del BNG.

## Parte 5 · A escala y en producción

Vigilar cientos de OLT sin saturarlas, proteger un programa que puede cambiar toda la red y mantenerlo en marcha mientras las marcas y el propio gestor cambian.

### 14. Colectar potencias, estados y alarmas sin saturar las OLT

Cada cuánto preguntar, a cuántas OLT a la vez y qué hacer con los datos, para tener el tablero al día sin que la OLT se queje.

- La analogía del inspector que recorre los pisos: no puede estar en todos a la vez
- La CPU de la tarjeta de control es poca: cuánto aguanta una OLT de consultas
- Sondeo con calendario: potencias cada quince minutos, estados cada minuto y lo que puede esperar
- Concurrencia con `asyncio`: muchas OLT a la vez, pocas sesiones por OLT
- *Traps* y telemetría por suscripción (gNMI y NETCONF): que la OLT avise en lugar de preguntarle
- Guardar las series de tiempo y no guardar de más
- Del dato a la alarma útil: umbrales y alarmas que se repiten (las alarmas de toda la red están en «NMS»)

**Laboratorios**

- Planificador del colector: mueve el número de OLT, el intervalo y la concurrencia, y mira la carga en cada OLT y qué tan viejo queda el dato del tablero
- Tablero de potencias: mira las 512 ONT de Las Acacias con su potencia y su historia, y encuentra el puerto con una fibra que se está degradando

**Prácticas**

- Escribe un colector con `asyncio` que lea las potencias de diez OLT simuladas con un límite de sesiones por OLT. Qué observar: el tiempo total con concurrencia 1, 5 y 20, y cuándo empiezan los errores

**Lo que te llevas:** Se pregunta lo justo, cada lo justo y a pocas puertas por OLT; lo urgente lo avisa la OLT.

### 15. Seguridad: credenciales, roles, auditoría y varios clientes

Quien entra al gestor puede cambiar todas las OLT: credenciales en una bóveda, permisos por rol, cada comando registrado y, si es un servicio para varios operadores, cada uno aislado del otro.

- El riesgo en una frase: un gestor comprometido es una red de acceso comprometida
- Credenciales de las OLT en una bóveda, nunca en el código ni en la base de datos
- Roles y permisos: quién ve, quién autoriza, quién cambia planes y quién borra
- Auditoría de cada comando: quién pidió qué, qué se envió y qué respondió la OLT
- Llegar a las OLT: redes de gestión, túneles y agentes dentro de la red del operador
- Multi-cliente: cuando el gestor es un servicio en la nube para muchos operadores y uno no puede ver al otro
- La seguridad de la OLT misma está en «OLT», y la de las aplicaciones en general en «Seguridad informática»

**Laboratorios**

- Matriz de roles: asigna permisos a cinco perfiles de usuario y mira qué acciones quedan permitidas y cuáles bloqueadas
- Auditoría: una ONT dejó de funcionar a las tres de la mañana; busca en el registro quién la tocó, qué comando se envió y desde dónde
- Fuga entre clientes: en un gestor multi-cliente, quita el filtro de cliente de una consulta y mira qué datos de otro operador aparecen

**Lo que te llevas:** Ninguna credencial a la vista, cada acción con un dueño y un registro, y cada cliente encerrado en sus datos.

### 16. Escala, alta disponibilidad, pruebas y el día a día del gestor

Pasar de veinte OLT a quinientas, que una caída del gestor no apague nada, probar contra OLT simuladas y convivir con firmwares y versiones que cambian.

- Escalar: más trabajadores, colas separadas por tipo de trabajo y la base de datos como límite
- Alta disponibilidad: si el gestor se cae, las ONT siguen navegando; lo que se pierde es la capacidad de cambiar
- La pirámide de pruebas: unidades, *drivers* contra OLT simuladas, y un laboratorio con una OLT real antes de producción
- La matriz de compatibilidad: marca, modelo y versión de firmware frente a versión del gestor
- Cuando un fabricante publica firmware nuevo: probar el *driver* antes de que llegue a la red
- Actualizar el propio gestor sin perder trabajos en la cola
- Empaquetar y desplegar (contenedores y entrega continua en «DevOps») y vigilar al propio gestor

**Laboratorios**

- Crece la red: sube de 20 a 500 OLT y mira dónde aparece primero el cuello de botella (trabajadores, cola, colector o base de datos) y qué cambio lo resuelve
- Matriz de compatibilidad: actualiza el firmware de una OLT de la marca B y mira qué pruebas del *driver* fallan antes de que el cambio llegue a producción
- El gestor se cae: apágalo con cincuenta trabajos en la cola y mira qué pasa con las ONT en servicio y con los trabajos al volver

**Prácticas**

- Levanta tres OLT simuladas en procesos aparte, con Python y sin instalar nada más, y corre la batería completa de pruebas del gestor. Qué observar: qué pruebas dependen del firmware de la OLT simulada

**Lo que te llevas:** El gestor se diseña para crecer por piezas, caerse sin afectar a los clientes y no tocar una OLT con un *driver* que no pasó sus pruebas.
