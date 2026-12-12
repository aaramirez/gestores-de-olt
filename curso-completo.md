# Gestores de OLT: el software que administra la red de fibra

> Cómo se diseña y se construye el software que administra muchas OLT de varias marcas: la arquitectura, las formas de hablar con cada equipo (consola, SNMP, NETCONF/YANG y APIs), los traductores por marca, el modelo de datos, el autodescubrimiento de ONT, las plantillas de planes, las tareas idempotentes, la reconciliación, la API hacia los demás sistemas, la seguridad, la escala y las pruebas, con Python.

Autor: Alexander A. Ramírez M.. Licencia: CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es). Sitio: https://aaramirez.github.io/gestores-de-olt/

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

---

# Qué hace un gestor de OLT y qué no

*Un operador con OLT de dos marcas termina con un técnico que se sabe los comandos de cada una y altas que dependen de quién está de turno. Este capítulo dibuja el programa que pone todas esas OLT detrás de una sola pantalla y una sola API, y marca dónde termina su trabajo.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html.

Un jueves a las once de la mañana, Jorge, técnico de campo de Fibra Ejemplo, termina de instalar la fibra en una casa nueva de Las Acacias. Conecta la ONT, la luz verde parpadea y llama a la central: «Ya está enchufada, ¿me la autorizan?». En la central, la persona que sabe los comandos de la `OLT-NORTE-1` está en otra llamada. Cuando por fin se conecta, busca la ONT nueva, copia el número de serie a mano, elige el perfil del plan de memoria y escribe tres comandos. Jorge espera veinticinco minutos en la sala del cliente, con el café ya frío.

La misma tarde, en otra casa, la OLT es la `OLT-NORTE-3`, de otra marca. Los comandos son otros, la forma de escribir el puerto es otra y el único que los domina está de vacaciones. La instalación queda «pendiente de activación» hasta el lunes.

Nada de esto es un problema de fibra. La luz llega, la ONT está bien y el plan está vendido. Es un problema de **software**: no hay un programa que sepa hablar con las dos marcas, que encuentre solo la ONT nueva, que sepa qué plan compró el cliente y que deje constancia de lo que hizo. Ese programa se llama **gestor de OLT** (*OLT manager*), y este curso enseña a diseñarlo y construirlo.

En Fibra Ejemplo, el encargo le cae a un equipo pequeño: **Valentina**, la líder técnica del gestor; **Tomás**, el desarrollador que se va a pelear con la marca B, e **Irene**, de seguridad, que desde el primer día pregunta quién va a poder tocar qué. Los vas a acompañar los dieciséis capítulos, desde la primera conexión por SSH hasta el gestor en producción.

*Diagrama: **Dónde estamos.** Tres franjas. A la derecha, los sistemas del negocio (BSS, OSS y orquestador) y los de operación (NMS y ACS), que piden o reciben datos. En el medio, el gestor de OLT, la pieza resaltada de este curso: una sola API hacia arriba y un traductor por marca hacia abajo. A la izquierda, la red de acceso: las OLT de las marcas A y B en la central y, al otro lado de la fibra, las ONT de las casas. Las flechas grises son lo que el gestor no hace: el ACS configura el equipo de la casa por su cuenta y el BNG maneja la sesión del cliente.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html#01-diagrama-1))

## La OLT en una línea

La **OLT** (*Optical Line Terminal*, terminal de línea óptica) es el equipo de la central que enciende la fibra de cientos de casas. Tiene **tarjetas** (*line cards*) con varios **puertos PON** (*Passive Optical Network*, red óptica pasiva): cada puerto manda luz por una fibra que se divide con **splitters** (divisores ópticos) hasta llegar a decenas de casas. En cada casa, una **ONT** (*Optical Network Terminal*, terminal de red óptica) convierte la luz en Internet, voz y televisión. La tecnología que usan Fibra Ejemplo y casi todos los operadores de la región es **GPON** (*Gigabit-capable PON*, PON con capacidad de gigabits), la norma UIT-T G.984.

En Las Acacias, la OLT es la `OLT-NORTE-1`. Su tarjeta 5 lleva los 8 puertos del barrio, con 64 casas posibles por puerto. Elena Paredes, la primera clienta del barrio, es la ONT 1 del puerto 3 de esa tarjeta: en la notación de la OLT, `0/5/3/1` (marco 0, ranura 5, puerto 3, ONT 1). Carmen Díaz es la ONT 5 del mismo puerto, `0/5/3/5`.

Lo que importa para este curso es cómo se le habla. Cada OLT trae su propia **CLI** (*Command Line Interface*, interfaz de línea de comandos): una consola donde se escriben órdenes de texto. Y cada marca inventó la suya. Así se autoriza una ONT nueva en cada una de las dos marcas inventadas de Fibra Ejemplo:

```
# Marca A (OLT-NORTE-1)
ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500

# Marca B (OLT-NORTE-3)
onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500
```

Una dice `ont`, la otra `onu`; una separa la ONT con un espacio, la otra con dos puntos; una dice `profile`, la otra `service-profile`. Multiplica esas diferencias por cada operación (listar, borrar, cambiar plan, leer potencia) y por cada versión de firmware, y tienes el problema que resuelve el gestor. La OLT por dentro, sus perfiles y cómo transporta el tráfico están en el curso [OLT: la cabecera de la red de fibra](https://aaramirez.github.io/olt/temario.html); aquí la tratamos como una caja que obedece comandos y devuelve texto o datos.

## La analogía del control remoto universal

> **Imagínalo así.** Piensa en una casa con un televisor de una marca, un equipo de sonido de otra y un decodificador de una tercera. Cada uno trae su control, con botones distintos para lo mismo. Un **control remoto universal** pone un solo juego de botones («subir volumen», «canal 5», «apagar») y por dentro sabe qué señal infrarroja entiende cada aparato. Cuando compras un televisor nuevo, no cambias tu manera de usar el control: le enseñas el código de la marca nueva.

Un gestor de OLT es ese control. Hacia arriba ofrece un solo juego de botones: «autorizar esta ONT con este plan», «dame la potencia de este puerto», «cambia el plan de esta casa». Hacia abajo tiene un **traductor por marca** (en el curso lo llamamos ***driver***, el nombre que se usa en el trabajo) que convierte cada botón en los comandos exactos de la marca A o de la marca B. Cuando el operador compra OLT de una tercera marca, el resto del gestor no cambia: se escribe un *driver* nuevo.

La analogía tiene un límite que conviene ver desde ya. Un control remoto manda la señal y no se entera de si el televisor la obedeció. Un gestor sí tiene que enterarse: lee después de escribir, guarda lo que debería haber en cada OLT y lo compara con lo que hay. Esa parte, que el control remoto no tiene, es la mitad del curso.

*Diagrama: **El control remoto universal de las OLT.** Arriba, los botones comunes que ve cualquier sistema o persona: autorizar, cambiar plan, leer potencias, borrar. En el medio, el gestor con un *driver* por marca. Abajo, las dos OLT de Fibra Ejemplo con el comando que recibe cada una para el mismo botón «autorizar»: `ont add 0/5/3 9 sn …` en la marca A y `onu set 1/1/3:6 serial …` en la marca B. La flecha de vuelta, que un control de televisor no tiene, es la lectura que confirma que el cambio quedó hecho.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html#01-diagrama-2))

## Lo que hace un gestor

Un gestor de OLT, de los que se compran o de los que se construyen, hace seis trabajos. Este curso los construye uno por uno.

| Trabajo | Qué es | Ejemplo en Las Acacias | Capítulos |
|---|---|---|---|
| **Inventario** (*inventory*) | Saber qué OLT, tarjetas, puertos y ONT hay, y qué debería estar configurado en cada una | «En `0/5/3` deberían estar 26 ONT, la 5 es de Carmen con Hogar 500 + Voz» | 7 y 11 |
| **Descubrimiento y alta** | Encontrar la ONT recién conectada, emparejarla con su orden de instalación y autorizarla | La ONT que conectó Jorge aparece sin configurar en `0/5/3` y coincide con una orden | 8 |
| **Planes** | Traducir «Hogar 500» a los perfiles de cada marca y firmware | La misma plantilla genera los comandos de la marca A y de la marca B | 9 |
| **Potencias y estados** | Leer cuánta luz recibe cada ONT y si está en línea | Carmen recibe −21,4 dBm; dentro del rango −8 a −27 dBm de la clase B+ | 4 y 14 |
| **Alarmas** | Escuchar lo que la OLT avisa: ONT caída, ONT nueva, potencia fuera de rango | La OLT avisa a las 4:40 que una ONT de `0/5/3` perdió la luz | 4 y 14 |
| **API** (*Application Programming Interface*, interfaz de programación de aplicaciones) | La puerta por la que otros programas le piden trabajo | El OSS pide «alta de la orden `OS-77120`» y recibe un número de seguimiento | 12 |

Debajo de los seis está el mismo músculo: **hablar con cada OLT por la puerta que tenga**. Algunas solo ofrecen la consola por **SSH** (*Secure Shell*, intérprete seguro), un canal cifrado para escribir comandos a distancia (capítulo 3). Casi todas responden por **SNMP** (*Simple Network Management Protocol*, protocolo simple de gestión de red) para leer estados y potencias (capítulo 4). Las más nuevas aceptan **NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red) o una API REST (capítulo 5). El gestor esconde esas puertas detrás de sus *drivers* (capítulo 6).

## Lo que no hace

Un gestor de OLT crece mal cuando empieza a hacer el trabajo de otros. Cada sistema del operador tiene un dueño, y el gestor tiene que saber dónde termina el suyo.

- **No monitorea toda la red.** El **NMS** (*Network Management System*, sistema de gestión de red) vigila routers, enlaces, energía y servidores, unas 250 piezas en Fibra Ejemplo. El gestor ve las OLT y lo que ellas ven, y le pasa sus alarmas al NMS. El monitoreo a fondo está en el curso [NMS: la gestión de red](https://aaramirez.github.io/nms/temario.html).
- **No vende ni factura.** El **BSS** (*Business Support Systems*, sistemas de soporte del negocio) tiene el catálogo, los contratos y las facturas. Para el gestor, «Hogar 500» es una plantilla técnica, no un precio. Está en [BSS: los sistemas del negocio del operador](https://aaramirez.github.io/bss/temario.html).
- **No orquesta el servicio de punta a punta.** El **OSS** (*Operations Support Systems*, sistemas de soporte de la operación) y su **orquestador** (*orchestrator*), el programa que reparte una orden entre todos los sistemas que la tocan, deciden que un alta es «primero la OLT, después el ACS y RADIUS, al final la verificación». El gestor hace la primera parte y avisa. Está en [OSS: los sistemas que operan la red](https://aaramirez.github.io/oss/temario.html).
- **No configura el Wi-Fi de la casa.** Eso lo hace el **ACS** (*Auto Configuration Server*, servidor de autoconfiguración) con **TR-069**, la norma del Broadband Forum para gestionar el equipo del cliente. Está en [Gestión remota de equipos](https://aaramirez.github.io/gestion-remota-de-equipos/temario.html).
- **No abre, corta ni cambia la sesión del cliente.** Eso lo hace el **BNG** (*Broadband Network Gateway*, pasarela de red de banda ancha), el equipo que da la dirección IP y aplica la velocidad del plan, junto con **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), el servidor que dice quién puede navegar y con qué plan. El corte por falta de pago, casi siempre, se hace ahí. Están en [BNG: la puerta de banda ancha](https://aaramirez.github.io/bng/temario.html), y el software que los automatiza, en [Automatizar el BNG](https://aaramirez.github.io/automatizacion-del-bng/temario.html).

Míralo en una sola alta. Cuando Carmen contrató Hogar 500 + Voz, su pedido pasó por cinco sistemas, y el gestor de OLT hizo uno de los pasos.

*Diagrama: **Un alta, cinco sistemas.** Participantes de izquierda a derecha: BSS, orquestador del OSS, gestor de OLT, la `OLT-NORTE-1`, el ACS y RADIUS con el BNG; el tiempo corre hacia abajo. ① El BSS entrega el pedido al orquestador. ② El orquestador le pide al gestor «alta de `EJMP0002D214` en `0/5/3`, plan Hogar 500 + Voz» y ③ recibe un número de seguimiento. ④ El gestor traduce y manda los comandos a la OLT; ⑤ la OLT confirma y ⑥ el gestor lee para verificar. ⑦ El gestor avisa al orquestador que la ONT está en línea. ⑧ y ⑨ El orquestador sigue con el ACS (Wi-Fi y voz de la casa) y con RADIUS (la cuenta y el plan de velocidad). A la derecha, la franja resaltada marca la parte que es del gestor.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html#01-diagrama-3))

Pon a prueba la frontera. Algunas tareas son claras; otras, como «ver por qué Carmen no navega», tocan a varios sistemas y conviene saber cuál mira primero.

> **Laboratorio interactivo: ¿Quién lo hace?**
>
> Elige una tarea de la lista y asígnala al sistema que le toca: gestor de OLT, NMS, BSS, OSS y orquestador, ACS o BNG y RADIUS. Cada respuesta explica por qué. Al terminar las quince, mira cuántas son del gestor y cuáles comparte con otro sistema.
>
> 1. Elige una tarea. 2. Elige el sistema que la hace.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html#01-lab-1

> **En la práctica.** En la vida real la frontera se borra por comodidad. El NMS «ya tiene SNMP con las OLT», así que alguien le agrega un botón para autorizar ONT. El gestor «ya sabe de clientes», así que alguien le pone un botón de corte. Un año después hay dos sistemas que configuran las OLT y nadie sabe cuál tiene la verdad. La regla que conviene escribir el primer día: **un solo sistema escribe en las OLT**, y los demás le piden.

## Gestores del mercado, como ejemplos públicos

Antes de construir uno, conviene mirar lo que ya existe. Hay tres familias, y todas aparecen aquí solo como ejemplos públicos del mercado:

- **Los sistemas de cada fabricante.** Cada marca grande de OLT vende o entrega su propio software de gestión: Huawei tiene iMaster NCE, Nokia tiene Altiplano, ZTE tiene NetNumen. Conocen a fondo su propia marca, incluidas funciones que nadie más maneja, pero casi nunca a la competencia.
- **Los gestores multimarca.** Programas que hablan con OLT de varios fabricantes y muestran todo con la misma pantalla. Un ejemplo conocido es **SmartOLT**, un servicio en la nube: el operador conecta sus OLT a la plataforma del proveedor y trabaja desde el navegador. Es un **SaaS** (*Software as a Service*, software como servicio): no se instala, se paga por uso. Hay otros comerciales y muchos desarrollos propios de operadores.
- **La OLT abierta.** **VOLTHA** (*Virtual OLT Hardware Abstraction*, abstracción virtual del hardware de la OLT), un proyecto de código abierto que hoy cuida LF Broadband, convierte la OLT en un equipo sencillo que maneja un software abierto en servidores comunes. Cambia la pregunta: ya no es «cómo le hablo a cada marca», sino «qué OLT soporta este software». El capítulo 5 lo mira de cerca.

Todos hacen, con más o menos pulido, los seis trabajos de la tabla anterior. Lo que cambia es quién es dueño del código y del dato, cuántas marcas soportan y cuánto cuesta cada ONT gestionada.

### Práctica (en el navegador): Lee la API de un gestor de OLT del mercado

Vas a mirar la documentación pública de la API de un gestor multimarca y reconocer en ella los seis trabajos del capítulo. Solo se lee: no necesitas cuenta ni vas a llamar a ningún servicio.

1. Abre [api.smartolt.com](https://api.smartolt.com/), la documentación pública de la API de SmartOLT, un ejemplo del mercado.
2. Recorre el índice de operaciones. Anota en una lista tres operaciones que sean de **inventario** (listar OLT, tarjetas o puertos), tres de **alta** (ONT sin configurar, autorizar) y dos de **potencias o estados**.
3. Busca una operación que **no** sea de la OLT, por ejemplo algo del Wi-Fi de la casa, y anota qué sistema del capítulo debería ser su dueño.
4. Abre después la documentación de [VOLTHA](https://docs.voltha.org/) y busca cómo se llama ahí la acción de autorizar una ONT.

**Qué observar:** las operaciones se agrupan casi igual que la tabla de los seis trabajos, aunque cada producto les ponga otro nombre. Fíjate en cómo identifica cada API a una ONT (número de serie, posición o un identificador propio) y en si las operaciones de alta devuelven el resultado al momento o un número para consultar después: las dos decisiones vuelven en los capítulos 7 y 12. La documentación de un producto comercial puede cambiar o pedir registro en el futuro; si pasa, usa la de VOLTHA.

## Construir o comprar

Antes de escribir una línea de código, Valentina tuvo que defender la decisión frente al comité. Estos son los cinco criterios que usó, y que sirven para cualquier operador:

1. **Marcas soportadas.** Un gestor comprado sirve si soporta todas tus marcas y modelos, incluidas las versiones de firmware que tienes en la red. Uno propio soporta lo que tu equipo sea capaz de escribir y probar.
2. **Control del dato.** El inventario de ONT, las potencias y la historia de cada cambio son datos del operador. En un servicio en la nube viven en servidores ajenos; hay que preguntar cómo se exportan y qué pasa al terminar el contrato.
3. **Costo por ONT.** Los servicios suelen cobrar por ONT gestionada y por mes. Con pocas ONT es barato; con cien mil, la cuenta mensual pesa. Construir tiene un costo fijo alto (el equipo) y un costo por ONT casi cero.
4. **Dependencia del proveedor** (*vendor lock-in*, encierro con el proveedor). Si el proveedor sube el precio, cambia la API o deja de existir, ¿cuánto cuesta salir?
5. **Equipo para mantenerlo.** Un gestor propio no se termina: cada firmware nuevo, cada marca nueva y cada falla de madrugada son trabajo. Sin al menos dos personas que lo conozcan, el gestor propio es otro «único que sabe los comandos».

*Diagrama: **Construir, comprar un servicio o usar el sistema del fabricante.** Una tabla de tres columnas y cinco filas, una por criterio. El sistema del fabricante gana en profundidad con su marca y pierde en multimarca. El servicio multimarca gana en arranque rápido y pierde en control del dato y en costo cuando crece la red. El gestor propio gana en control y en costo por ONT a gran escala, y pierde en tiempo de arranque y en la necesidad de un equipo estable. Los puntos verdes y naranjas marcan la ventaja y la desventaja de cada camino.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html#01-diagrama-4))

No hay una respuesta única: depende del tamaño de la red, del número de marcas y del equipo que se puede sostener. Mueve los números y mira cuándo conviene cada camino.

> **Laboratorio interactivo: Construir o comprar**
>
> Mueve el número de OLT, de marcas, de ONT gestionadas y de personas en el equipo de desarrollo. Mira el costo acumulado de cada camino a tres años y en qué mes se cruzan las curvas. Los precios son supuestos del laboratorio, no los de ningún proveedor: cámbialos y mira cómo cambia la decisión.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html#01-lab-2

Con los números de Fibra Ejemplo que trae el laboratorio (48 OLT, cien mil ONT y dos marcas), el gestor propio le gana al servicio multimarca antes de los tres años, pero no a los sistemas de cada fabricante. Lo que inclinó la decisión fue lo que la planilla no mide: una sola API para el OSS en lugar de una por marca, el inventario en casa y la libertad de comprar OLT de una tercera marca sin cambiar de herramienta.

> **Un caso real.** Un operador FTTH de la región empezó con un gestor en la nube cuando tenía dos OLT y pocos miles de clientes: en una semana estaba autorizando ONT desde el navegador. Tres años después tenía tres marcas, decenas de OLT y una factura mensual que crecía con cada cliente. Lo que lo llevó a construir el suyo no fue solo el precio: necesitaba que el alta la disparara su propio sistema de órdenes, sin una persona copiando números de serie entre pantallas, y la API del servicio no cubría todos sus modelos. Mantuvo el servicio un año más mientras su gestor propio crecía OLT por OLT. La lección que repiten estos operadores: la decisión no es para siempre, y la migración cuesta menos si el inventario siempre fue tuyo.

## Fibra Ejemplo decide construir el suyo

Fibra Ejemplo tiene unos cien mil clientes de fibra en tres ciudades, ocho centrales y 48 OLT de dos marcas, que en el curso llamamos **marca A** y **marca B**. Las Acacias, el barrio de 512 casas de la central Norte, ya está encendido: unas 205 ONT el primer año, todas en la tarjeta 5 de la `OLT-NORTE-1`.

El comité aprobó construir, con una condición: empezar chico. El gestor arranca con las **20 OLT de las centrales Norte, Centro y Sur**, de las dos marcas, y crece a las 48 cuando haya probado que no rompe nada. De ahí el lema del proyecto: **veinte OLT, dos marcas y un solo botón de «autorizar»**.

Lo que el equipo tiene al empezar:

- La `OLT-NORTE-1`, de la **marca A**, con firmware `A-5.2`. Es la de Las Acacias, con Elena en `0/5/3/1` y Carmen en `0/5/3/5`.
- La `OLT-NORTE-3`, de la **marca B**, con firmware `B-21.4`. Escribe sus posiciones de otra forma: `1/1/3:5` es la ONT 5 del puerto 3.
- Una **red de gestión** separada de la de clientes, `10.10.0.0/16`, por donde se llega a la consola y al SNMP de cada OLT. En ella, las VLAN del barrio ya están definidas: 100 para Internet, 30 para voz, 40 para televisión y 50 para gestión.
- Un sistema de órdenes en el OSS que hoy imprime la orden (`OS-77120` fue el alta de Carmen; `OS-80455`, el cambio de plan de Elena de Hogar 200 a Hogar 500) y una persona que la teclea en la OLT.
- Una planilla con las ONT de cada puerto, que nadie actualiza desde hace meses.

Lo que quiere lograr en un año:

1. Que un alta tome minutos, no horas, sin que nadie escriba un comando.
2. Que el inventario diga lo mismo que las OLT, y que cuando no lo diga, el gestor lo note.
3. Las potencias de cada ONT cada quince minutos, sin que la OLT se queje.
4. Una API para que el OSS le pida altas, bajas, cambios de plan y mudanzas.
5. Que Irene pueda responder, para cada comando que llegó a una OLT, quién lo pidió y por qué.

*Diagrama: **El recorrido del curso.** Cinco paradas de izquierda a derecha, una por parte. El mapa (capítulos 1 y 2): qué hace el gestor y de qué piezas está hecho. Hablar con la OLT (3 a 6): consola, SNMP, NETCONF y APIs, y el *driver* por marca. El modelo y el trabajo (7 a 11): inventario, descubrimiento, plantillas de planes, tareas que se pueden repetir y reconciliación. El gestor y los demás sistemas (12 y 13): la API y el alta completa con el ACS y el BNG. A escala y en producción (14 a 16): colectar sin saturar, seguridad y operación. Debajo de cada parada, lo que tiene Fibra Ejemplo al terminarla, de «20 OLT y una planilla» a «48 OLT detrás de una API».* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html#01-diagrama-5))

Cada capítulo agrega una pieza a un mismo proyecto en Python, con OLT simuladas que corren en tu computadora y responden como lo harían las de la marca A y la marca B. En el capítulo 2 lo descargas y das tu primera alta. Si Python es nuevo para ti, lo básico está en [Programación en Python](https://aaramirez.github.io/programacion-python/temario.html); si quieres repasar qué es una API antes del capítulo 12, en [Backend y APIs](https://aaramirez.github.io/backend/temario.html). Y si quieres ver el gestor en el mapa de todo el operador, el capítulo 29 de [Cómo funciona un telco](https://aaramirez.github.io/telco/29-las-plataformas-de-gestion-en-la-practica.html) lo pone al lado del ACS y del NMS en una página.

La frontera que Valentina dibujó en la primera reunión, y con la que cierra este capítulo, es la que sostiene todo lo demás: **el gestor de OLT es dueño de la configuración de las OLT y de lo que ellas ven; todo lo demás lo pide o lo entrega por una API.**

### Pruébate

- **¿Qué problema resuelve un gestor de OLT que no resuelve tener buenos técnicos?**
  Respuesta: Pone todas las marcas detrás de una sola forma de pedir las cosas, encuentra y autoriza las ONT sin que nadie copie números de serie, guarda lo que debería haber en cada OLT y deja registro de cada cambio. Con buenos técnicos, el conocimiento sigue en la cabeza de pocas personas y cada alta depende de quién está de turno.
- **¿Qué tiene un gestor que un control remoto universal no tiene?**
  Respuesta: La vuelta: lee después de escribir para confirmar que el cambio quedó hecho, y compara lo que debería haber en cada OLT con lo que hay.
- **Una clienta no navega por una factura vencida. ¿Qué sistema la corta, casi siempre?**
  Respuesta: RADIUS y el BNG, que manejan la sesión. El gestor de OLT no corta por falta de pago en el caso normal.
- **¿Quién cambia el nombre del Wi-Fi de una casa: el gestor de OLT o el ACS?**
  Respuesta: El ACS, con TR-069. El gestor deja la ONT en línea y avisa; el equipo de la casa lo configura el ACS.
- **Nombra tres de los cinco criterios para decidir entre construir y comprar.**
  Respuesta: Marcas soportadas, control del dato, costo por ONT, dependencia del proveedor y equipo para mantenerlo.
- **¿Por qué Fibra Ejemplo empieza con 20 OLT y no con las 48?**
  Respuesta: Para probar el gestor en una parte de la red, con las dos marcas, antes de confiarle toda la red; si algo falla, el daño queda acotado.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué diferencia hay entre GPON, XG-PON y XGS-PON, y qué cambia para un gestor cuando una OLT tiene puertos de los dos tipos?
   Pista: busca «ITU-T G.9807.1 XGS-PON».
2. ¿Qué quiere decir que una herramienta es de código abierto y qué licencias permiten usarla dentro de un producto comercial?
   Pista: busca «licencia Apache 2.0 frente a GPL».
3. ¿Cómo se calcula el costo total de propiedad (TCO) de un sistema de software a varios años?
   Pista: busca «total cost of ownership software».
4. ¿Qué es el modelo FCAPS y en qué letras cae el trabajo de un gestor de OLT?
   Pista: busca «FCAPS ITU-T M.3400».
5. ¿Qué es LF Broadband y qué otros proyectos abiertos de redes de acceso cuida además de VOLTHA?
   Pista: busca «LF Broadband projects».

### Para saber más

- [Las plataformas de gestión en la práctica, capítulo 29 de Cómo funciona un telco](https://aaramirez.github.io/telco/29-las-plataformas-de-gestion-en-la-practica.html) · lectura
- [OLT: la cabecera de la red de fibra (curso)](https://aaramirez.github.io/olt/temario.html) · lectura
- [Documentación de VOLTHA (inglés)](https://docs.voltha.org/) · referencia
- [Documentación pública de la API de SmartOLT, un ejemplo del mercado (inglés)](https://api.smartolt.com/) · referencia

---

# Las piezas de un gestor: del clic al comando en la OLT

*Entre el botón «autorizar» y la ONT en línea hay seis piezas, y cada una existe por una razón. Este capítulo las presenta con la cocina de un restaurante, sigue un alta de punta a punta y te deja el esqueleto en Python que el curso va a completar.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html.

La primera versión del gestor de Fibra Ejemplo la escribió Tomás en un fin de semana, y funcionaba. Era una página web con un botón «autorizar». Al apretarlo, el servidor web abría una conexión SSH a la OLT, escribía los comandos, esperaba la respuesta y devolvía «listo». Con la `OLT-NORTE-1` en el laboratorio, tardaba seis segundos.

El lunes la probaron con tres personas de atención a la vez. Una alta se quedó colgada cuarenta segundos porque la OLT estaba lenta. Otra falló porque la OLT ya tenía abiertas todas las sesiones de consola que acepta. La tercera se cortó porque la persona cerró la pestaña del navegador a la mitad, y la ONT quedó agregada sin su servicio. Nadie sabía cuáles se habían hecho y cuáles no.

Valentina no culpó al código, que era correcto. Culpó a la forma: **la pantalla estaba hablando directo con la OLT**. Este capítulo arma la forma correcta, pieza por pieza, y sigue un alta por todas ellas.

*Diagrama: **Las seis piezas del gestor.** De arriba abajo. Arriba, quien pide: la interfaz web y otros sistemas como el OSS, que entran por la API. En el medio, el corazón: la API escribe en el inventario y en la cola de trabajos; los trabajadores toman trabajos de la cola y llaman al *driver* de la marca que toca; el colector, al costado, sube estados, potencias y alarmas. Abajo, las OLT de las marcas A y B. A la derecha, la base de datos que comparten el inventario, la cola y el colector. Las flechas de color van hacia la OLT (escribir) y las punteadas vuelven de ella (leer).* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html#02-diagrama-1))

## La cocina de un restaurante

> **Imagínalo así.** Piensa en un restaurante con mucha gente. El **mesero** toma el pedido en la mesa y lo escribe en una **comanda**: no entra a la cocina a cocinar ni se queda esperando junto a la hornalla. Pega la comanda en el **riel** de pedidos y vuelve a atender. Los **cocineros** toman las comandas del riel en orden, y cada uno sabe preparar sus platos: uno hace las pastas, otro la parrilla. Si a un plato le falta un ingrediente, la comanda vuelve al riel con una nota. Mientras tanto, alguien revisa la **despensa** y anota lo que hay. Y el **libro de recetas** dice cómo debe quedar cada plato, aunque el cocinero cambie.

En el gestor de OLT, la **API** es el mesero: recibe el pedido y lo anota, pero no cocina. La **cola de trabajos** es el riel de comandas. Los **trabajadores** son los cocineros, y cada uno usa el ***driver*** de la marca, que es su especialidad. El **colector** es quien revisa la despensa: sube de las OLT lo que realmente hay. El **inventario** es el libro de recetas: cómo debería quedar cada OLT. Y la **base de datos** es la libreta donde todo eso queda escrito.

La analogía explica la falla del primer gestor de Tomás: el mesero entraba a la cocina, cocinaba él mismo y dejaba a la mesa esperando. Con tres mesas funcionaba; con treinta, no. Y si el cliente se iba a la mitad, el plato quedaba a medio hacer en la hornalla sin que nadie lo anotara.

*Diagrama: **El restaurante y el gestor, pieza por pieza.** Dos columnas. A la izquierda, el restaurante: mesero, riel de comandas, cocineros con su especialidad, despensa, libro de recetas y libreta. A la derecha, la pieza del gestor que cumple el mismo papel: API, cola de trabajos, trabajadores con su *driver*, colector, inventario y base de datos. Las líneas unen cada par. Debajo, la regla que comparten: quien toma el pedido nunca cocina.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html#02-diagrama-2))

## El inventario: lo que debería haber en cada OLT

El **inventario** (*inventory*) es la lista de todo lo que el gestor administra, guardada con su forma: OLT, tarjetas, puertos PON, ONT y el servicio de cada una. En Las Acacias, el inventario dice que la `OLT-NORTE-1` tiene una tarjeta en la ranura 5 con 8 puertos, que en el puerto `0/5/3` está la ONT 1 con serie `EJMP0001A2B3` y plan Hogar 200 (Elena) y la ONT 5 con serie `EJMP0002D214` y plan Hogar 500 + Voz (Carmen).

Lo importante es la palabra **debería**. El inventario no es una copia de la OLT: es la intención del operador. Por eso cada dato que puede cambiar tiene dos valores: el **estado deseado** (*desired state*), lo que el gestor quiere que haya, y el **estado observado** (*observed state*), lo que la OLT dijo la última vez que se le preguntó. Cuando Elena pasa de Hogar 200 a Hogar 500, primero cambia el deseado; el observado cambia recién cuando el trabajador aplicó el cambio y el colector lo leyó.

Esa separación parece un detalle y es la base de todo el curso. Permite saber qué está pendiente (deseado distinto de observado), detectar cambios hechos a mano en la consola (observado distinto de deseado sin un trabajo que lo explique) y repetir un trabajo sin miedo (si ya coinciden, no hay nada que hacer). El modelo de datos completo está en el capítulo 7 y la reconciliación, en el 11.

## La cola de trabajos y los trabajadores

Una **cola de trabajos** (*job queue*) es una lista de tareas pendientes que se guarda fuera de la memoria de cualquier programa, normalmente en una base de datos. Cada **trabajo** (*job*) dice qué hay que hacer («autorizar `EJMP0003A0F1` en `0/5/3` con Hogar 500»), en qué OLT y en qué estado está. Un **trabajador** (*worker*) es un programa que toma el siguiente trabajo, lo ejecuta y anota el resultado.

¿Por qué no hablar con la OLT directo desde la pantalla, como hacía la primera versión? Por cinco razones que el lunes de prueba dejó a la vista:

1. **La OLT es lenta y variable.** Un comando puede tardar un segundo o cuarenta. La pantalla no puede quedar congelada esperando; con la cola, contesta en milisegundos «recibido, trabajo n.º 4417».
2. **La OLT acepta pocas sesiones a la vez.** Muchas OLT admiten unas pocas sesiones de consola simultáneas. Si cada pantalla abre la suya, se agotan. Con la cola, el gestor decide cuántos trabajadores hablan con cada OLT: uno, casi siempre.
3. **Las cosas fallan a la mitad.** Se corta la red, la OLT se reinicia, el navegador se cierra. Un trabajo en la cola sobrevive a todo eso: si el trabajador muere, el trabajo vuelve a quedar pendiente y otro lo toma.
4. **Los reintentos necesitan memoria.** Si la OLT respondió «ocupada», hay que volver a intentar en un rato. La cola recuerda cuántas veces se intentó y cuándo toca el próximo intento; después de varios fracasos, el trabajo pasa a **muerto** (*dead letter*, carta muerta) y una persona lo revisa.
5. **Todo queda registrado.** Cada trabajo tiene quién lo pidió, cuándo, qué se mandó y qué respondió la OLT. Irene lo pidió el primer día.

*Diagrama: **La vida de un trabajo.** Cuatro estados y un desvío, con los nombres que usa la cola del esqueleto. Un trabajo nace **`pendiente`**. Un trabajador lo toma y pasa a **`en_proceso`**. Si la OLT confirma y la lectura coincide, termina **`hecho`**. Si falla algo que puede pasar solo (la OLT ocupada, una conexión cortada), toma el desvío del **reintento**: regresa a `pendiente` con una espera que crece con cada intento. Después de cinco intentos, o ante un error que no se arregla esperando (la serie no existe en la OLT), pasa a **`muerto`** y espera a una persona. Debajo de cada estado, cuántos trabajos así hay en un día normal de Fibra Ejemplo.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html#02-diagrama-3))

Lo que la cola no resuelve sola es la repetición: si un trabajador manda los comandos, la conexión se corta antes de la respuesta y otro trabajador lo reintenta, ¿la OLT recibe la orden dos veces? Para que eso no rompa nada, cada trabajo se escribe como «que la ONT quede así», no como «agrega esto». Esa idea, la **idempotencia** (*idempotency*), tiene su propio capítulo, el 10.

## Los *drivers*: la única pieza que sabe hablar con cada equipo

El ***driver*** (traductor por marca) es la única pieza del gestor que sabe con qué marca está hablando. Todas las demás le piden cosas con las mismas palabras. En el esqueleto del curso, esas palabras son los métodos de una clase de Python, `Driver`, definida en `gestor/drivers/base.py`:

```
class Driver(ABC):
    """La clase madre de todos los drivers. Se usa con `with`."""

    capacidades: set[str] = set()      # por ejemplo {"autofind", "potencias", "netconf", "tv"}

    def conectar(self): ...
    def cerrar(self): ...
    def listar_ont(self, puerto): ...
    def listar_sin_configurar(self): ...
    def autorizar(self, puerto, numero, serie, plan, descripcion=""): ...
    def aplicar_plan(self, posicion, plan): ...
    def cambiar_descripcion(self, posicion, descripcion): ...
    def leer_potencias(self, puerto): ...
    def borrar(self, posicion): ...
    def leer_configuracion(self): ...
```

Cada marca tiene su versión. `gestor/drivers/marca_a.py` convierte `autorizar("0/5/3", 9, "EJMP0003A0F1", "hogar-500")` en `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500` y lo escribe por SSH; `gestor/drivers/marca_b.py`, en una OLT de la marca B, convierte un pedido parecido para su puerto `1/1/3` en `onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500`. Hacia el resto del gestor, las dos hablan igual: el puerto se escribe `marco/ranura/puerto` y la posición de una ONT, `marco/ranura/puerto/número` (`1/1/3/6`), aunque la marca B escriba `1/1/3:6` en su consola. El trabajador no sabe cuál de los dos está usando: le pide al registro de *drivers* «el de la OLT de este trabajo» y llama a `autorizar`.

El atributo `capacidades` responde una pregunta que va a aparecer seguido: **¿esta OLT puede hacer tal cosa?** Si la marca B no tiene una forma de listar las ONT sin configurar, su *driver* no declara `"autofind"` y el resto del gestor sabe que tiene que buscarlas de otra manera. Así ninguna otra pieza tiene que preguntar «¿es de la marca B?».

Los capítulos 3, 4 y 5 muestran las puertas por las que un *driver* puede hablar con la OLT (consola, SNMP, NETCONF y REST), y el capítulo 6 enseña a escribir uno completo y a probarlo sin una OLT real.

## El colector: lo que sube de las OLT

Hasta aquí todo baja: del pedido a la OLT. El **colector** (*collector*) hace el viaje al revés. Cada cierto tiempo, y sin que nadie se lo pida, pregunta a cada OLT el estado de sus ONT (en línea o caídas), la **potencia óptica** (*optical power*) que recibe cada una, medida en **dBm** (decibelios referidos a un milivatio), y las alarmas activas. También escucha los avisos que la OLT manda por su cuenta cuando algo pasa.

Lo que lee va a la columna de estado observado del inventario y a una tabla de historia, para poder dibujar la potencia de Carmen de los últimos tres meses y notar si baja de −21,4 dBm hacia −27 dBm, el borde del rango de una ONT clase B+.

El colector vive aparte de los trabajadores por una razón: su ritmo es otro. Los trabajos llegan cuando alguien pide algo; el colector trabaja siempre, con un calendario (estados cada minuto, potencias cada quince) y un límite de cuántas preguntas hace a cada OLT a la vez, para no saturar su procesador. Cómo leer por SNMP está en el capítulo 4; cómo hacerlo con cientos de OLT sin que se quejen, en el 14.

## La API, la interfaz web y la base de datos

La **API** es la única puerta de entrada al gestor. Por ella entran la interfaz web, el OSS que pide altas, el sistema de atención que consulta la potencia de una casa y cualquier script de un ingeniero. Tener una sola puerta permite revisar en un solo lugar quién puede hacer qué (capítulo 15) y validar cada pedido antes de que llegue a la cola: si la serie no tiene el formato correcto o el puerto no existe en el inventario, la API lo rechaza en el momento. En el esqueleto se escribe con **FastAPI**, un marco de trabajo (*framework*) de Python para APIs web, y el capítulo 12 la completa.

La **interfaz web** es, para el gestor, un cliente más de la API. No tiene atajos ni acceso privilegiado: aprieta «autorizar» y recibe el mismo número de seguimiento que recibiría el OSS. Eso parece una limitación y es una ventaja: todo lo que puede hacer una persona en la pantalla lo puede automatizar un programa, y al revés.

La **base de datos** guarda el inventario, la cola y la historia. En el esqueleto es **SQLite**, una base de datos completa que vive en un solo archivo (`gestor.db`) y no necesita servidor: perfecta para aprender y para las pruebas. En producción, Fibra Ejemplo usa una base relacional con servidor, por ejemplo PostgreSQL, porque varios trabajadores escriben a la vez. El diseño de bases de datos a fondo está en [Bases de datos](https://aaramirez.github.io/bases-de-datos/temario.html).

Con las seis piezas sobre la mesa, ármalas tú. Fíjate en lo que pasa si dejas que la interfaz web hable directo con la OLT, como en la primera versión de Tomás.

> **Laboratorio interactivo: Arma la arquitectura**
>
> Activa o corta cada conexión entre las piezas y aprieta «Simular un lunes»: treinta altas en diez minutos, una OLT lenta y un navegador que se cierra a la mitad. Mira cuántas altas terminan bien, cuántas quedan a medias y cuántas sesiones de consola se abren a la vez. Prueba primero la arquitectura recomendada y después conecta la interfaz web directo con la OLT.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html#02-lab-1

> **En la práctica.** La tentación de «un atajo» aparece en todos los equipos. Una consulta de potencia que la pantalla hace directo a la OLT porque «es solo una lectura» parece inofensiva, hasta que cuarenta agentes de atención la piden a la vez un lunes por la mañana y la OLT se queda sin sesiones para los trabajos de alta. En Fibra Ejemplo la regla quedó escrita en el README del proyecto: **solo los trabajadores y el colector hablan con las OLT**, y cada uno respeta un límite de sesiones por OLT.

## El viaje de un alta, pieza por pieza

Sigamos ahora un alta real de punta a punta. Es el alta de Carmen (`OS-77120`) tal como la haría el gestor terminado: ONT `EJMP0002D214` en el puerto `0/5/3` de la `OLT-NORTE-1`, plan Hogar 500 + Voz.

1. **El OSS llama a la API** con la orden: serie, OLT, puerto y plan.
2. **La API valida**: la serie tiene el formato correcto, el puerto existe y tiene lugar, el plan existe. Si algo falla, contesta un error claro y nada más pasa.
3. **La API escribe en el inventario** el estado deseado (una ONT nueva en `0/5/3`, número 5, plan `hogar-500-voz`) y **encola un trabajo**. Las dos escrituras van juntas: o se guardan ambas o ninguna.
4. **La API contesta** «aceptado, trabajo n.º 4417». Han pasado unos milisegundos.
5. **Un trabajador toma el trabajo** y lo marca «en curso». Es el único trabajador que está hablando con la `OLT-NORTE-1` en ese momento.
6. **El trabajador pide el *driver*** de la `OLT-NORTE-1`, que es de la marca A, y llama a `autorizar`.
7. **El *driver* traduce y escribe**: abre la sesión SSH, espera el *prompt*, entra en modo configuración y manda los comandos de la marca A.
8. **La OLT responde** con el *prompt* y sin mensaje de error.
9. **El *driver* lee para verificar**: pide la lista de ONT del puerto y confirma que la 5 está con la serie y el perfil correctos.
10. **El trabajador marca el trabajo «hecho»** y actualiza el estado observado en el inventario.
11. **El gestor avisa al OSS** que la orden terminó. En pocos minutos, el colector lee la potencia de la ONT nueva por su cuenta y la guarda en la historia: −21,4 dBm.

*Diagrama: **El viaje de un alta.** Seis participantes de izquierda a derecha: OSS, API, base de datos (inventario y cola), trabajador, *driver* de la marca A y `OLT-NORTE-1`; el tiempo corre hacia abajo. ① El OSS pide el alta; ② la API escribe el estado deseado y el trabajo en una sola transacción y ③ contesta «aceptado, n.º 4417». Esa es la fase rápida, en milisegundos. ④ El trabajador toma el trabajo; ⑤ llama a `autorizar`; ⑥ el *driver* manda `ont add` por SSH y ⑦ la OLT responde con el *prompt*; ⑧ el *driver* lee las ONT del puerto para verificar; ⑨ el trabajador marca el trabajo hecho y el estado observado. Es la fase lenta, en segundos. ⑩ El gestor avisa al OSS. A la derecha, una barra por fase con su tiempo típico.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html#02-diagrama-4))

La línea que divide el diagrama es la idea del capítulo: **la fase rápida termina en la cola, y todo lo lento pasa después, del otro lado.** Quien pide no espera a la OLT. Míralo en movimiento y apaga una pieza a la vez para ver dónde se detiene el alta.

> **Laboratorio interactivo: Recorre el alta**
>
> Aprieta «Autorizar» y sigue el mensaje paso a paso por la API, la cola, el trabajador, el *driver* y la OLT simulada. Después apaga una pieza (la base de datos, los trabajadores, la OLT) y vuelve a empezar: mira en qué paso se detiene el alta, qué ve quien la pidió y qué pasa cuando la pieza vuelve.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html#02-lab-2

Fíjate en lo que pasa al apagar los trabajadores: la API sigue aceptando altas, que esperan en la cola, y cuando un trabajador vuelve las procesa en orden. El cliente que llamó no se entera. Si en cambio se apaga la base de datos, la API no puede guardar nada y rechaza el pedido en el momento: es mejor un «no» claro que un «sí» que se pierde.

## El esqueleto en Python

El curso trae un proyecto de Python que vas a completar capítulo a capítulo: **`gestor-olt-ejemplo`**. Tiene las piezas de este capítulo con nombres fijos, una OLT simulada que responde como las marcas A y B, y una batería de pruebas. Necesitas Python 3.11 o más nuevo.

*Diagrama: **El esqueleto y sus piezas.** A la izquierda, el árbol de carpetas del proyecto `gestor-olt-ejemplo`. A la derecha, la pieza de la arquitectura que vive en cada archivo, con el color de la figura 1 y el capítulo que la completa: `api.py` es la API (capítulo 12), `cola.py` y `trabajador.py` son la cola y los trabajadores (10), `drivers/` son los traductores (3 a 6), `colector.py` es el colector (14), `modelo.py` es el inventario (7), `descubrimiento.py` (8) y `reconciliacion.py` (11) son trabajos especiales. Abajo, `olt_simulada/` hace de red: no es parte del gestor.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html#02-diagrama-5))

Lo que trae cada parte:

- `olt_simulada/`: una OLT falsa que escucha en tu propia computadora (`127.0.0.1`) por consola SSH, SNMP, NETCONF y REST. Viene cargada con Las Acacias: la tarjeta 5 con 8 puertos, Elena, Carmen, 200 ONT autorizadas y 3 ONT sin configurar. Usuario `gestor`, clave `gestor123`.
- `README.md`: la referencia del proyecto, con cada comando y lo que hay que observar en cada práctica. Si un capítulo y el README no coinciden, manda el README.
- `gestor/`: el esqueleto. `modelo.py` (inventario en SQLite), `cola.py`, `trabajador.py`, `drivers/` (la marca A completa, la B a medio hacer), `colector.py`, `descubrimiento.py`, `reconciliacion.py`, `api.py` y `__main__.py`, la línea de comandos `python -m gestor`.
- `planes/`: las plantillas `hogar-200.yaml`, `hogar-500.yaml`, `hogar-500-voz.yaml` y `hogar-1000.yaml`.
- `plantillas/textfsm/`, `tests/contrato/` y `soluciones/`, que aparecen en los capítulos 3, 6 y 16.

### Práctica (en la terminal): Tu primera alta con el gestor de ejemplo

Vas a descargar el proyecto, levantar una OLT simulada de la marca A y dar de alta una ONT ficticia desde la línea de comandos. Todo corre en tu computadora, en `127.0.0.1`: no toca ninguna red ni equipo real. Necesitas Python 3.11 o más nuevo y dos terminales abiertas en la carpeta del proyecto.

```
# Windows (PowerShell)
Invoke-WebRequest https://aaramirez.github.io/gestores-de-olt/gestor-olt-ejemplo.zip -OutFile gestor-olt-ejemplo.zip
Expand-Archive gestor-olt-ejemplo.zip -DestinationPath .
cd gestor-olt-ejemplo
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081

# macOS y Linux
curl -LO https://aaramirez.github.io/gestores-de-olt/gestor-olt-ejemplo.zip
unzip gestor-olt-ejemplo.zip
cd gestor-olt-ejemplo
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
```

Si PowerShell no deja activar el entorno, corre una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. La OLT simulada queda corriendo en esa terminal: cuando está lista escribe una línea como `[OLT-NORTE-1] marca A, firmware A-5.2, 200 ONT y 3 sin configurar...`. En la segunda terminal, entra a la carpeta, activa el mismo entorno (`.venv\Scripts\Activate.ps1` en Windows, `source .venv/bin/activate` en macOS y Linux) y corre:

```
python -m olt_simulada.control --olt 8081 conectar-ont 0/5/3 EJMP0003A0F1
python -m gestor init --borrar
python -m gestor alta --orden OS-90001 --serie EJMP0003A0F1 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500 --descripcion "Casa 240"
python -m gestor -v trabajador
python -m gestor onts --olt OLT-NORTE-1 --puerto 0/5/3
```

1. El primer comando «enchufa» una ONT nueva en el puerto `0/5/3` de la OLT simulada, como si Jorge acabara de instalarla en la casa 240. La OLT del curso ya arranca con esa ONT esperando, así que contesta `ya estaba en la lista de ONT sin configurar`.
2. `init --borrar` crea `gestor.db` desde cero con Las Acacias, las dos OLT del curso, los planes y tres órdenes de ejemplo.
3. `alta` hace lo que haría la API: valida, escribe el estado deseado y encola el trabajo. Fíjate en que termina enseguida, sin hablar con la OLT.
4. `trabajador` toma el trabajo de la cola y lo ejecuta; `-v` muestra cada comando que el *driver* escribe en la consola. Cuando la cola queda vacía, el trabajador termina solo.
5. `onts` muestra el inventario del puerto: la ONT nueva quedó en el número 9, el primer número libre de `0/5/3`.
6. Corre `alta` otra vez con la misma orden y vuelve a lanzar el trabajador.

**Qué observar:** el orden de los registros es el del viaje de la figura: `[cli]` recibe la orden y `[cola]` la encola, sin ninguna línea de la OLT (ahí termina lo que ve quien la pidió); después `[cola]` entrega el trabajo al `[trabajador]` y `[driver A]` escribe `enable`, `screen-length 0`, `display version`, `config`, `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500` y `ont modify 0/5/3 9 desc "Casa 240"`, y vuelve a leer el puerto con `display ont info 0/5/3`; al final, `[cola]` marca el trabajo `hecho`. Entre el paso 3 y el 4 la ONT no existe en la OLT, aunque el inventario ya la quiera: deseado y observado son distintos. En el paso 6, el gestor contesta que la orden `OS-90001` ya existe y no encola nada; el capítulo 10 explica por qué eso no basta para que una repetición sea segura. Si quieres repetir la práctica desde el principio, devuelve la OLT a sus datos de fábrica con `python -m olt_simulada.control --olt 8081 reiniciar`. La solución con todos los pasos, en una base temporal, es `python soluciones/cap02/alta_de_punta_a_punta.py` (usa la serie libre `EJMP0003A001`, que también queda en el número 9). Al terminar, detén la OLT simulada con Ctrl+C.

> **Un caso real.** Un operador FTTH de la región tenía un gestor propio cuya pantalla abría la consola de la OLT directamente. Funcionó años, mientras eran pocos. Cuando atención al cliente empezó a usarlo para consultar potencias, las altas de los técnicos empezaron a fallar en las horas pico con un mensaje que nadie entendía: la OLT había llegado a su máximo de sesiones de consola. El arreglo no fue cambiar de OLT, sino poner una cola en el medio y un límite de una o dos sesiones por OLT, compartidas por todos los pedidos. Las consultas de potencia pasaron a leerse del inventario, que el colector mantenía al día. Las altas dejaron de fallar y las consultas se volvieron instantáneas, porque ya no esperaban a la OLT.

La idea con la que Valentina reescribió el gestor, y con la que cierra este capítulo: **entre quien pide y la OLT siempre hay una cola y un traductor; así la pantalla no espera a la OLT y ninguna otra pieza depende de la marca.**

### Pruébate

- **¿Qué papel cumple cada pieza en la analogía del restaurante?**
  Respuesta: La API es el mesero, la cola de trabajos es el riel de comandas, los trabajadores con su *driver* son los cocineros con su especialidad, el colector revisa la despensa, el inventario es el libro de recetas y la base de datos es la libreta.
- **Nombra tres razones por las que la pantalla no debe hablar directo con la OLT.**
  Respuesta: La OLT es lenta y variable, acepta pocas sesiones a la vez, las cosas fallan a la mitad, los reintentos necesitan memoria y todo debe quedar registrado. La cola resuelve las cinco.
- **¿Qué diferencia hay entre el estado deseado y el estado observado?**
  Respuesta: El deseado es lo que el gestor quiere que haya en la OLT; el observado es lo que la OLT dijo la última vez que se le preguntó. Cuando difieren, hay un trabajo pendiente o un cambio que nadie pidió.
- **¿Qué pieza es la única que sabe con qué marca está hablando, y cómo se entera el resto de lo que una marca no puede hacer?**
  Respuesta: El *driver*. El resto lo sabe por su atributo `capacidades`, sin preguntar la marca.
- **Se apagan todos los trabajadores durante diez minutos. ¿Qué pasa con las altas que llegan?**
  Respuesta: La API las sigue aceptando y quedan pendientes en la cola. Cuando vuelve un trabajador, las procesa en orden. Quien pidió ve el trabajo «pendiente» más tiempo, pero nada se pierde.
- **¿Por qué el colector no es un trabajador más?**
  Respuesta: Porque su ritmo es otro: trabaja siempre, con un calendario propio y un límite de preguntas por OLT, mientras que los trabajos llegan cuando alguien pide algo.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es una transacción en una base de datos y qué significan las letras de ACID?
   Pista: busca «propiedades ACID transacciones».
2. ¿Por qué SQLite no es buena idea cuando muchos programas escriben a la vez, y qué cambia el modo WAL?
   Pista: busca «SQLite write-ahead logging concurrency».
3. ¿Qué es un entorno virtual de Python (`venv`) y por qué conviene uno por proyecto?
   Pista: busca «Python venv documentation».
4. ¿Qué diferencia hay entre una cola en una base de datos y un intermediario de mensajes como RabbitMQ o Redis?
   Pista: busca «database as a queue vs message broker».
5. ¿Qué es la arquitectura hexagonal (puertos y adaptadores) y en qué se parece a la idea del *driver* por marca?
   Pista: busca «ports and adapters architecture».

### Para saber más

- [Automatización de red, capítulo 30 de Cómo funciona un telco](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) · lectura
- [Documentación de FastAPI (inglés)](https://fastapi.tiangolo.com/) · referencia
- [SQLite: cuándo usarlo (inglés)](https://www.sqlite.org/whentouse.html) · lectura
- [El orquestador, capítulo 38 de Cómo funciona un telco](https://aaramirez.github.io/telco/38-el-orquestador.html) · lectura

---

# La consola por SSH: comandos, pantallas y screen scraping

*Toda OLT tiene una consola: la misma pantalla de texto que usa el técnico. Este capítulo enseña a un programa a escribir en ella y a leer lo que responde, y muestra todo lo que puede salir mal cuando una máquina lee un texto pensado para personas.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html.

El *driver* de la marca A funcionó tres meses sin una queja. Un martes a las dos de la mañana, el reporte de diferencias del gestor llegó con 25 líneas nuevas, todas del mismo puerto de la `OLT-NORTE-2`: según el gestor, las 25 ONT tenían el número de serie «online», ninguna coincidía con el inventario y el reporte proponía borrarlas. Daniela, del turno de noche del NOC, no borró nada: llamó a Valentina.

Tomás tardó una hora en encontrarlo. El fin de semana, el equipo de red había actualizado esa OLT al firmware `A-5.3`, que movió la columna del estado delante de la columna del número de serie. El *driver* leía la tabla por posición: «la tercera palabra es la serie, la cuarta es el estado». Ahora la tercera palabra era el estado. Nada estaba roto en la OLT; lo que se rompió fue la lectura.

Ese martes resume este capítulo. La consola es la puerta que **todas** las OLT tienen, y por eso todo gestor termina usándola. Pero es una puerta pensada para personas, y un programa que la usa tiene que aprender a esperar, a leer y a desconfiar.

## La analogía del robot que escribe y lee la pantalla

> **Imagínalo así.** Imagina un robot sentado frente a la computadora del técnico. Tiene dedos para el teclado y una cámara apuntando a la pantalla. No entiende lo que lee: solo sabe comparar. Escribe `display ont info 0/5/3`, aprieta Enter y mira la pantalla hasta que aparece algo que reconoce, el `OLT-NORTE-1>` del final. Si aparece `--More--`, aprieta la barra espaciadora. Si pasa un minuto y no reconoce nada, se rinde. Después recorta la pantalla en pedazos con una regla: «de la columna 9 a la 21 está la serie». El robot es rápido y no se cansa, pero si alguien mueve una columna, recorta mal sin darse cuenta.

Eso es el ***screen scraping*** (raspado de pantalla): un programa que maneja una interfaz hecha para personas escribiendo lo que escribiría una persona y extrayendo datos del texto que le llega. En redes se dice también **automatizar la CLI**, la **interfaz de línea de comandos** (*Command Line Interface*). Funciona con cualquier OLT, desde la más vieja, porque no le pide nada al equipo que el técnico no use ya. Su debilidad es la misma: depende de un texto que nadie prometió mantener igual.

## SSH y Telnet: dos caminos hasta la consola

Para que el robot escriba a distancia hace falta un canal. Hay dos.

**Telnet** es el más viejo: un protocolo de 1983 ([RFC 854](https://www.rfc-editor.org/rfc/rfc854)) que abre una conexión **TCP** (*Transmission Control Protocol*, protocolo de control de transmisión) al puerto 23 y pasa los caracteres tal cual, de ida y de vuelta. Tal cual quiere decir **sin cifrar**: el usuario, la clave y cada comando viajan legibles. Cualquiera que pueda ver el tráfico de la red de gestión, por ejemplo con un analizador como Wireshark, lee la clave de la OLT.

**SSH** (*Secure Shell*, intérprete seguro) hace lo mismo con todo cifrado, por TCP al puerto 22. Se definió en una familia de normas de 2006 ([RFC 4251](https://www.rfc-editor.org/rfc/rfc4251) a [4254](https://www.rfc-editor.org/rfc/rfc4254)): primero los dos extremos acuerdan un cifrado y la OLT prueba quién es con su **clave de equipo** (*host key*); después el gestor se identifica con usuario y clave, o con una **llave pública** (*public key*); recién entonces se abre el **canal** (*channel*) por donde pasan los comandos.

*Diagrama: **Lo que ve un intruso en la red de gestión.** Dos filas con la misma sesión: el gestor entra a la `OLT-NORTE-1` y autoriza una ONT. Arriba, por Telnet (puerto 23): un analizador de tráfico muestra en texto claro el usuario `gestor`, la clave `gestor123` y el comando `ont add` completo. Abajo, por SSH (puerto 22): el mismo analizador ve el intercambio de claves al principio y después solo bloques cifrados del mismo tamaño aproximado, sin un carácter legible. A la derecha, lo que el intruso puede hacer con cada una.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html#03-diagrama-1))

Si SSH es mejor en todo, ¿por qué Telnet sigue apareciendo? Por tres razones que vas a encontrar en cualquier red de acceso:

- **OLT viejas** que solo traen Telnet, o con un SSH de algoritmos tan antiguos que los clientes modernos se niegan a usarlos.
- **Valores de fábrica**: muchos equipos salen con Telnet activo, y nadie lo apagó.
- **Costumbre y scripts viejos** que «siempre funcionaron así».

La regla para el gestor es simple: **SSH siempre; Telnet solo si no queda otra, por una red de gestión aislada y con fecha para apagarlo**. Fibra Ejemplo apagó Telnet en sus 48 OLT antes de conectar el gestor. Irene lo pidió como condición, y la OLT simulada del curso, como corresponde, solo escucha por SSH.

## Esperar el *prompt*: modos, paginación y confirmaciones

Escribir es fácil. Lo difícil es **saber cuándo terminó de responder la OLT**. Un comando puede contestar en una línea o en mil, en medio segundo o en treinta. El programa no puede «ver» que la OLT terminó: tiene que reconocer una señal. Esa señal es el ***prompt*** (indicador), el texto que la OLT escribe cuando está lista para el próximo comando.

En la marca A del curso, el *prompt* cambia según el **modo**:

| Modo | *Prompt* | Cómo se entra | Para qué |
|---|---|---|---|
| Usuario | `OLT-NORTE-1>` | al iniciar sesión | mirar (`display …`) |
| Privilegiado | `OLT-NORTE-1#` | `enable` | mirar todo |
| Configuración | `OLT-NORTE-1(config)#` | `config` | cambiar (`ont add`, `ont delete`) |

El programa tiene que saber en qué modo está y esperar el *prompt* que corresponde. Un `ont add` en modo usuario no hace nada útil: la OLT contesta que no conoce el comando.

Además del *prompt*, hay otras dos cosas que la OLT escribe esperando algo de vuelta:

- **La paginación** (*paging*). Cuando una respuesta no entra en una pantalla, la OLT escribe una línea como `--More--` y se detiene hasta que alguien aprieta la barra espaciadora. Una persona ni lo piensa. Un programa que espera el *prompt* se queda esperando para siempre, porque el *prompt* no llega hasta que se aprieta la tecla. Muchas OLT permiten apagar la paginación en la sesión con un comando (en algunas marcas se llama `screen-length 0` o `terminal length 0`); si no, el programa tiene que reconocer `--More--` y responder.
- **Las confirmaciones**. Algunos comandos peligrosos preguntan antes de actuar: `Are you sure? (y/n)`. El programa tiene que reconocer la pregunta y contestar, o se queda colgado igual que con la paginación.

Todo esto se resume en una regla: **cada vez que el programa escribe, sabe qué patrones puede recibir (el *prompt*, `--More--`, una pregunta, un error) y cuánto está dispuesto a esperar**. Ese tiempo es el **tiempo de espera** (*timeout*): si se agota, el programa no adivina, corta y lo reporta.

*Diagrama: **Una sesión de consola, vista por el robot.** Dos participantes: el *driver* del gestor y la `OLT-NORTE-1`; el tiempo corre hacia abajo. ① Conexión TCP al puerto 22 y saludo SSH. ② Usuario y clave; ③ la OLT responde `OLT-NORTE-1>`. ④ `enable`; ⑤ `OLT-NORTE-1#`. ⑥ `display ont info 0/5/3`; ⑦ la OLT manda la primera página y `--More--`; ⑧ el robot manda un espacio; ⑨ llega el resto y el *prompt*. ⑩ `quit` y la sesión se cierra. A la izquierda de cada respuesta, el patrón que el robot estaba esperando. A la derecha, las fases: entrar, cambiar de modo, leer y salir.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html#03-diagrama-2))

> **Laboratorio interactivo: OLT simulada: la consola de la marca A**
>
> Escribe comandos en la consola de la `OLT-NORTE-1` simulada: `display ont info 0/5/3`, `display ont autofind`, `enable`, `config`, `ont add …`. Usa Enter o la barra espaciadora cuando aparezca `--More--`. Después aprieta «Que lo haga el robot» y mira qué patrón espera en cada paso; quítale el conocimiento de `--More--` y mira dónde se queda colgado.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html#03-lab-1

## Bibliotecas de Python para la consola: Netmiko y Scrapli

Escribir el robot desde cero, con SSH, esperas y patrones, es mucho trabajo y muy repetido. Por eso existen **bibliotecas** (*libraries*) que ya lo resuelven. Dos ejemplos libres y conocidos:

- **Netmiko**, de Kirk Byers, construida sobre **Paramiko** (la implementación de SSH en Python más usada). Trae soporte para decenas de plataformas de red, con sus *prompts*, sus modos y su forma de apagar la paginación. Para un equipo que no conoce, como las marcas inventadas del curso, ofrece un tipo genérico (`device_type="generic"`) y funciones para escribir y esperar patrones a mano.
- **Scrapli**, de Carl Montanari, más nueva y pensada para la velocidad. Puede usar el cliente SSH del sistema o bibliotecas de Python, y tiene una versión con `asyncio` para manejar muchas sesiones a la vez, algo que aparece en el capítulo 14. Su `GenericDriver` acepta el patrón del *prompt* como parámetro.

Con Netmiko, leer la lista de ONT de un puerto de la marca A, atendiendo la paginación, se ve así:

```
from netmiko import ConnectHandler

OLT = {"device_type": "generic", "host": "127.0.0.1", "port": 2201,
       "username": "gestor", "password": "gestor123"}
PROMPT = r"OLT-NORTE-1[>#]"

with ConnectHandler(**OLT) as con:
    con.find_prompt()                  # lee el saludo y el primer prompt
    con.write_channel("display ont info 0/5/3\n")
    salida = ""
    while True:
        trozo = con.read_until_pattern(pattern=r"--More--|" + PROMPT, read_timeout=20)
        salida += trozo
        if "--More--" not in trozo:
            break
        con.write_channel(" ")
```

Fíjate en cuatro decisiones del código, que son las del robot: antes de escribir, `find_prompt()` consume el saludo de la OLT y su primer *prompt* (si no, la primera espera encuentra ese *prompt* viejo y se lleva una respuesta vacía); el patrón acepta las dos señales posibles (`--More--` o el *prompt*); cada espera tiene su tiempo máximo (`read_timeout=20`); y el bucle termina solo cuando llega el *prompt*. Para una marca que Netmiko sí conoce, `send_command` hace todo eso solo; para una inventada, se arma a mano una vez y se guarda en el *driver*.

La diferencia entre las bibliotecas no cambia el problema de fondo: al final tienes un texto en una variable. El paso siguiente es convertirlo en datos.

## Convertir texto en datos: expresiones regulares y TextFSM

Esto es lo que devuelve la `OLT-NORTE-1`, con firmware `A-5.2`, al pedirle las ONT del puerto de Las Acacias (recortado):

```
  ----------------------------------------------------------------------------
  F/S/P   ONT-ID  SN              Run-state  Profile         Description
  ----------------------------------------------------------------------------
  0/5/3   1       EJMP0001A2B3    online     hogar-200       Los Sauces 14
  0/5/3   5       EJMP0002D214    online     hogar-500-voz   Casa 214
  0/5/3   6       EJMP0002E531    online     hogar-500       Casa 231
  0/5/3   21      EJMP0001147A    offline    hogar-500       Casa 250
  ----------------------------------------------------------------------------
  Total: 26, online: 25
```

Para el gestor, eso tiene que volverse una lista de registros con campos: `{"ont": 5, "serie": "EJMP0002D214", "estado": "online", "perfil": "hogar-500-voz", "descripcion": "Casa 214"}`. Hay tres formas de hacerlo, de la más frágil a la más robusta.

**Por posición.** Partir cada línea por espacios y decir «la palabra 3 es la serie». Es lo que hacía el primer *driver*. Se rompe con cualquier columna nueva o movida, y no distingue una línea de datos de una línea de otra cosa.

**Con una expresión regular** (*regular expression*, o *regex*): un patrón que describe la forma de una línea válida. Por ejemplo, `^\s+(\d+/\d+/\d+)\s+(\d+)\s+(EJMP[0-9A-F]{8})\s+(online|offline)` solo acepta líneas que empiezan con una posición, un número, una serie con el formato de Fibra Ejemplo y un estado válido. Las líneas que no cumplen se ignoran, en lugar de convertirse en datos basura.

**Con una plantilla TextFSM.** **TextFSM** es una biblioteca de Google que organiza esas expresiones regulares en un archivo de plantilla: primero declara los campos (`Value`) con su patrón, y después las reglas de un **autómata de estados finitos** (*finite state machine*, FSM): qué línea reconocer y qué hacer con ella. La plantilla para la tabla de arriba:

```
Value PUERTO (\d+/\d+/\d+)
Value NUMERO (\d+)
Value SERIE (EJMP[0-9A-F]{8})
Value ESTADO (online|offline)
Value PERFIL (\S+)
Value DESCRIPCION (.*?)

# Marca A, firmware A-5.2: F/S/P  ONT-ID  SN  Run-state  Profile  Description
Start
  ^\s+${PUERTO}\s+${NUMERO}\s+${SERIE}\s+${ESTADO}\s+${PERFIL}\s*${DESCRIPCION}\s*$$ -> Record
```

La ventaja no es solo la prolijidad. La plantilla es un archivo aparte, versionado, con un nombre que dice para qué marca, comando y firmware sirve, y se puede probar contra salidas guardadas sin conectarse a ninguna OLT. Hay colecciones públicas de plantillas para equipos de muchas marcas, como **ntc-templates**, de Network to Code; para las OLT casi nunca hay, y cada operador escribe las suyas. En el esqueleto del curso viven en `plantillas/textfsm/`, una por marca, comando y firmware: la de arriba es `marca_a_A-5.2_display_ont_info.textfsm`, y a su lado está `marca_a_A-5.3_display_ont_info.textfsm`.

*Diagrama: **Del texto a los datos.** Tres columnas. A la izquierda, la salida cruda de `display ont info 0/5/3`, con el eco del comando, un encabezado, líneas de separación, filas de ONT, una marca `--More--` de la paginación y el total. En el medio, la plantilla TextFSM: los campos con su patrón y la regla que reconoce una fila. A la derecha, la lista de diccionarios que recibe el gestor. Las flechas muestran qué pasa con cada línea: las filas de ONT se vuelven registros; el eco, el encabezado, las separaciones, la marca de paginación y el total se descartan porque no cumplen el patrón.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html#03-diagrama-3))

### Práctica (en la terminal): Lista las ONT de un puerto con Netmiko y TextFSM

Vas a conectarte por SSH a la OLT simulada de la marca A del curso, leer las ONT del puerto `0/5/3` atendiendo la paginación y convertirlas en una lista de diccionarios con la plantilla TextFSM del proyecto. Todo corre en `127.0.0.1`. Necesitas el proyecto `gestor-olt-ejemplo` del capítulo 2, con su entorno activado, y la OLT simulada corriendo en otra terminal:

```
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
```

Guarda este programa como `listar_ont.py` en la carpeta del proyecto:

```
import textfsm
from netmiko import ConnectHandler

OLT = {"device_type": "generic", "host": "127.0.0.1", "port": 2201,
       "username": "gestor", "password": "gestor123"}
PROMPT = r"OLT-NORTE-1[>#]"

with ConnectHandler(**OLT) as con:
    print("Prompt:", con.find_prompt())
    con.write_channel("display ont info 0/5/3\n")
    salida, paginas = "", 1
    while True:
        trozo = con.read_until_pattern(pattern=r"--More--|" + PROMPT, read_timeout=20)
        salida += trozo
        if "--More--" not in trozo:
            break
        paginas += 1
        con.write_channel(" ")

with open("plantillas/textfsm/marca_a_A-5.2_display_ont_info.textfsm") as f:
    filas = textfsm.TextFSM(f).ParseTextToDicts(salida)

print(f"{len(filas)} ONT en {paginas} páginas")
for fila in filas[:5]:
    print(fila)
```

Córrelo dos veces: la segunda, después de «actualizar» la OLT simulada al firmware `A-5.3`, el que mueve una columna. Al terminar, vuelve al `A-5.2`.

```
python listar_ont.py
python -m olt_simulada.control --olt 8081 firmware A-5.3
python listar_ont.py
python -m olt_simulada.control --olt 8081 firmware A-5.2
```

1. Cuenta cuántas páginas tuvo la salida (la OLT corta cada 20 líneas, así que son 2) y compara el número de ONT con el `Total` que escribe la OLT al final (en el puerto `0/5/3` son 26).
2. Abre la plantilla y busca qué línea reconoce una fila de ONT.
3. Con el firmware `A-5.3`, mira cuántas filas reconoce la plantilla de la `A-5.2`.
4. Cambia `read_timeout=20` por `read_timeout=1` y borra la línea `con.write_channel(" ")`. Córrelo y mira qué error da (`netmiko.exceptions.ReadTimeout`).
5. Compara con las soluciones del proyecto: la de Netmiko apaga la paginación con `screen-length 0` y elige la plantilla según `display version`; la de Scrapli hace lo mismo con su `GenericDriver`.

```
python soluciones/cap03/netmiko_listar.py --puerto 0/5/3
python soluciones/cap03/scrapli_listar.py --puerto 0/5/3
```

**Qué observar:** la paginación hace que la salida llegue en varios trozos y que el programa tenga que responder a cada `--More--`; si no lo hace, se queda esperando un *prompt* que nunca llega hasta que se agota el tiempo de espera (paso 4). Las líneas que no son filas de ONT (el eco del comando, el encabezado, las separaciones, el total) no aparecen en el resultado: la plantilla solo acepta lo que cumple su patrón. Con el firmware `A-5.3`, la plantilla vieja no reconoce ninguna fila y devuelve 0 ONT: es mucho mejor que devolver 26 ONT con la serie «online», pero solo sirve si el programa compara con el `Total` y avisa. La solución de Netmiko muestra además qué pasa con una línea inesperada en medio de la tabla: TextFSM la ignora y una expresión regular ingenua la convierte en una ONT falsa. Con Netmiko, el patrón del *prompt* debe ir sin grupos (`(?:...)`), porque Netmiko parte el texto con él.

## Las trampas: firmware, mensajes a destiempo y sesiones máximas

El martes de las series «online» no fue mala suerte. Hay tres trampas que todo *driver* de consola encuentra tarde o temprano.

**Un firmware nuevo que mueve una columna.** Los fabricantes cambian la salida de sus comandos entre versiones: agregan columnas, cambian el orden, renombran un estado (`online` por `up`), cambian el separador decimal. No lo anuncian, porque la salida está pensada para personas, y una persona se da cuenta sola. En Fibra Ejemplo, el firmware `A-5.3` movió la columna del estado (`Run-state`) delante de la del número de serie. Hay dos defensas, y conviene usar las dos:

1. **Una plantilla por versión**: el *driver* lee la versión de firmware al conectarse (un `display version`) y elige la plantilla que corresponde. Si la versión no tiene plantilla, no adivina: se niega a leer y avisa.
2. **Validar cada campo y contar**: el estado solo puede ser `online` u `offline`, la serie tiene que tener el formato de las series y la potencia, cuando se lee, tiene que ser un número razonable. Y el número de filas leídas tiene que coincidir con el `Total` que escribe la propia OLT. Un campo que no valida es una alarma para el equipo del gestor, no un dato vacío.

**Mensajes que llegan a destiempo.** Muchas OLT reales escriben avisos en la consola cuando algo pasa (una ONT que se conecta, una alarma, un usuario que entró), y los escriben en medio de lo que sea que estén mostrando. La OLT simulada del curso no lo hace, pero el laboratorio de abajo sí. Un aviso puede caer entre dos filas de la tabla o, peor, partir una fila en dos. Por eso conviene apagar los avisos en la sesión del gestor si la marca lo permite, y escribir plantillas que solo acepten líneas completas y válidas.

**Sesiones máximas por OLT.** Cada OLT acepta un número limitado de sesiones de consola a la vez, muchas veces pocas, y las comparten el gestor, los técnicos y cualquier otro sistema. Si el gestor abre una sesión por pedido, las agota y deja afuera al técnico que está atendiendo una falla. Es el problema del capítulo 2, visto desde la consola: el gestor debe abrir pocas sesiones por OLT (una, casi siempre), reutilizarlas y cerrarlas bien. Una sesión que se corta sin `quit` puede quedar «ocupada» en la OLT unos minutos.

> **Laboratorio interactivo: Parser frágil**
>
> Elige el firmware de la OLT simulada (`A-5.2` o `A-5.3`) y la forma de leer la salida: por posición, con una expresión regular fija, con una plantilla por versión o leyendo el encabezado. Mira la tabla que entiende el gestor y cuántas filas salen mal. Agrega un aviso a destiempo en medio de la salida y mira qué método lo resiste.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html#03-lab-2

## Saber si un comando funcionó

Leer es la mitad del trabajo. La otra mitad es **escribir y saber si funcionó**, y la consola no lo hace fácil. No hay un código de resultado como en una API: la OLT responde con texto libre, y el éxito muchas veces es… no decir nada. Así responde la marca A a tres intentos de autorizar:

```
OLT-NORTE-1(config)# ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500
  Number of ONTs that can be added: 1, success: 1
OLT-NORTE-1(config)#

OLT-NORTE-1(config)# ont add 0/5/3 5 sn EJMP0003A0F1 profile hogar-500
  Failure: the ONT ID already exists
OLT-NORTE-1(config)#

OLT-NORTE-1(config)# ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-5000
  Failure: the profile hogar-5000 does not exist
OLT-NORTE-1(config)#
```

El primero funcionó; el segundo y el tercero, no. Y los errores no tienen un formato fijo: en la marca A, unos empiezan con `Failure:` y otros, los de sintaxis, con `%`; en la marca B son otros. Cada marca, y a veces cada comando, tiene los suyos. El *driver* necesita una lista de patrones de error por marca, y tratar como error cualquier texto que no esperaba.

Pero ni siquiera un *prompt* limpio prueba que todo quedó bien. La conexión pudo cortarse después de escribir y antes de leer; la OLT pudo aceptar el comando y aplicarlo distinto. Por eso la regla de oro del *driver* de consola es **leer después de escribir**: después de cada cambio, pedir el estado y compararlo con lo que se quería.

*Diagrama: **Escribir y verificar.** Dos participantes: el *driver* y la OLT; el tiempo corre hacia abajo. ① El *driver* manda `ont add 0/5/3 9 …`. ② La OLT responde con texto y el *prompt*. El *driver* revisa el texto contra la lista de errores de la marca: si encuentra uno, termina con un error que el gestor entiende («la posición 9 ya existe»). ③ Si no hay error, pide `display ont info 0/5/3` y ④ recibe la tabla. ⑤ Compara la fila 9 con lo pedido: serie, perfil y estado. Si coinciden, el trabajo está hecho; si no, el trabajo vuelve a la cola o se marca para revisión. A la derecha, las fases: escribir, revisar el texto, leer y comparar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html#03-diagrama-4))

Esa verificación es más lenta, porque agrega una lectura a cada cambio. Vale la pena: es la única forma de que el estado observado del inventario diga la verdad, y es la base de las tareas que se pueden repetir sin daño del capítulo 10. Cuando la OLT ofrece algo mejor que la consola, con datos estructurados y transacciones de verdad, el gestor lo usa: eso es el capítulo 5.

> **Un caso real.** Un operador FTTH de la región actualizó el firmware de un grupo de OLT un fin de semana, después de probarlo con un técnico que dio de alta y de baja un par de ONT a mano. Todo anduvo. El lunes, su sistema de altas empezó a dejar ONT agregadas sin servicio: el firmware nuevo pedía una confirmación (`(y/n)`) en un comando que antes no la pedía, el script no la reconocía, esperaba el *prompt*, se agotaba el tiempo y daba el paso por fallido sin deshacer lo hecho. Lo que cambiaron no fue solo el script: agregaron a su laboratorio una batería de pruebas automáticas que corre todos los comandos del *driver* contra la OLT con el firmware nuevo antes de actualizar la red, y una regla de que una versión sin plantillas probadas no se instala.

La consola nunca se va del todo: es la puerta de emergencia de cualquier OLT y, en muchas, la única que permite ciertos cambios. La idea con la que cierra este capítulo: **la consola funciona en todas las OLT y se rompe con cualquier cambio: se usa con plantillas probadas, tiempos de espera claros y verificación después de cada cambio.**

### Pruébate

- **¿Qué es el *screen scraping* y por qué funciona con cualquier OLT?**
  Respuesta: Es manejar una interfaz pensada para personas escribiendo lo que escribiría una persona y extrayendo datos del texto que vuelve. Funciona con cualquier OLT porque todas tienen consola y no le pide al equipo nada que no use ya el técnico.
- **¿Por qué Telnet es peligroso aunque la red de gestión esté separada?**
  Respuesta: Porque todo viaja sin cifrar, incluida la clave: cualquiera que pueda ver el tráfico de esa red (un equipo comprometido, un puerto espejado, un intruso) la lee.
- **Un script espera el *prompt* después de un comando largo y se queda colgado. ¿Cuáles son las dos causas más probables?**
  Respuesta: La paginación (`--More--` esperando una tecla) o una confirmación (`(y/n)`) que el script no reconoce. En los dos casos el *prompt* no llega hasta que alguien responde.
- **¿Qué ventaja tiene una plantilla TextFSM sobre partir la línea por espacios?**
  Respuesta: Solo acepta líneas que cumplen el patrón de una fila válida, así que ignora encabezados, separadores y avisos; y vive en un archivo aparte, versionado y probado contra salidas guardadas.
- **¿Cuáles son las dos defensas contra un firmware que mueve una columna?**
  Respuesta: Elegir la plantilla según la versión de firmware (y negarse a leer si no hay plantilla) y validar cada campo (estado, potencia y serie con valores posibles).
- **La OLT devolvió el *prompt* sin ningún mensaje después de un `ont add`. ¿Ya está hecho?**
  Respuesta: No necesariamente. Hay que leer después de escribir y comparar con lo pedido; un *prompt* limpio no prueba que el cambio quedó como se quería.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es una clave de equipo (*host key*) en SSH y qué te protege cuando el cliente avisa que cambió?
   Pista: busca «SSH known_hosts host key verification».
2. ¿Qué algoritmos de cifrado de SSH se consideran obsoletos y por qué algunos equipos viejos todavía los usan?
   Pista: busca «SSH deprecated algorithms diffie-hellman-group1-sha1».
3. ¿Qué es la consola serie (RS-232) de un equipo de red y cuándo se usa en lugar de SSH?
   Pista: busca «out-of-band console server».
4. ¿Qué diferencia hay entre un cuantificador codicioso (*greedy*) y uno perezoso (*lazy*) en una expresión regular, y por qué importa al leer tablas?
   Pista: busca «regex greedy vs lazy quantifiers».
5. ¿Qué es TTP (*Template Text Parser*) y en qué se diferencia de TextFSM?
   Pista: busca «ttp template text parser python».

### Para saber más

- [Netmiko: código y documentación (inglés)](https://github.com/ktbyers/netmiko) · herramienta
- [Scrapli: documentación (inglés)](https://carlmontanari.github.io/scrapli/) · herramienta
- [TextFSM, de Google: código y guía de plantillas (inglés)](https://github.com/google/textfsm) · herramienta
- [ntc-templates: plantillas TextFSM para equipos de red (inglés)](https://github.com/networktocode/ntc-templates) · referencia
- [RFC 4253: el protocolo de transporte de SSH (inglés)](https://www.rfc-editor.org/rfc/rfc4253) · norma

---

# SNMP: leer estados y potencias, y escuchar traps

*Casi todas las OLT cuentan lo que ven por SNMP: árboles de números, índices que esconden el puerto y avisos que llegan sin pedirlos. Este capítulo muestra lo que un gestor necesita de ese protocolo: dónde está la potencia de cada ONT, cómo leer un puerto entero sin pedir dato por dato y cómo enterarse al momento de que una ONT se cayó.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/04-snmp.html.

Cuando el colector de Fibra Ejemplo leía las potencias por consola, recorrer los 8 puertos de la `OLT-NORTE-1` le llevaba casi un minuto: abrir la sesión, entrar en modo privilegiado, pedir `display ont optical-info` puerto por puerto, esperar cada `--More--` y convertir cada tabla con su plantilla. Con veinte OLT, eso ocupaba una sesión de consola de cada una durante buena parte del día, justo la sesión que necesitaban los trabajos de alta.

Tomás probó lo mismo por SNMP. La lectura de las 200 potencias de Las Acacias bajó a menos de un segundo, sin ninguna sesión de consola abierta y sin plantillas de texto: la OLT devolvía números, no tablas para personas. Y además, cuando una ONT se caía, la OLT le avisaba al gestor sin que nadie preguntara.

Hubo, claro, una trampa. El primer número que leyó para la ONT de Carmen fue `-2140`, y el índice de la fila era `328453`, que no se parece en nada a `0/5/3/5`. Este capítulo explica de dónde salen esos dos números.

## SNMP en lo que necesita un gestor

**SNMP** (*Simple Network Management Protocol*, protocolo simple de gestión de red) es el protocolo con el que casi todos los equipos de red cuentan su estado desde fines de los años ochenta. Su historia completa, los contadores de tráfico y cómo lo usa un NMS para vigilar toda la red están en el curso [NMS: la gestión de red](https://aaramirez.github.io/nms/temario.html) y en el capítulo 27 de [Cómo funciona un telco](https://aaramirez.github.io/telco/27-gestion-de-red.html). Aquí tomamos solo lo que necesita un gestor de OLT.

Hay dos papeles. El **gestor SNMP** (*SNMP manager*) es el programa que pregunta: en nuestro caso, el colector del gestor de OLT. El **agente** (*agent*) es el programa dentro del equipo que responde: el de la OLT. Hablan por **UDP** (*User Datagram Protocol*, protocolo de datagramas de usuario): el gestor manda las preguntas al puerto 161 del agente, y el agente manda sus avisos al puerto 162 del gestor. UDP no abre una conexión ni garantiza la entrega: si un paquete se pierde, el gestor vuelve a preguntar cuando se agota su tiempo de espera.

Para un gestor de OLT, SNMP sirve para tres cosas: **leer** estados y potencias de muchas ONT rápido, **escuchar** los avisos de la OLT y, muy de vez en cuando, **escribir** algo. Las dos primeras son el centro de este capítulo; la tercera, el final.

> **Imagínalo así.** Piensa en una biblioteca enorme donde cada dato está en una ficha, y cada ficha tiene una **signatura**: una dirección numérica que dice exactamente dónde está. `1.3.6.1.2.1.1.1.0` no significa nada para quien no conoce la biblioteca, pero el bibliotecario sabe que es «sección 1, estante 3, fila 6… ficha 0». El lector no puede pedir «la potencia de Carmen»: tiene que pedir la ficha por su signatura. Puede pedir una ficha, o pedir «la que sigue a esta», y así recorrer un estante entero. Y existe un **catálogo** que traduce cada signatura a un nombre que una persona entiende.

En SNMP, la signatura es el **OID** (*Object Identifier*, identificador de objeto): una secuencia de números separados por puntos que señala un dato dentro de un árbol mundial. El catálogo es la **MIB** (*Management Information Base*, base de información de gestión): un archivo de texto que dice qué hay en cada rama, cómo se llama, de qué tipo es y en qué unidad viene. Y el árbol entero es compartido por todos los fabricantes del mundo: cada uno tiene su rama propia.

## Las MIB del fabricante: dónde está la potencia de cada ONT

El árbol tiene ramas comunes, que todo equipo de red debería tener, y ramas privadas. Las comunes viven bajo `1.3.6.1.2.1` (llamada `mib-2`): ahí están la descripción del equipo (`sysDescr`, `1.3.6.1.2.1.1.1.0`), el tiempo desde que arrancó (`sysUpTime`, `.1.3.0`), su nombre (`sysName`, `.1.5.0`) y los contadores de cada interfaz. Ninguna rama común dice nada sobre ONT, potencias ópticas ni autorizaciones: eso es propio de cada fabricante.

Las ramas privadas viven bajo `1.3.6.1.4.1` (`enterprises`), y cada fabricante tiene su número, el **PEN** (*Private Enterprise Number*, número privado de empresa), que reparte la **IANA** (*Internet Assigned Numbers Authority*, autoridad de números asignados de Internet). Debajo de su número, cada fabricante cuelga lo que quiera, con la forma que quiera, y lo describe en sus archivos MIB. Para encontrar la potencia de una ONT en una OLT real hay que conseguir la MIB de esa marca y ese firmware, leerla y probar.

Las OLT inventadas del curso usan el número `32473`, que la [RFC 5612](https://www.rfc-editor.org/rfc/rfc5612) reservó para documentación y ejemplos: ningún equipo real lo usa. Debajo, la marca A tiene su rama `.1` y la marca B la suya, `.2`. La tabla de ONT de la marca A es esta:

| Columna | OID (con el índice al final) | Qué es | Unidad |
|---|---|---|---|
| 1 | `1.3.6.1.4.1.32473.1.1.1.1.1.<índice>` | número de serie | texto |
| 2 | `….1.1.1.2.<índice>` | perfil | texto |
| 3 | `….1.1.1.3.<índice>` | estado | 1 en línea, 2 fuera de línea |
| 4 | `….1.1.1.4.<índice>` | potencia que recibe la ONT | centésimas de dBm |
| 5 | `….1.1.1.5.<índice>` | potencia que emite la ONT | centésimas de dBm |
| 6 | `….1.1.1.6.<índice>` | potencia que recibe la OLT de esa ONT | centésimas de dBm |
| 7 | `….1.1.1.7.<índice>` | descripción | texto |

Ese `-2140` del principio era la columna 4: **centésimas de dBm**, es decir, −21,40 dBm, la potencia de Carmen. Las MIB usan enteros porque SNMP maneja mal los decimales; cada fabricante elige su escala. La marca B guarda la potencia en **décimas** (`-214`) y en otra columna. Un *driver* que se equivoca de escala reporta una ONT a −2,1 dBm o a −214 dBm, y las dos son imposibles: otra vez, conviene validar cada valor contra un rango razonable, como el de −8 a −27 dBm de una ONT clase B+.

*Diagrama: **El árbol de OID, de la raíz a la potencia de Carmen.** De izquierda a derecha, cada nodo con su número y su nombre: `iso (1)`, `org (3)`, `dod (6)`, `internet (1)`. Ahí el árbol se abre en dos ramas. Arriba, la común: `mgmt (2)`, `mib-2 (1)`, `system (1)` con `sysDescr`, `sysUpTime` y `sysName`. Abajo, la privada: `private (4)`, `enterprises (1)`, el número de documentación `32473`, la marca A `(1)`, la tabla de ONT, sus siete columnas y, en la columna 4, la fila `328453` con el valor `-2140`. Debajo de cada tramo, quién lo define: la norma, la IANA y el fabricante.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/04-snmp.html#04-diagrama-1))

## Índices que esconden marco, ranura, puerto y ONT

El último número del OID es el **índice** (*index*) de la fila: dice de qué ONT es el dato. Y cada fabricante inventa cómo convertir la posición de la ONT en un solo número. La marca A del curso usa una idea muy común: guardar cada parte de la posición en un **byte** (8 bits) de un número de 32 bits.

```
índice = marco × 2^24 + ranura × 2^16 + puerto × 2^8 + ont
```

Para Carmen, en `0/5/3/5`: 0 × 16.777.216 + 5 × 65.536 + 3 × 256 + 5 = **328.453**. Para Elena, en `0/5/3/1`, es 328.449. Escrito en hexadecimal se ve mejor la idea: `328453` es `0x00050305`, y cada par de cifras es un pedazo de la posición: `00`, `05`, `03`, `05`.

Decodificar es la operación inversa: dividir y quedarse con el resto, o desplazar bits.

```
def posicion_marca_a(indice):
    return (indice >> 24, (indice >> 16) & 0xFF, (indice >> 8) & 0xFF, indice & 0xFF)

posicion_marca_a(328453)   # (0, 5, 3, 5)
```

La marca B usa otra regla, decimal: `índice = ranura × 1000 + puerto × 100 + ont`. La ONT 5 del puerto `1/1/3` es la fila 1305. Es más fácil de leer a ojo y tiene una trampa: deja solo cien lugares por puerto. La ONT 101 del puerto 3 (1.000 + 300 + 101 = 1.401) tendría el mismo índice que la ONT 1 del puerto 4 (1.000 + 400 + 1 = 1.401). Muchas OLT GPON admiten hasta 128 ONT por puerto; si un operador llega a eso con un esquema así, dos ONT comparten fila. Otras marcas reales usan el índice de la interfaz del puerto más el número de ONT como dos números separados al final del OID. Por eso el decodificador vive en el *driver*: **el índice es una dirección, y cada marca la escribe a su manera**.

*Diagrama: **Dos maneras de esconder una posición en un número.** Arriba, la marca A: el índice `328453` en hexadecimal (`00 05 03 05`), dividido en cuatro bytes con una flecha de cada byte a su parte de la posición: marco 0, ranura 5, puerto 3, ONT 5. Abajo, la marca B: el índice `1305` dividido en cifras decimales: ranura 1, puerto 3, ONT 05. A la derecha, la trampa de la marca B: la ONT 101 del puerto 3 y la ONT 1 del puerto 4 caen en el mismo índice, 1401.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/04-snmp.html#04-diagrama-2))

Prueba el explorador: recorre el árbol de la OLT simulada hasta encontrar la potencia de una ONT, y después decodifica el índice de cualquier fila en las dos marcas.

> **Laboratorio interactivo: Explorador de MIB**
>
> Navega el árbol SNMP de la `OLT-NORTE-1` simulada rama por rama, desde `iso` hasta la tabla de ONT, y encuentra la potencia que recibe la ONT de Carmen. Después usa el decodificador: escribe un índice o mueve marco, ranura, puerto y ONT, y mira cómo queda el número en la marca A y en la marca B.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/04-snmp.html#04-lab-1

## `get`, `walk` y `bulkwalk`: cuánto cuesta leer un puerto

El gestor SNMP tiene tres formas de pedir datos, y la diferencia entre ellas es la diferencia entre un colector que funciona y uno que satura la OLT.

- **`get`** (pedido `GetRequest`): «dame el valor de este OID exacto». Sirve cuando sabes qué fila quieres, como la potencia de Carmen.
- **`walk`** (recorrido con `GetNextRequest`): «dame el que sigue a este». El gestor empieza en el comienzo de una columna y pide el siguiente, y el siguiente, hasta salirse de la columna. Recorre la tabla sin saber de antemano qué índices existen, que es lo normal: no sabes qué ONT hay en un puerto hasta preguntarlo. El costo es **una ida y vuelta por cada valor**.
- **`bulkwalk`** (recorrido con `GetBulkRequest`, que llegó con SNMPv2c): «dame los próximos *N* que siguen a este». El parámetro *N* se llama `max-repetitions`. Con *N* = 25, un pedido trae 25 filas. El costo baja a **una ida y vuelta por cada 25 valores**.

Haz la cuenta con un puerto lleno: 64 ONT y dos columnas (estado y potencia) son 128 valores. Con `walk`, son 128 pedidos más uno final para descubrir que la columna terminó: unos 130 viajes de ida y vuelta. Si cada uno tarda 20 milisegundos, son 2,6 segundos. Con `bulkwalk` y `max-repetitions` de 25, son 6 pedidos y unos 0,12 segundos. Para 48 OLT con 8 puertos cada una, la diferencia es entre minutos y segundos, y entre una OLT tranquila y una ocupada contestando paquetes.

`bulkwalk` no es gratis: cada respuesta es más grande, y el agente tiene que juntar las 25 filas antes de contestar. Una respuesta que no entra en un paquete UDP se parte en fragmentos o el agente contesta con un error de «demasiado grande» (`tooBig`). Por eso `max-repetitions` se elige: entre 10 y 50 suele ser razonable, y algunas OLT tienen un límite propio.

Hay un truco más, que usa el colector del curso: **empezar el recorrido a mitad de columna**. Como el índice de la marca A ordena las filas por marco, ranura y puerto, todas las ONT del puerto `0/5/3` están entre los índices 328.448 y 328.703. Si el `bulkwalk` empieza en `….1.1.1.4.328448` y se detiene al pasar el 328.703, lee solo ese puerto, no las 200 ONT de la OLT.

*Diagrama: **Tres formas de preguntar.** Dos participantes, el colector y el agente SNMP de la OLT; el tiempo corre hacia abajo, en tres bloques. En el primero, `get`: ① un `GetRequest` por la potencia de Carmen y ② la respuesta `-2140`. En el segundo, `walk`: ③ `GetNext` desde el comienzo de la columna, ④ la fila de la ONT 1, ⑤ `GetNext` desde esa fila, ⑥ la ONT 2, y así, una ida y vuelta por fila, hasta ⑦ una respuesta que ya es de otra columna y marca el fin. En el tercero, `bulkwalk`: ⑧ un `GetBulk` con `max-repetitions` 25 y ⑨ una respuesta con 25 filas. A la derecha, cuántas idas y vueltas cuesta leer 64 ONT con cada uno: 64 pedidos sueltos, unas 65 con `walk` y 3 con `bulkwalk`, por cada columna.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/04-snmp.html#04-diagrama-3))

> **Laboratorio interactivo: *Walk* o *bulkwalk***
>
> Lee un puerto de 64 ONT con cada método y mira cuántos paquetes viajan y cuánto tarda. Mueve el número de ONT, las columnas que lees, el tiempo de ida y vuelta de la red y el `max-repetitions`. Activa «recorrer toda la columna» para ver cuánto cuesta no empezar en el índice del puerto.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/04-snmp.html#04-lab-2

## *Traps*: la OLT avisa sin que le pregunten

Hasta aquí el gestor pregunta. Pero hay cosas que no pueden esperar al próximo recorrido del colector: una ONT que se apaga, una ONT nueva que aparece sin configurar. Para eso existe el ***trap*** (trampa, aviso): un mensaje que el agente de la OLT manda **por su cuenta** al puerto 162 del gestor, en el momento en que algo pasa.

Un *trap* lleva su propio OID, que dice qué pasó, y una lista de valores con los detalles. En la marca A del curso hay dos:

| *Trap* | OID | Lleva |
|---|---|---|
| ONT caída | `1.3.6.1.4.1.32473.1.2.0.1` | la serie (columna 1) y el estado nuevo (columna 3), con el índice de la ONT |
| ONT sin configurar | `1.3.6.1.4.1.32473.1.2.0.2` | el índice del puerto y la serie de la ONT nueva |

Con el *trap* de «ONT sin configurar», el gestor no tiene que sondear cada puerto cada minuto para descubrir las ONT nuevas: la OLT le avisa cuando Jorge enchufa una. El capítulo 8 lo usa para el autodescubrimiento.

Los *traps* tienen dos debilidades que el gestor tiene que cubrir:

1. **Viajan por UDP y nadie confirma.** Si el paquete se pierde (una red congestionada, el gestor reiniciándose), el aviso se pierde y la OLT no se entera. SNMPv2c agregó el **INFORM**, un aviso que el gestor sí confirma y que el agente reintenta si no recibe respuesta, pero no todas las OLT lo ofrecen.
2. **Pueden llegar en avalancha.** Cuando se corta la luz en un barrio, cientos de ONT avisan su último suspiro a la vez y la OLT manda cientos de *traps* en segundos. El receptor tiene que aguantarlos sin perderlos y sin tumbar al resto del gestor.

Por eso la regla es usar los dos caminos: **los *traps* para enterarse rápido, y un sondeo periódico para no depender de ellos**. Si un *trap* se perdió, el siguiente recorrido del colector encuentra la diferencia.

*Diagrama: **Una ONT se cae y la OLT avisa.** Cuatro participantes: la ONT de Carmen, la `OLT-NORTE-1`, el receptor de *traps* del gestor y el inventario; el tiempo corre hacia abajo. ① La ONT deja de responder (por ejemplo, alguien la desenchufa). ② La OLT detecta la pérdida en pocos segundos y ③ manda un *trap* SNMPv2c al puerto 162 con el OID de «ONT caída», la serie y el estado 2. ④ El receptor decodifica el índice `328453` en `0/5/3/5` y ⑤ actualiza el estado observado y registra la alarma. ⑥ Minutos después, el sondeo periódico del colector confirma el estado; si el *trap* se hubiera perdido, este paso lo habría descubierto igual. A la derecha, el tiempo típico de cada fase: segundos para el aviso, minutos para el sondeo.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/04-snmp.html#04-diagrama-4))

### Práctica (en la terminal): Lee un puerto con pysnmp y recibe un *trap*

Vas a leer por SNMP los estados y las potencias del puerto `0/5/3` de la OLT simulada, decodificar el índice de cada fila y recibir el *trap* que la OLT manda cuando apagas la ONT de Carmen. Todo corre en `127.0.0.1`. Necesitas el proyecto `gestor-olt-ejemplo` con su entorno activado (trae **pysnmp**, la biblioteca de SNMP para Python) y tres terminales. En la primera, levanta la OLT simulada; manda sus *traps* a `127.0.0.1:1620`, un puerto alto que no pide permisos de administrador (no al 1162, que en el curso es el SNMP de la `OLT-NORTE-3`):

```
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
```

Guarda este programa como `leer_puerto.py`:

```
import asyncio
import time
from pysnmp.hlapi.v3arch.asyncio import (CommunityData, ContextData, ObjectIdentity, ObjectType,
                                         SnmpEngine, UdpTransportTarget, bulk_walk_cmd)

TABLA = "1.3.6.1.4.1.32473.1.1.1.1"   # tabla de ONT de la marca A
ESTADO, RX = 3, 4                      # columnas: estado y potencia que recibe la ONT

def indice(marco, ranura, puerto, ont=0):
    return (marco << 24) + (ranura << 16) + (puerto << 8) + ont

def decodificar(i):
    return f"{i >> 24}/{(i >> 16) & 0xFF}/{(i >> 8) & 0xFF}/{i & 0xFF}"

async def leer_columna(motor, destino, columna):
    filas = {}
    async for error, estado, _, varbinds in bulk_walk_cmd(
            motor, CommunityData("publico"), destino, ContextData(), 0, 25,
            ObjectType(ObjectIdentity(f"{TABLA}.{columna}")), lexicographicMode=False):
        if error or estado:
            raise SystemExit(f"Error SNMP: {error or estado.prettyPrint()}")
        for oid, valor in varbinds:
            filas[oid[-1]] = int(valor)
    return filas

async def main():
    motor = SnmpEngine()
    destino = await UdpTransportTarget.create(("127.0.0.1", 1161), timeout=2, retries=1)
    destino.set_local_address(("127.0.0.1", 0))   # necesario en Windows; en Linux y macOS no molesta
    desde, hasta = indice(0, 5, 3), indice(0, 5, 4)
    inicio = time.perf_counter()
    estados = await leer_columna(motor, destino, ESTADO)
    potencias = await leer_columna(motor, destino, RX)
    print(f"Leídas {len(potencias)} filas en {time.perf_counter() - inicio:.2f} s")
    for i in sorted(potencias):
        if desde <= i < hasta:
            texto = "en línea" if estados.get(i) == 1 else "fuera de línea"
            print(f"{i:>9}  {decodificar(i):>9}  {potencias[i] / 100:7.2f} dBm  {texto}")
    motor.close_dispatcher()

asyncio.run(main())
```

Y este como `escuchar_traps.py`:

```
import asyncio
import time
from pysnmp.carrier.asyncio.dgram import udp
from pysnmp.entity import config, engine
from pysnmp.entity.rfc3413 import ntfrcv

def al_recibir(motor, referencia, contexto_id, contexto, varbinds, extra):
    print(time.strftime("%H:%M:%S"), "trap recibido", flush=True)
    for oid, valor in varbinds:
        print("   ", oid.prettyPrint(), "=", valor.prettyPrint(), flush=True)

async def main():
    motor = engine.SnmpEngine()
    config.add_transport(motor, udp.DOMAIN_NAME, udp.UdpTransport().open_server_mode(("127.0.0.1", 1620)))
    config.add_v1_system(motor, "curso", "publico")
    ntfrcv.NotificationReceiver(motor, al_recibir)
    print("Escuchando traps en 127.0.0.1:1620 (Ctrl+C para salir)", flush=True)
    await asyncio.Event().wait()   # espera para siempre: los traps llegan solos

asyncio.run(main())
```

La línea `set_local_address` de `leer_puerto.py` importa en Windows: con pysnmp 7, si el cliente no liga su socket a una dirección local, la consulta se queda sin respuesta (`No SNMP response received before timeout`) aunque la OLT funcione.

En la segunda terminal, deja escuchando los *traps*. En la tercera, lee el puerto, apaga la ONT de Carmen, vuelve a leer y enciéndela otra vez:

```
python escuchar_traps.py
python leer_puerto.py
python -m olt_simulada.control --olt 8081 apagar-ont 0/5/3/5
python leer_puerto.py
python -m olt_simulada.control --olt 8081 encender-ont 0/5/3/5
```

1. En la primera lectura, busca la fila `328453` y comprueba que decodifica a `0/5/3/5` con −21,40 dBm.
2. Mira cuántas filas leyó en total: es la columna entera de la OLT, no solo el puerto. ¿Cuántas eran del puerto `0/5/3`?
3. Anota la hora del apagado y la hora del *trap* en la segunda terminal.
4. Cambia el `25` de `bulk_walk_cmd` por `1` y vuelve a leer: es casi un `walk`. Compara el tiempo.
5. Compara con la solución del proyecto, que lee también por SNMPv3 y la marca B (con su índice decimal y sus décimas de dBm), cuenta las respuestas de *getbulk* y mide los milisegundos entre el apagado y el *trap*:

```
python soluciones/cap04/snmp_olt.py leer --puerto 0/5/3
python soluciones/cap04/snmp_olt.py leer --puerto 0/5/3 --v3
python soluciones/cap04/snmp_olt.py leer --marca B --snmp 1162 --puerto 1/1/3
python soluciones/cap04/snmp_olt.py prueba-trap --apagar 0/5/3/5
```

**Qué observar:** el índice de cada fila es la posición escrita como un número de 32 bits, y solo el *driver* sabe decodificarlo. La potencia llega como entero en centésimas de dBm; con la ONT apagada vale 0, que no es una medida: el estado dice que no hay nada que medir. El *trap* llega casi en el mismo segundo en que apagas la ONT, sin que el programa de lectura pregunte nada, y trae el OID de «ONT caída» (`1.3.6.1.4.1.32473.1.2.0.1`) con la serie y el estado 2 de la fila `328453`; al encenderla no llega ningún *trap*. Con `max-repetitions` de 1, la misma lectura cuesta muchas más idas y vueltas. Si no llega ningún *trap*, revisa que nada más esté usando el puerto 1620: la OLT simulada dice en su línea de arranque a dónde los manda (`Traps a 127.0.0.1:1620`) y escribe `trap ont-caida enviado` cada vez que manda uno.

## SNMPv3 frente a comunidades en texto plano

En SNMPv1 y SNMPv2c, la única protección es la **comunidad** (*community string*): una palabra que viaja en cada paquete, sin cifrar, y que funciona como clave compartida. Cualquiera que vea el tráfico de la red de gestión la lee, igual que la clave de Telnet del capítulo anterior. Y con la comunidad de lectura puede leer todo lo que el agente muestra; con la de escritura, si existe, puede cambiar cosas.

**SNMPv3** ([RFC 3411](https://www.rfc-editor.org/rfc/rfc3411) a [3418](https://www.rfc-editor.org/rfc/rfc3418)) agregó lo que faltaba con el **USM** (*User-based Security Model*, modelo de seguridad basado en usuarios, [RFC 3414](https://www.rfc-editor.org/rfc/rfc3414)):

- **Usuarios** con nombre propio en lugar de una palabra compartida.
- **Autenticación** (*authentication*): cada mensaje lleva una firma calculada con una clave, por ejemplo con SHA, que prueba quién lo mandó y que nadie lo cambió en el camino.
- **Privacidad** (*privacy*): el contenido va cifrado, por ejemplo con AES ([RFC 3826](https://www.rfc-editor.org/rfc/rfc3826)).
- **Vistas** (*views*), con el **VACM** (*View-based Access Control Model*, modelo de control de acceso basado en vistas): qué ramas del árbol puede ver o escribir cada usuario.

Hay tres niveles: sin autenticación ni cifrado (`noAuthNoPriv`), con autenticación sin cifrado (`authNoPriv`) y con las dos (`authPriv`). Para un gestor de OLT, el nivel razonable es `authPriv`, con un usuario de solo lectura para el colector. La OLT simulada del curso acepta las dos formas: la comunidad `publico` en SNMPv2c y el usuario `gestor` en SNMPv3, con SHA y AES. En pysnmp, cambiar de una a otra es cambiar `CommunityData("publico")` por `UsmUserData("gestor", "gestor123", "gestor123", authProtocol=usmHMACSHAAuthProtocol, privProtocol=usmAesCfb128Protocol)`.

¿Por qué hay tantas redes todavía con SNMPv2c? Por las mismas razones que Telnet: equipos viejos, configuraciones de fábrica y la comodidad de una sola palabra. Irene lo dejó escrito para Fibra Ejemplo: SNMPv3 con `authPriv` en todas las OLT que lo soporten, y las que no, en una red de gestión aislada, con comunidades largas, distintas por OLT y de solo lectura.

## Por qué SNMP casi nunca se usa para configurar

SNMP tiene un `SetRequest` que escribe valores, y en teoría se podría autorizar una ONT escribiendo filas en una tabla. En la práctica, casi ningún gestor lo hace, por razones que la propia comunidad de Internet escribió en 2002, en la [RFC 3535](https://www.rfc-editor.org/rfc/rfc3535), el informe de un taller que concluyó que SNMP se usaba sobre todo para leer y casi nada para configurar:

- **Las MIB de configuración son incompletas.** Muchos fabricantes publican MIB para leer, pero lo que se puede escribir es una parte pequeña de lo que permite la consola. Para muchas operaciones, simplemente no hay OID.
- **Crear una fila es complicado.** Agregar una ONT por SNMP suele exigir el mecanismo `RowStatus`: crear la fila en un estado de espera, escribir cada columna y activarla al final, en varios pasos que cada fabricante interpreta un poco distinto.
- **No hay transacciones de verdad entre varios pedidos.** Un `SetRequest` aplica sus valores todos o ninguno, pero un alta que necesita varios pedidos (crear la ONT, asignarle el servicio, la VLAN) puede quedar a medias si uno falla, y no hay forma de confirmar o deshacer el conjunto.
- **UDP y comunidades de escritura.** Un `SetRequest` perdido se reintenta sin saber si el primero llegó, y una comunidad de escritura en texto claro es una llave de la red entera.

Por eso nació **NETCONF**, con transacciones, almacén candidato y modelos de datos pensados para configurar, que es el tema del capítulo 5. En el gestor, la división queda así: **SNMP para leer y escuchar; consola, NETCONF o la API del fabricante para escribir**.

> **Un caso real.** Un operador FTTH de la región recibía los *traps* de sus OLT directamente en el mismo proceso que atendía su API. Una madrugada, un corte de energía en una zona hizo que varias OLT mandaran miles de *traps* de ONT caídas en pocos minutos. El proceso se saturó: dejó de responder la API, el sistema de atención no podía consultar potencias y los *traps* que llegaron durante la saturación se perdieron. Cuando volvió la luz, el gestor seguía mostrando cientos de ONT caídas que ya estaban en línea. La corrección tuvo tres partes: un receptor de *traps* separado, que solo los guarda en una cola; un proceso que los consume a su ritmo, juntando los avisos repetidos de una misma ONT; y un sondeo completo de cada OLT afectada después de una avalancha, para corregir lo que se hubiera perdido.

El colector de Fibra Ejemplo terminó usando SNMP para todo lo que lee: estados cada minuto, potencias cada quince, los *traps* para lo urgente y la consola reservada para escribir. La idea con la que cierra este capítulo: **SNMP es para leer y escuchar; el índice de cada fila es una dirección que hay que saber decodificar por marca.**

### Pruébate

- **¿Qué es un OID y qué es una MIB?**
  Respuesta: El OID es la dirección numérica de un dato en el árbol de SNMP, como la signatura de una ficha. La MIB es el catálogo que dice qué hay en cada rama, cómo se llama, de qué tipo es y en qué unidad viene.
- **La OLT de la marca A devuelve `-2140` en la columna 4 de la tabla de ONT. ¿Qué potencia es?**
  Respuesta: −21,40 dBm, porque la marca A guarda las potencias en centésimas de dBm.
- **¿Qué ONT es la fila `328449` en la marca A?**
  Respuesta: 328.449 = 5 × 65.536 + 3 × 256 + 1, es decir, `0/5/3/1`: la ONT de Elena.
- **¿Cuántas idas y vueltas cuesta leer 64 ONT de una columna con `walk` y con `bulkwalk` de `max-repetitions` 25?**
  Respuesta: Con `walk`, unas 65 (una por fila más la que descubre el fin). Con `bulkwalk`, 3.
- **¿Por qué el gestor no puede depender solo de los *traps*?**
  Respuesta: Porque viajan por UDP sin confirmación y se pueden perder, y porque en una avalancha el receptor puede saturarse. Hace falta un sondeo periódico que corrija lo que se perdió.
- **¿Qué agrega SNMPv3 frente a una comunidad de SNMPv2c?**
  Respuesta: Usuarios con nombre, autenticación de cada mensaje, cifrado del contenido y vistas que limitan qué ramas ve o escribe cada usuario.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es ASN.1 y la codificación BER, y por qué un mismo valor de SNMP ocupa distinto número de bytes según su tamaño?
   Pista: busca «ASN.1 BER encoding SNMP».
2. ¿Cómo se obtiene un número privado de empresa (PEN) de la IANA y quién lo puede pedir?
   Pista: busca «IANA private enterprise number request».
3. ¿Qué es el IF-MIB y qué diferencia hay entre los contadores de 32 y de 64 bits de una interfaz?
   Pista: busca «IF-MIB ifHCInOctets counter wrap».
4. ¿Qué tamaño máximo tiene un paquete UDP sin fragmentar en una red Ethernet y de dónde sale ese número?
   Pista: busca «MTU 1500 UDP payload 1472».
5. ¿Qué es la telemetría por suscripción (por ejemplo gNMI) y por qué algunos fabricantes la proponen como reemplazo del sondeo por SNMP?
   Pista: busca «gNMI streaming telemetry vs SNMP polling».

### Para saber más

- [Gestión de red, capítulo 27 de Cómo funciona un telco](https://aaramirez.github.io/telco/27-gestion-de-red.html) · lectura
- [RFC 3416: las operaciones de SNMPv2, incluido GetBulk (inglés)](https://www.rfc-editor.org/rfc/rfc3416) · norma
- [RFC 3535: informe del taller de gestión de red del IAB (inglés)](https://www.rfc-editor.org/rfc/rfc3535) · lectura
- [RFC 5612: el número de empresa para documentación (inglés)](https://www.rfc-editor.org/rfc/rfc5612) · norma
- [Documentación de pysnmp (inglés)](https://docs.lextudio.com/pysnmp/) · herramienta

---

# NETCONF, YANG, APIs REST y VOLTHA: las puertas modernas

*La consola obliga al gestor a escribir como un técnico y a leer como un adivino. Las puertas modernas cambian el texto libre por datos con nombre y tipo, y el «ojalá funcione» por una transacción. Este capítulo las abre una por una y termina con la tabla que hay que llenar antes de elegir.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html.

Es lunes y Tomás, el desarrollador del *driver* de la marca B, tiene en pantalla dos ventanas. En una, la consola de la `OLT-NORTE-1`: para dar de alta una ONT escribe `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500` y la OLT contesta con una línea de texto que hay que leer con una expresión regular. En la otra, la misma alta hecha por NETCONF: un documento XML con campos que tienen nombre, la OLT lo valida contra un modelo y, si algo no cumple, devuelve un error con la ruta exacta del campo que falló. Nada se aplica hasta que Tomás dice `commit`.

Valentina, la líder técnica del gestor, le hace la pregunta que ordena este capítulo: «¿Cuál de las dos usamos?». La respuesta corta es «la segunda, siempre que la OLT la tenga de verdad». La larga ocupa las páginas que siguen.

Las dos puertas que casi todas las OLT tienen, la consola por SSH y SNMP, están en los capítulos [03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html) y [04](https://aaramirez.github.io/gestores-de-olt/04-snmp.html). El [capítulo 30 de «Cómo funciona un telco»](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) presenta NETCONF y YANG en dos páginas; aquí se abren con el detalle que necesita quien programa un gestor.

## El formulario frente a la carta

> **Imagínalo así.** Imagina que tienes que pedirle a una oficina pública que cambie la dirección de tu casa. Puedes mandar una **carta**: «Estimados, me mudé a la calle Los Sauces, casa 14, y quisiera…». Quien la recibe tiene que leerla, entender qué pides, adivinar si «casa 14» es el número o el lote y contestarte con otra carta que tú también tienes que interpretar. O puedes llenar el **formulario oficial**: casillas con nombre («calle», «número», «código postal»), cada una con su formato, y una ventanilla que te lo devuelve en el acto si dejaste una casilla obligatoria vacía o escribiste letras donde van números. Con el formulario, además, el trámite se aprueba entero o no se aprueba: nunca queda la calle cambiada y el número viejo.

La consola es la carta. El gestor escribe frases pensadas para personas, y la OLT contesta con más frases: tablas alineadas con espacios, mensajes de error en texto libre, avisos que cambian de redacción entre versiones de firmware. Todo el trabajo de interpretar recae en el gestor, y cualquier cambio en la redacción lo rompe.

Las puertas modernas son el formulario. Tienen tres piezas que conviene separar desde el principio:

- **El modelo de datos** (*data model*): la lista de casillas, con su nombre, su tipo y sus reglas. En las redes, ese modelo se escribe en **YANG**.
- **El protocolo** (*protocol*): la ventanilla, es decir, cómo se entrega el formulario lleno, cómo se pide una copia y cómo se confirma el trámite. Los dos más usados con YANG son **NETCONF** y **RESTCONF**.
- **La codificación** (*encoding*): en qué papel se escribe el formulario. NETCONF usa **XML** (*Extensible Markup Language*, lenguaje de marcado extensible), etiquetas que abren y cierran como cajas una dentro de otra; RESTCONF acepta XML y **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript), el formato de llaves y comillas de casi todas las APIs web.

*Diagrama: **Cuatro puertas hacia la misma OLT.** Cuatro columnas, una por puerta: la consola por SSH, SNMP, NETCONF con YANG y una API REST. Cada fila responde una pregunta que le importa al gestor: qué viaja (texto, números de un árbol, XML con un modelo, JSON), si la OLT valida el pedido antes de aplicarlo, si hay transacción (todo o nada), cómo se sabe si funcionó y qué se rompe con un firmware nuevo. Las celdas verdes son ventajas para el gestor y las naranjas, trabajo extra. La consola y SNMP están a la izquierda porque son las que casi todas las OLT tienen; NETCONF es la única con transacción de verdad.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-1))

## YANG: el modelo que dice qué se puede configurar

**YANG** (*Yet Another Next Generation*, «otra nueva generación más») es un lenguaje para describir modelos de datos de equipos de red. Lo publica el **IETF** (*Internet Engineering Task Force*, Grupo de Trabajo de Ingeniería de Internet), el organismo que escribe las normas de Internet: la versión 1.1, la actual, está en la **[RFC 7950](https://www.rfc-editor.org/rfc/rfc7950)** (*Request for Comments*, el nombre histórico de las normas del IETF).

Un archivo YANG se llama **módulo** (*module*) y describe un árbol. Las piezas son pocas:

- **`container`** (contenedor): una caja con nombre que agrupa otras cosas, como una carpeta.
- **`list`** (lista): una colección de elementos del mismo tipo, cada uno identificado por una **clave** (*key*). Las ONT de una OLT son una lista cuya clave puede ser el nombre o la posición.
- **`leaf`** (hoja): un dato suelto con su **tipo** (*type*): un número, un texto, un sí o no, una dirección IP.
- **`leaf-list`**: una hoja con varios valores, como la lista de VLAN de un puerto.
- **`typedef`** (definición de tipo): un tipo con nombre y reglas, que se reutiliza. Por ejemplo, «número de serie de ONT = cuatro caracteres más ocho dígitos hexadecimales».

Además, cada hoja puede llevar restricciones: **`mandatory`** (obligatoria), **`range`** (rango de números permitidos), **`pattern`** (un patrón de texto, escrito como expresión regular), **`default`** (valor por omisión) y **`must`** (una condición que debe cumplirse entre varios campos). Las hojas se marcan también como **configuración** (*config true*: lo que el gestor escribe) o **estado** (*config false*: lo que la OLT informa y nadie puede escribir, como la potencia que recibe una ONT).

Así se ve, simplificado, el modelo de la OLT simulada del curso, cuyo espacio de nombres es `urn:ejemplo:gestores-de-olt:acceso`. El archivo completo está en el proyecto, en `olt_simulada/yang/ejemplo-acceso.yang`.

```
module ejemplo-acceso {
  namespace "urn:ejemplo:gestores-de-olt:acceso";
  prefix acc;

  typedef serie-ont {
    type string { pattern 'EJMP[0-9A-F]{8}'; }   // en el curso, solo series de ejemplo
  }

  container acceso {
    container puertos-pon {
      list puerto-pon {
        key "nombre";
        leaf nombre { type string; }               // 0/5/3
        list ont {
          key "id";
          leaf id          { type uint8 { range "1..128"; } }
          leaf serie       { type serie-ont; mandatory true; }
          leaf perfil      { type enumeration { enum hogar-200; enum hogar-500; ... }
                             mandatory true; }
          leaf descripcion { type string { length "0..64"; } }
          leaf estado      { type enumeration { enum en-linea; enum fuera-de-linea; } config false; }
          leaf rx-dbm      { type decimal64 { fraction-digits 2; } config false; }
        }
      }
    }
  }
}
```

Con ese modelo, la OLT puede rechazar una ONT sin perfil o con un perfil que no está en la lista, un número de ONT 200 en un puerto que admite 128, un número de serie con una letra de menos o una descripción de 80 caracteres, **antes** de tocar nada. Y el gestor puede leer `rx-dbm`, la potencia que recibe la ONT, sin una sola expresión regular: el dato llega con su nombre.

*Diagrama: **Un modelo YANG es un árbol.** A la izquierda, el árbol del modelo de acceso del curso: los contenedores `acceso` y `puertos-pon`, la lista `puerto-pon` con su clave `nombre`, y dentro la lista `ont` con su clave `id` y sus hojas. Las hojas de configuración van en negro; las de estado (`estado` y `rx-dbm`), en gris: son de solo lectura. A la derecha, la ONT nueva del puerto `0/5/3` escrita en XML; las líneas punteadas unen cada nodo con su etiqueta. Abajo, tres reglas que la OLT comprueba antes de aceptar: número de ONT entre 1 y 128, serie con el patrón y perfil obligatorio.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-3))

YANG tiene dos herramientas más que importan cuando hay varias marcas. **`augment`** (aumentar) permite que un fabricante agregue ramas propias a un modelo estándar sin tocarlo: «al nodo ONT del modelo común le agrego mi hoja `modo-ahorro`». **`deviation`** (desviación) permite que un fabricante declare en qué **no** cumple: «la hoja `descripcion` no la soporto» o «en mi equipo el rango es más corto». Un gestor serio lee las desviaciones de cada OLT antes de confiar en el modelo estándar.

Para explorar módulos existe **pyang**, una herramienta libre en Python que los valida y los dibuja como árbol de texto (`pyang -f tree modulo.yang`).

> **Laboratorio interactivo: Explorador YANG**
>
> Recorre el árbol del modelo de acceso del curso y haz clic en cada nodo para ver su tipo y sus reglas. Después llena el formulario de una ONT nueva para el puerto `0/5/3` y mira el XML que se arma. El validador te marca en rojo lo que falta o lo que no cumple el modelo: prueba con un número de serie de once caracteres, sin perfil, con un número de ONT fuera de rango o con uno que ya está ocupado.
>
> Es el modelo de juguete del curso (`urn:ejemplo:gestores-de-olt:acceso`), inspirado en la v-ANI de TR-385. En la marca A, el número de ONT va de 0 a 127 y los perfiles existentes son hogar-200, hogar-500 y hogar-500-voz.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-lab-2

### Práctica (en la terminal): Lee un modelo YANG de verdad del Broadband Forum

El Broadband Forum publica sus modelos YANG en GitHub. Vas a descargar el que describe la ONT tal como la ve la OLT (la «v-ANI», que se explica en la sección de TR-385) y buscar la hoja del número de serie esperado y el patrón que debe cumplir. Solo se lee un archivo público.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xponvani-v-ani-body.yang | Select-String "leaf expected-serial-number" -Context 0,8
curl.exe -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xpon-types.yang | Select-String "typedef onu-serial-number" -Context 0,4

# macOS y Linux
curl -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xponvani-v-ani-body.yang | grep -A8 "leaf expected-serial-number"
curl -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xpon-types.yang | grep -A4 "typedef onu-serial-number"
```

1. En la primera salida, lee la descripción de `expected-serial-number`: cuántos bytes tiene el número de serie y qué significa cada mitad.
2. En la segunda, copia el `pattern` del tipo `onu-serial-number` y compáralo con `EJMP0003A0F1`.
3. Opcional: si tienes Python, instala pyang con `pip install pyang`, descarga la carpeta completa del repositorio y dibuja el árbol con `pyang -f tree`.

**Qué observar:** el número de serie de una ONT son cuatro caracteres del fabricante más ocho dígitos hexadecimales, y el modelo lo exige con el patrón `[ -~]{4}[0-9a-fA-F]{8}`: el mismo dato que la consola acepta como texto suelto, aquí tiene regla. Fíjate también en las referencias a las normas UIT-T al pie de la hoja: el modelo no inventa los números, los toma de la norma. Si el archivo cambió de lugar, busca su nombre en el repositorio `BroadbandForum/yang`.

## NETCONF: leer y escribir configuración con transacciones

**NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red) es la ventanilla que recibe esos formularios. Lo define la **[RFC 6241](https://www.rfc-editor.org/rfc/rfc6241)** del IETF. Viaja dentro de **SSH** (*Secure Shell*, intérprete de comandos seguro), el mismo canal cifrado de la consola, pero no como una sesión de texto: el gestor pide el **subsistema** (*subsystem*) `netconf` y desde ahí todo son mensajes XML. El puerto asignado es el 830 ([RFC 6242](https://www.rfc-editor.org/rfc/rfc6242)); la OLT simulada del curso usa el 8301 para no pedir permisos de administrador.

Cada mensaje es una **RPC** (*Remote Procedure Call*, llamada a procedimiento remoto): el gestor manda un `<rpc>` con una operación y la OLT contesta con un `<rpc-reply>` que trae `<ok/>`, los datos pedidos o un `<rpc-error>` con la ruta del campo que falló.

### Los almacenes: lo que corre, el borrador y el arranque

Lo más valioso de NETCONF es que separa la configuración en **almacenes** (*datastores*), varias copias con distinto papel:

- **`running`** (en ejecución): la configuración activa, la que la OLT está usando ahora mismo.
- **`candidate`** (candidata): un borrador. El gestor escribe ahí todo lo que quiera; la OLT no cambia nada mientras tanto.
- **`startup`** (arranque): la que la OLT carga al encenderse, en los equipos que la separan de `running`.

Las operaciones principales son pocas: **`get-config`** lee un almacén (con un **filtro** para pedir solo una rama, por ejemplo una ONT), **`get`** lee configuración y estado juntos, **`edit-config`** escribe cambios en un almacén, **`validate`** pide que la OLT revise el borrador sin aplicarlo, **`commit`** copia el borrador a `running` de una sola vez, **`discard-changes`** tira el borrador, y **`lock`** y **`unlock`** bloquean y liberan un almacén para que nadie más escriba mientras tanto.

El resultado es una **transacción** (*transaction*): un grupo de cambios que se aplica entero o no se aplica. Si el gestor tiene que dar de alta una ONT, crear su puerto de servicio y asignarle una VLAN, escribe las tres cosas en `candidate` y hace un solo `commit`. Si la tercera no cumple el modelo, el `commit` falla y **ninguna** de las tres llega a `running`. Con la consola, en cambio, los dos primeros comandos ya se aplicaron cuando falla el tercero, y el gestor tiene que limpiar a mano (el [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html) trata esas compensaciones).

Muchas OLT ofrecen además el **commit confirmado** (*confirmed commit*): el cambio se aplica, pero si el gestor no lo confirma en unos minutos, la OLT vuelve sola a la configuración anterior. Es la red de seguridad para un cambio que podría dejar a la OLT inalcanzable, como tocar su propia red de gestión.

### Una sesión paso a paso

*Diagrama: **Una sesión NETCONF para dar de alta una ONT.** Dos participantes: el gestor, a la izquierda, y una OLT con NETCONF, a la derecha; el tiempo corre hacia abajo. En la apertura, la conexión SSH y el subsistema `netconf`. En el saludo (① y ②), cada lado manda un `<hello>` con sus capacidades: la OLT anuncia que tiene almacén candidato y validación. En el trabajo (③ a ⑥), el gestor bloquea el borrador, escribe la ONT `0/5/3/9` con `edit-config`, pide `validate` y, con todo en orden, `commit`; cada paso vuelve con un `<ok/>`. En el cierre (⑦ y ⑧), libera el bloqueo y cierra la sesión. A la derecha, la barra de fases y, abajo en naranja, el camino alternativo: si `validate` devuelve un error, el gestor manda `discard-changes` y `running` queda intacto.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-2))

No todas las OLT ofrecen `validate` por separado. La OLT simulada del curso, por ejemplo, no lo anuncia: revisa cada `edit-config` en el momento en que llega y vuelve a revisar todo en el `commit`, y el efecto para el gestor es el mismo.

Así se ve el pedido de la ONT nueva, el que viaja en el paso ④ del diagrama:

```
<rpc message-id="105" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <edit-config>
    <target><candidate/></target>
    <config>
      <acceso xmlns="urn:ejemplo:gestores-de-olt:acceso">
        <puertos-pon>
          <puerto-pon>
            <nombre>0/5/3</nombre>
            <ont>
              <id>9</id>
              <serie>EJMP0003A0F1</serie>
              <perfil>hogar-500</perfil>
              <descripcion>alta de prueba</descripcion>
            </ont>
          </puerto-pon>
        </puertos-pon>
      </acceso>
    </config>
  </edit-config>
</rpc>
```

Y así contesta la OLT simulada si el número de serie no cumple el patrón (los mensajes vienen en inglés, como en casi todos los equipos). Fíjate en `error-path`: dice exactamente qué hoja falló, algo que la consola nunca da.

```
<rpc-reply message-id="105" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <rpc-error>
    <error-type>application</error-type>
    <error-tag>invalid-value</error-tag>
    <error-severity>error</error-severity>
    <error-path>/acceso/puertos-pon/puerto-pon[nombre='0/5/3']/ont[id='9']/serie</error-path>
    <error-message>serie EJMP0003A0F: must match EJMP[0-9A-F]{8}</error-message>
  </rpc-error>
</rpc-reply>
```

En Python, la biblioteca libre **ncclient** se encarga del SSH, del saludo y de armar y desarmar el XML. El gestor del curso la usa en el *driver* de cualquier marca que tenga NETCONF.

### Práctica (en la terminal): Cambia la descripción de una ONT con NETCONF y confírmala con `commit`

Vas a conectarte por NETCONF a la OLT simulada del curso, leer la configuración de Carmen, cambiar su descripción en el almacén candidato y comprobar que `running` no cambia hasta el `commit`. Necesitas el proyecto `gestor-olt-ejemplo` instalado como en el [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html), con su entorno virtual activado. Deja la OLT simulada corriendo en una terminal:

```
# Windows (PowerShell)
cd gestor-olt-ejemplo
.venv\Scripts\Activate.ps1
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081

# macOS y Linux
cd gestor-olt-ejemplo
source .venv/bin/activate
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
```

En otra terminal, con el entorno activado, guarda este programa como `netconf_carmen.py` en la carpeta del proyecto:

```
from ncclient import manager

NS = "urn:ejemplo:gestores-de-olt:acceso"
CARMEN = "<puerto-pon><nombre>0/5/3</nombre><ont><id>5</id>{}</ont></puerto-pon>"
FILTRO = f'<acceso xmlns="{NS}"><puertos-pon>{CARMEN.format("")}</puertos-pon></acceso>'
NUEVA = "<descripcion>Casa 214, orden OS-77120</descripcion>"
CAMBIO = f'<config><acceso xmlns="{NS}"><puertos-pon>{CARMEN.format(NUEVA)}</puertos-pon></acceso></config>'

with manager.connect(host="127.0.0.1", port=8301, username="gestor",
                     password="gestor123", hostkey_verify=False,
                     look_for_keys=False, allow_agent=False) as olt:
    print("Capacidades:", [c for c in olt.server_capabilities if "candidate" in c])
    print("ANTES, running:", olt.get_config("running", filter=("subtree", FILTRO)))
    olt.edit_config(target="candidate", config=CAMBIO)
    print("DESPUÉS DE edit-config, running:", olt.get_config("running", filter=("subtree", FILTRO)))
    print("DESPUÉS DE edit-config, candidate:", olt.get_config("candidate", filter=("subtree", FILTRO)))
    olt.commit()
    print("DESPUÉS DE commit, running:", olt.get_config("running", filter=("subtree", FILTRO)))
```

```
python netconf_carmen.py
```

1. Compara las tres lecturas de `running`: antes, después de `edit-config` y después de `commit`.
2. Cambia en el programa el texto de `NUEVA` por una descripción de más de 64 caracteres y vuelve a correrlo.
3. Prueba también a quitar la línea del `commit` y a leer la ONT de Carmen por la consola (`display ont info 0/5/3 5`) mientras el cambio está solo en el borrador.

**Qué observar:** la descripción nueva aparece en `candidate` pero no en `running` hasta que se hace el `commit`; ese es el borrador en acción. Con un texto que no cumple el modelo, la OLT contesta con un `rpc-error` `invalid-value` con la ruta del dato (`.../ont[id='5']/descripcion`) y no aplica nada; ncclient lo muestra como una excepción `RPCError: descripcion: longer than 64 characters (model: length 0..64)`. La solución del proyecto hace los mismos pasos, muestra el `error-path` y prueba además editar `running` directo, que la OLT rechaza (`operation-not-supported`):

```
python soluciones/cap05/netconf_descripcion.py --puerto 0/5/3 --ont 5 --descripcion "Casa 214 - Carmen"
```

Para conectarse con ncclient a la OLT simulada hacen falta `hostkey_verify=False, look_for_keys=False, allow_agent=False`, como en el programa. Al terminar, si quieres devolverle a Carmen su descripción original, corre `python -m olt_simulada.control --olt 8081 reiniciar`.

## Los modelos del Broadband Forum para el acceso: TR-383 y TR-385

Un modelo YANG solo sirve entre marcas si todas usan el mismo. Para las redes de acceso, ese trabajo lo hace el **Broadband Forum**, el consorcio de operadores y fabricantes que también publica TR-069 para los equipos de la casa. Sus modelos se publican como informes técnicos (*Technical Reports*, TR) y el código YANG, en un repositorio público de GitHub. Los dos que le importan a un gestor de OLT son:

- **TR-383** (*Common YANG Modules for Access Networks*, módulos YANG comunes para redes de acceso): lo que comparte cualquier equipo de acceso, sea de fibra, de cobre o de otra tecnología. Interfaces, subinterfaces con sus VLAN, reenvío de capa 2, calidad de servicio, multicast para la TV, hardware (tarjetas, puertos y transceptores). Se amplía con enmiendas periódicas.
- **TR-385** (*YANG Modules for PON Management*, módulos YANG para la gestión de PON): lo propio de las redes ópticas pasivas de la UIT-T, como GPON, XGS-PON y sus sucesoras. Puertos PON, canales, T-CONT y puertos GEM, la activación y la autenticación de las ONT.

TR-385 describe la ONT con dos objetos que vale la pena conocer por su nombre, porque aparecen en todas las OLT que lo implementan. La **v-ANI** (*virtual Access Network Interface*, interfaz virtual de red de acceso) es la ONT **tal como la ve la OLT**: la que se configura en el puerto PON, con su número de ONT y el número de serie esperado (`expected-serial-number`, el de la práctica anterior). La **ANI** es la interfaz óptica de la ONT **tal como la ve la propia ONT**. Unir una con otra es, en el idioma del modelo, «autorizar» la ONT.

Fibra Ejemplo no implementa TR-385 completo en su OLT simulada: el modelo del curso es una versión de juguete, con la misma idea (por cada puerto PON, una lista de ONT con su número, el número de serie esperado, el perfil y el estado) en unas pocas hojas. Un modelo estándar real tiene decenas de módulos y miles de líneas.

### Las extensiones de cada fabricante

En la práctica, ninguna OLT habla «TR-385 puro». Los fabricantes implementan el estándar **y** agregan módulos propios con `augment` para lo que el estándar no cubre (sus perfiles de línea, sus alarmas, sus funciones especiales), y declaran `deviation` para lo que no soportan. Algunos, además, ofrecen solo su modelo propio por NETCONF, sin el estándar.

Para el gestor esto tiene una consecuencia de diseño: aunque dos marcas hablen NETCONF, **siguen necesitando dos *drivers***, porque el XML que aceptan no es idéntico. Lo que cambia es el tamaño del *driver*: traducir entre dos árboles con nombre es mucho más corto y más seguro que leer tablas de texto. El [capítulo 06](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html) arma esa interfaz común.

> **En la práctica.** Antes de confiar en el modelo estándar de una OLT, el equipo de Valentina lee de la propia OLT tres listas: los módulos que implementa (los anuncia en su `<hello>`), las desviaciones declaradas y la versión de cada módulo. Van a la tabla de capacidades del final del capítulo. Un módulo «soportado» con veinte desviaciones es, para el gestor, un módulo propio con otro nombre.

## APIs REST de fabricantes y RESTCONF

La tercera puerta se parece a la web. Una **API** (*Application Programming Interface*, interfaz de programación de aplicaciones) es un contrato para que un programa le pida cosas a otro. Las APIs **REST** (*Representational State Transfer*, transferencia de estado representacional) son el estilo más común: cada cosa tiene una dirección web (un **recurso**, *resource*) y se usan los métodos de **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto) para leerla o cambiarla: `GET` lee, `POST` crea, `PUT` o `PATCH` cambian y `DELETE` borra.

**Las APIs REST propias de cada fabricante.** Muchas OLT nuevas, o el sistema del fabricante que está delante de ellas, ofrecen una API REST con recursos propios. La OLT simulada del curso tiene una así: `GET /api/onts?puerto=0/5/3` lista las ONT de un puerto, `GET /api/onts/0/5/3/5` devuelve la de Carmen, `POST /api/onts` da de alta una nueva, `PATCH` le cambia el perfil y `DELETE /api/onts/{posicion}` la borra. Son fáciles de usar, pero cada fabricante las diseña a su manera y casi ninguna tiene transacciones: si un alta son tres pedidos y falla el tercero, los dos primeros ya quedaron.

**RESTCONF** ([RFC 8040](https://www.rfc-editor.org/rfc/rfc8040)). Es el hermano web de NETCONF: los mismos modelos YANG, pero con pedidos HTTP sueltos en lugar de una sesión SSH. Cada nodo del árbol YANG tiene su dirección bajo `/restconf/data/`, y los datos pueden ir en XML o en JSON (con el tipo `application/yang-data+json`). La ONT de Carmen en el modelo del curso sería algo como `GET /restconf/data/ejemplo-acceso:acceso/puertos-pon/puerto-pon=0%2F5%2F3/ont=5` (las barras del nombre del puerto van codificadas). La OLT simulada no tiene RESTCONF; su API es del primer tipo. RESTCONF valida contra el modelo como NETCONF, pero cada pedido se aplica solo: no tiene almacén candidato ni `commit` de varios pedidos juntos.

|  | API REST del fabricante | RESTCONF | NETCONF |
|---|---|---|---|
| Modelo publicado | a veces, en un PDF | sí, YANG | sí, YANG |
| Formato | JSON, casi siempre | JSON o XML | XML |
| Validación previa | según el fabricante | contra el modelo | contra el modelo |
| Varios cambios como uno | rara vez | no | sí, con `candidate` y `commit` |
| Facilidad para empezar | alta | alta | media |
| Igual entre marcas | no | si comparten modelo | si comparten modelo |

> **Laboratorio interactivo: La misma alta, tres puertas**
>
> Elige una puerta (consola, NETCONF o REST) y avanza paso a paso el alta de la ONT `EJMP0003A0F1` en la posición `0/5/3/9` de la OLT simulada. Mira cada mensaje que sale y cada respuesta que vuelve. Después elige dónde se corta la conexión (antes de un paso, o durante un paso con la respuesta perdida) y repite: compara en qué estado queda la OLT en cada puerta y qué cree el gestor que pasó.
>
> La OLT, los comandos y los recursos son los de la OLT simulada del curso (marca A, firmware A-5.2), salvo el paso del puerto de servicio, que es propio de este laboratorio: muestra qué pasa cuando un alta necesita más de un pedido.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-lab-1

## VOLTHA y SEBA: la OLT convertida en un equipo sencillo

Las tres puertas anteriores suponen que la OLT es una caja inteligente, con su sistema operativo y su consola, a la que el gestor le habla desde afuera. Hay otra idea, que viene del mundo de las **SDN** (*Software-Defined Networking*, redes definidas por software): sacar la inteligencia de la caja y ponerla en un software central.

**VOLTHA** (*Virtual OLT Hardware Abstraction*, abstracción de hardware de OLT virtual) es un proyecto de código abierto que hace eso con las OLT. Nació en la **ONF** (*Open Networking Foundation*, Fundación de Redes Abiertas) y desde fines de 2023 lo cuida **LF Broadband**, un fondo de la Linux Foundation, junto con **SEBA** (*SDN-Enabled Broadband Access*, acceso de banda ancha habilitado por SDN), el diseño de referencia que lo usa. Según el propio proyecto, VOLTHA está en producción en operadores grandes de Europa y Asia.

La idea, simplificada, tiene tres capas:

- **Abajo, la OLT** es una «caja blanca» (*white box*): hardware con chips PON y un programa pequeño, el **agente** (*agent*), que solo sabe obedecer. En el adaptador más usado, el agente se llama OpenOLT y habla con VOLTHA por **gRPC** (*gRPC Remote Procedure Calls*, un sistema de llamadas remotas de código abierto).
- **En el medio, VOLTHA** tiene un **adaptador** (*adapter*) por tipo de OLT y otro por tipo de ONT, que se ocupa de **OMCI** (*ONU Management and Control Interface*, la interfaz de gestión de la ONT que define la UIT-T, a fondo en [«ONT»](https://aaramirez.github.io/ont/temario.html)). Hacia arriba, VOLTHA presenta todo el sistema PON, con sus cientos de ONT, como si fuera **un switch Ethernet programable**.
- **Arriba, un controlador SDN** (en SEBA, ONOS, un controlador de código abierto) maneja ese «switch» con **OpenFlow**, un protocolo estándar para programar switches, y los sistemas del operador le piden servicios a través de una capa de mediación.

*Diagrama: **VOLTHA y SEBA en capas.** Tres franjas, de arriba hacia abajo. Arriba, los sistemas del negocio (OSS y BSS) y el controlador SDN, que ve un único switch programable. En el medio, VOLTHA: su núcleo, un adaptador de OLT y un adaptador de ONT que habla OMCI. Abajo, en la red del operador, la OLT de caja blanca con su agente y las ONT de las casas, unidas por la fibra. A la derecha, para comparar, el camino del gestor de este curso: el gestor con un *driver* por marca que habla directo con cada OLT completa. Las flechas indican qué protocolo usa cada tramo: OpenFlow arriba, gRPC hacia la OLT, OMCI hacia la ONT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-4))

¿Por qué no lo usa todo el mundo? Exige OLT compatibles con un agente abierto, un equipo que opere una plataforma de **contenedores** (*containers*, programas empaquetados con todo lo que necesitan) y asumir el soporte de punta a punta. Para un operador mediano con OLT de dos marcas ya instaladas, como Fibra Ejemplo, VOLTHA es una opción para las OLT que compre en el futuro, no una forma de manejar las que ya tiene. Por eso el gestor del curso trata a VOLTHA como **una marca más**: si algún día hay OLT detrás de VOLTHA, tendrán su *driver* que hable con VOLTHA por su API, y el resto del gestor no se entera.

> **Un caso real.** Un operador FTTH de la región probó en un mismo año una OLT de caja blanca con VOLTHA y un gestor propio para sus OLT existentes. VOLTHA funcionó en el laboratorio, pero pedía un equipo de plataforma que el operador no tenía. El gestor propio empezó por consola en todas las OLT y pasó a NETCONF en las que lo tenían bien implementado. La lección: elegir la puerta por OLT, no por moda, y dejar que el *driver* esconda la diferencia.

## Qué soporta cada OLT de verdad: la tabla antes de elegir puerta

Que el folleto de una OLT diga «soporta NETCONF/YANG» no significa que sirva para todo. Hay OLT con NETCONF solo para leer, o solo para una parte de la configuración (las interfaces sí, las ONT no), o sin TR-385, o con un `commit` que tarda un minuto. Por eso, antes de escribir un *driver*, el equipo arma una **tabla de capacidades** por marca, modelo y versión de firmware, y la llena probando contra una OLT de laboratorio, no leyendo folletos.

Para la marca A con el firmware `A-5.2`, la tabla de Fibra Ejemplo quedó así. La de la marca B la arma Tomás en el próximo capítulo.

| Tarea | Consola | SNMP | NETCONF | REST |
|---|---|---|---|---|
| Listar las ONT de un puerto | sí, con plantilla TextFSM | sí, con `bulkwalk` | sí | sí |
| Ver ONT sin configurar | sí (`display ont autofind`) | sí, y *trap* | no, no está en el modelo | sí (`/api/sin-configurar`) |
| Autorizar una ONT con su perfil | sí | no | sí, con `commit` | sí, sin transacción |
| Cambiar el perfil (el plan) | sí | no | sí, con `commit` | sí |
| Leer potencias | sí | sí, la más barata | sí | sí |
| Leer la configuración completa | sí (`display current-configuration`) | no | sí (`get-config`) | solo las ONT |
| Volver atrás si falla | a mano | — | `discard-changes` | a mano |

Cada fila tiene una **puerta elegida** y una de respaldo. En la `OLT-NORTE-1`, el gestor escribe por NETCONF, lee potencias por SNMP porque es lo que menos carga a la OLT ([capítulo 14](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html)) y usa la consola solo para lo que ninguna otra puerta permite. Esa decisión vive dentro del *driver*: el resto del gestor pide «autorizar» y no sabe por qué puerta salió.

*Diagrama: **Elegir puerta por tarea.** Una matriz con las tareas del gestor en filas (autorizar, cambiar el perfil, leer potencias, ver ONT sin configurar, leer la configuración completa) y las cuatro puertas en columnas. En cada celda, un círculo lleno marca la puerta elegida para la marca A, un círculo vacío la de respaldo y una raya lo que esa puerta no permite. Debajo, la regla con que se elige: primero la que tiene modelo y transacción, después la que menos carga a la OLT, y la consola al final.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-5))

Valentina cerró la reunión del lunes con la respuesta a su propia pregunta. Tomás escribiría el alta de la marca A por NETCONF y dejaría la consola como respaldo, y el *driver* de la marca B empezaría por la consola, la puerta que ya conocía, hasta llenar la tabla de la marca B. La regla que se llevaron es la de este capítulo: **cuando la OLT ofrece un modelo de datos y transacciones, se usan; la consola queda para lo que ninguna otra puerta permite.**

### Pruébate

- **¿Qué diferencia hay entre YANG y NETCONF?**
  Respuesta: YANG es el modelo de datos: dice qué se puede configurar, cómo se llama cada cosa y qué reglas cumple. NETCONF es el protocolo que transporta esos datos para leerlos y escribirlos. RESTCONF usa los mismos modelos con otro protocolo.
- **¿Para qué sirve el almacén `candidate` de NETCONF?**
  Respuesta: Es un borrador: el gestor escribe ahí todos los cambios, la OLT los valida y solo se aplican juntos con `commit`. Si algo falla, `discard-changes` los descarta y `running` queda intacto.
- **Una OLT rechaza un `edit-config` y devuelve un `rpc-error`. ¿Qué dato del error le ahorra trabajo al gestor frente a la consola?**
  Respuesta: El `error-path`, que dice exactamente qué hoja del modelo falló, junto con un `error-tag` estándar. En la consola el error es texto libre que cambia entre versiones.
- **¿Qué cubren TR-383 y TR-385?**
  Respuesta: TR-383, los módulos YANG comunes a cualquier red de acceso (interfaces, VLAN, reenvío, QoS, multicast, hardware). TR-385, los propios de las PON de la UIT-T (puertos PON, canales, T-CONT, GEM, activación y autenticación de las ONT).
- **¿Qué hace VOLTHA con la OLT y por qué Fibra Ejemplo no lo adopta para su red actual?**
  Respuesta: Convierte una OLT de caja blanca en un equipo sencillo y presenta todo el sistema PON como un switch programable para un controlador SDN. Exige OLT compatibles con su agente y un equipo de plataforma; sirve para OLT futuras, no para las que ya están instaladas.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el «marco» de mensajes de NETCONF y por qué la versión 1.1 cambió el separador `]]>]]>` por bloques con longitud?
   Pista: busca «NETCONF chunked framing [RFC 6242](https://www.rfc-editor.org/rfc/rfc6242)».
2. ¿Qué es la arquitectura NMDA y qué almacenes agrega, como `operational`?
   Pista: busca «[RFC 8342](https://www.rfc-editor.org/rfc/rfc8342) Network Management Datastore Architecture».
3. ¿Qué es gNMI y en qué se diferencia de NETCONF para leer datos de los equipos?
   Pista: busca «gNMI OpenConfig specification».
4. ¿Qué es un controlador SDN como ONOS y qué diferencia hay entre su interfaz «hacia el norte» y «hacia el sur»?
   Pista: busca «ONOS northbound southbound».

### Para saber más

- [RFC 6241: Network Configuration Protocol, NETCONF (IETF, inglés)](https://www.rfc-editor.org/rfc/rfc6241) · norma
- [RFC 7950: The YANG 1.1 Data Modeling Language (IETF, inglés)](https://www.rfc-editor.org/rfc/rfc7950) · norma
- [RFC 8040: RESTCONF Protocol (IETF, inglés)](https://www.rfc-editor.org/rfc/rfc8040) · norma
- [Modelos YANG del Broadband Forum, con TR-383 y TR-385 (GitHub, inglés)](https://github.com/BroadbandForum/yang) · referencia
- [VOLTHA en LF Broadband (inglés)](https://lfbroadband.org/voltha/) · lectura
- [Documentación de ncclient, la biblioteca NETCONF de Python (inglés)](https://ncclient.readthedocs.io/) · referencia
- [Automatización de red, capítulo 30 de Cómo funciona un telco](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) · lectura

---

# El driver por marca: una interfaz, muchas traducciones

*El gestor dice «autoriza esta ONT con este plan» siempre con las mismas palabras. El driver de cada marca lo convierte en los comandos exactos de esa OLT y ese firmware. Este capítulo arma esa pieza, le pone una batería de pruebas y muestra cuánto cuesta sumar una marca nueva.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html.

Tomás tiene una tarea con fecha: que el gestor de Fibra Ejemplo maneje también la `OLT-NORTE-3`, de la marca B. El *driver* de la marca A ya funciona: autoriza ONT, cambia planes, lee potencias y borra. El de la marca B está a medio hacer: sabe conectarse y listar ONT, y nada más.

La primera idea de Tomás fue copiar el *driver* A y cambiar los comandos. Valentina lo frenó con una pregunta: «¿Y cómo vas a saber que el tuyo hace lo mismo que el otro?». La respuesta de este capítulo tiene dos partes. Una **interfaz común**, que dice qué debe saber hacer cualquier *driver*, con qué datos entra y qué devuelve. Y una **batería de pruebas de contrato**, la misma para todas las marcas, que un *driver* nuevo tiene que pasar antes de tocar una OLT de verdad.

El [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html) presentó el *driver* como la única pieza que sabe con qué marca habla. Los capítulos [03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html) a [05](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) mostraron las puertas por las que puede hablar: consola, SNMP, NETCONF y REST. Aquí se arma la pieza completa.

## El intérprete: un idioma para el gestor, uno por marca para la OLT

> **Imagínalo así.** Piensa en una reunión de negocios con socios de tres países. La directora habla en español, siempre con las mismas frases: «propongan precio», «firmen el contrato». Detrás de cada socio hay un intérprete que conoce su idioma y también sus costumbres: a uno hay que pedirle las cosas con fórmulas de cortesía, a otro hay que confirmarle todo por escrito, el tercero contesta «sí» cuando quiere decir «lo voy a pensar». La directora no aprende tres idiomas ni tres costumbres: confía en que cada intérprete traduce bien, y para eso, antes de contratarlo, le tomó el mismo examen a los tres.

En el gestor, la directora es el resto del programa: la API, la cola, el descubrimiento, la reconciliación. Los socios son las OLT. Cada intérprete es un ***driver*** (controlador, traductor por marca): una clase de Python que recibe pedidos en el idioma del gestor y los convierte en lo que entiende una marca y una versión de firmware. Y el examen es la batería de pruebas de contrato.

La palabra *driver* viene de los sistemas operativos, donde un controlador de impresora traduce «imprime esta página» al lenguaje de cada modelo. La idea es la misma, y también la regla que la hace funcionar: **todo lo que depende de la marca vive en el *driver*, y nada fuera del *driver* depende de la marca.**

*Diagrama: **Una interfaz, varios *drivers*.** Arriba, las piezas del gestor que piden trabajo: la API, el trabajador de la cola, el descubrimiento, la reconciliación y el colector. Todas hablan con una sola caja, la interfaz `Driver`, con sus métodos y el atributo `capacidades`. Debajo, tres *drivers* que la implementan: marca A por consola (y con NETCONF disponible), marca B por consola y un futuro *driver* para OLT detrás de VOLTHA, en gris. Cada uno baja por su propia puerta hasta su OLT. A la derecha, la batería de pruebas de contrato apunta a los tres: el mismo examen para todos.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-1))

## La interfaz común en Python

La interfaz vive en `gestor/drivers/base.py`. En Python se escribe como una **clase abstracta** (*abstract base class*): una clase que declara métodos pero no los implementa, y que obliga a cada subclase a implementarlos. Si al *driver* de la marca B le falta un método, Python se niega a crearlo, antes de que llegue a una OLT.

```
from abc import ABC, abstractmethod

class Driver(ABC):
    """Lo que el gestor sabe pedirle a cualquier OLT, de cualquier marca."""

    capacidades: set[str] = set()        # {"autofind", "potencias", "netconf", "tv"}

    @abstractmethod
    def conectar(self) -> None: ...      # abre la sesión y averigua self.firmware

    @abstractmethod
    def cerrar(self) -> None: ...

    @abstractmethod
    def listar_ont(self, puerto: str) -> list[dict]:
        """Las ONT de un puerto: posicion, numero, serie, plan, estado, descripcion."""

    @abstractmethod
    def listar_sin_configurar(self) -> list[dict]: ...          # [{puerto, serie}]

    @abstractmethod
    def autorizar(self, puerto: str, numero: int, serie: str, plan: str,
                  descripcion: str = "") -> None:
        """Deja la ONT autorizada con su plan. Si la OLT se niega, lanza ErrorOLT."""

    @abstractmethod
    def aplicar_plan(self, posicion: str, plan: str) -> None: ...

    @abstractmethod
    def cambiar_descripcion(self, posicion: str, descripcion: str) -> None: ...

    @abstractmethod
    def leer_potencias(self, puerto: str) -> list[dict]: ...    # [{posicion, rx_dbm, ...}]

    @abstractmethod
    def borrar(self, posicion: str) -> None: ...

    @abstractmethod
    def leer_configuracion(self) -> dict: ...                   # {texto, onts}
```

Hay cuatro decisiones de diseño escondidas en esas pocas líneas, y cada una ahorra errores después.

**Los datos entran y salen en el idioma del gestor.** El puerto siempre se escribe `marco/ranura/puerto` (`0/5/3` o `1/1/3`) y la posición de una ONT siempre `marco/ranura/puerto/número` (`0/5/3/9`). Que la marca B escriba `1/1/3:6` en su consola es asunto de su *driver*: lo traduce al bajar y lo destraduce al subir. Igual con los estados: el gestor solo conoce `en-linea` y `fuera-de-linea`, aunque una marca diga `online` y otra `working`.

**El plan es el nombre del gestor.** El *driver* recibe `hogar-500` y decide cómo se llama eso en su OLT. En Fibra Ejemplo, por ahora, los perfiles tienen el mismo nombre en las dos marcas; el [capítulo 09](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html) muestra qué pasa cuando no.

**Los errores se traducen también.** La marca A contesta `Failure: the ONT ID already exists`; la marca B, `%Error 20302`. Ninguno de los dos textos debe salir del *driver*. Los dos se convierten en el mismo error del gestor, `ErrorOLT` («la OLT contestó, pero se negó»), que guarda el texto crudo solo para la auditoría. Su hermano `ErrorConexion` («no se pudo hablar con la OLT») se marca como reintentable. Así la cola decide si reintenta y la API le dice al negocio algo que entienda ([capítulo 12](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html)).

**Escribir no basta: el *driver* verifica.** `autorizar` no termina cuando la OLT dice «listo», sino cuando el *driver* vuelve a leer la ONT y la encuentra con la serie y el perfil pedidos. Por consola es la única forma de estar seguro ([capítulo 03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html)); por NETCONF es una lectura barata que confirma el `commit`.

Así se ve `autorizar` en el *driver* de la marca A cuando usa la consola, recortado a lo esencial:

```
class DriverMarcaA(Driver):
    capacidades = {"autofind", "potencias", "netconf", "tv"}

    def autorizar(self, puerto, numero, serie, plan, descripcion=""):
        validar_puerto(puerto)                       # "0/5/3", la forma neutral
        perfil = self.perfil_de(plan)                # el perfil de esta marca para el plan
        self._modo_config()                          # enable + config
        self._enviar(f"ont add {puerto} {numero} sn {serie} profile {perfil}")
        if descripcion:                              # «Failure:» se convierte en ErrorOLT
            self._enviar(f'ont modify {puerto} {numero} desc "{descripcion}"')
        self._verificar(puerto, numero, serie=serie, plan=plan)   # leer después de escribir
```

*Diagrama: **El *driver* de la marca B autoriza una ONT.** Tres participantes: el trabajador del gestor, el *driver* B y la `OLT-NORTE-3`. ① El trabajador llama `autorizar("1/1/3", 6, "EJMP0003B001", "hogar-500")`. ② El *driver* traduce la posición a `1/1/3:6` y entra al modo de configuración con `configure`. ③ Manda `onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500` y ④ la OLT contesta `%Info: onu 1/1/3:6 created`. ⑤ Sin salir del modo de configuración, ⑥ verifica con `show pon onu all 1/1/3`, ⑦ lee la fila de la ONT 6 y ⑧ le devuelve al trabajador un resultado sin rastro de la marca. A la derecha, las fases: traducir, escribir, verificar y responder.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-2))

## Capacidades: lo que una marca puede y otra no

No todas las OLT saben hacer lo mismo. Una tiene NETCONF y otra no; una lista las ONT sin configurar con un comando y otra solo las avisa por *trap*; una maneja TV multicast y otra no se usa para TV. El gestor necesita saberlo **sin preguntar la marca**, porque en cuanto aparece un `if marca == "B"` fuera del *driver*, la regla de oro se rompió y la próxima marca obliga a buscar todos esos `if` por el código.

Para eso está el atributo `capacidades`: un conjunto de palabras que cada *driver* declara. El resto del gestor pregunta por la capacidad, no por la marca:

```
if "autofind" in driver.capacidades:
    nuevas = driver.listar_sin_configurar()   # [{puerto, serie}] de toda la OLT
else:
    nuevas = esperar_traps()                  # capítulo 08
```

Las capacidades del curso son pocas y con nombre fijo: `autofind` (lista las ONT sin configurar), `potencias` (lee las potencias ópticas), `netconf` (tiene la puerta con transacciones) y `tv` (configura multicast). En el proyecto, la marca A declara las cuatro y la marca B solo `autofind` y `potencias`. Una capacidad nueva se agrega a la lista común, con su significado escrito, antes de que un *driver* la declare.

Las capacidades también deciden qué pruebas se corren. Si un *driver* no declara `tv`, la batería salta las pruebas de TV en lugar de marcarlas como fallidas; si la declara, tienen que pasar. Declarar una capacidad es una promesa que se comprueba.

> **En la práctica.** En la pantalla del gestor, las capacidades se ven como botones que aparecen o no. Si Lucía, en atención, abre una ONT de una OLT sin capacidad `tv`, el botón «revisar TV» no está, en lugar de estar y fallar. Para el NOC, la lista de capacidades por OLT es también un inventario técnico: dice qué OLT quedarán atrás cuando se lance un servicio nuevo.

## Versiones de firmware: el mismo comando que cambia de forma

La marca no alcanza para saber cómo hablarle a una OLT: hay que saber también la **versión de firmware** (*firmware version*), el software que corre dentro del equipo. El fabricante lo actualiza para corregir fallas o agregar funciones, y a veces, sin avisar, cambia la forma de una salida. La OLT simulada del curso trae casos inventados, parecidos a los que se ven en las OLT reales:

- **Una columna que se mueve.** En la marca A, el firmware `A-5.3` cambia el orden de las columnas de `display ont info`: el estado (`Run-state`) pasa antes del número de serie. Un *parser* escrito para `A-5.2` lee el estado donde esperaba la serie y viceversa. Es la trampa del [capítulo 03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html).
- **Un dato que se escribe distinto según dónde se lea.** La marca A muestra la serie como `EJMP0003A0F1` en `display ont info`, pero en su configuración (`display current-configuration`) la guarda con las cuatro letras en hexadecimal: `sn-auth 454A4D500003A0F1`. Quien compare las dos sin saberlo ve dos ONT distintas.
- **Mayúsculas.** La marca B muestra el perfil `hogar-500` en sus listados, pero en `show running-config` lo escribe `HOGAR-500`. Y como su consola no acepta espacios en el nombre de la ONT, «Casa 306» queda `Casa_306`.

La respuesta del *driver* es elegir la traducción por versión. Al conectarse, lee la versión (`display version` en la marca A, `show version` en la B) y elige la plantilla de lectura que corresponde: `plantillas/textfsm/` tiene una plantilla TextFSM por marca y por versión, y el *driver* usa la más nueva que no sea posterior al firmware de la OLT. Si la versión es desconocida, el *driver* no adivina: se niega a escribir y avisa. Leer con una plantilla vieja puede ser un error molesto; escribir con una suposición vieja puede borrar la ONT de otra casa.

*Diagrama: **El mismo dato en tres firmwares.** Tres columnas, `A-5.2`, `A-5.3` y `B-21.4`, y tres filas: la fila de la ONT en el listado, la serie en la configuración y el perfil en la configuración. En `A-5.2`, la fila dice número, serie y estado en ese orden; en `A-5.3`, el estado se adelantó a la serie (en naranja, la columna que se movió). En la configuración de la marca A, la serie aparece en hexadecimal. En la marca B, el perfil en mayúsculas. Abajo, lo que entrega el *driver* en los tres casos: el mismo diccionario, con la serie `EJMP0003A0F1`, el plan `hogar-500` y el estado `en-linea`.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-3))

Pruébalo: elige una orden y mira qué envía cada *driver*.

> **Laboratorio interactivo: Traductor de órdenes**
>
> Elige una orden del gestor (autorizar una ONT con el plan de 500 Mbps, cambiar el plan, leer potencias o borrar) y mira, lado a lado, lo que envía el *driver* de la marca A con el firmware `A-5.2`, el de la marca B y el de la marca A con un firmware viejo, `A-4.8`, que todavía tiene una OLT de la central Sur. Después cambia la posición o el plan y mira qué partes de cada traducción cambian.
>
> Las tres OLT reciben la misma orden en el puerto 3 de su tarjeta de acceso: `0/5/3` en la marca A y `1/1/3` en la marca B. El firmware `A-4.8` es inventado, como las dos marcas. En azul, la verificación; en naranja, las confirmaciones y lo que cambia respecto del `A-5.2`.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-lab-1

## Pruebas de contrato: el mismo examen para todos los *drivers*

Una **prueba de contrato** (*contract test*) comprueba que una pieza cumple lo que su interfaz promete, sin mirar cómo lo hace por dentro. Para los *drivers*, el contrato es la clase `Driver` más sus reglas escritas: qué devuelve cada método, qué error lanza en cada caso y qué estado deja en la OLT.

En el proyecto del curso, la batería está en `tests/contrato/` y se corre con **pytest**, la herramienta de pruebas más usada en Python. Cada prueba recibe un *driver* ya conectado a una OLT simulada de su marca, y la misma prueba se repite en tres casos: la marca A con `A-5.2`, la marca A con `A-5.3` (el firmware que mueve la columna) y la marca B con `B-21.4`. Antes de cada prueba, la OLT vuelve a sus datos de fábrica. Así se ven dos de las pruebas de `tests/contrato/test_contrato.py`; `caso` trae los datos de cada OLT (el puerto, un número libre, uno ocupado, una serie nueva):

```
def test_autorizar(driver, caso):
    driver.autorizar(caso["puerto"], caso["libre"], caso["nueva"], "hogar-500", "Casa nueva")
    ont = _en(driver, caso["puerto"], caso["libre"])
    assert ont is not None
    assert (ont["serie"], ont["plan"], ont["descripcion"]) == (caso["nueva"], "hogar-500", "Casa nueva")

def test_autorizar_numero_ocupado_falla(driver, caso):
    with pytest.raises(ErrorOLT):
        driver.autorizar(caso["puerto"], caso["ocupado"], caso["nueva"], "hogar-500")
```

Lo que importa no es la sintaxis sino lo que la batería exige, que se puede leer como una lista de preguntas:

- **Lo básico.** ¿Autoriza, lista, cambia el plan y la descripción, lee potencias, lee la configuración, lista las ONT sin configurar y borra? ¿Lo que lista coincide con lo que se autorizó?
- **Los errores.** ¿Un número ocupado, una serie repetida, un plan que no existe o borrar una ONT que no existe dan el error del gestor correcto, y no un texto de la marca?
- **El idioma común.** ¿Las posiciones vuelven como `0/5/3/9`, los estados como `en-linea`, las potencias como números en dBm?
- **Las trampas de la consola.** ¿Funciona con paginación (`--More--`), con la confirmación de borrado de la marca A y con el firmware `A-5.3`, que mueve una columna?
- **Las capacidades.** Para cada capacidad declarada, ¿pasa sus pruebas?

La batería corre contra la **OLT simulada**, no contra una real. Así es rápida (unos segundos), repetible (la OLT arranca siempre igual) y segura (nadie se queda sin servicio si una prueba borra la ONT equivocada). La OLT simulada se puede poner difícil a propósito: el control `firmware A-5.3` cambia la versión en caliente (la batería tiene un caso entero con ese firmware) y `cortar-conexiones` corta la sesión a la mitad, que es la prueba del [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html).

> **Laboratorio interactivo: Batería de contrato**
>
> Elige un *driver*: el de la marca A, el de la marca B a medio hacer o uno nuevo para una marca C. Marca qué métodos tiene implementados y qué capacidades declara, y corre la batería. Mira qué pruebas pasan, cuáles fallan y por qué, y cuáles se saltan porque la capacidad no está declarada.
>
> La batería es la misma para los tres drivers. Lo que la OLT de cada marca sabe hacer de verdad no se puede cambiar: si declaras una capacidad que la OLT no tiene, sus pruebas fallan.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-lab-2

### Práctica (en la terminal): Completa el *driver* de la marca B y hazlo pasar la batería de contrato

Vas a completar `gestor/drivers/marca_b.py`, que hoy solo sabe conectarse y listar ONT, a partir de la interfaz común y del *driver* de la marca A como ejemplo. Necesitas el proyecto `gestor-olt-ejemplo` instalado como en el [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html), con su entorno virtual activado. La batería levanta sola sus propias OLT simuladas en puertos libres; no hace falta tener ninguna corriendo.

```
# Windows (PowerShell)
cd gestor-olt-ejemplo
.venv\Scripts\Activate.ps1
python -m pytest tests/contrato -k B-21 -v

# macOS y Linux
cd gestor-olt-ejemplo
source .venv/bin/activate
python -m pytest tests/contrato -k B-21 -v
```

1. Corre la batería antes de tocar nada: de las 16 pruebas del caso `B-21.4`, pasan 5 (`test_capacidades`, `test_firmware` y las tres que solo usan `listar_ont`: `test_listar_ont`, `test_listar_ont_trae_todo_el_puerto` y `test_posiciones_neutrales`) y fallan 11 con `NotImplementedError`, cuyo mensaje dice qué comando usar en cada método.
2. Abre `gestor/drivers/marca_b.py` y completa `autorizar` primero: traduce la posición a `1/1/3:6`, entra con `configure`, manda `onu set 1/1/3:6 serial … service-profile … name Casa_306` (el nombre, con `_` en lugar de espacios) y verifica con `show pon onu all 1/1/3`. Vuelve a correr la batería.
3. Sigue con `aplicar_plan` y `cambiar_descripcion` (`onu modify 1/1/3:6 service-profile …` y `onu modify 1/1/3:6 name …`), `borrar` (`no onu 1/1/3:6`, que no pide confirmación), `leer_potencias` (`show pon power onu 1/1/3`, con `N/A` para las ONT fuera de línea), `listar_sin_configurar` (`show pon onu uncfg`), `leer_configuracion` (`show running-config`) y la traducción de errores (`%Error 20302` es «la ONT ya existe»).
4. Cuando todo pase, corre la batería completa de los tres casos con `python -m pytest tests/contrato -v`: son 48 pruebas. Para probar la solución del curso en lugar de tu versión, agrega `--driver-b soluciones.cap06.marca_b`.

```
python -m pytest tests/contrato -q
python -m pytest tests/contrato -q --driver-b soluciones.cap06.marca_b
```

**Qué observar:** qué pruebas fallan primero: las de lectura que no son `listar_ont` (potencias, configuración, ONT sin configurar) y después todas las de escritura. Mira también las traducciones que hay que hacer: `1/1/3/6` ↔ `1/1/3:6`, «Casa 306» ↔ `Casa_306` y los errores `%Error` de la marca B convertidos en `ErrorOLT`. Si te trabas, la solución está en `soluciones/cap06/marca_b.py`. Para que el resto del gestor use tu *driver* B sin copiarlo encima del original, define la variable `GESTOR_DRIVER_B=soluciones.cap06.marca_b` (o el módulo donde esté el tuyo).

## Grabar y reproducir: sesiones reales como casos de prueba

La OLT simulada imita a las OLT de verdad, pero las imita como alguien las escribió. El día que una OLT real conteste algo que la simulada no conoce, por ejemplo un aviso que llega a destiempo en medio de una tabla, la batería no lo va a descubrir. Para cerrar esa brecha se usa una técnica de prueba que viene del desarrollo web: **grabar y reproducir** (*record and replay*).

La idea tiene dos tiempos. **Grabar**: en el laboratorio, con una OLT real de la marca y la versión que importan, el *driver* corre sus operaciones normales y un grabador guarda cada comando enviado y cada respuesta recibida, con sus tiempos, en un archivo de texto (en la jerga, un *cassette*). **Reproducir**: en las pruebas, un servidor falso lee el archivo y contesta exactamente lo mismo, en el mismo orden. El *driver* cree que habla con la OLT real.

*Diagrama: **Grabar una vez, reproducir siempre.** Arriba, la grabación en el laboratorio: el *driver* le habla a una OLT real de la marca B y, en el medio, el grabador copia cada comando y cada respuesta a un archivo. Abajo, la reproducción en las pruebas: el mismo *driver* le habla a un reproductor que lee el archivo y contesta igual que la OLT real, sin red. Si el *driver* manda un comando que no está en la grabación, el reproductor falla la prueba: el *driver* cambió su conversación y alguien tiene que revisar si fue a propósito.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-4))

Tres reglas hacen útiles las grabaciones. **Se limpian antes de guardarse**: nada de claves, direcciones reales ni nombres de clientes, que se reemplazan por los de ejemplo antes de entrar al repositorio. **Se etiquetan por marca y firmware**: una grabación de `B-21.4` sirve para probar el *driver* contra `B-21.4`, no contra la versión siguiente. **Se vuelven a grabar** cuando llega un firmware nuevo: la diferencia entre la grabación vieja y la nueva es, literalmente, la lista de cosas que cambiaron.

Para las APIs HTTP hay bibliotecas listas, como **VCR.py** en Python, que graban y reproducen pedidos web. Para la consola por SSH lo habitual es un grabador propio de pocas decenas de líneas, que guarda pares «comando, respuesta». El gestor del curso usa los dos tipos de prueba: la OLT simulada para las situaciones que se quieren provocar (cortes, firmware nuevo, números ocupados) y las grabaciones para las respuestas reales que nadie imaginó.

## Agregar una marca nueva: la lista de trabajo y cuánto cuesta

Un año después, Fibra Ejemplo compra OLT de una tercera marca para la central Valle. Con la interfaz y la batería en su lugar, sumar la marca C es una lista de trabajo conocida:

1. **Conseguir una OLT de laboratorio** de la marca C, con el firmware que se va a instalar, y los manuales de su consola y de su API.
2. **Llenar la tabla de capacidades** ([capítulo 05](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html)): qué puertas tiene y qué tarea conviene hacer por cada una.
3. **Grabar sesiones** de las operaciones del contrato contra la OLT de laboratorio.
4. **Escribir el *driver***, método por método, con la batería como guía: se escribe hasta que pasa.
5. **Agregar la marca a la OLT simulada**, con su sintaxis, para poder provocar fallas.
6. **Escribir sus plantillas** de lectura y de planes ([capítulo 09](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html)).
7. **Piloto**: una OLT real de la marca C en producción, con pocos clientes, y la reconciliación ([capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html)) vigilando que lo que el gestor cree coincida con lo que hay.

¿Cuánto cuesta? Depende sobre todo de la puerta. Un *driver* por NETCONF con un modelo bien implementado son días de trabajo. Uno por consola, con sus plantillas, sus errores en texto libre y sus casos raros, son semanas. El costo que más se olvida es el de después: cada firmware nuevo de cada marca hay que probarlo antes de instalarlo en la red ([capítulo 16](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html)), y un gestor con cinco marcas tiene cinco calendarios de firmware.

> **Un caso real.** Un operador FTTH de la región heredó, al comprar otra empresa, OLT de una marca que su gestor no conocía. La primera versión del *driver* nuevo se escribió en dos semanas copiando y adaptando el de otra marca, sin pruebas comunes. Funcionó con las altas, pero los errores de la marca nueva llegaban al sistema de órdenes como texto crudo, y una ONT con serie repetida quedaba «en proceso» para siempre. Cuando el equipo escribió la batería de contrato y se la aplicó a los dos *drivers*, aparecieron once diferencias de comportamiento, tres de ellas en el *driver* viejo, que llevaba años en producción. La lección: la batería no solo prueba el *driver* nuevo, también descubre lo que los viejos hacían mal sin que nadie lo notara.

Tomás terminó el *driver* de la marca B en una semana. El último día no escribió código: corrió la batería contra las dos marcas, vio todo en verde y le mandó a Valentina una sola línea con el resultado. La regla que el equipo dejó escrita en la primera página del repositorio es la de este capítulo: **todo lo que depende de la marca vive en el *driver*, detrás de una interfaz común y de una batería de pruebas que cada *driver* debe pasar.**

### Pruébate

- **¿Por qué el gestor le pasa al *driver* de la marca B la posición `1/1/3/6` y no `1/1/3:6`?**
  Respuesta: Porque los datos entran y salen en el idioma del gestor. La forma `1/1/3:6` es de la consola de la marca B y su traducción vive solo dentro de su *driver*; si se filtrara, el resto del gestor tendría que saber de marcas.
- **¿Qué gana el gestor preguntando `"autofind" in driver.capacidades` en lugar de preguntar la marca?**
  Respuesta: Que ninguna pieza fuera del *driver* depende de la marca. Una marca nueva que declare la capacidad funciona sin tocar el resto del código, y la batería comprueba que la promesa se cumple.
- **¿Por qué `autorizar` vuelve a leer la ONT después de escribir?**
  Respuesta: Porque «la OLT contestó sin error» no garantiza que la ONT haya quedado como se pidió, sobre todo por consola. El *driver* termina cuando ve la serie y el perfil pedidos.
- **Una OLT de la marca A pasa del firmware `A-5.2` al `A-5.3`. ¿Qué cambia y qué hace el *driver*?**
  Respuesta: Cambia el orden de las columnas de `display ont info`. El *driver* lee la versión al conectarse y usa la plantilla TextFSM de esa versión; si la versión fuera desconocida, no escribiría y avisaría.
- **¿Qué diferencia hay entre probar contra la OLT simulada y contra una grabación?**
  Respuesta: La OLT simulada sirve para provocar situaciones (cortes, firmware nuevo, números ocupados). La grabación reproduce respuestas reales de una OLT de verdad, incluso las que nadie imaginó al escribir el simulador.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el «principio de sustitución de Liskov» y qué tiene que ver con que todos los *drivers* se puedan usar en lugar de otros?
   Pista: busca «Liskov substitution principle».
2. ¿Qué son los «protocolos» de Python (`typing.Protocol`) y en qué se diferencian de una clase abstracta para declarar una interfaz?
   Pista: busca «PEP 544 structural subtyping».
3. ¿Cómo funcionan los *fixtures* parametrizados de pytest para correr la misma prueba con varios objetos?
   Pista: busca «pytest parametrize fixtures».
4. ¿Qué son las pruebas de contrato dirigidas por el consumidor, como las de la herramienta Pact?
   Pista: busca «consumer-driven contract testing».
5. ¿Qué es la versión semántica (*semantic versioning*) y por qué muchos fabricantes de equipos de red no la usan para su firmware?
   Pista: busca «semver».

### Para saber más

- [Documentación de pytest (inglés)](https://docs.pytest.org/) · referencia
- [abc: clases base abstractas, documentación de Python (inglés)](https://docs.python.org/3/library/abc.html) · referencia
- [VCR.py: grabar y reproducir pedidos HTTP en las pruebas (inglés)](https://vcrpy.readthedocs.io/) · herramienta
- [NAPALM: una interfaz común en Python para equipos de red de varias marcas (inglés)](https://napalm.readthedocs.io/) · referencia
- [OLT: la cabecera de la red de fibra, el curso sobre la OLT por dentro](https://aaramirez.github.io/olt/temario.html) · lectura

---

# El modelo de datos: OLT, tarjeta, puerto, ONT y servicio

*Antes de mandar un solo comando, el gestor tiene que saber qué hay en la red y qué debería haber. Este capítulo arma el plano: qué entidades guarda, cómo reconoce una ONT aunque cambie de lugar, por qué guarda dos versiones de cada dato y cómo reparte números sin que dos altas elijan el mismo.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html.

El martes llegó la orden `OS-80455`: Elena Paredes, la primera clienta de Las Acacias, sube de Hogar 200 a Hogar 500. Lucía, en atención, abre la ficha de Elena en el gestor y ve dos cosas que parecen contradecirse: «plan: Hogar 500» y, justo al lado, «en la OLT: hogar-200». No es un error de la pantalla. Es el corazón de este capítulo: el gestor guarda **lo que quiere** que haya en la OLT y **lo que la OLT dice** que hay, y durante unos segundos, mientras el trabajador aplica el cambio, las dos cosas son distintas.

Todo lo que hace un gestor de OLT depende de cómo guarda la red en su base de datos. Si el modelo es confuso, el descubrimiento empareja mal, la reconciliación ve diferencias que no existen y dos altas simultáneas se pisan. Si es claro, cada pieza de los capítulos siguientes se escribe casi sola. El [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html) llamó a esta pieza **inventario** (*inventory*); aquí se abre por dentro, con las tablas de `gestor/modelo.py`.

## El plano del edificio

> **Imagínalo así.** Piensa en el administrador de un edificio grande. Tiene un plano: el edificio tiene pisos, cada piso tiene departamentos numerados, y en cada departamento vive alguien con un contrato. El plano dice que en el 5.° B vive la familia Díaz con contrato de dos dormitorios. Pero el administrador sabe que el plano y la realidad no siempre coinciden: hay que anotar por separado **lo que dice el contrato** y **lo que vio el portero** en su última ronda. Y cuando llega una familia nueva, hay que darle un departamento libre sin que dos empleados de la administración le den el mismo a dos familias en la misma mañana.

En el gestor, el edificio es la OLT, los pisos son las tarjetas, los pasillos son los puertos PON y los departamentos son los números de ONT de cada puerto. Quien vive ahí es la ONT de un cliente, con su plan. El contrato es el **estado deseado**; la ronda del portero, el **estado observado**. Y repartir departamentos es asignar recursos.

## Las entidades: de la OLT al puerto de servicio

Una **entidad** (*entity*) es un tipo de cosa que el gestor guarda, con sus datos y sus relaciones con otras. Casi todas se convierten en una tabla de la base de datos. El gestor del curso tiene siete; la OLT por dentro, con todas sus piezas, está en el curso [«OLT»](https://aaramirez.github.io/olt/temario.html), así que aquí van en una línea cada una.

- **OLT** (*Optical Line Terminal*, terminal de línea óptica): el equipo de la central. Guarda su nombre (`OLT-NORTE-1`), la central, la marca, el modelo, la versión de firmware y su dirección en la red de gestión (`10.10.0.0/16`). La marca y el firmware deciden qué *driver* se usa ([capítulo 06](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html)).
- **Tarjeta** (*card* o *board*): la placa de la OLT que lleva los puertos. En la `OLT-NORTE-1`, la tarjeta 5 es la de Las Acacias.
- **Puerto PON** (*Passive Optical Network*, red óptica pasiva): la salida de fibra que, a través de los *splitters*, llega a unas 64 casas. Se escribe `marco/ranura/puerto`: `0/5/3`.
- **ONT** (*Optical Network Terminal*, terminal de red óptica): el equipo de la casa. Guarda su número de serie, el puerto y el número que ocupa en él, el plan y su estado.
- **Perfil** (*profile*): la configuración con nombre que ya existe dentro de la OLT y que la ONT usa, como `hogar-500` (los perfiles de línea, de servicio y de tráfico están en el [capítulo 06 de «OLT»](https://aaramirez.github.io/olt/06-perfiles.html)).
- **Plantilla de plan** (*plan template*): el plan comercial escrito en el idioma del gestor, en `planes/hogar-500.yaml`, que dice qué perfil y qué servicios lleva en cada marca ([capítulo 09](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html)).
- **Puerto de servicio** (*service port*): la conexión entre una ONT y una VLAN, por ejemplo «la ONT de Carmen, VLAN 100 de Internet». Carmen, que tiene Hogar 500 + Voz, tiene dos: Internet en la VLAN 100 y voz en la VLAN 30.

Las relaciones son las del plano: una OLT tiene muchas tarjetas, una tarjeta muchos puertos, un puerto muchas ONT, una ONT muchos puertos de servicio. Cada ONT usa una plantilla de plan, y cada plantilla se traduce en un perfil distinto en cada marca.

*Diagrama: **Las entidades del gestor y sus relaciones.** Siete cajas unidas por líneas. A la izquierda, la cadena física: `OLT` → `tarjeta` → `puerto PON` → `ONT`, cada línea con «1» de un lado y «muchos» del otro. De la ONT salen dos líneas más: hacia `puerto de servicio` (una ONT tiene varios, uno por VLAN) y hacia `plantilla de plan` (muchas ONT usan la misma plantilla). La plantilla, a su vez, apunta al `perfil` que le corresponde en cada marca. Cada caja muestra sus datos principales y, en gris, el ejemplo de Las Acacias: `OLT-NORTE-1`, tarjeta 5, puerto `0/5/3`, la ONT de Carmen, sus dos puertos de servicio y la plantilla `hogar-500-voz`.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html#07-diagrama-1))

## Identificar una ONT: tres nombres para el mismo equipo

Una ONT se puede nombrar de tres maneras, y confundirlas es la fuente de los errores más caros de un gestor.

**El número de serie** (*serial number*), como `EJMP0002D214`, el de Carmen. Viene grabado de fábrica y lo informa la ONT cuando se conecta. Identifica **el aparato**: si el técnico cambia la ONT de Carmen por una nueva, la serie cambia aunque la casa, el puerto y el plan sean los mismos.

**La posición** (*position*): `0/5/3/5`, la OLT, el puerto y el número que la ONT ocupa en él. Identifica **el lugar**: si Carmen se muda, su posición nueva es otra, en otra OLT incluso, y el número 5 del puerto `0/5/3` queda libre para la próxima casa.

**El identificador interno** (*internal identifier*): un número que el gestor le asigna al **servicio** el día del alta y que **nunca cambia**, como el número de contrato de un departamento. Si Carmen cambia de equipo, de puerto o de plan, su identificador interno sigue siendo el mismo, y con él siguen su historia, sus órdenes y sus alarmas.

La regla práctica es usar cada nombre para lo suyo. Las otras tablas, como la historia y los puertos de servicio, apuntan al identificador interno, nunca a la serie ni a la posición. La serie se usa para **emparejar** una ONT que aparece con su orden ([capítulo 08](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html)). La posición se usa para **hablar con la OLT**: es lo que el *driver* necesita. Y dos restricciones de la base de datos protegen contra los choques: no puede haber dos ONT con la misma serie, ni dos ONT en la misma posición.

> **En la práctica.** El error de la casa 231 es un ejemplo conocido en Fibra Ejemplo: la ONT instalada era la `EJMP0002E531`, pero la orden se cargó con la `EJMP0002E351`, con dos cifras invertidas. Un gestor que identificara a los clientes por la serie habría creado un cliente «nuevo» sin historia cuando se corrigió el dato. Con el identificador interno, corregir la serie es cambiar un campo del mismo servicio, y queda anotado en su historia.

## Estado deseado y estado observado: dos columnas para el mismo dato

Volvamos a la pantalla de Lucía. El gestor guarda cada dato configurable de una ONT **dos veces**:

- **Deseado** (*desired state*): lo que el gestor quiere que haya en la OLT. Lo escriben las órdenes del negocio: el alta, el cambio de plan, la baja. Después de la `OS-80455`, el plan deseado de Elena es `hogar-500`.
- **Observado** (*observed state*): lo que la OLT dijo la última vez que alguien le preguntó, con la hora de esa lectura. Lo escriben el trabajador después de cada cambio y el colector en sus rondas. Hasta que el trabajador aplica el cambio, el plan observado de Elena sigue siendo `hogar-200`.

Además, hay datos que **solo** son observados, porque nadie los decide: la potencia que recibe la ONT, si está en línea, la última vez que se cayó. Esos tienen una sola columna.

¿Por qué no guardar un solo valor? Porque un solo valor obliga a elegir una mentira. Si el gestor guarda solo el deseado, la pantalla dice «Hogar 500» mientras Elena navega a 200, y nadie sabe que el cambio está pendiente o que falló. Si guarda solo el observado, la orden del negocio se pierde en cuanto el trabajador falla: nadie recuerda qué se quería. Con las dos columnas, la diferencia entre ellas **es** la lista de trabajo:

- **Deseado y observado iguales**: todo en orden.
- **Deseado distinto del observado, con un trabajo en la cola**: cambio en curso; la pantalla dice «aplicando».
- **Deseado distinto del observado, sin trabajo en la cola**: algo falló o alguien tocó la OLT a mano. Es **deriva** (*drift*), y es el tema del [capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html).

Es la misma idea que usan los sistemas de automatización modernos, como Kubernetes en la nube o Ansible en las redes: describir el estado deseado y dejar que un proceso acerque la realidad a él, en lugar de guardar una lista de comandos ejecutados.

*Diagrama: **Dos columnas para cada ONT.** Una tabla con tres filas de ejemplo: Carmen, Elena y la ONT `0/5/1/25`. Para cada una, el dato deseado a la izquierda y el observado a la derecha, con la hora de la lectura. Carmen: todo igual, en verde. Elena: plan deseado `hogar-500` y observado `hogar-200`, en naranja, con el trabajo de la `OS-80455` en la cola: «aplicando». La `0/5/1/25`: deseado «libre», observado «ONT con serie `EJMP0003A0C4`, perfil `hogar-200`», en rojo y sin trabajo en la cola: alguien la dio de alta a mano. Debajo, la regla: igual, en curso o deriva.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html#07-diagrama-2))

Recorre el modelo de Las Acacias y mira las dos columnas de cada entidad.

> **Laboratorio interactivo: Modelo vivo**
>
> Haz clic en la `OLT-NORTE-1`, baja por la tarjeta 5 hasta un puerto y elige una ONT. Mira cada entidad con sus datos deseados y observados. Después aprieta «Llega la OS-80455» y sigue el cambio de plan de Elena: cómo cambia primero el deseado, aparece el trabajo en la cola y, cuando el trabajador termina, se iguala el observado. Prueba también «Un técnico toca la consola» y mira cómo aparece una diferencia sin trabajo detrás.
>
> Datos de la OLT simulada del curso: la tarjeta 5 de la `OLT-NORTE-1` tiene 8 puertos y 200 ONT; en el `0/5/3` hay 26 y los números 9 y 17 están libres. Las series de las ONT sin nombre son inventadas para el laboratorio.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html#07-lab-1

## Recursos que se agotan: números, VLAN y puertos de servicio

Algunos datos no los elige el negocio sino el gestor, de una lista finita. Son los **recursos** (*resources*), y el gestor tiene que repartirlos sin repetir ni perder ninguno:

- **El número de ONT en el puerto.** En la OLT simulada va de 1 a 128 por puerto. En Las Acacias cada puerto atiende a lo sumo 64 casas, así que sobran números, pero no se pueden repetir: dos ONT con el mismo número en el mismo puerto es una configuración que la OLT rechaza o, peor, que pisa la ONT de otra casa.
- **Las VLAN por cliente.** En Fibra Ejemplo, el tráfico de Las Acacias viaja al BNG con dos etiquetas: la S-VLAN 2010, igual para todo el barrio, y una C-VLAN propia de cada ONT, que sale de una regla: 1300 más el número de ONT. Carmen, la ONT 5, usa la 1305. Si la regla se rompe, el BNG atiende a una casa con la identidad de otra (el BNG y sus etiquetas están en [«BNG»](https://aaramirez.github.io/bng/temario.html)).
- **Los índices de puerto de servicio**, que algunas marcas numeran por OLT y no por puerto, con un máximo por tarjeta.

### Dos altas a la vez: la carrera por el número libre

La forma ingenua de asignar un número es «busca el número libre más bajo del puerto y úsalo». En el puerto `0/5/3` de Las Acacias hay 26 ONT y los números 9 y 17 están libres, así que la próxima alta recibe el 9. Funciona perfecto con una alta por vez. Ahora imagina dos trabajadores de la cola que procesan en el mismo segundo las altas de las casas 240 y 238, las dos en ese puerto:

1. El trabajador 1 lee la tabla: el número libre más bajo es el 9.
2. El trabajador 2 lee la tabla: el número libre más bajo es el 9.
3. El trabajador 1 guarda «ONT nueva en el 9» y manda el `ont add 0/5/3 9 …`.
4. El trabajador 2 guarda «ONT nueva en el 9» y manda su `ont add 0/5/3 9 …`.

Con suerte, la OLT rechaza el segundo y queda un alta fallida que alguien tiene que mirar. Sin suerte (si el *driver* usa una operación que reemplaza en lugar de crear), el segundo cliente pisa al primero. A este tipo de error se le llama **condición de carrera** (*race condition*): el resultado depende de quién llega primero, y casi nunca aparece en las pruebas con un solo usuario.

*Diagrama: **Dos trabajadores y un número libre.** Arriba, sin protección: los trabajadores 1 y 2 leen a la vez la tabla del puerto `0/5/3` (① y ②), los dos ven libre el 9, los dos lo guardan (③ y ④) y los dos mandan `ont add 0/5/3 9` (⑤ y ⑥); la segunda alta choca. Abajo, con protección: el trabajador 1 inserta la fila de la ONT 9 dentro de una transacción (①); el trabajador 2 intenta insertar también la 9 (②) y la base de datos lo rechaza por la restricción «una ONT por posición» (③); el trabajador 2 vuelve a buscar y toma el 17 (④). Las dos altas terminan bien: la casa 240 en el 9 y la 238 en el 17.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html#07-diagrama-3))

Hay tres protecciones, y un buen gestor usa más de una:

1. **Una restricción de unicidad** (*unique constraint*) en la base de datos: «la combinación OLT, puerto y número no se repite». Si dos trabajadores intentan guardar la misma posición, la base acepta al primero y rechaza al segundo, que vuelve a buscar. Es la red de seguridad que nunca falla.
2. **Reservar dentro de una transacción**: el trabajador busca el número y guarda la reserva en la misma **transacción** (*transaction*) de la base, con el bloqueo adecuado, antes de hablar con la OLT. En bases como PostgreSQL se pide con `SELECT … FOR UPDATE`; en SQLite, la base del curso, con una transacción `BEGIN IMMEDIATE`, que deja escribir a uno solo por vez. Así lo hace la función `numero_libre` de `gestor/modelo.py`.
3. **Una fila por OLT en la cola**: si todos los trabajos de una misma OLT pasan por una sola fila, nunca hay dos altas del mismo puerto a la vez. El [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html) lo usa también para no configurar una OLT desde dos sesiones.

El orden importa: **primero se reserva en la base, después se habla con la OLT**. Si el trabajador manda el comando y recién después guarda el número, hay un momento en que la OLT tiene una ONT que el gestor no sabe que existe.

> **Laboratorio interactivo: Asignación de recursos**
>
> Lanza treinta altas en el puerto `0/5/3` a la vez, con varios trabajadores, primero sin ninguna protección y después con la restricción de unicidad, con la reserva en transacción o con las dos. Mira en la cuadrícula qué números se asignan, cuántos choques hay y qué ONT quedan pisadas, y cómo cambia la C-VLAN de cada una. Mueve el número de trabajadores para ver cuándo aparecen los choques.
>
> Cada ronda, cada trabajador toma una alta y busca el número libre más bajo. Sin reserva en transacción, todos los de una ronda leen la tabla al mismo tiempo. El puerto empieza con 26 ONT y los números 9 y 17 libres; la C-VLAN de cada ONT es 1300 más su número.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html#07-lab-2

## El esquema en una base relacional y la historia de cada cambio

El gestor del curso guarda su modelo en **SQLite**, una base de datos **relacional** (*relational database*) que vive en un solo archivo, `gestor.db`, sin servidor aparte. Para un operador con cientos de OLT, el mismo esquema se lleva a PostgreSQL u otra base con servidor; el diseño no cambia. Cómo se diseñan tablas, claves e índices en general está en el curso [«Bases de datos»](https://aaramirez.github.io/bases-de-datos/temario.html); aquí, lo propio de un gestor de OLT.

Así es la tabla de las ONT en `gestor/modelo.py`. Fíjate en los pares `_deseado` y `_observado` y en las dos restricciones: la serie es única (`UNIQUE` en su columna) y la posición también (`UNIQUE` al final). La serie tiene una sola columna porque se compara al emparejar, no se «aplica».

```
CREATE TABLE ont (
    id                    INTEGER PRIMARY KEY,   -- identificador interno: no cambia nunca
    olt_id                INTEGER NOT NULL REFERENCES olt(id),
    puerto                TEXT NOT NULL,         -- 0/5/3
    numero                INTEGER NOT NULL,      -- 5  → posición 0/5/3/5
    serie                 TEXT NOT NULL UNIQUE,
    estado_deseado        TEXT NOT NULL DEFAULT 'autorizada',  -- autorizada | borrada
    estado_observado      TEXT,                  -- en-linea | fuera-de-linea | ausente
    plan_deseado          TEXT NOT NULL,
    plan_observado        TEXT,
    descripcion_deseada   TEXT NOT NULL DEFAULT '',
    descripcion_observada TEXT,
    rx_dbm                REAL,                  -- solo observado: la última potencia leída
    observado_en          REAL,                  -- cuándo se miró la OLT por última vez
    UNIQUE (olt_id, puerto, numero)
);
```

Para ver de un vistazo qué falta aplicar, basta una consulta que compare las columnas:

```
SELECT puerto, numero, plan_deseado, plan_observado
FROM ont
WHERE plan_deseado <> plan_observado;
```

### La historia de cada cambio

El estado actual no alcanza. Cuando Carmen llama porque su Internet anda lento desde el jueves, Lucía necesita saber qué le pasó a esa ONT el jueves. Por eso el gestor guarda también una tabla de **historia** (*history* o *audit log*): una fila por cada cambio, que nunca se borra ni se edita, con quién lo pidió, qué cambió, de qué valor a qué valor, qué orden lo originó y si fue en el deseado o en el observado.

*Diagrama: **La historia de una ONT.** Una línea de tiempo horizontal para la ONT de Carmen, identificador interno fijo. Cada marca es una fila de la tabla de historia: el alta por la `OS-77120` (deseado), la autorización confirmada por el trabajador (observado), una caída y su vuelta detectadas por el colector (observado), la potencia que baja de −21,4 a −24,9 dBm y vuelve (observado) y un cambio de descripción. Las marcas de lo deseado van arriba de la línea y las de lo observado, abajo. A la derecha, la fila completa de una de ellas: hora, entidad, campo, valor anterior, valor nuevo, origen y quién.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html#07-diagrama-4))

La historia sirve a tres públicos. A **atención**, para contestar «¿qué pasó el jueves?». A **seguridad**, para saber quién cambió qué ([capítulo 15](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html)). Y a **los propios desarrolladores**, para reconstruir un error: con la historia completa se puede saber cómo estaba el modelo en cualquier momento del pasado.

### Práctica (en la terminal): Explora la base de datos del gestor

Vas a crear la base de ejemplo del gestor, con Las Acacias y las dos OLT, y mirar sus tablas con el módulo `sqlite3` que ya trae Python, sin instalar nada más. Necesitas el proyecto `gestor-olt-ejemplo` instalado como en el [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html), con su entorno virtual activado.

```
# Windows (PowerShell)
cd gestor-olt-ejemplo
.venv\Scripts\Activate.ps1
python -m gestor init --borrar

# macOS y Linux
cd gestor-olt-ejemplo
source .venv/bin/activate
python -m gestor init --borrar
```

Guarda este programa como `mirar_modelo.py` en la carpeta del proyecto y córrelo con `python mirar_modelo.py`:

```
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")   # el esquema trae acentos y flechas
db = sqlite3.connect("gestor.db")
for (tabla,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    columnas = [c[1] for c in db.execute(f"PRAGMA table_info({tabla})")]
    filas = db.execute(f"SELECT count(*) FROM {tabla}").fetchone()[0]
    print(f"{tabla} ({filas} filas): {', '.join(columnas)}")

print()
print("Restricciones de la tabla de ONT:")
for (sql,) in db.execute("SELECT sql FROM sqlite_master WHERE name LIKE 'ont%' AND sql IS NOT NULL"):
    print(sql)
```

1. En la lista de tablas, encuentra las entidades del capítulo (`olt`, `tarjeta`, `puerto`, `ont`, `plantilla` y `servicio`, que es el puerto de servicio) y la de historia, `historial`. El perfil no tiene tabla: vive dentro de cada plantilla, uno por marca. Verás también `orden`, `trabajo` y `medicion`, que usan los capítulos 08, 10 y 14.
2. En la tabla de las ONT, separa las columnas de lo deseado, las de lo observado y las que son solo observadas.
3. Busca en el `CREATE TABLE` las restricciones `UNIQUE` y piensa qué choque evita cada una.

`--borrar` empieza de cero aunque ya tengas un `gestor.db` de las prácticas anteriores.

**Qué observar:** la tabla `ont` tiene 241 filas (las 200 de Las Acacias y las 41 de la `OLT-NORTE-3`) y, recién creada la base, todas sus columnas `_observado` están vacías: el gestor sabe lo que quiere, pero todavía no le preguntó nada a la OLT. Se llenan cuando corre el trabajador, la reconciliación o el colector. La tabla `historial` arranca vacía y crece con cada cambio.

> **Un caso real.** Un operador FTTH de la región empezó su gestor con una sola columna por dato: la configuración «actual» de cada ONT, que se actualizaba al mandar el comando. Durante meses funcionó. Después, una OLT se reinició con una configuración de respaldo de dos semanas antes, y unas trescientas ONT volvieron a sus planes viejos. El gestor seguía mostrando los planes nuevos, porque nunca había vuelto a mirar. Los clientes llamaron durante tres días antes de que alguien sospechara de la OLT. El rediseño separó deseado y observado y agregó una lectura nocturna de cada OLT; la diferencia entre las dos columnas pasó a ser la primera alarma del día.

Elena navegó a 500 megas once segundos después de que Lucía abrió su ficha. En ese tiempo, el modelo hizo lo que debía: guardó lo que el negocio quería, mostró lo que la OLT tenía, puso el trabajo en la cola y, cuando el trabajador terminó, igualó las dos columnas y dejó la historia escrita. La regla del capítulo es la que hace posible todo lo que sigue: **el gestor guarda por separado lo que quiere y lo que ve; comparar las dos columnas es la base de todo lo demás.**

### Pruébate

- **¿Qué identifica el número de serie, qué la posición y qué el identificador interno?**
  Respuesta: La serie identifica el aparato (cambia si se reemplaza la ONT). La posición identifica el lugar en la OLT (cambia si el cliente se muda). El identificador interno identifica el servicio y no cambia nunca; por eso las demás tablas apuntan a él.
- **¿Por qué el gestor guarda un valor deseado y otro observado para el plan de cada ONT?**
  Respuesta: Porque con uno solo hay que elegir entre mostrar lo que se quiere aunque no esté aplicado, o perder la orden si el cambio falla. La diferencia entre los dos es la lista de trabajo pendiente o la deriva.
- **El plan deseado y el observado de una ONT son distintos y no hay ningún trabajo en la cola. ¿Qué significa?**
  Respuesta: Que algo falló sin dejar trabajo pendiente o que alguien cambió la OLT a mano: es deriva, y la reconciliación decide quién tiene razón.
- **¿Qué C-VLAN le toca a la ONT 12 de un puerto de Las Acacias?**
  Respuesta: La 1312: la regla es 1300 más el número de ONT.
- **Dos trabajadores eligen a la vez el número libre más bajo de un puerto. ¿Qué tres protecciones evitan el choque?**
  Respuesta: Una restricción de unicidad en la base, reservar el número dentro de una transacción antes de hablar con la OLT, y una sola fila de trabajos por OLT.
- **¿Por qué se reserva el número en la base antes de mandar el comando a la OLT?**
  Respuesta: Para que nunca haya un momento en que la OLT tenga una ONT que el gestor no conoce: si el comando falla, se libera la reserva; si la base falla, no se mandó nada.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué son las formas normales de una base de datos relacional y cuándo conviene romperlas a propósito?
   Pista: busca «normalización bases de datos tercera forma normal».
2. ¿Qué es un UUID y qué ventajas y desventajas tiene frente a un número entero autoincremental como identificador interno?
   Pista: busca «UUID vs autoincrement primary key».
3. ¿Qué niveles de aislamiento de transacciones existen (por ejemplo, *read committed* y *serializable*) y qué anomalías evita cada uno?
   Pista: busca «niveles de aislamiento SQL».
4. ¿Qué es el patrón *event sourcing* y en qué se diferencia de guardar el estado actual más una tabla de historia?
   Pista: busca «event sourcing Martin Fowler».
5. ¿Cómo maneja SQLite la escritura de varios procesos a la vez y qué es su modo WAL?
   Pista: busca «SQLite WAL mode concurrency».

### Para saber más

- [Documentación de SQLite: restricciones y transacciones (inglés)](https://www.sqlite.org/lang_transaction.html) · referencia
- [sqlite3, el módulo de Python para SQLite (inglés)](https://docs.python.org/3/library/sqlite3.html) · referencia
- [Bases de datos, el curso de diseño de tablas, claves y consultas](https://aaramirez.github.io/bases-de-datos/temario.html) · lectura
- [OLT: la cabecera de la red de fibra, con tarjetas, puertos, perfiles y VLAN](https://aaramirez.github.io/olt/temario.html) · lectura

---

# Autodescubrimiento y autorización de ONT

*Jorge conecta la fibra en la casa y la ONT enciende sus luces. En la central, la OLT ve un equipo que nadie le presentó. Este capítulo sigue a ese equipo desde que aparece «sin configurar» hasta que el cliente navega: cómo lo encuentra el gestor, cómo lo empareja con su orden, qué hace cuando algo no coincide y cuánto tarda todo.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html.

Son las 10:40 de la mañana y Jorge, el técnico de campo, termina de conectar la acometida en la casa 240 de Las Acacias. Enchufa la ONT, que es la `EJMP0003A0F1`, y mira las luces: la de energía encendida, la de PON parpadeando. Antes, en este momento, Jorge llamaba por teléfono al NOC, dictaba el número de serie letra por letra y esperaba a que alguien lo escribiera en la consola de la OLT. A veces esperaba veinte minutos. A veces el número llegaba con una letra cambiada.

Con el gestor, Jorge no llama a nadie. Medio minuto después, la luz de PON queda fija y la aplicación de su teléfono dice «ONT autorizada, plan Hogar 500». Lo que pasó en ese medio minuto, entre la OLT, el gestor y la orden de instalación, es el tema de este capítulo, y es probablemente la función del gestor que más se nota en el día a día de un operador.

## Lo que pasa en la fibra, en una línea, y lo que le toca al gestor

Cuando una ONT se enciende, la OLT la descubre por la fibra: le pide su número de serie y, si la tiene en su lista de ONT autorizadas, la deja entrar; si no, la anota en una lista de **ONT sin configurar** (*unconfigured ONT*, también llamada *autofind*). Cómo se autentica una ONT, por **número de serie** o por **LOID** (*Logical ONU Identifier*, identificador lógico de la ONT, una clave de la línea que el técnico escribe en el equipo), está a fondo en el [capítulo 05 de «ONT»](https://aaramirez.github.io/ont/05-autenticacion.html); el alta vista desde la OLT, en el [capítulo 09 de «OLT»](https://aaramirez.github.io/olt/09-aprovisionamiento.html).

Aquí importa lo que viene después: la OLT **sabe** que hay una ONT nueva, pero no sabe de quién es ni qué plan lleva. Eso lo sabe el negocio, en la **orden de servicio** (*service order*) que creó el vendedor y que trae el número de serie que Jorge registró al instalar. El trabajo del gestor es unir las dos cosas: enterarse de que apareció una ONT, encontrar su orden, decidir si la autoriza y hacerlo.

*Diagrama: **De la fibra a la ONT autorizada.** Cinco participantes: la ONT de la casa, la `OLT-NORTE-1`, el gestor, el sistema de órdenes y Jorge con su aplicación. ① La ONT enciende y la OLT la descubre por la fibra. ② La OLT la anota como sin configurar en el puerto `0/5/3` y manda un *trap*. ③ El gestor se entera (por el *trap* o en su próximo sondeo). ④ Busca una orden con esa serie y ⑤ la encuentra: `EJMP0003A0F1`, puerto esperado `0/5/3`, plan `hogar-500`. ⑥ Asigna número, perfil y servicios y pone el trabajo en la cola. ⑦ El *driver* autoriza en la OLT y ⑧ verifica que quedó en línea. ⑨ El gestor avisa al sistema de órdenes y a la aplicación de Jorge. A la derecha, las fases: descubrir, emparejar, autorizar y avisar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html#08-diagrama-1))

## Encontrar las ONT sin configurar: preguntar o esperar el aviso

El gestor tiene dos maneras de enterarse de que apareció una ONT, las mismas que se usan para casi todo lo que pasa en una red.

**Sondear** (*polling*): cada cierto tiempo, el gestor le pregunta a cada OLT por su lista de ONT sin configurar. En la OLT simulada de la marca A es el comando `display ont autofind`; en la marca B, `show pon onu uncfg`; por la API REST, `GET /api/sin-configurar`. El *driver* traduce todas al mismo resultado: una lista de pares «puerto, serie». Sondear es simple y confiable, pero tiene dos costos. El primero es la **demora**: si el gestor pregunta cada cinco minutos, una ONT espera en promedio dos minutos y medio antes de que alguien la vea, y hasta cinco en el peor caso. El segundo es la **carga**: veinte OLT preguntadas cada minuto son 1.200 consultas por hora, casi todas para escuchar «no hay nada nuevo».

**Escuchar el *trap***: muchas OLT mandan un aviso **SNMP** (*Simple Network Management Protocol*, protocolo simple de gestión de red) en el momento en que aparece una ONT sin configurar. Un ***trap*** (aviso no pedido) es un mensaje que el equipo envía por su cuenta, sin que nadie le pregunte ([capítulo 04](https://aaramirez.github.io/gestores-de-olt/04-snmp.html)). La OLT simulada del curso los manda a `127.0.0.1:1620`. Con *traps*, la demora baja a segundos y la carga desaparece. El problema es que el *trap* viaja por **UDP** (*User Datagram Protocol*, protocolo de datagramas de usuario), que no confirma la entrega: si el gestor estaba reiniciándose o un enlace perdió el paquete, el aviso no llega y nadie lo vuelve a mandar.

Por eso el diseño que funciona usa **las dos**: el *trap* para enterarse rápido y un sondeo lento, por ejemplo cada diez o quince minutos, como red de seguridad para lo que el *trap* no trajo. Si el *driver* de una marca no declara la capacidad `autofind` ([capítulo 06](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html)), el gestor solo puede esperar los *traps* o comparar listados completos.

Un detalle que evita sustos: la lista de sin configurar **no es un evento, es un estado**. Una ONT puede aparecer, desaparecer porque el técnico la desenchufó para mover el cable, y volver a aparecer. El gestor no la trata como «nueva» cada vez: la guarda una sola vez, con la hora en que la vio por primera y por última vez.

> **Laboratorio interactivo: Descubrimiento en vivo**
>
> Conecta ONT en distintos puertos de la OLT simulada y mira cuándo aparecen en la lista del gestor, primero solo con sondeo y después con *traps*. Mueve el intervalo de sondeo y la probabilidad de que un *trap* se pierda, y mira cuánto espera cada ONT y cuántas consultas le cuesta a la OLT.
>
> Conecta una ONT en un puerto (cada clic es una ONT nueva):
>
> El reloj corre acelerado: un segundo de la página son dos minutos de la central. La OLT es la `OLT-NORTE-1` con sus 8 puertos de Las Acacias; las series son de laboratorio.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html#08-lab-1

## Emparejar con la orden de instalación

Encontrada la ONT, el gestor busca su orden. Las órdenes que esperan una ONT están en su base, con el número de serie que el técnico registró, la OLT y el puerto donde se espera la ONT (los decidió el estudio de **factibilidad**, que dijo qué caja y qué puerto atienden esa casa) y el plan.

El emparejamiento compara tres datos, en este orden:

1. **El número de serie.** Es la llave. Si hay una orden abierta con exactamente esa serie, es candidata; si no hay ninguna, la ONT no tiene dueño conocido.
2. **La OLT y el puerto.** La ONT apareció en `0/5/3`; la orden la espera en `0/5/3`. Si coinciden, el emparejamiento es completo.
3. **El estado de la orden.** Tiene que estar lista para activar: no cancelada, no suspendida por falta de pago, no esperando otra cosa.

Cuando las tres coinciden, no hay nada que decidir. Lo interesante es todo lo demás, y la regla que Valentina escribió en la pizarra el primer día: **lo que no coincide se muestra, no se adivina**. Una serie parecida no es la misma serie. Un puerto vecino no es el puerto esperado. El gestor puede **sugerir** («la serie `EJMP0002E531` se parece a la de la orden de la casa 231, `EJMP0002E351`: ¿dos cifras invertidas?»), pero la decisión la toma una persona, porque autorizar la ONT equivocada es darle servicio a quien no pagó, o dárselo a una casa con el plan de otra.

*Diagrama: **Cómo decide el gestor.** Un árbol de decisión que empieza con «apareció una ONT sin configurar». Primera pregunta: ¿hay una orden abierta con esta serie? Si no, ¿hay una parecida (una o dos cifras distintas)? Si la hay, «sugerir a una persona»; si no, «mostrar como ONT sin dueño». Si hay orden, segunda pregunta: ¿la OLT y el puerto coinciden? Si no, «escalar: puerto equivocado». Tercera: ¿la orden está lista para activar? Si no, «esperar». Cuarta: ¿la serie ya está autorizada en otra posición? Si sí, «escalar: posible mudanza o clon». Solo al final de la rama donde todo coincide aparece, en verde, «autorizar».* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html#08-diagrama-2))

## Autorización manual, semiautomática y automática

Con el emparejamiento resuelto, queda decidir **quién aprieta el botón**. Hay tres niveles, y un operador suele pasar por los tres en ese orden, a medida que confía en sus datos:

- **Manual.** El gestor muestra la lista de ONT sin configurar con su orden sugerida y una persona del NOC aprieta «autorizar» en cada una. Es más rápido que la consola, porque el gestor ya trae todos los datos, pero todavía depende de que alguien esté mirando.
- **Semiautomática.** El gestor autoriza solo cuando la coincidencia es completa (serie, OLT, puerto y orden lista) y deja el resto en una bandeja para una persona. Es el punto de equilibrio de la mayoría de los operadores: el 90 % de las instalaciones no necesita a nadie y el 10 % raro lo ve alguien con criterio.
- **Automática.** El gestor autoriza toda ONT que aparezca, con o sin orden, con un plan por defecto o una VLAN de «pendiente de activar». Se usa en algunos modelos de venta donde el cliente compra la ONT en una tienda y la activa él mismo con un portal. Es la más rápida y la más peligrosa: sin la orden, cualquier ONT compatible conectada a la red recibe algo.

Fibra Ejemplo arrancó con manual en las 20 OLT de las centrales Norte, Centro y Sur durante dos semanas, para medir cuántas veces el gestor sugería bien. Cuando la sugerencia acertaba en todos los casos completos, pasó a semiautomática.

## Asignar el número, el perfil y los puertos de servicio

Autorizar no es solo decir «sí». El gestor arma la configuración completa de la ONT con lo que ya tiene en su modelo ([capítulo 07](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html)):

- **El número de ONT** en el puerto: el libre más bajo, reservado dentro de una transacción antes de hablar con la OLT. En el puerto `0/5/3` de Las Acacias, con 26 ONT y los números 9 y 17 libres, la `EJMP0003A0F1` recibe el 9.
- **El perfil**, que sale de la plantilla del plan de la orden: `hogar-500` ([capítulo 09](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html)).
- **Los puertos de servicio**: la VLAN 100 de Internet, la 30 si el plan tiene voz, la 40 si tiene TV, y la de gestión, la 50, para que el ACS pueda configurar el equipo después.
- **La descripción**, con la orden y la dirección, para que quien mire la OLT por consola entienda qué es cada ONT.

Con todo eso, el gestor pone **un solo trabajo** en la cola: «autorizar la ONT `EJMP0003A0F1` en `0/5/3/9` con el plan `hogar-500`». El trabajador llama al *driver*, el *driver* autoriza y verifica, y el gestor actualiza el estado observado. Si algo falla a la mitad, la cola reintenta sin duplicar ([capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html)).

### Práctica (en la terminal): Descubre y autoriza las ONT que tienen orden

La OLT simulada arranca con tres ONT sin configurar y el inventario del gestor, con tres órdenes de alta pendientes: la `OS-95001` de la casa 240 (`EJMP0003A0F1`, esperada en `0/5/3`), la `OS-95002` de la casa 150 (`EJMP0003A0F2`, esperada en `0/5/2`) y la `OS-95003`, que es de la `OLT-NORTE-3` (`EJMP0003B0F1` en `1/1/2`). Vas a correr el descubrimiento, que solo mira y clasifica, y después la tarea que además autoriza las que coinciden. Necesitas el proyecto `gestor-olt-ejemplo` instalado como en el [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html) y la OLT simulada de la marca A corriendo en otra terminal:

```
# Windows (PowerShell)
cd gestor-olt-ejemplo
.venv\Scripts\Activate.ps1
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081

# macOS y Linux
cd gestor-olt-ejemplo
source .venv/bin/activate
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
```

En la segunda terminal, con el entorno activado, corre uno por uno:

```
python -m gestor init --borrar
python -m gestor descubrir --olt OLT-NORTE-1
python -m gestor descubrir --olt OLT-NORTE-1
python soluciones/cap08/descubrir_y_autorizar.py
```

1. `init --borrar` empieza con un inventario limpio (si la OLT simulada viene de otra práctica, devuélvela antes a sus datos de fábrica con `python -m olt_simulada.control --olt 8081 reiniciar`). Mira la salida del primer `descubrir`: cada ONT sin configurar sale con su clase. `EJMP0003A0F1` en `0/5/3` sale `coincide` con la `OS-95001`; `EJMP0003A0F2` apareció en `0/5/1` y su orden la espera en `0/5/2`: `puerto-equivocado`; `EJMP0003A0F3`, en `0/5/6`, sale `sin-orden`.
2. Corre el mismo `descubrir` otra vez: el resultado es idéntico, porque `gestor/descubrimiento.py` solo mira y arma la lista.
3. Abre `gestor/descubrimiento.py` y escribe la parte que falta: por cada ONT que coincide, encolar un alta con la clave `alta:<orden>` y marcar la orden como en cola; todo lo demás, solo informarlo. Compara tu versión con `soluciones/cap08/descubrir_y_autorizar.py`, que es lo que corre el último comando: descubre dos veces seguidas, llama al trabajador y vuelve a descubrir.

**Qué observar:** en la segunda corrida de la solución, la casa 240 aparece como `en-curso` y no se encola otra alta (`trabajos nuevos: 0`): la orden ya está `en_cola` y, aunque no lo estuviera, la clave `alta:OS-95001` de la cola no deja duplicar el trabajo. Esa es la propiedad que permite correr el descubrimiento cada minuto sin miedo. Después del trabajador, la `EJMP0003A0F1` queda autorizada en `0/5/3/9` (compruébalo en la consola con `display ont info 0/5/3 9`) y desaparece de la lista; las otras dos siguen ahí, mostradas y no adivinadas. La solución recorre también la `OLT-NORTE-3`, que está en el inventario: verás un error de que su *driver* todavía no sabe listar las ONT sin configurar (o de conexión, si no la levantaste). Hasta completar el *driver* B del capítulo 06, esa OLT no se puede descubrir.

## Casos raros: puerto equivocado, ONT duplicada y la que estaba en otra OLT

En una red de miles de instalaciones, lo raro pasa todas las semanas. Los casos que el gestor tiene que reconocer, con lo que conviene hacer en cada uno:

**La ONT en el puerto equivocado.** La orden la espera en `0/5/3` y apareció en `0/5/4`. Casi siempre es que el técnico conectó la acometida en otro puerto de la caja NAP, o que la factibilidad asignó mal. Si el gestor la autoriza donde apareció, el cliente navega, pero el inventario de planta queda mintiendo y la próxima avería se busca en el puerto equivocado. Lo correcto es avisarle a Jorge en el momento, mientras todavía está en la casa, para que la cambie de puerto o confirme que el inventario estaba mal.

**La serie que casi coincide.** El caso de la casa 231: la orden decía `EJMP0002E351` y la ONT era la `EJMP0002E531`. El gestor la sugiere, una persona confirma con Jorge y se corrige la serie de la orden, nunca al revés.

**La ONT duplicada.** La misma serie aparece a la vez en dos puertos, o en un puerto mientras ya está autorizada y en línea en otro. Una serie es única de fábrica, así que dos equipos con la misma serie significan una **clonación** (*cloning*): alguien copió la identidad de una ONT para usar el servicio de otro. Es un caso para seguridad, no para el NOC, y la autenticación por serie más contraseña o LOID lo dificulta ([capítulo 05 de «ONT»](https://aaramirez.github.io/ont/05-autenticacion.html)).

**La que estaba autorizada en otra OLT.** La serie ya figura en el inventario como autorizada en la `OLT-SUR-1`, pero aparece sin configurar en la `OLT-NORTE-1`. Puede ser una **mudanza**: el cliente se llevó su ONT a la casa nueva. Puede ser un equipo recuperado de una baja y reinstalado sin limpiar el inventario. La regla es la misma de todo el capítulo: **sin una orden de mudanza, no se autoriza**, y el caso va a una persona. Con orden de mudanza, el gestor sigue el flujo del [capítulo 12](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html): activa primero en el destino y libera después el origen, siempre bajo esa orden. Una serie autorizada en dos OLT sin una mudanza en curso es una contradicción que la reconciliación va a marcar ([capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html)).

**La ONT sin orden.** Puede ser un técnico que se adelantó a la venta, un equipo de prueba o un vecino curioso que conectó una ONT comprada por Internet. Se muestra, con la hora y el puerto, y se espera. Si nadie la reclama en unos días, el NOC la revisa.

> **Laboratorio interactivo: Emparejar**
>
> El gestor encontró diez ONT sin configurar en la `OLT-NORTE-1` y tiene sus órdenes abiertas al lado. Para cada una decide: autorizar, esperar, escalar a una persona o no autorizar. Después aprieta «Revisar» y mira cuáles coinciden con la regla del capítulo y qué habría pasado con cada error.
>
> Las diez ONT y sus órdenes son de laboratorio. La regla del capítulo: se autoriza solo lo que coincide en serie, OLT, puerto y estado de la orden; lo que no coincide se muestra o se escala, no se adivina.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html#08-lab-2

> **Un caso real.** Un operador FTTH de la región activó la autorización automática para acelerar las instalaciones: toda ONT que aparecía recibía un plan básico mientras se cargaba la orden. Durante un mes los tiempos de instalación bajaron a la mitad. Al cerrar el mes, la reconciliación encontró casi un centenar de ONT navegando sin orden ni cliente asociado: equipos de prueba, equipos de bajas reinstalados por su cuenta y algunas conexiones que nadie pudo explicar. El operador volvió a la autorización semiautomática y conservó la mejora de tiempos atacando la otra mitad del problema: los *traps* que no se estaban escuchando y una cola que procesaba las altas cada cinco minutos.

## Medir la instalación: del enchufe a la primera página

Un gestor que autoriza bien todavía puede ser lento, y la lentitud se paga en tiempo de técnicos en la calle. Por eso el gestor mide cada instalación y separa el tiempo total en tramos, con la hora de cada evento que ya guarda en su historia ([capítulo 07](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html)):

1. **De conectar a detectar**: desde que la OLT ve la ONT hasta que el gestor se entera. Con *traps*, segundos; con sondeo, medio intervalo en promedio.
2. **De detectar a decidir**: emparejamiento y, si hace falta, la espera de una persona. En la autorización semiautomática es casi cero para las completas y puede ser de horas para las raras.
3. **De decidir a autorizar**: el tiempo en la cola y el del *driver* con la OLT. Unos segundos si la cola no está saturada.
4. **De autorizar a navegar**: la ONT recibe su configuración por la fibra, el ACS configura el router de la casa y el BNG abre la sesión. Ese tramo ya no es del gestor, pero el gestor lo mide porque es lo que siente el cliente ([capítulo 13](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html)).

*Diagrama: **Dónde se va el tiempo de una instalación.** Dos barras horizontales, una por diseño, con los cuatro tramos en colores distintos. Arriba, el gestor con sondeo cada cinco minutos y autorización manual: la detección se lleva dos minutos y medio en promedio y la decisión, siete minutos de espera a que alguien del NOC mire; total, unos diez minutos. Abajo, con *traps* y autorización semiautomática: la detección baja a cinco segundos y la decisión, a menos de un segundo; total, alrededor de un minuto, dominado por la configuración de la ONT y la sesión. Debajo de cada barra, el tramo más largo marcado.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html#08-diagrama-3))

Lo que se reporta no es el promedio sino los **percentiles** (*percentiles*): cuánto tardó la mediana de las instalaciones y cuánto tardó el 90 % más rápido. Un promedio de un minuto puede esconder un 5 % de instalaciones que tardaron una hora, y esas son las de los técnicos que llaman al NOC. En Fibra Ejemplo, el tablero del gestor muestra cada día las dos cifras por central, y una lista de las diez instalaciones más lentas con el tramo donde se fue el tiempo.

Jorge, aquella mañana, ya estaba guardando las herramientas cuando su aplicación avisó que la casa navegaba. Nadie en el NOC se enteró de esa instalación, y esa es la mejor señal de que salió bien. La regla del capítulo es corta: **una ONT nueva se autoriza solo cuando coincide con una orden; lo que no coincide se muestra, no se adivina.**

### Pruébate

- **¿Por qué conviene usar *traps* y sondeo a la vez para encontrar ONT sin configurar?**
  Respuesta: Porque el *trap* avisa en segundos y no carga a la OLT, pero viaja por UDP y puede perderse; el sondeo lento recoge lo que el *trap* no trajo.
- **¿Qué tres datos compara el gestor para emparejar una ONT con su orden?**
  Respuesta: El número de serie, la OLT y el puerto esperados, y que la orden esté lista para activar.
- **La ONT apareció en `0/5/4` y la orden la espera en `0/5/3`. ¿Por qué no autorizarla donde apareció?**
  Respuesta: Porque el inventario de planta quedaría equivocado y la próxima avería se buscaría en el puerto equivocado. Hay que avisarle al técnico mientras está en la casa para corregir la conexión o el inventario.
- **¿Qué indica la misma serie apareciendo en dos puertos a la vez?**
  Respuesta: Una posible clonación: dos equipos con la identidad de uno. Es un caso de seguridad, no se autoriza.
- **¿Qué diferencia hay entre la autorización semiautomática y la automática?**
  Respuesta: La semiautomática autoriza solo las coincidencias completas con una orden y deja el resto a una persona; la automática autoriza toda ONT que aparece, con o sin orden.
- **¿Qué pasa si se corre la tarea de descubrimiento dos veces seguidas?**
  Respuesta: La segunda no hace nada nuevo: las ONT ya autorizadas no están sin configurar y las que no tienen orden se siguen mostrando sin autorizar.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un *inform* de SNMP y en qué se diferencia de un *trap* en cuanto a la confirmación de entrega?
   Pista: busca «SNMP inform vs trap».
2. ¿Cómo se calcula un percentil 90 y por qué los equipos de operaciones lo prefieren al promedio para medir tiempos?
   Pista: busca «percentiles latencia p90 p99».
3. ¿Qué es la distancia de Levenshtein y cómo se usa para sugerir que dos textos son «casi iguales»?
   Pista: busca «distancia de edición Levenshtein».
4. ¿Cómo se integra la aplicación del técnico de campo con los sistemas del operador para cerrar una orden en el momento?
   Pista: busca «field service management mobile app work order».
5. ¿Qué medidas usa la norma GPON para proteger la autenticación de la ONT además del número de serie?
   Pista: busca «G.984.3 registration ID password authentication».

### Para saber más

- [La autenticación de la ONT: número de serie, contraseña y LOID, capítulo 05 de «ONT»](https://aaramirez.github.io/ont/05-autenticacion.html) · lectura
- [Aprovisionamiento: dar de alta a un cliente en la OLT, capítulo 09 de «OLT»](https://aaramirez.github.io/olt/09-aprovisionamiento.html) · lectura
- [Las plataformas de gestión en la práctica, capítulo 29 de Cómo funciona un telco](https://aaramirez.github.io/telco/29-las-plataformas-de-gestion-en-la-practica.html) · lectura
- [RFC 3416: operaciones de SNMPv2, incluidos los traps y los informs (IETF, inglés)](https://www.rfc-editor.org/rfc/rfc3416) · norma

---

# Plantillas de planes: de «500 Mbps» a los comandos de cada marca

*Ventas vende «Hogar 500»; la OLT de la marca A quiere un perfil de línea y la de la marca B quiere otra cosa. Este capítulo escribe el plan una sola vez, en el idioma del gestor, y deja que el software lo traduzca a cada marca, a cada firmware y a cada versión.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html.

Es lunes en la oficina del equipo del gestor de Fibra Ejemplo. Valentina, la líder técnica, abre la planilla que el área de red usa desde hace años para saber qué perfil va con cada plan. Tiene tres pestañas, una por marca, y en la pestaña de la marca B alguien escribió a mano «hogar-500 (ojo: en la NORTE-3 se llama distinto)». Nadie recuerda por qué.

Tomás, que escribe el *driver* de la marca B, lo resume así: «Si el gestor copia esa planilla, copia también sus errores». La decisión del equipo es otra: el plan se escribe **una sola vez**, en un formato propio del gestor que no sabe de marcas, y lo que necesita cada OLT se **genera** desde ahí. Este capítulo cuenta cómo es ese formato, cómo se traduce, qué pasa cuando cambia y por qué hay cosas del plan que la OLT ni siquiera ve.

## Los perfiles de la OLT en una línea

Una **OLT** (*Optical Line Terminal*, terminal de línea óptica), el equipo de la central que atiende las fibras de cientos de casas, no se configura cliente por cliente desde cero. Guarda **perfiles** (*profiles*): recetas con nombre que muchas **ONT** (*Optical Network Terminal*, terminal de red óptica), los equipos de las casas, comparten. Casi todas las marcas reparten esa receta en tres familias:

- el **perfil de línea** (*line profile*): qué canales viajan por la fibra y qué turnos de subida reciben;
- el **perfil de servicio** (*service profile*): por qué puertos de la ONT sale cada servicio;
- el **perfil de tráfico** (*traffic profile*): cuánto y con qué prioridad pasa por cada canal.

Detrás de esas palabras hay piezas de GPON que este curso no vuelve a explicar: los **T-CONT** (*Transmission Container*, contenedor de transmisión), las colas de subida de cada ONT; los **puertos GEM** (de *GPON Encapsulation Method*, método de encapsulado de GPON), los canales; la **DBA** (*Dynamic Bandwidth Allocation*, asignación dinámica de ancho de banda), que reparte los turnos, y las **VLAN** (*Virtual Local Area Network*, red local virtual), las etiquetas que separan cada servicio. Todo eso está a fondo en el capítulo de perfiles del curso [OLT: la cabecera de la red de fibra](https://aaramirez.github.io/olt/temario.html). Aquí importa una sola consecuencia: **cada marca corta la receta a su manera**, y el gestor tiene que hablar con todas.

> **Imagínalo así.** Piensa en una canción que va a tocar una banda. El compositor no escribe una canción distinta para la trompeta, otra para el saxofón y otra para el piano: escribe una sola **partitura** y después se sacan las **partes** de cada instrumento, transportadas a su tono. Si el compositor cambia un compás, nadie corrige las partes a mano: se vuelven a sacar de la partitura. El plan comercial es la partitura; los comandos de la marca A y de la marca B son las partes. Y el *driver* es el copista que sabe en qué tono toca cada instrumento.

## La plantilla del gestor: el plan en un formato neutro

Una **plantilla de plan** (*plan template*) es un archivo de texto que describe **qué** necesita una casa con ese plan, sin decir **cómo** lo escribe cada marca. En el proyecto del curso viven en la carpeta `planes/` y están en **YAML** (*YAML Ain't Markup Language*, un formato de datos legible por personas, con sangrías en lugar de llaves), el mismo formato que usan muchas herramientas de automatización de redes.

Esta es la plantilla del plan de Carmen, «Hogar 500 + Voz», tal como la escribe Fibra Ejemplo en su versión 3:

```
plan: hogar-500-voz
nombre_comercial: "Hogar 500 + Voz"
version: 3
oss: acceso-500-250          # el nombre del mismo plan en el catálogo del OSS
velocidad:                   # informativa: la aplica el BNG, no la OLT
  bajada_mbps: 500
  subida_mbps: 250
equipo: hgu                  # ONT con router (HGU) o puente (SFU)
servicios:
  internet:
    vlan: 100
    clase: mejor-esfuerzo
    techo_subida_mbps: 550
  voz:
    vlan: 30
    clase: asegurada
    asegurado_mbps: 2
    puertos_telefonicos: 1
  gestion:
    vlan: 50
    clase: asegurada
    asegurado_mbps: 2
```

El archivo del proyecto, `planes/hogar-500-voz.yaml`, es más corto: no trae el nombre del OSS, el equipo, la clase de turno ni el techo, ni el servicio de gestión. Agrega en cambio un bloque `marcas` con el nombre del perfil de cada marca, porque la OLT simulada ya trae esos perfiles creados:

```
nombre: hogar-500-voz
version: 1
comercial: "Hogar 500 + Voz"
bajada_mbps: 500
subida_mbps: 250
servicios:
  - tipo: internet
    vlan: 100
  - tipo: voz
    vlan: 30
marcas:
  A:
    perfil: hogar-500-voz
  B:
    perfil: hogar-500-voz
```

La idea es la misma. `gestor/planes.py` lee esos archivos y hace las dos traducciones: `perfil_para("hogar-500-voz", "B")` da el perfil de la marca y `plan_de_perfil("HOGAR-500-VOZ", "B")` hace el camino de vuelta, sin importar las mayúsculas.

Fíjate en lo que **sí** dice: los servicios, la VLAN de cada uno, la clase de turno que necesita (asegurada para la voz y la gestión, de **mejor esfuerzo**, *best effort*, para Internet), un techo de subida en la PON y el tipo de equipo. Y fíjate en lo que **no** dice: ningún comando, ningún número de T-CONT, ningún nombre de perfil de una marca. Tampoco dice nada de una casa en particular: el número de serie, la posición en el puerto y la etiqueta de cliente los pone la orden de alta, no el plan.

Tres reglas hacen que una plantilla sirva por años:

- **Un plan, un archivo, un dueño.** El catálogo comercial vive en el **BSS** (*Business Support Systems*, sistemas de soporte del negocio) y el catálogo de servicios, en el **OSS** (*Operations Support Systems*, sistemas de soporte de la operación). La plantilla del gestor es la traducción de ese plan a la red de acceso, y el campo `oss` guarda el nombre que usa el OSS (`acceso-500-250`) para que una orden que llega con ese nombre encuentre su plantilla. El ACS tiene su propio perfil para el equipo de la casa, también llamado `hogar-500-voz`: el plan es la llave común, cada sistema guarda su parte.
- **Datos, no lógica.** La plantilla no tiene condiciones ni bucles. Si un plan necesita «si es marca B, haz esto», eso es trabajo del *driver*, no del plan.
- **Validada antes de usarse.** Un **esquema** (*schema*), la lista de campos permitidos con su tipo y su rango, rechaza la plantilla que trae una VLAN 5000 (las VLAN van de 1 a 4094) o dos servicios en la misma VLAN. Es mucho más barato que lo note el gestor al cargar el archivo que el cliente al no tener teléfono.

## Los planes de Fibra Ejemplo escritos como plantillas

Fibra Ejemplo vende tres planes: «Hogar 200», «Hogar 500» y «Hogar 1000», cada uno con telefonía opcional. El gestor empieza con los que hay en Las Acacias, y en el proyecto del curso están en `hogar-200.yaml`, `hogar-500.yaml`, `hogar-500-voz.yaml` y `hogar-1000.yaml`.

Lo interesante es **cuánto se parecen**. Entre el plan de 200 y el de 500 cambian tres números: la velocidad comercial (200/100 frente a 500/250 Mbps) y el techo de subida de Internet en la PON (220 frente a 550 Mbps, un 10 % por encima del plan para que la PON nunca sea la que frena al cliente, como en el curso OLT). Entre «Hogar 500» y «Hogar 500 + Voz» cambia un solo bloque: el servicio de voz con su VLAN 30. La gestión, con su VLAN 50, está en los tres, porque sin ella el operador no puede administrar el equipo.

*Diagrama: **Tres planes, una forma.** Tres columnas, una por plantilla: `hogar-200`, `hogar-500` y `hogar-500-voz`. Cada fila es un campo de la plantilla: velocidad comercial, equipo, servicio de Internet (VLAN y techo de subida), servicio de voz y servicio de gestión. Las celdas iguales a la columna de la izquierda van en gris; las que cambian van resaltadas. Se ve que pasar de 200 a 500 toca solo la velocidad y el techo, y que agregar la voz suma un bloque sin tocar los demás. Abajo, en violeta, lo que esos cambios significan para la OLT: un perfil de línea distinto para 200 y 500, y un servicio más en la ONT para la voz.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-2))

Ese parecido no es casualidad: es diseño. Cuantos menos campos cambian entre planes, más fácil es el **cambio de plan**, la orden que más se repite después del alta. Cuando Elena pasa de 200 a 500 con la orden `OS-80455`, el gestor compara las dos plantillas, ve que en la OLT solo cambia el techo de subida de Internet y manda un único cambio: `aplicar_plan(posicion, plan)` sobre la ONT `0/5/3/1`. Nada de borrar y volver a crear la ONT.

Plantillas parecidas también permiten **herencia** (*inheritance*): `hogar-500-voz` podría decir «soy `hogar-500` más el bloque de voz». Ahorra texto, pero obliga a leer dos archivos para saber qué tiene un plan. El proyecto del curso escribe cada plan completo, que es más largo y más fácil de revisar; las dos decisiones son defendibles mientras el equipo elija una y la respete.

## De la plantilla a la marca: perfiles que existen y perfiles que hay que crear

La traducción la hace el *driver* de cada marca, el mismo del capítulo 6, con su operación `aplicar_plan`. Pero antes de asignarle un perfil a una ONT, el perfil tiene que **existir** en esa OLT. Ahí aparece la diferencia entre las marcas inventadas del curso, que copian lo que se ve en el mercado:

- **La marca A** guarda perfiles con nombre y los reutiliza: en la OLT simulada del curso, un perfil por plan, `hogar-500`, que se asigna en el alta con `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500`. Si se modifica un perfil en uso, el cambio llega a todas las ONT que lo usan cuando se confirma.
- **La marca B** separa más: un perfil de servicio con nombre (`onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500`), pero los canales se escriben en cada ONT. Y **no deja modificar un perfil que tiene ONT asignadas**: hay que crear uno nuevo y mover a los clientes.

La OLT simulada del curso simplifica esta parte: en las dos marcas trae ya creados los perfiles de los planes (`hogar-200`, `hogar-500`, `hogar-500-voz`, `hogar-1000` y `hogar-1000-voz`) y el alta solo los nombra. Los comandos para crear perfiles y canales que aparecen en este capítulo y en su laboratorio son ilustrativos, con la sintaxis inventada de cada marca.

*Diagrama: **Una plantilla, dos traducciones.** A la izquierda, la plantilla neutra `hogar-500-voz` con sus tres servicios. En el medio, los dos *drivers*, cada uno con su regla de traducción. Arriba, la marca A: la plantilla se convierte en un perfil con nombre en la `OLT-NORTE-1`, que muchas ONT comparten, y el alta de cada casa es una línea que lo nombra. Abajo, la marca B: la plantilla se convierte en un perfil de servicio en la `OLT-NORTE-3` más los canales escritos en cada ONT. A la derecha, el resultado en las dos OLT: la misma casa queda con los mismos servicios y las mismas VLAN, escritos de dos maneras.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-1))

Para que nada dependa de la memoria de nadie, el gestor sigue un procedimiento fijo cada vez que va a usar un plan en una OLT. Se llama **asegurar el perfil** (*ensure profile*) y tiene cuatro pasos:

1. **Leer** los perfiles que ya tiene la OLT.
2. **Comparar** cada uno con lo que la plantilla genera para esa marca y ese firmware. La forma práctica es una **huella** (*fingerprint* o *hash*): un resumen corto, como `9c41e2`, calculado sobre el contenido generado. Si la huella del perfil de la OLT coincide con la de la plantilla, el perfil está bien.
3. **Crear** el perfil solo si falta, con un nombre que lleva la versión (`hogar-500-v3`; los que trae la OLT simulada, como `hogar-500`, son de antes del gestor y no la llevan). Si existe con el mismo nombre pero otra huella, alguien lo cambió a mano: no se pisa, se avisa (el capítulo 11 trata esas diferencias).
4. **Asignar** el perfil a la ONT y **verificar** leyendo de vuelta lo que quedó.

*Diagrama: **Asegurar el perfil antes de usarlo.** Cuatro participantes: el trabajador del gestor, el *driver* de la marca A, la OLT `OLT-NORTE-1` y el inventario. ① El trabajador pide aplicar `hogar-500-voz` a la ONT `0/5/3/5`. ② El *driver* genera el perfil de la marca A desde la plantilla y calcula su huella. ③ y ④ Lee los perfiles de la OLT y recibe la lista. ⑤ Compara: el perfil `hogar-500-voz-v3` no existe, así que ⑥ lo crea. ⑦ Asigna el perfil a la ONT. ⑧ y ⑨ Lee la ONT de vuelta y confirma. ⑩ El trabajador guarda en el inventario la plantilla y la versión que quedaron aplicadas. A la derecha, las fases: preparar (sin tocar la OLT), comprobar, crear si falta y aplicar. Si el perfil ya existía con la misma huella, los pasos ⑤ y ⑥ se saltan.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-3))

Este procedimiento es la primera aparición de una idea que el capítulo 10 convierte en regla: **antes de escribir, leer; escribir solo lo que falta; después, comprobar**. Gracias a eso, asegurar el perfil diez veces seguidas deja la OLT igual que asegurarlo una.

Hay un tercer eje además de la marca: el **firmware**, el programa interno de la OLT. La marca A con firmware `A-5.2` y con `A-5.3` acepta los mismos perfiles, pero un firmware nuevo puede pedir un parámetro más o rechazar uno viejo. Por eso el traductor no es «marca A» sino «marca A, firmware `A-5.2`», y la batería de pruebas de contrato del capítulo 6 incluye generar los perfiles de todos los planes con cada versión. Un plan que no se puede traducir para una OLT se detecta en las pruebas, no en el alta de un cliente.

Pruébalo: arma el plan y mira lo que genera cada *driver*.

> **Laboratorio interactivo: Editor de plantillas**
>
> Elige la velocidad, el tipo de equipo y los servicios, y cambia las VLAN. A la izquierda queda la plantilla YAML y a la derecha, en vivo, lo que generan el *driver* de la marca A y el de la marca B para una ONT nueva. Mira qué perfiles ya existen en cada OLT y cuáles hay que crear. Después pon la voz en la misma VLAN que Internet y mira qué dice el validador.
>
> La sintaxis de las marcas A y B es la inventada del curso. Las OLT ya tienen los perfiles publicados de cada plan; si la plantilla no coincide con ninguno, el driver crea una versión nueva.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-lab-1

### Práctica (en la terminal): Traduce una plantilla a dos marcas con Python

Vas a escribir un traductor mínimo, sin el resto del gestor: lee una plantilla YAML y genera los comandos de la marca A y de la marca B del curso para una ONT. Necesitas Python 3.11 o más nuevo y la biblioteca PyYAML. Guarda el programa como `traducir_plan.py` en una carpeta vacía.

```
# Windows (PowerShell)
python -m pip install pyyaml
python traducir_plan.py

# macOS y Linux
python3 -m pip install pyyaml
python3 traducir_plan.py
```

```
import hashlib, json
import yaml

PLANTILLA = """
plan: hogar-500-voz
version: 3
servicios:
  internet: {vlan: 100, clase: mejor-esfuerzo, techo_subida_mbps: 550}
  voz:      {vlan: 30,  clase: asegurada, asegurado_mbps: 2}
  gestion:  {vlan: 50,  clase: asegurada, asegurado_mbps: 2}
"""

def validar(p):
    vlans = [s["vlan"] for s in p["servicios"].values()]
    assert all(1 <= v <= 4094 for v in vlans), "VLAN fuera de rango"
    assert len(vlans) == len(set(vlans)), "dos servicios en la misma VLAN"

def huella(texto):
    return hashlib.sha256(texto.encode()).hexdigest()[:6]

def marca_a(p, puerto, numero, serie):
    nombre = f"{p['plan']}-v{p['version']}"
    lineas = [f"profile add {nombre}"]
    for i, (srv, s) in enumerate(p["servicios"].items(), start=1):
        tcont = 1 if s["clase"] == "asegurada" else 2
        lineas.append(f"profile {nombre} gem {i} vlan {s['vlan']} tcont {tcont}  # {srv}")
    lineas.append(f"ont add {puerto} {numero} sn {serie} profile {nombre}")
    return nombre, lineas

def marca_b(p, puerto, numero, serie):
    nombre = f"{p['plan']}-v{p['version']}"
    lineas = [f"service-profile {nombre} create"]
    lineas.append(f"onu set {puerto}:{numero} serial {serie} service-profile {nombre}")
    for srv, s in p["servicios"].items():
        lineas.append(f"onu {puerto}:{numero} service {srv} vlan {s['vlan']}")
    return nombre, lineas

plan = yaml.safe_load(PLANTILLA)
validar(plan)
print("huella de la plantilla:", huella(json.dumps(plan, sort_keys=True)))
for marca, (nombre, lineas) in {
    "A": marca_a(plan, "0/5/3", 9, "EJMP0003A0F1"),
    "B": marca_b(plan, "1/1/3", 6, "EJMP0003B001"),
}.items():
    print(f"\n# marca {marca}: perfil {nombre}, huella {huella(chr(10).join(lineas))}")
    print("\n".join(lineas))
```

1. Corre el programa y compara las dos salidas: la misma plantilla, dos formas de escribirla.
2. Cambia `vlan: 30` por `vlan: 100` en la voz y vuelve a correrlo.
3. Devuelve la VLAN a 30, cambia `version: 3` por `version: 4` y mira qué pasa con el nombre del perfil y con las huellas.

**Qué observar:** la huella de la plantilla no cambia si cambias el orden de los servicios en el texto (por el `sort_keys`), pero sí si cambias cualquier valor; con eso el gestor sabe si dos perfiles son «el mismo» sin compararlos campo por campo. El validador detiene la plantilla con dos servicios en la misma VLAN antes de que llegue a ninguna OLT. La sintaxis de las marcas A y B es la inventada del curso: con una OLT real, cada línea sale del manual del fabricante, y la estructura del programa es la misma.

## Versiones de plantilla: los clientes que se quedan atrás

Un plan cambia con los años. Fibra Ejemplo sube el techo de subida, agrega la TV en la VLAN 40, cambia la clase de la gestión. Cada cambio de la plantilla es una **versión** nueva: el campo `version` sube de 2 a 3 y el archivo viejo no se borra, porque hay clientes que todavía lo tienen.

Esa es la parte que una planilla nunca resuelve: **saber qué versión tiene cada cliente**. En el gestor, el inventario del capítulo 7 guarda, para cada servicio, el plan y la versión con que se configuró (en la columna del estado observado) y el plan y la versión que debería tener (en la del estado deseado). Cuando sale `hogar-500` versión 3, el deseado de todos los clientes de ese plan pasa a 3, pero el observado sigue en 2 hasta que el gestor los migra. La diferencia entre las dos columnas es, literalmente, la lista de trabajo.

Las versiones tienen otra ventaja: dicen **qué tipo de cambio** es. Una convención útil, inspirada en el **versionado semántico** (*semantic versioning*), separa dos clases:

- **Cambios compatibles**: un techo un poco más alto, una prioridad distinta. Se aplican sobre el servicio en marcha, el cliente no lo nota y se pueden migrar a todos sin apuro.
- **Cambios que cortan**: una VLAN distinta, un servicio que cambia de puerto en la ONT. Durante unos segundos la casa pierde ese servicio, a veces hay que tocar también el **BNG** (*Broadband Network Gateway*, pasarela de red de banda ancha) o la plataforma de voz, y conviene hacerlos de madrugada, por lotes y con aviso.

Mira qué pasa con los clientes cuando la plantilla cambia.

> **Laboratorio interactivo: Nueva versión**
>
> Elige qué cambia en la plantilla de «Hogar 500»: el techo de subida, la VLAN de gestión o la TV. Mira cuántos clientes de cada OLT quedan en la versión vieja y qué lote propone el gestor para empezar. Después migra lote por lote, sube la tasa de fallas y mira cuándo se detiene solo.
>
> Las 20 OLT de las centrales Norte, Centro y Sur con sus clientes de «Hogar 500» (números de ejemplo). La A y la B al lado de cada OLT son su marca. Las fallas se sortean en cada lote.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-lab-2

## Cambiar una plantilla para miles de clientes

Cambiar una plantilla en el archivo toma un minuto. Llevar el cambio a todos los clientes de ese plan en las 20 OLT de las centrales Norte, Centro y Sur, que son miles, es otra cosa. La forma segura tiene cuatro piezas:

**Piloto.** El primer lote es chico y elegido a propósito: unas pocas decenas de clientes, de **las dos marcas** y de los firmwares que hay en la red, idealmente en una OLT donde el equipo del NOC pueda mirar de cerca. Un cambio que funciona en la marca A y falla en la B se descubre con 20 clientes y no con 2.000.

**Lotes que crecen.** Si el piloto sale bien, el siguiente lote es más grande (el 10 %, después el 25 %, después el resto), siempre **una OLT a la vez por trabajador**, porque la OLT es la que pone el límite: el capítulo 10 explica por qué dos trabajos no deben configurar la misma OLT a la vez.

**Verificación después de cada lote.** No alcanza con que el comando se haya aceptado. Después de cada lote, el gestor lee las ONT migradas y comprueba lo que se puede comprobar: que la ONT sigue en línea, que su potencia no cambió, que tiene el perfil nuevo. Si la plataforma lo permite, también mira señales de los otros sistemas, como las sesiones del BNG de esas casas.

**Una regla para detenerse.** Antes de empezar se fija un **umbral de error**: por ejemplo, si más del 2 % de un lote falla, el despliegue se detiene solo y espera a una persona. Detenerse no es fracasar; es lo que evita que un error en la plantilla llegue a todos.

*Diagrama: **Un cambio de plantilla en olas.** De izquierda a derecha, cuatro olas: piloto (unos 20 clientes de las dos marcas), 10 %, 25 % y el resto. Entre una ola y la siguiente hay una compuerta de verificación: ONT en línea, potencia igual y perfil nuevo leído de vuelta. Si una compuerta encuentra más fallas que el umbral, una flecha rosada baja a «detener y avisar», con la opción de volver los clientes del lote a la versión anterior. Debajo de cada ola, cuántos clientes quedan en la versión vieja y en la nueva.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-4))

> **Un caso real.** Un operador FTTH de la región cambió el perfil de una marca de OLT para mejorar la prioridad de la voz y lo aplicó a todas las OLT de esa marca en una noche, directo en el perfil compartido. En los firmwares nuevos funcionó; en una versión vieja, el equipo aceptó el comando pero dejó a las ONT con el canal de voz sin turno asegurado, y los teléfonos empezaron a cortarse al día siguiente, en horario de llamadas. Volver atrás llevó otra noche. Desde entonces ese operador no modifica un perfil compartido: crea uno nuevo con la versión en el nombre, lo prueba en un piloto por cada firmware de la red y mueve a los clientes por lotes.

## Lo que la OLT no configura: la velocidad que siente el cliente

Queda una pregunta que el área comercial siempre hace: si el plan es de 500 Mbps, ¿dónde está ese 500 en la OLT? La respuesta corta es que **no está**, o no está como límite.

La OLT pone un **techo** generoso a la subida de Internet en la PON (los 550 Mbps de la plantilla) y reparte turnos, pero el límite exacto que siente el cliente, los 500 de bajada y los 250 de subida, lo aplica el BNG, el equipo que abre la sesión de cada casa hacia Internet, con una **política** (*policy*) por plan: `PLAN-200`, `PLAN-500`. Es una decisión de diseño de Fibra Ejemplo, explicada en el curso [OLT](https://aaramirez.github.io/olt/temario.html), y tiene una ventaja clara: una promoción de «doble velocidad por un mes» se resuelve en el BNG, sin tocar ninguna OLT. Cómo se cambia esa política en caliente está en el curso [BNG](https://aaramirez.github.io/bng/temario.html), y el software que lo hace, en [Automatizar el BNG](https://aaramirez.github.io/automatizacion-del-bng/temario.html).

Por eso la plantilla del gestor guarda la velocidad comercial como dato **informativo**: el gestor no la configura, pero la conoce, para mostrarla en la pantalla y para que el servicio de órdenes sepa qué parte de un cambio de plan va a la OLT y qué parte va al RADIUS y al BNG. El capítulo 13 arma esa división completa.

> **En la práctica.** Cuando alguien pide «crear el plan de 750 megas para mañana», la pregunta útil para el equipo del gestor es cuál de las tres piezas cambia. Si solo cambia la velocidad comercial, es un trabajo del BNG y el gestor solo agrega una plantilla que reutiliza el techo de 1000. Si cambia el techo de la PON o un servicio, es una plantilla nueva, su traducción para cada marca y firmware, la batería de pruebas y un piloto. Saberlo de antemano evita prometer en un día lo que lleva una semana.

El plan de 500 Mbps de Carmen, entonces, vive en cuatro lugares: en el catálogo del BSS como producto, en el OSS como `acceso-500-250`, en el gestor como `hogar-500-voz` versión 3 y en el BNG como `PLAN-500`. Lo que hace este capítulo es que, al menos en la red de acceso, exista **una sola fuente**.

La idea que queda: **el plan se escribe una vez en el idioma del gestor; los perfiles de cada marca son una traducción generada, no una copia a mano.**

### Pruébate

- **¿Qué dice una plantilla del gestor y qué no dice?**
  Respuesta: Dice los servicios, sus VLAN, la clase de turno, el techo de subida en la PON, el tipo de equipo y la velocidad comercial como dato informativo. No dice comandos ni nombres de perfiles de ninguna marca, ni datos de una casa (serie, posición, etiqueta de cliente).
- **¿Qué cambia en la OLT cuando Elena pasa de Hogar 200 a Hogar 500?**
  Respuesta: Solo el techo de subida de Internet en la PON (de 220 a 550 Mbps), que en la marca A es un perfil distinto. La velocidad que ella siente la cambia el BNG con su política.
- **¿Qué son los cuatro pasos de «asegurar el perfil»?**
  Respuesta: Leer los perfiles de la OLT, compararlos por su huella con lo que genera la plantilla, crear solo el que falta y asignarlo a la ONT verificando después.
- **La marca B no deja modificar un perfil en uso. ¿Cómo se lleva a sus clientes a la versión nueva de un plan?**
  Respuesta: Se crea un perfil nuevo con la versión en el nombre (por ejemplo `hogar-500-v4`) y se mueve a los clientes a ese perfil por lotes; el viejo se borra cuando ya nadie lo usa.
- **¿Por qué el piloto de un cambio de plantilla debe incluir las dos marcas y los distintos firmwares?**
  Respuesta: Porque la traducción es distinta para cada combinación, y un error que solo aparece en una de ellas se descubre con pocos clientes en lugar de con miles.
- **¿Para qué sirve guardar la versión de la plantilla en el estado deseado y en el observado?**
  Respuesta: Para saber qué clientes quedaron en la versión vieja: la diferencia entre las dos columnas es la lista de clientes que falta migrar.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un esquema JSON (JSON Schema) y cómo se usa para validar archivos YAML?
   Pista: busca «JSON Schema validar YAML Python».
2. ¿Qué es Jinja2 y por qué muchas herramientas de automatización de redes generan configuraciones con plantillas de texto?
   Pista: busca «Jinja2 network configuration templates».
3. ¿Qué garantiza y qué no garantiza una función de resumen como SHA-256 cuando se usa para comparar dos configuraciones?
   Pista: busca «función hash colisiones SHA-256».
4. ¿Qué es un despliegue «canario» y de dónde viene el nombre?
   Pista: busca «canary deployment origen del término».
5. ¿Qué diferencia hay entre una VLAN de servicio por cliente (1:1) y una por servicio (N:1)?
   Pista: busca «VLAN 1:1 vs N:1 GPON».

### Para saber más

- [Perfiles de la OLT, en «OLT: la cabecera de la red de fibra»](https://aaramirez.github.io/olt/temario.html) · curso
- [Cambio de plan, capítulo 43 de Cómo funciona un telco](https://aaramirez.github.io/telco/43-cambio-de-plan.html) · lectura
- [Especificación de YAML 1.2.2 (inglés)](https://yaml.org/spec/1.2.2/) · norma
- [Versionado semántico](https://semver.org/lang/es/) · referencia
- [Documentación de plantillas de Jinja (inglés)](https://jinja.palletsprojects.com/en/stable/templates/) · referencia

---

# Tareas idempotentes, transacciones y vuelta atrás

*Una conexión que se corta a la mitad de un alta deja la pregunta más incómoda del gestor: ¿la OLT recibió el comando o no? Este capítulo muestra cómo escribir cada tarea para que repetirla no rompa nada, cómo la cola reintenta sin martillar a la OLT y cómo se deshace lo hecho cuando la OLT no sabe deshacer.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html.

Martes, 10:41. El trabajador del gestor toma el alta de una casa nueva de Las Acacias y le escribe a la `OLT-NORTE-1` el comando para autorizar la ONT. La OLT lo recibe, lo ejecuta y empieza a contestar. En ese instante, un equipo de la red de gestión se reinicia y la conexión SSH se corta. El trabajador nunca ve la respuesta.

¿Qué hace ahora? Si supone que el comando no llegó y lo repite, la OLT contesta con un error: «la ONT ya existe». Si supone que llegó y sigue adelante, puede estar equivocado: quizá la conexión se cortó antes. Valentina lo dice en la reunión del equipo con una frase que queda escrita en el tablero: **«En una red, "no recibí la respuesta" no quiere decir "no pasó"»**.

Este capítulo trata de cómo se escribe un gestor que convive con esa duda. La respuesta tiene cuatro piezas: tareas que se pueden repetir sin daño, una cola que reintenta con calma, una sola tarea a la vez por OLT y una forma de deshacer lo que quedó a medias.

## El interruptor y el timbre

> **Imagínalo así.** Junto a la puerta de una casa hay dos botones. Uno es el **interruptor** de la luz del pasillo, de los que tienen una posición «encendido» y otra «apagado»: si lo pones en «encendido» una vez, la luz se enciende; si lo vuelves a empujar hacia «encendido», no pasa nada, porque ya estaba. El otro es el **timbre**: cada vez que lo aprietas, suena. Apretarlo dos veces no es lo mismo que apretarlo una; la segunda vez molestas al vecino. Una tarea de un gestor tiene que ser como el interruptor: decir «que quede encendido», no «suena otra vez».

En matemática y en informática esa propiedad tiene nombre: **idempotencia** (*idempotence*). Una operación es **idempotente** si hacerla una vez o hacerla muchas deja el mismo resultado. Poner la luz en «encendido» es idempotente; tocar el timbre no. En el mundo de las API web, el mismo concepto aparece en la norma de HTTP: un `PUT` que dice «este recurso queda así» es idempotente; un `POST` que dice «agrega uno más» no lo es.

## Idempotencia: «que la ONT quede así» en lugar de «agrega esto»

La forma ingenua de escribir un alta es una lista de órdenes: «autoriza esta ONT, crea su puerto de servicio, aplícale el plan». Funciona la primera vez. La segunda vez, la OLT contesta con errores, o peor, crea un segundo puerto de servicio para la misma casa. Es el timbre.

La forma idempotente cambia la pregunta. En lugar de «¿qué comandos mando?», la tarea pregunta «¿cómo tiene que quedar la ONT?» y sigue tres pasos que ya aparecieron al asegurar un perfil en el capítulo 9:

1. **Leer** el estado actual en la OLT.
2. **Comparar** con el estado deseado.
3. **Hacer solo lo que falta**, y después volver a leer para comprobar.

En el esqueleto del gestor, con la interfaz común del capítulo 6 (`listar_ont`, `autorizar`, `aplicar_plan`), el alta idempotente queda así (es el corazón de `soluciones/cap10/alta_idempotente.py`, sin la parte del inventario):

```
def alta(driver, puerto, numero, serie, plan, descripcion=""):
    """Deja la ONT `serie` en `puerto` con el número `numero`, el plan y la descripción.
    Se puede correr cuantas veces haga falta: el resultado es el mismo."""
    posicion = f"{puerto}/{numero}"
    mia = next((o for o in driver.listar_ont(puerto) if o["serie"] == serie), None)
    if mia is None:
        driver.autorizar(puerto, numero, serie, plan, descripcion)   # falta todo
    elif mia["numero"] != numero:                                     # conflicto: lo decide una persona
        raise ErrorOLT(f"{serie} ya está en {mia['posicion']} y el inventario la espera en {posicion}")
    else:                                                             # ya existe: solo lo que difiere
        if mia["plan"] != plan:
            driver.aplicar_plan(posicion, plan)
        if mia["descripcion"] != descripcion:
            driver.cambiar_descripcion(posicion, descripcion)
```

Fíjate en el caso del medio. Si la ONT ya existe, pero con **otro número**, la tarea no la borra ni la mueve por su cuenta: levanta un **conflicto** (un `ErrorOLT`, que la cola no reintenta) y se detiene. La verificación no hace falta escribirla aquí: cada método del *driver* ya lee después de escribir. Idempotente no quiere decir «forzar a toda costa»; quiere decir «llegar al estado pedido o explicar por qué no se puede». Esa diferencia es la que separa un gestor confiable de uno que, ante la duda, pisa la configuración de otro cliente.

*Diagrama: **El timbre y el interruptor, en la OLT.** Dos columnas, cada una con tres corridas de la misma alta, de arriba abajo, y la conexión que se corta en la primera. A la izquierda, el alta como lista de órdenes: la primera corrida autoriza la ONT y se corta antes de crear el servicio; la segunda repite `ont add`, recibe «la ONT ya existe» y se detiene; la tercera, igual. A la derecha, el alta idempotente: la primera corrida lee, ve que falta todo y avanza hasta el corte; la segunda lee, ve que solo falta el servicio y lo crea; la tercera lee, ve que todo está y no envía nada. Abajo, el resultado: a la izquierda, un trabajo muerto y una ONT a medias; a la derecha, la misma ONT completa.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html#10-diagrama-1))

Escribir tareas así tiene un costo: cada tarea **lee antes de escribir**, y leer un puerto de la OLT cuesta tiempo. Para un alta, una lectura de más es despreciable frente a una visita técnica por una ONT a medias. Para una tarea que se repite en miles de ONT, como un cambio de plantilla del capítulo 9, conviene leer un puerto entero una vez y comparar todas sus ONT en memoria.

## La cola de trabajos: estados, reintentos y trabajos que mueren

Ninguna pieza del gestor le habla a la OLT directo desde la pantalla o desde la API: pone un **trabajo** (*job*) en la **cola** (*queue*), y un **trabajador** (*worker*) lo toma cuando puede. El capítulo 2 explicó por qué; aquí importa qué le pasa a un trabajo en su vida. En el esqueleto del curso la cola vive en `gestor/cola.py`, sobre una tabla de SQLite, y el trabajador en `gestor/trabajador.py`.

Cada trabajo está siempre en uno de cinco estados (en `gestor/cola.py`, «en curso» se llama `en_proceso`, y «reintentar» es un trabajo `pendiente` cuyo próximo intento está en el futuro):

- **pendiente**: espera turno;
- **en curso**: un trabajador lo tomó y lo está ejecutando;
- **hecho**: terminó y la verificación salió bien;
- **reintentar**: falló por algo pasajero (un corte, un tiempo de espera vencido) y volverá a la fila después de una espera;
- **muerto** (*dead letter*): falló demasiadas veces, o falló por algo que reintentar no arregla (un conflicto, un plan que no existe). Queda guardado, con su historia, para que una persona lo mire.

*Diagrama: **La vida de un trabajo en la cola.** Cinco estados unidos por flechas. De «pendiente» a «en curso» cuando un trabajador lo toma. De «en curso» a «hecho» cuando la tarea termina y verifica. De «en curso» a «reintentar» cuando hay una falla pasajera; de «reintentar» vuelve a «pendiente» después de una espera que se duplica en cada intento (2, 4, 8, 16 segundos, con una pizca de azar). De «en curso» a «muerto» cuando se acaban los intentos o la falla es permanente. Una flecha punteada sale de «muerto» hacia «pendiente»: solo una persona la recorre, después de entender qué pasó.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html#10-diagrama-2))

Dos decisiones de diseño hacen que los reintentos ayuden en lugar de empeorar las cosas.

**Esperar cada vez más.** Si la OLT no contesta porque está ocupada, reintentar al instante la ocupa más. La regla habitual es la **espera exponencial** (*exponential backoff*): 2 segundos antes del segundo intento, 4 antes del tercero, 8, 16, con un tope. Y se le agrega una **variación al azar** (*jitter*), unos segundos de más o de menos, para que cincuenta trabajos que fallaron juntos no vuelvan todos en el mismo instante.

**Distinguir lo pasajero de lo permanente.** Un corte de conexión o un tiempo de espera vencido son pasajeros: vale la pena reintentar. «El plan `hogar-750` no existe» o «esa serie ya está en otro puerto» son permanentes: reintentar cien veces da cien veces el mismo error y gasta cien sesiones de la OLT. Esos trabajos van directo a muertos.

Ahora la pregunta del principio. Cuando la conexión se corta **después** de que la OLT ejecutó el comando, el trabajador cree que falló y reintenta. Con una tarea idempotente, el reintento lee, ve que la ONT ya está y sigue con lo que falte. Sin idempotencia, el reintento choca con «ya existe» y el trabajo muere con la ONT a medias. Ese es el caso que el laboratorio pone a prueba cincuenta veces seguidas.

> **Laboratorio interactivo: Cola con fallas**
>
> Lanza cincuenta altas contra la OLT simulada. Sube la probabilidad de cortes y de respuestas perdidas, elige cuántos intentos tiene cada trabajo y prende o apaga la idempotencia. Mira cómo cada trabajo pasa por sus estados, cuántos terminan, cuántos mueren y cuántas ONT quedan a medias. Fíjate en el tiempo total con y sin espera creciente.
>
> Cinco OLT simuladas, diez altas en cada una y cuatro trabajadores; cada OLT atiende un trabajo por vez. Cada alta lee el puerto (1 s), manda tres comandos (2 s cada uno) y verifica (1 s). Los cortes se sortean en cada corrida.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html#10-lab-1

## Una OLT, una fila: bloqueos para no pisarse

El gestor tiene varios trabajadores para hacer muchas cosas a la vez. Pero si dos de ellos configuran **la misma OLT** al mismo tiempo, aparecen problemas que ninguna tarea idempotente evita:

- Dos altas en el mismo puerto leen a la vez que el número 9 está libre y las dos lo usan. Una gana y la otra recibe un error, o, en algunas marcas, la segunda pisa a la primera.
- La consola de muchas OLT tiene un solo **modo de configuración** a la vez: si un trabajador está dentro y otro entra, el segundo espera, recibe un error o, peor, sus comandos se mezclan con los del primero.
- Las OLT admiten pocas sesiones a la vez, y el colector del capítulo 14 también necesita las suyas.

La regla del gestor del curso es simple: **una OLT, una fila**. Antes de tocar una OLT, el trabajador toma un **bloqueo** (*lock*) a nombre de esa OLT; si otro trabajador lo tiene, el trabajo espera y el trabajador toma otro de otra OLT. Así, veinte OLT pueden avanzar en paralelo, pero cada una recibe un trabajo por vez.

La cola del esqueleto lo resuelve de la forma más simple: al tomar el siguiente trabajo, `gestor/cola.py` salta los de cualquier OLT que ya tenga otro trabajo `en_proceso`, dentro de una transacción `BEGIN IMMEDIATE`. Un gestor con muchos procesos necesita algo más explícito. En una cola sobre SQLite, el bloqueo puede ser una fila de una tabla con el nombre de la OLT, quién la tiene y **hasta cuándo**. Esa fecha de vencimiento es lo que se llama un **arriendo** (*lease*): si el trabajador que tenía el bloqueo se cae a la mitad, nadie tiene que liberarlo a mano, porque el arriendo vence solo y otro trabajador puede seguir. Tomar el bloqueo tiene que ser una operación **atómica**, que pasa entera o no pasa: en SQLite, una transacción que empieza con `BEGIN IMMEDIATE` y actualiza la fila solo si está libre o vencida.

El arriendo tiene una trampa. Si el trabajador no se cayó, sino que se quedó trabado más tiempo que su arriendo, puede despertar y seguir escribiendo cuando otro ya tomó la OLT. Por eso un trabajador renueva su arriendo mientras trabaja y, antes de cada comando, comprueba que sigue siendo suyo. En sistemas más grandes se usan servicios de coordinación hechos para esto; la idea es la misma.

*Diagrama: **Un alta idempotente con su bloqueo.** Cuatro participantes: la cola, el trabajador, el *driver* de la marca A y la `OLT-NORTE-1`. ① El trabajador toma el trabajo y ② el bloqueo de la OLT con un arriendo de 60 segundos. ③ y ④ El *driver* lee el puerto `0/5/3`: la serie no está. ⑤ Autoriza la ONT. ⑥ La conexión se corta antes de la respuesta: el trabajo pasa a «reintentar» y el bloqueo se suelta. ⑦ Ocho segundos después, otro intento: ⑧ y ⑨ lee el puerto y encuentra la ONT ya autorizada, con el plan correcto. ⑩ No envía nada más, verifica y marca el trabajo como hecho. A la derecha, las fases: tomar, leer, escribir, reintentar y verificar. La línea rosada marca el corte.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html#10-diagrama-3))

## Transacciones de verdad y transacciones de mentira

Un alta real tiene varios pasos en la OLT: autorizar la ONT, crear el puerto de servicio de Internet, el de voz, aplicar el perfil. Lo ideal sería que fueran **una transacción** (*transaction*): o quedan todos o no queda ninguno, como en una base de datos.

**Algunas OLT lo permiten de verdad.** Con **NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red, [RFC 6241](https://www.rfc-editor.org/rfc/rfc6241)), del capítulo 5, el gestor escribe todos los cambios en el almacén **candidato** (*candidate*), una copia de trabajo de la configuración que todavía no se aplica. Puede pedirle a la OLT que la valide (`validate`) y, si todo está bien, la confirma de una vez con `commit`. Si algo falla antes, `discard-changes` tira la copia y la configuración en uso queda intacta. NETCONF tiene además un `lock` propio sobre el almacén, para que nadie más escriba mientras tanto, y una opción de **confirmación con plazo** (*confirmed commit*): el cambio se aplica, pero si el gestor no lo vuelve a confirmar antes de un tiempo, la OLT lo deshace sola. Sirve para cambios que podrían cortar justo la conexión de gestión.

**La consola no tiene nada de eso.** Cada comando se aplica en el momento en que se escribe. Si el tercer comando falla, los dos primeros ya están hechos. Algunas marcas ofrecen un «guardar configuración» al final, pero eso solo decide qué se conserva si la OLT se reinicia: no deshace lo que ya está funcionando. Para un gestor, la consola es una transacción de mentira, y hay que tratarla como tal.

*Diagrama: **Dos formas de cambiar la OLT.** Arriba, NETCONF: los cambios van al almacén candidato (una caja punteada), se validan y pasan juntos al almacén en uso con `commit`; si algo falla, `discard-changes` borra el candidato y el almacén en uso no se entera. Abajo, la consola: cada comando entra directo a la configuración en uso; si el tercero falla, el primero y el segundo ya están aplicados, y al lado de cada uno, en el diario del gestor, está escrito el comando que lo deshace. A la derecha de cada fila, qué queda si se corta a la mitad: nada en NETCONF; dos pasos y su diario en la consola.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html#10-diagrama-4))

Por eso el *driver* declara si su OLT tiene transacciones, con las **capacidades** (*capabilities*) del capítulo 6: un *driver* con `"netconf"` en su conjunto `capacidades` puede agrupar los pasos en un `commit`; uno de consola no, y la tarea sabe que tiene que llevar la cuenta ella misma.

## Vuelta atrás: compensar cuando la OLT no sabe deshacer

Llevar la cuenta tiene un nombre: un **diario** (*journal*). Antes de ejecutar cada paso, la tarea escribe en la base de datos qué va a hacer y **cuál es el paso que lo deshace**. Después de ejecutarlo, lo marca como hecho. Si la tarea falla y decide volver atrás, recorre el diario **al revés** y ejecuta los pasos de deshacer de todo lo que quedó hecho.

Esos pasos de deshacer se llaman **compensaciones** (*compensations*), y el patrón completo, una serie de pasos donde cada uno tiene su compensación, se conoce como **saga**. Para un alta en la marca A:

| Paso | Lo que hace | Su compensación |
|---|---|---|
| 1 | Reservar el número 9 del puerto `0/5/3` en el inventario | Liberar el número 9 |
| 2 | `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500` | `ont delete 0/5/3 9` |
| 3 | Crear el puerto de servicio de Internet (VLAN 100) | Borrar ese puerto de servicio |
| 4 | Crear el puerto de servicio de gestión (VLAN 50) | Borrar ese puerto de servicio |
| 5 | Verificar que la ONT está en línea con el plan | (nada que deshacer) |

Tres reglas hacen que las compensaciones funcionen:

- **Las compensaciones también son idempotentes.** «Borrar la ONT 9 si existe» puede correr dos veces sin error. Si la compensación misma se corta a la mitad, se repite.
- **No toda vuelta atrás es deseable.** Si el paso que falló es la verificación porque la ONT todavía no se encendió, tal vez lo correcto no es deshacer, sino esperar. La tarea distingue entre «falló, deshago» y «está incompleto, reintento más tarde».
- **Algunas cosas no se compensan.** Un aviso que ya salió hacia el OSS no se «des-envía»: se manda otro que lo corrige. Por eso los avisos hacia afuera van al final, cuando todo lo demás quedó firme.

> **Laboratorio interactivo: Vuelta atrás**
>
> Elige en qué paso se corta un alta y si la OLT se maneja por consola o por NETCONF. Mira qué quedó hecho en la OLT, qué dice el diario del gestor y qué compensaciones se ejecutan, en qué orden, hasta volver al estado anterior. Después corta también la compensación y mira qué pasa al repetirla.
>
> El alta de la ONT `EJMP0003A0F1` como número 9 del puerto `0/5/3` de la `OLT-NORTE-1`, con el plan `hogar-500`. Sintaxis inventada de la marca A del curso.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html#10-lab-2

### Práctica (en la terminal): Un alta que se puede repetir

Vas a convertir la tarea de alta en idempotente y a correrla tres veces contra la OLT simulada de la marca A, cortando la conexión a la mitad. Necesitas el proyecto del curso, `gestor-olt-ejemplo`, con sus dependencias instaladas como dice su `README.md`, y dos terminales abiertas en su carpeta con el entorno activado. La primera queda con la OLT simulada corriendo. La ONT `EJMP0003A0F1` (la casa 240, orden `OS-95001`) ya está conectada en el puerto `0/5/3`, esperando que alguien la autorice; el inventario le dará el número 9.

```
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
```

La `tarea_alta` de `gestor/trabajador.py` **no** es idempotente a propósito (el propio archivo lo avisa). Primero, mírala fallar con la cola. En la segunda terminal:

```
python -m olt_simulada.control --olt 8081 reiniciar
python -m gestor init --borrar
python -m olt_simulada.control --olt 8081 cortar-conexiones --tras-cambios 1
python -m gestor alta --orden OS-95001 --serie EJMP0003A0F1 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500 --descripcion "Casa 240"
python -m gestor trabajador
python -m gestor cola
```

1. `cortar-conexiones --tras-cambios 1` arma un corte: la OLT simulada cortará las sesiones justo después del próximo cambio que reciba, es decir, entre el `ont add` y la descripción. Mira los registros del trabajador: el primer intento falla con un corte (`ErrorConexion`, reintentable) y el trabajo vuelve a `pendiente`; el segundo repite el `ont add`, recibe `Failure: the ONT ID already exists` y el trabajo termina `muerto`, como muestra `cola`.
2. Escribe tu versión idempotente de `tarea_alta`: leer el puerto con `listar_ont`, comparar y llamar a `autorizar`, `aplicar_plan` o `cambiar_descripcion` solo si hace falta. La solución está en `soluciones/cap10/alta_idempotente.py`, y `soluciones/cap10/trabajador_idempotente.py` es el trabajador que la usa.
3. Repite los cuatro primeros comandos (con `reiniciar` e `init --borrar`, la OLT y el inventario vuelven a empezar) y en lugar de `python -m gestor trabajador` corre `python soluciones/cap10/trabajador_idempotente.py`. Después, `python -m gestor cola`.
4. Para ver las tres corridas seguidas, con la tarea original y con la idempotente y con el corte en dos momentos distintos, corre `python soluciones/cap10/probar.py`. Usa una base temporal y no toca tu `gestor.db`.
5. Al final, entra a la consola de la OLT simulada con `ssh -p 2201 gestor@127.0.0.1` (clave `gestor123`) y mira la ONT con `display ont info 0/5/3 9`.

**Qué observar:** con la tarea idempotente, el reintento después del corte ve la ONT ya creada, le pone solo la descripción que faltaba y el trabajo termina `hecho`; la ONT `0/5/3/9` queda igual que con una sola corrida (`EJMP0003A0F1`, `hogar-500`, «Casa 240»). En `probar.py`, si el corte se arma antes de la segunda corrida, ni llega a dispararse: la tarea idempotente no tiene nada que cambiar. Con la original, cada repetición falla con `the ONT ID already exists` y, si el corte cae entre `ont add` y la descripción, la ONT queda a medias para siempre. Las esperas entre reintentos (2, 4, 8, 16 s) se acortan con la variable `GESTOR_ESPERA_BASE`, en segundos.

## Bibliotecas de colas en Python

El esqueleto del curso trae una cola propia, sobre SQLite, para que se vea cada pieza. En producción, muchos equipos usan una biblioteca hecha y probada. Tres ejemplos públicos del ecosistema de Python:

- **Celery**, la más usada y la más completa: trabajadores, reintentos con espera exponencial, tareas programadas y varias opciones de **intermediario** (*broker*), el servicio que guarda la fila, como RabbitMQ o Redis.
- **RQ** (*Redis Queue*), mucho más simple: la cola vive en **Redis**, una base de datos en memoria, y un trabajo es una función de Python.
- **Dramatiq**, un punto medio, con reintentos y espera exponencial activados de fábrica.

Ninguna de ellas hace idempotente una tarea. Al contrario: casi todas garantizan que un trabajo se entrega **al menos una vez** (*at-least-once*), lo que significa que, si un trabajador se cae justo después de ejecutar un trabajo y antes de avisar que terminó, otro lo va a volver a ejecutar. La biblioteca resuelve la fila; la idempotencia y el bloqueo por OLT siguen siendo trabajo del gestor.

> **Un caso real.** Un operador FTTH de la región automatizó sus altas con un *script* que mandaba los comandos de la consola uno tras otro, sin leer antes. Funcionó bien durante meses, hasta una noche de mantenimiento en la red de gestión con cortes cortos y repetidos. El *script* reintentaba desde el primer comando: en algunas OLT, el segundo intento falló con «ya existe» y dejó la ONT sin su puerto de servicio; en otras, una versión de firmware asignó otro puerto de servicio en lugar de dar error, y unas decenas de casas quedaron con dos. Encontrarlas llevó días. La corrección fue reescribir cada tarea para que leyera primero y comparara, y agregar una reconciliación nocturna, el tema del capítulo 11, para detectar lo que se escapara.

> **En la práctica.** Cuando un trabajo muere, la tentación es apretar «reintentar» en la pantalla de trabajos muertos. Antes conviene leer por qué murió. Si fue un corte, reintentar está bien, y con tareas idempotentes es seguro. Si fue un conflicto («esa serie ya está en otro puerto»), reintentar no lo arregla: hay que averiguar si la ONT se instaló en el puerto equivocado o si la orden trae un dato malo, y el capítulo 8 dice qué hacer con cada caso.

La idea que queda de este capítulo: **cada tarea describe el estado final y puede repetirse sin daño; si la OLT no tiene transacciones, el gestor lleva la cuenta para deshacer.**

### Pruébate

- **¿Qué quiere decir que una tarea sea idempotente?**
  Respuesta: Que correrla una vez o muchas deja el mismo resultado. Una tarea de alta idempotente dice cómo tiene que quedar la ONT, lee el estado actual y hace solo lo que falta.
- **La conexión se corta justo después de que la OLT ejecutó `ont add`. ¿Qué pasa en el reintento con una tarea ingenua y con una idempotente?**
  Respuesta: La ingenua repite el `ont add`, recibe «ya existe» y el trabajo muere con la ONT a medias. La idempotente lee el puerto, encuentra la ONT y sigue con lo que falte.
- **¿Por qué los reintentos esperan cada vez más y con algo de azar?**
  Respuesta: Para no saturar una OLT que quizá falló por estar ocupada, y para que muchos trabajos que fallaron juntos no vuelvan todos en el mismo instante.
- **¿Qué fallas van directo a «muerto» sin reintentar?**
  Respuesta: Las permanentes, que reintentar no arregla: un plan que no existe, una serie que ya está en otro puerto, un dato inválido en la orden.
- **¿Para qué sirve el arriendo del bloqueo de una OLT?**
  Respuesta: Para que, si el trabajador que tiene el bloqueo se cae, el bloqueo venza solo y otro trabajador pueda seguir sin que nadie lo libere a mano.
- **¿Qué ofrece NETCONF que la consola no tiene?**
  Respuesta: Un almacén candidato donde se preparan los cambios, la validación y el `commit` que los aplica todos juntos, `discard-changes` para descartarlos y la confirmación con plazo que deshace sola si no se confirma.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un «token de cercado» (*fencing token*) y qué problema de los bloqueos con arriendo resuelve?
   Pista: busca «fencing token distributed lock».
2. ¿Qué diferencia hay entre las garantías de entrega «como mucho una vez», «al menos una vez» y «exactamente una vez»?
   Pista: busca «at-most-once at-least-once exactly-once delivery».
3. ¿Qué hace el modo WAL de SQLite y cómo cambia lo que pueden hacer a la vez varios procesos que escriben en la misma base?
   Pista: busca «SQLite write-ahead logging concurrency».
4. ¿Qué son los niveles de aislamiento de una transacción en una base de datos relacional?
   Pista: busca «niveles de aislamiento SQL read committed serializable».
5. ¿Qué es un «disyuntor» (*circuit breaker*) en un sistema que llama a otro, y en qué se diferencia de un reintento?
   Pista: busca «circuit breaker pattern».

### Para saber más

- [RFC 6241: Network Configuration Protocol, NETCONF (inglés)](https://www.rfc-editor.org/rfc/rfc6241) · norma
- [Timeouts, retries, and backoff with jitter, Amazon Builders' Library (inglés)](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) · lectura
- [El patrón saga, en microservices.io (inglés)](https://microservices.io/patterns/data/saga.html) · lectura
- [Transacciones en SQLite (inglés)](https://www.sqlite.org/lang_transaction.html) · referencia
- [Documentación de Celery (inglés)](https://docs.celeryq.dev/en/stable/) · herramienta

---

# Reconciliación: cuando el inventario y la OLT no dicen lo mismo

*Una madrugada, alguien autoriza una ONT a mano por la consola para sacar a un cliente del apuro. El gestor no se entera, y su inventario empieza a mentir. Este capítulo enseña a leer la OLT entera, compararla con lo que el gestor cree que hay y decidir, diferencia por diferencia, quién tiene razón.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html.

Sábado, 2:50 de la madrugada. El gestor está detenido por una actualización que se alargó, y un cliente pyme de Las Acacias llama al NOC porque su ONT nueva no tiene servicio. Rodrigo, el ingeniero de guardia, hace lo que haría cualquiera con experiencia: entra por SSH a la `OLT-NORTE-1`, autoriza la ONT a mano en el número libre del puerto y el cliente vuelve a navegar a las 3:05. Deja una nota en el sistema de incidentes y se va a dormir.

El lunes, el gestor vuelve a la normalidad. Su inventario dice que ese número de ONT está libre, porque nadie se lo contó. A media mañana, una orden de alta de otra casa elige ese mismo número. Con una tarea idempotente del capítulo 10, el gestor no pisa nada: detecta que ahí hay otra serie y levanta un conflicto. Pero la pregunta de fondo sigue en pie, y es la de este capítulo: **¿cuántas otras cosas hay en la OLT que el gestor no sabe?**

## La bodega y la planilla

> **Imagínalo así.** Una ferretería lleva su inventario en una planilla: «tornillos de 6 mm, 40 cajas». La planilla dice lo que debería haber. Pero un vendedor sacó dos cajas para un cliente apurado y no lo anotó, un proveedor dejó una caja de más que nadie registró y otra se mojó y se tiró. Si nadie va al estante a contar, la planilla se aparta poco a poco de la realidad, y un día la ferretería vende algo que no tiene. Por eso, cada tanto, alguien cuenta el estante, compara con la planilla y, para cada diferencia, decide: ¿se corrige la planilla o se repone el estante?

En el gestor, la planilla es el **inventario** del capítulo 7, con su columna de **estado deseado** (lo que debería estar configurado), y el estante es la configuración real de cada OLT. La distancia que se va abriendo entre los dos se llama **deriva** (*drift*), y el trabajo de medirla y cerrarla se llama **reconciliación** (*reconciliation*). En el esqueleto del curso vive en `gestor/reconciliacion.py`, y se corre con `python -m gestor reconciliar --olt OLT-NORTE-1`.

## De dónde sale la deriva

La deriva no aparece por mala voluntad: aparece porque el gestor no es la única puerta a la OLT. Las fuentes más comunes, de la más frecuente a la menos:

- **El cambio a mano.** Como el de Rodrigo: alguien entra por consola para resolver algo urgente, o porque el gestor todavía no sabe hacer esa operación. Es la fuente principal y no se puede prohibir del todo: en una emergencia, la consola es la última herramienta que funciona.
- **La tarea que murió.** Un trabajo que quedó en la cola de muertos del capítulo 10, con la ONT a medias. El inventario dice que la ONT tiene su servicio; la OLT tiene solo una parte.
- **El error de carga.** Un dato que entró mal al inventario desde el principio. En Las Acacias hay uno conocido: en la casa 231 se instaló la ONT `EJMP0002E531`, pero la orden se cargó con `EJMP0002E351`, dos cifras cambiadas de lugar. La ONT funciona; el inventario está mal.
- **La OLT restaurada.** Se cambia una tarjeta de control y se carga la configuración desde un respaldo de hace una semana. Todo lo que se hizo en esa semana desaparece de la OLT, aunque el inventario lo siga recordando.
- **El firmware nuevo.** Una actualización que cambia un valor por defecto o renombra algo. Nadie tocó nada, pero la configuración ya no es la misma.

*Diagrama: **Cinco caminos a la deriva.** En el centro, dos columnas enfrentadas: el inventario del gestor (estado deseado) y la configuración de la `OLT-NORTE-1`. Alrededor, cinco flechas que separan una de la otra, cada una con su origen: el cambio a mano por consola (llega solo a la OLT), la tarea muerta en la cola (deja la OLT a medias), el error de carga (solo en el inventario), la restauración de un respaldo viejo (la OLT vuelve atrás) y el firmware nuevo (la OLT cambia sola). Cada causa lleva un ejemplo de Las Acacias. Abajo, la reconciliación, que lee las dos columnas, las compara y decide.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html#11-diagrama-1))

## Leer la OLT entera y compararla con el inventario

Reconciliar empieza por leer **toda** la configuración de la OLT, no una ONT por vez. La interfaz común del *driver* tiene una operación para eso, `leer_configuracion()`, y cada *driver* la cumple con la puerta que tenga: en la marca A del curso, `display current-configuration` por consola; en la marca B, `show running-config`; en una OLT con NETCONF, un `get-config` del almacén en uso, que devuelve el mismo contenido ya estructurado.

Lo que vuelve de la consola es texto, y aquí aparece la parte más trabajosa del capítulo: **el mismo dato escrito de formas distintas**. La OLT simulada del curso trae a propósito tres de las trampas que se ven en la vida real:

- La **marca A** escribe la serie en su configuración en hexadecimal: la ONT de Carmen, `EJMP0002D214`, aparece como `454A4D500002D214`, porque `EJMP` en código ASCII es `45 4A 4D 50`.
- La **marca B** escribe los nombres de los perfiles en mayúsculas en su `show running-config`: `HOGAR-500-VOZ` donde el inventario dice `hogar-500-voz`.
- La **marca B** no admite espacios en la descripción y los cambia por guiones bajos: «Casa 306» se vuelve `Casa_306`.

Si el gestor compara el texto tal cual, cada una de esas diferencias aparece como una deriva, y el reporte se llena de falsas alarmas. Por eso, entre leer y comparar hay un paso obligatorio: **normalizar** (*normalize*), es decir, llevar los dos lados a una sola forma canónica. Posiciones como tuplas de cuatro números, series en el formato `EJMP` + 8 hexadecimales en mayúsculas, perfiles en minúsculas, descripciones sin espacios de más. En el esqueleto del curso, el *driver* convierte el texto en datos pero entrega los valores tal como los escribe la OLT (`leer_configuracion()` devuelve `{"texto", "onts"}`), y la normalización y la comparación viven en `gestor/reconciliacion.py`, que recibe la marca de cada OLT para saber qué mañas esperar. Otra opción válida es normalizar dentro del *driver*; lo que importa es que se haga en un solo lugar.

*Diagrama: **Una reconciliación paso a paso.** Cuatro participantes: el reconciliador del gestor, el inventario, el *driver* de la marca A y la `OLT-NORTE-1`. ① El reconciliador pide el estado deseado de la OLT al inventario y ② recibe la lista de ONT con su serie, plan y descripción. ③ Pide al *driver* `leer_configuracion()`; ④ el *driver* manda `display current-configuration` y ⑤ recibe miles de líneas de texto, con paginación. ⑥ El *driver* las convierte en datos, con los valores tal como los escribe la OLT. ⑦ Devuelve la lista observada. ⑧ El reconciliador normaliza (serie de hexadecimal a `EJMP…`, perfiles en minúsculas), empareja por posición y clasifica cada diferencia. ⑨ Aplica las reglas de quién gana: lo seguro pasa a la cola como trabajo, lo dudoso va a una persona. ⑩ Guarda el reporte de deriva. A la derecha, las fases: leer los dos lados, normalizar, comparar y decidir.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html#11-diagrama-2))

Para comparar, el gestor tiene que saber qué ONT de un lado corresponde a cuál del otro: **emparejar** (*match*). La llave natural es la **serie**, porque es del equipo y no cambia; la posición es la segunda llave. Emparejar por las dos permite ver algo que una sola llave escondería: la misma serie en otra posición, que es una ONT **movida**, no una que falta y otra que sobra.

### Práctica (en la terminal): Compara el inventario con la OLT simulada

Vas a hacer tres cambios a mano en la consola de la OLT simulada, como lo haría alguien de guardia, y a comparar después lo que dice el gestor con lo que tiene la OLT. Necesitas el proyecto del curso, `gestor-olt-ejemplo`, instalado como dice su `README.md`, y la OLT simulada de la marca A corriendo en otra terminal.

```
# Terminal 1: la OLT simulada (queda corriendo)
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
# Terminal 2: el inventario del gestor y la primera reconciliación
python -m olt_simulada.control --olt 8081 reiniciar
python -m gestor init --borrar
python -m gestor reconciliar --olt OLT-NORTE-1
# Terminal 2: los cambios a mano (clave gestor123)
ssh -p 2201 gestor@127.0.0.1
```

1. `reiniciar` e `init --borrar` dejan la OLT y el inventario como de fábrica. La primera reconciliación ya muestra diferencias: la versión del proyecto compara al pie de la letra, y el resumen dice `{'distinta: serie': 200}`. Mira una línea cualquiera: `serie: inventario='EJMP0001B660' olt='454A4D500001B660'`.
2. En la consola, entra a modo configuración con `enable` y `config`, y haz tres cambios: autoriza la ONT que espera en el puerto 3 con `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500 desc "Casa 240"`, cambia el plan de Elena con `ont modify 0/5/3 1 profile hogar-500` y cambia la descripción de Carmen con `ont modify 0/5/3 5 desc "CASA 214"`. Sal con `quit` hasta cerrar la sesión.
3. Corre de nuevo `python -m gestor reconciliar --olt OLT-NORTE-1` y lee el reporte.
4. Abre `gestor/reconciliacion.py` y mejora sus funciones `normalizar_serie`, `normalizar_perfil` y `normalizar_descripcion`, que hoy solo quitan espacios. Las de abajo son las de la solución. Vuelve a reconciliar y compara.
5. La solución, `python soluciones/cap11/reconciliar.py`, hace sus propios cambios a mano en las dos OLT (en una base temporal) y muestra la comparación ingenua y la normalizada, una al lado de la otra. Para la `OLT-NORTE-3` necesita el *driver* B completo, así que usa el de `soluciones/cap06/`; levanta también esa OLT, como dice el README.

```
HEX = re.compile(r"^[0-9A-F]{16}$")

def normalizar_serie(valor, marca):
    """La marca A escribe EJMP0001A2B3 como 454A4D500001A2B3 (los 4 primeros caracteres en hex)."""
    valor = (valor or "").strip().upper()
    if HEX.match(valor):
        valor = bytes.fromhex(valor[:8]).decode("ascii") + valor[8:]
    return valor

def normalizar_perfil(valor, marca):
    """La marca B escribe los perfiles en mayúsculas en su configuración."""
    return (valor or "").strip().lower()

def normalizar_descripcion(valor, marca):
    """La marca B no admite espacios en el nombre: «Casa 306» llega como Casa_306."""
    valor = (valor or "").strip()
    if marca == "B":
        valor = valor.replace("_", " ")
    return " ".join(valor.split())
```

**Qué observar:** sin normalizar, la marca A da unas 200 diferencias (todas las series, porque las escribe en hexadecimal: `454A4D500001A2B3` es `EJMP0001A2B3`) y la marca B, 41 (perfiles en mayúsculas y `_` en los nombres). Normalizando, quedan solo los cambios hechos a mano. De los tres tuyos, dos son deriva de verdad: la ONT `0/5/3/9` sobra en la OLT y el plan de Elena es distinto (`hogar-200` en el inventario, `hogar-500` en la OLT). El tercero, «CASA 214» frente a «Casa 214», es una diferencia de formato o no, según decidas comparar las descripciones con mayúsculas o sin ellas; esa decisión es una regla de negocio, no un detalle técnico. En la solución, los tres cambios son otros (un plan distinto, una ONT que falta y una que sobra) y quedan exactamente tres diferencias.

## Falta, sobra o está distinta

Con las dos listas emparejadas, cada diferencia cae en uno de tres tipos. Conviene nombrarlos siempre igual, porque cada uno tiene causas y remedios distintos:

- **Falta en la OLT**: el inventario dice que la ONT existe y la OLT no la tiene. Causas típicas: la OLT restaurada de un respaldo viejo, una tarea de alta que murió antes de autorizar, alguien que la borró a mano. Si el cliente está activo, casi seguro está sin servicio.
- **Sobra en la OLT**: la OLT tiene una ONT que el inventario no conoce. Causas típicas: un alta a mano, como la de Rodrigo, o una baja que el inventario registró pero que nunca llegó a la OLT. Puede ser un cliente que navega sin que el sistema lo sepa, o una ONT vieja que ocupa un número que nadie puede usar.
- **Está distinta**: las dos la tienen, pero algún campo no coincide: el plan, la descripción, la posición (una ONT movida) o incluso la serie, como en la casa 231.

*Diagrama: **Tres tipos de diferencia.** Dos círculos que se cruzan: a la izquierda, las ONT del inventario; a la derecha, las de la OLT. En la parte del círculo izquierdo que no se cruza, «falta en la OLT», con un ejemplo: la ONT de una tarea muerta. En la parte del círculo derecho que no se cruza, «sobra en la OLT», con la ONT `EJMP0003A0F1` autorizada a mano. En el cruce, las ONT que están en los dos lados; la mayoría coincide (en gris) y unas pocas están distintas (resaltadas): el plan de Elena, la descripción de Carmen y la serie de la casa 231. Debajo de cada zona, quién suele tener razón.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html#11-diagrama-3))

Detecta la deriva tú mismo en la OLT simulada del laboratorio.

> **Laboratorio interactivo: Detector de deriva**
>
> Haz cambios a mano en la consola de la OLT simulada (autorizar, borrar, cambiar un plan o una descripción) o simula una tarea muerta y una restauración de respaldo. Después corre la reconciliación y mira cómo aparece cada cambio en el reporte, clasificado por tipo. Prende y apaga la normalización para ver cuántas diferencias son solo de formato.
>
> Un tramo del puerto `0/5/3` de la OLT simulada de la marca A, que escribe la serie en hexadecimal (EJMP = 454A4D50). La casa 231 trae su error de carga desde el principio: el inventario dice `EJMP0002E351`.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html#11-lab-1

## Quién gana: corregir la OLT, corregir el inventario o preguntar

Encontrar una diferencia es la mitad del trabajo. La otra mitad es decidir **quién tiene razón**, y no hay una respuesta única. Un principio ordena casi todos los casos:

- El **inventario manda en lo que decidió el negocio**: qué plan tiene cada cliente, qué servicios contrató, qué ONT está dada de baja. Esos datos vienen del BSS y del OSS, y si la OLT no coincide, se corrige la OLT.
- La **OLT manda en lo que mide la red**: si la ONT está en línea, su potencia, el firmware de la propia OLT. Esos datos van a la columna de **estado observado** y nunca son deriva: el gestor solo los copia.
- Lo que **no encaja** en ninguno de los dos va a una persona.

Con ese principio, Fibra Ejemplo escribe sus reglas como una tabla que el reconciliador aplica una por una:

| Diferencia | Regla | Por qué |
|---|---|---|
| Distinta: plan | Corregir la OLT con `aplicar_plan` | El plan lo pagó el cliente: manda el BSS |
| Distinta: descripción | Corregir la OLT, sin avisar | Es un dato cosmético |
| Falta en la OLT, cliente activo | Corregir la OLT con el alta idempotente | El cliente está sin servicio |
| Falta en la OLT, cliente dado de baja | Corregir el inventario | La baja ya se hizo; el inventario se atrasó |
| Sobra en la OLT, ONT en línea | Escalar a una persona | Puede ser un cliente real sin registrar |
| Sobra en la OLT, apagada hace más de 30 días | Proponer borrarla, con aprobación | Ocupa un número; nadie la usa |
| Distinta: serie | Escalar a una persona | Uno de los dos está mal y no se sabe cuál |

Fíjate en dos reglas. La de la **ONT que sobra y está en línea** no se corrige sola nunca: borrarla dejaría sin servicio a alguien que quizá paga, como el cliente pyme de Rodrigo. Lo correcto es mostrarla, buscar la orden o el incidente que la explica y **cargarla en el inventario**. Y la de la **serie distinta** necesita a alguien que mire la ONT de verdad, o su etiqueta en una foto de la instalación: en la casa 231, la ONT física es la que manda, y lo que se corrige es el inventario.

Hay una tercera opción que conviene tener siempre: **no tocar** una OLT mientras alguien trabaja en ella. Un reconciliador automático que «corrige» la OLT en medio de un incidente puede deshacer justo el arreglo de emergencia del ingeniero de guardia. Por eso el gestor permite poner una OLT en **modo mantenimiento**: se sigue reconciliando y reportando, pero no se corrige nada solo.

> **Laboratorio interactivo: Quién gana**
>
> Para cada diferencia del reporte de la `OLT-NORTE-1`, elige qué hacer: corregir la OLT, corregir el inventario o escalar a una persona. Mira el resultado de cada decisión: qué clientes quedan con servicio, cuáles lo pierden y qué queda pendiente. Después aplica las reglas de Fibra Ejemplo de una vez y compara.
>
> Las diferencias son del reporte de la `OLT-NORTE-1` del lunes. Lo que «de verdad» pasó con cada una está oculto: lo descubres al decidir.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html#11-lab-2

## Reconciliar todo el tiempo o cada noche

¿Cada cuánto se reconcilia? La respuesta depende del costo de leer una OLT y del riesgo de no enterarse.

**Leer una OLT entera cuesta.** Por consola, `display current-configuration` de una OLT con un par de miles de ONT son miles de líneas, que salen por páginas y ocupan una de las pocas sesiones que la OLT admite; puede tomar uno o varios minutos y cargar su tarjeta de control, la misma que atiende al colector y a las altas. Por NETCONF es más rápido y más limpio, pero igual pesa. Por eso hay tres estrategias, y un gestor maduro las combina:

- **Por tarea**: después de cada cambio, la tarea idempotente ya lee y verifica la ONT que tocó. Es una reconciliación pequeña, de una sola ONT, gratis.
- **Por evento**: muchas OLT avisan cuando alguien cambia su configuración, con un *trap* SNMP (capítulo 4) o un mensaje de **syslog**, el registro de eventos que la OLT envía a un servidor central. El gestor puede reconciliar esa OLT poco después del aviso. Así, el alta a mano de Rodrigo habría aparecido en el reporte a las 3:10 y no el lunes.
- **Completa, cada noche**: todas las OLT, una por vez por trabajador, en el horario de menos tráfico. Atrapa lo que los avisos no cuentan: una OLT restaurada, un firmware nuevo, una tarea que murió sin que nadie la mirara.

La idea de fondo es la de un **bucle de control** (*control loop*): mirar el estado real, compararlo con el deseado y actuar para acercarlos, una y otra vez. Es la misma idea con la que trabajan los orquestadores de contenedores como Kubernetes, y es la que hace que un gestor de OLT se parezca más a un termostato que a un *script*.

## El reporte de deriva como indicador de salud

El reporte de cada reconciliación no sirve solo para corregir: **contado a lo largo del tiempo, dice cómo trabaja el operador**. Fibra Ejemplo mira cada mañana tres números por OLT y por central: cuántas diferencias nuevas aparecieron, de qué tipo y de qué origen (cambio a mano, tarea muerta, error de carga).

*Diagrama: **La deriva de dos semanas.** Un gráfico de barras apiladas: catorce días en el eje horizontal y el número de diferencias nuevas en el vertical, con tres colores por tipo (falta, sobra, distinta). La mayoría de los días hay entre 2 y 6 diferencias. El sábado de la segunda semana hay un pico de 31, casi todas «sobra en la OLT» y «distinta: plan»: es la noche en que el gestor estuvo detenido y el NOC trabajó por consola. Una línea punteada marca el objetivo de Fibra Ejemplo: menos de 5 diferencias nuevas por día en las 20 OLT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html#11-diagrama-4))

Leído así, el reporte cuenta historias. Si casi toda la deriva es «cambio a mano», al gestor le falta una función que la gente necesita y por eso entra a la consola: es una lista de pendientes para el equipo de Valentina. Si es «tarea muerta», hay un problema de idempotencia o de reintentos. Si es «error de carga», el problema está antes, en cómo llegan las órdenes. Y una OLT que de repente acumula cientos de «falta en la OLT» probablemente se restauró de un respaldo viejo: hay que revisarla hoy, no esperar a los reclamos.

> **Un caso real.** Un operador FTTH de la región decidió, al poner en marcha su gestor, prohibir del todo el acceso por consola a las OLT. Duró tres semanas: en el primer incidente de madrugada, la gente de guardia necesitó la consola y la regla se rompió sin dejar rastro. Lo que funcionó fue lo contrario: permitir la consola, pero reconciliar cada OLT minutos después de cada cambio avisado por syslog y pedir que cada diferencia «sobra en la OLT» se cerrara con el número del incidente que la explicaba. En pocos meses, la deriva por cambios a mano bajó a casi nada, porque el gestor fue aprendiendo a hacer lo que antes solo se podía hacer por consola.

> **En la práctica.** Antes de encender la corrección automática, conviene correr el reconciliador unas semanas **solo en modo reporte**. El primer reporte de una red con años de cambios a mano suele tener cientos de diferencias, y muchas son formatos mal normalizados o reglas que no contemplaban un caso. Corregir eso primero evita que el gestor «arregle» de una vez cien ONT que en realidad estaban bien.

La idea que deja el capítulo: **la OLT y el inventario se comparan siempre; cada diferencia tiene una regla de quién gana, y las dudosas las decide una persona.**

### Pruébate

- **¿Qué es la deriva y por qué aparece aunque el gestor funcione bien?**
  Respuesta: Es la distancia entre lo que el inventario dice que debería estar configurado y lo que la OLT tiene de verdad. Aparece porque el gestor no es la única puerta: hay cambios a mano, tareas que mueren, errores de carga, OLT restauradas de respaldos viejos y firmwares nuevos.
- **¿Por qué hay que normalizar antes de comparar?**
  Respuesta: Porque el mismo dato se escribe distinto según la marca y la puerta (la serie en hexadecimal, los perfiles en mayúsculas, los espacios cambiados por guiones bajos). Sin normalizar, el reporte se llena de diferencias que no son reales.
- **¿Cuáles son los tres tipos de diferencia?**
  Respuesta: Falta en la OLT (el inventario la tiene y la OLT no), sobra en la OLT (la OLT la tiene y el inventario no) y está distinta (las dos la tienen, pero algún campo no coincide).
- **Una ONT sobra en la OLT y está en línea. ¿Por qué no se borra sola?**
  Respuesta: Porque puede ser un cliente real que navega y quizá paga, autorizado a mano en una emergencia. Se escala a una persona, que busca la orden o el incidente y la carga en el inventario.
- **¿Por qué la potencia de una ONT nunca es deriva?**
  Respuesta: Porque es un dato que mide la red, no uno que decide el negocio: va a la columna de estado observado y la OLT siempre tiene razón.
- **¿Qué dice del operador un reporte de deriva donde casi todo es «cambio a mano»?**
  Respuesta: Que la gente entra a la consola para hacer cosas que el gestor todavía no sabe hacer: es una lista de funciones pendientes para el equipo del gestor.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es syslog y cómo se clasifican sus mensajes por gravedad?
   Pista: busca «[RFC 5424](https://www.rfc-editor.org/rfc/rfc5424) syslog severity».
2. ¿Qué es la «distancia de edición» entre dos textos y cómo puede ayudar a detectar una serie cargada con dos cifras cambiadas de lugar?
   Pista: busca «distancia de Levenshtein Damerau».
3. ¿Qué son los almacenes «intended» y «operational» de la arquitectura NMDA y en qué se parecen a las columnas de estado deseado y observado?
   Pista: busca «[RFC 8342](https://www.rfc-editor.org/rfc/rfc8342) NMDA».
4. ¿Qué es la «infraestructura como código» y cómo trata la deriva entre el código y lo que de verdad está desplegado?
   Pista: busca «infrastructure as code configuration drift».
5. ¿Cómo guardan algunos operadores la historia de la configuración de sus equipos con un sistema de control de versiones como Git?
   Pista: busca «Oxidized RANCID respaldo de configuraciones de red».

### Para saber más

- [Controladores y el bucle de control, en la documentación de Kubernetes (inglés)](https://kubernetes.io/docs/concepts/architecture/controller/) · lectura
- [RFC 8342: Network Management Datastore Architecture, NMDA (inglés)](https://www.rfc-editor.org/rfc/rfc8342) · norma
- [difflib: comparar secuencias en Python (inglés)](https://docs.python.org/3/library/difflib.html) · referencia
- [Automatización de red, capítulo 30 de Cómo funciona un telco](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) · lectura

---

# La API: altas, bajas, cambios de plan y mudanzas

*El OSS no quiere saber qué comando entiende la marca B: quiere pedir «da de alta a Carmen» y enterarse cuando esté hecho. Este capítulo diseña la puerta por la que el resto del operador le pide trabajo al gestor: órdenes que tardan, que a veces fallan y que pueden llegar dos veces.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html.

Hasta aquí, el gestor de Fibra Ejemplo recibe trabajo por su línea de comandos: `python -m gestor alta --orden OS-77120 …`. Sirve para el equipo de Valentina, pero no para el resto del operador. El **OSS** (*Operations Support Systems*, sistemas de soporte de la operación), que lleva las órdenes de servicio, necesita pedirle trabajo al gestor sin que nadie escriba un comando. Y lo necesita de una forma que aguante lo que pasa en la vida real: la red entre los dos sistemas se corta, el OSS reintenta, una ONT tarda veinte minutos en aparecer porque el técnico todavía está pelando la fibra.

Irene, de seguridad, y Tomás se sientan con el equipo del OSS a acordar la puerta. La primera discusión no es técnica: es de idioma. El OSS habla de órdenes, clientes y planes; el gestor, de puertos, series y perfiles. La **API** (*Application Programming Interface*, interfaz de programación de aplicaciones), el contrato con que un programa le pide cosas a otro, tiene que hablar el idioma del que pide. Este capítulo cuenta cómo queda ese contrato.

## Lo general de las APIs está en otro curso

Este capítulo no explica qué es **REST** (*Representational State Transfer*, transferencia de estado representacional), el estilo de API más común en la web, ni los métodos de **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto), ni cómo se documenta una API con OpenAPI. Todo eso está en el curso [Backend y APIs](https://aaramirez.github.io/backend/temario.html). Aquí se usa lo justo, y en una línea: un recurso es una «cosa» con dirección propia (`/ordenes/T-000123`), `POST` crea, `GET` lee, y cada respuesta trae un **código de estado** (*status code*) de tres cifras que dice cómo salió.

Lo propio de un gestor de OLT es otra cosa: sus órdenes **tardan**, **pueden fallar a la mitad** y **pueden llegar repetidas**. Esas tres propiedades ordenan todo el diseño.

> **Imagínalo así.** Piensa en una tintorería. Llevas un traje, la persona del mostrador lo revisa, te da un **ticket** con un número y te dice «el jueves». No te quedas parado en el mostrador hasta el jueves: te vas, y con el número puedes llamar a preguntar cómo va, o la tintorería te avisa cuando está listo. Si vuelves al otro día con el mismo traje y el mismo ticket, nadie lo lava dos veces: «este ya lo tenemos». Y si algo sale mal, no te explican la química de la mancha: te dicen «la mancha no salió, ¿lo intentamos con otro método?». La API del gestor funciona igual: recibe, da un número, avisa al terminar, reconoce lo repetido y explica los errores en palabras del cliente.

## Las operaciones del negocio

La API del gestor no ofrece «manda este comando a la OLT». Ofrece **operaciones del negocio**, las mismas que el OSS ya conoce, y cada una se traduce por dentro a trabajos en la cola del capítulo 10:

| Operación | Qué pide el OSS | Qué hace el gestor por dentro |
|---|---|---|
| Alta | «Activa la ONT `EJMP0002D214` de la orden `OS-77120` en `0/5/3` con `hogar-500-voz`» | Espera que la ONT aparezca, elige el número, la autoriza y verifica (capítulo 8) |
| Baja | «Desactiva el servicio de la casa 214» | Borra la ONT de la OLT y libera su número en el inventario |
| Cambio de plan | «Elena pasa a `hogar-500` (`OS-80455`)» | `aplicar_plan` sobre `0/5/3/1`: solo el perfil de la OLT (capítulo 9) |
| Suspensión | «Suspende por falta de pago» | Casi siempre no es del gestor: la hace el BNG por RADIUS (capítulo 13); si el operador la hace en la OLT, desactiva la ONT sin borrarla |
| Mudanza | «Carmen se va a Los Pinos» | Alta en la OLT nueva y baja en la vieja, en ese orden (al final del capítulo) |
| Reemplazo de ONT | «Cambia la ONT dañada por una nueva» | Borra la serie vieja y autoriza la nueva en la misma posición, con el mismo plan |

Cada operación recibe datos del negocio, no de la red: la orden, la serie, la OLT, el puerto PON y el plan. El número de ONT dentro del puerto, el nombre del perfil en la marca B o el formato de la posición son problema del gestor. Esa es la frontera que hace que el OSS no cambie una línea cuando Fibra Ejemplo compra OLT de una tercera marca.

*Diagrama: **Quién le habla a la API del gestor.** A la izquierda, sobre la franja de sistemas del negocio, tres clientes de la API: el BSS, el OSS y el orquestador. En el medio, el gestor: su API (`POST /ordenes`, `GET /ordenes/{id}`), la cola y los *drivers*. A la derecha, sobre la franja de la red del operador, las OLT de las marcas A y B. Las flechas de la izquierda llevan órdenes del negocio («alta», «mudanza»); las de la derecha, comandos de cada marca. Una flecha punteada vuelve del gestor al OSS: el aviso al terminar. Abajo, una nota: ningún sistema del negocio habla con una OLT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-1))

## Órdenes que tardan: aceptar, dar un número y avisar

Un alta puede tomar segundos, si la ONT ya está conectada, o una hora, si el técnico todavía no llegó. Ninguna API puede dejar al OSS esperando una hora con la conexión abierta. La solución es la del ticket de la tintorería, y HTTP ya la trae: el código **`202 Accepted`** (aceptado), que quiere decir «recibí tu pedido, lo voy a procesar, todavía no terminó».

El diálogo completo tiene tres momentos:

1. **Aceptar.** El OSS manda `POST /ordenes` con la orden. El gestor la valida (¿existe la OLT?, ¿existe el plan?, ¿la serie tiene formato válido?), la guarda, la pone en la cola y responde enseguida con `202`, un **número de seguimiento** (`T-000123`) y una cabecera `Location` con la dirección donde consultarla.
2. **Consultar.** Cuando quiera, el OSS pregunta `GET /ordenes/T-000123` y recibe el estado: `aceptada`, `en curso`, `esperando la ONT`, `completada` o `fallida`.
3. **Avisar.** Al terminar, el gestor no espera a que le pregunten: llama él a una dirección que el OSS registró antes, con un **aviso** (*webhook* o *callback*), un `POST` con el número de seguimiento, el resultado y los datos que el OSS necesita guardar, como el número de ONT asignado.

*Diagrama: **Una orden de alta que tarda.** Cuatro participantes: el OSS, la API del gestor, la cola con su trabajador y la `OLT-NORTE-1`. ① El OSS manda `POST /ordenes` con la clave de idempotencia `OS-77120-alta`. ② La API valida, guarda y encola, y ③ responde `202` con el seguimiento `T-000123`. ④ El trabajador toma el trabajo y ⑤ consulta la OLT: la ONT todavía no apareció. ⑥ El OSS pregunta por `T-000123` y recibe «esperando la ONT». ⑦ La red entre el OSS y el gestor se corta y el OSS repite el `POST` con la misma clave: ⑧ la API devuelve la misma respuesta, sin encolar nada. ⑨ La ONT aparece, el trabajador la autoriza y verifica. ⑩ El gestor llama al aviso del OSS: «completada, ONT 5». A la derecha, las fases: aceptar (milisegundos), trabajar (minutos) y avisar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-2))

El aviso tiene sus propias reglas, porque ahora es el gestor el que llama a otro sistema que puede estar caído: reintenta con espera creciente, como la cola del capítulo 10, y el aviso lleva el número de seguimiento para que el OSS pueda reconocer uno que le llega dos veces. Consultar y avisar no compiten: el aviso es lo rápido y lo normal, y la consulta es la red de seguridad cuando un aviso se pierde.

## Claves de idempotencia: la misma orden dos veces es una sola alta

El paso ⑦ del diagrama es el que más importa. El OSS mandó la orden, la conexión se cortó y no recibió la respuesta. Exactamente la duda del capítulo 10, ahora entre dos sistemas: ¿el gestor la recibió o no? El OSS no puede saberlo, así que reintenta. Si el gestor tratara cada `POST` como una orden nueva, Carmen terminaría con dos trabajos de alta en la cola.

La solución habitual es una **clave de idempotencia** (*idempotency key*): un identificador único que el que pide pone en una cabecera, `Idempotency-Key`, y que repite tal cual en cada reintento de la **misma** orden. El IETF tiene un borrador de norma que describe esta cabecera, y muchas APIs públicas de pagos la usan desde hace años. Las reglas del gestor son cuatro:

- **Clave nueva**: es una orden nueva. Se guarda la clave junto con una huella del contenido y la respuesta que se dio.
- **Clave conocida y mismo contenido**: es un reintento. Se devuelve **la misma respuesta** que la primera vez, con el mismo número de seguimiento, y no se encola nada.
- **Clave conocida y otro contenido**: es un error del que pide, que reutilizó una clave para otra cosa. Se rechaza con `422`, como propone el borrador.
- **Clave conocida, primera vez todavía procesándose**: llegaron dos copias casi a la vez. La segunda recibe `409 Conflict` y puede reintentar en un momento.

¿Qué usa el OSS como clave? Lo más natural es algo que ya identifica la orden en su mundo, como el número de orden más la operación: `OS-77120-alta`. Así, aunque el propio OSS se reinicie y pierda la memoria de lo que mandó, al reintentar genera la misma clave. Las claves se guardan un tiempo, por ejemplo unos días, y después se pueden borrar.

La clave de idempotencia y la tarea idempotente del capítulo 10 son dos capas de la misma defensa. La clave evita que **una orden repetida** genere dos trabajos; la tarea idempotente evita que **un trabajo repetido** deje la OLT distinta. Con las dos, un alta pedida tres veces termina siendo una sola ONT bien configurada.

> **Laboratorio interactivo: Consola de la API**
>
> Manda altas, cambios de plan, bajas y mudanzas al gestor simulado. Mira la respuesta `202` con su número de seguimiento y cómo avanza cada orden hasta el aviso final. Después repite una orden con la misma clave, manda otra con la misma clave y distinto contenido, y una sin clave, y compara las respuestas y la cola.
>
> El gestor simulado procesa cada orden en unos segundos; un alta de verdad puede esperar horas a que aparezca la ONT.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-lab-1

### Práctica (en la terminal): Agrega `POST /ordenes` al gestor

Vas a escribir el recurso que acepta un alta, la pone en la cola y devuelve un número de seguimiento, con su clave de idempotencia. Para probarlo sin el resto del proyecto, empieza con un archivo suelto, `api_ordenes.py`, en una carpeta vacía, que guarda todo en memoria. Después lo comparas con la versión del proyecto `gestor-olt-ejemplo`, que encola el trabajo de verdad. Necesitas Python 3.11 o más nuevo.

```
from hashlib import sha256
from itertools import count
from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel

app = FastAPI(title="Gestor de OLT de Fibra Ejemplo")
numeros = count(123)
vistas = {}      # clave -> (huella del contenido, respuesta); en el gestor, una tabla de SQLite
ordenes = {}     # seguimiento -> estado

class Alta(BaseModel):
    orden: str
    serie: str
    olt: str
    puerto: str
    plan: str

@app.post("/ordenes", status_code=202)
def crear_orden(alta: Alta, response: Response, idempotency_key: str = Header()):
    huella = sha256(alta.model_dump_json().encode()).hexdigest()
    if idempotency_key in vistas:
        huella_previa, respuesta = vistas[idempotency_key]
        if huella_previa != huella:
            raise HTTPException(422, "Esa clave ya se usó con otra orden")
        response.headers["Location"] = f"/ordenes/{respuesta['seguimiento']}"
        return respuesta
    seguimiento = f"T-{next(numeros):06d}"
    # en el gestor: cola.encolar(con, "alta", alta.olt, alta.model_dump(), clave=idempotency_key)
    ordenes[seguimiento] = "aceptada"
    respuesta = {"seguimiento": seguimiento, "estado": "aceptada", "orden": alta.orden}
    vistas[idempotency_key] = (huella, respuesta)
    response.headers["Location"] = f"/ordenes/{seguimiento}"
    return respuesta

@app.get("/ordenes/{seguimiento}")
def ver_orden(seguimiento: str):
    if seguimiento not in ordenes:
        raise HTTPException(404, "No hay una orden con ese número")
    return {"seguimiento": seguimiento, "estado": ordenes[seguimiento]}
```

Instala las bibliotecas y levanta la API en una terminal; en otra, manda la misma alta dos veces con la misma clave y una tercera con la misma clave y otro plan.

```
# Windows (PowerShell)
python -m pip install fastapi uvicorn
python -m uvicorn api_ordenes:app --port 8000
$alta = '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-500"}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="OS-90011-alta"} -ContentType "application/json" -Body $alta
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="OS-90011-alta"} -ContentType "application/json" -Body $alta
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="OS-90011-alta"} -ContentType "application/json" -Body $alta.Replace("hogar-500","hogar-200")

# macOS y Linux
python3 -m pip install fastapi uvicorn
python3 -m uvicorn api_ordenes:app --port 8000
curl -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: OS-90011-alta" -H "Content-Type: application/json" -d '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-500"}'
curl -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: OS-90011-alta" -H "Content-Type: application/json" -d '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-500"}'
curl -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: OS-90011-alta" -H "Content-Type: application/json" -d '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-200"}'
```

1. Compara las dos primeras respuestas: el número de seguimiento.
2. Mira la tercera: el código y el mensaje.
3. Abre `http://127.0.0.1:8000/docs` en el navegador: FastAPI arma sola la documentación interactiva de la API a partir del código.
4. Manda un `POST` sin la cabecera `Idempotency-Key` y mira qué responde.
5. Detén la API (Ctrl+C) y pasa al proyecto `gestor-olt-ejemplo`, con su entorno activado y la OLT simulada de la marca A corriendo. Allí, `gestor/api.py` solo lee (`GET /olts`, `GET /ordenes/{codigo}`, `GET /trabajos/{id}`…); la solución, `soluciones/cap12/api.py`, le agrega `POST /ordenes`. Corre la prueba de la solución, que no necesita levantar nada más que la OLT, y después la API completa:

```
python soluciones/cap12/probar_api.py
uvicorn soluciones.cap12.api:app --port 8000
```

En el proyecto, `POST /ordenes` recibe `{"orden", "tipo" (alta, cambio_plan o baja), "serie", "olt", "puerto", "plan", "descripcion"}` y la cabecera `Idempotency-Key`, y guarda las claves en una tabla de SQLite, en la misma transacción que encola el trabajo. Clave nueva: `202` con `{"seguimiento", "orden", "estado": "en_cola", "consultar": "/trabajos/N"}`, donde el seguimiento es el número del trabajo en la cola. Misma clave y mismo contenido: `202` con el mismo seguimiento y la cabecera `Idempotent-Replayed: true`, sin encolar nada. El trabajo se consulta en `GET /trabajos/{n}` y la orden, en `GET /ordenes/{codigo}`.

**Qué observar:** las dos primeras respuestas traen el mismo número de seguimiento, `T-000123`: la segunda no creó una orden nueva. La tercera recibe un `422`, porque la clave ya se usó con otro contenido. Sin la cabecera, FastAPI responde `422` sola, porque la declaraste obligatoria. Fíjate en que el diccionario `vistas` se pierde si reinicias la API: por eso, en el gestor, las claves se guardan en la base de datos, en la misma transacción que encola el trabajo. En `probar_api.py`, cuenta los trabajos de la cola después de mandar la misma orden dos veces: hay uno solo.

## Errores que el negocio entiende

Cuando un alta falla, la primera versión del gestor devolvía lo que había dicho la OLT: `Failure: The ONT does not exist` en la marca A, `%Error 4012: onu not found` en la marca B. Para el OSS eso no sirve: no sabe qué hacer con un texto que cambia según la marca y el firmware, y no se lo puede mostrar a una agente de atención como Lucía.

La regla es que **la API traduce los errores igual que traduce las órdenes**. Cada falla posible tiene un código estable, propio del gestor, y una explicación en palabras del negocio:

| Código del gestor | Qué quiere decir | Qué puede hacer el OSS |
|---|---|---|
| `ont-no-aparecio` | La ONT no se conectó en el puerto esperado en el plazo de la orden | Revisar con el técnico; reintentar después |
| `ont-en-otro-puerto` | La serie apareció, pero en otro puerto PON | Corregir el puerto en la orden o mover la fibra |
| `serie-en-otra-olt` | La serie ya está autorizada en otra OLT | Si es una mudanza, usar la operación de mudanza |
| `puerto-lleno` | No quedan números de ONT libres en ese puerto | Factibilidad: otro puerto u otra caja |
| `plan-desconocido` | El plan no tiene plantilla en el gestor | Revisar el catálogo (capítulo 9) |
| `olt-inalcanzable` | El gestor no llega a la OLT después de varios intentos | Nada: el gestor sigue reintentando y avisa |

Para el formato, hay una norma que viene bien: los **detalles de problema** (*Problem Details*, [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)), un JSON con campos fijos como `type`, `title`, `status` y `detail`, al que se le pueden agregar campos propios. Así, cualquier sistema que llame a la API sabe dónde buscar el código y el mensaje, y el texto crudo de la OLT queda guardado en el registro de auditoría del gestor (capítulo 15) para quien tenga que investigar, no en la respuesta al negocio.

*Diagrama: **El mismo error, dos maneras de contarlo.** A la izquierda, lo que devolvía la primera versión: el texto de la consola de la marca B (`%Error 4012: onu not found`), distinto al de la marca A, sin pista de qué hacer. A la derecha, la respuesta de la API con detalles de problema: tipo `ont-no-aparecio`, título «La ONT no apareció en el puerto esperado», la orden `OS-77120`, la OLT y el puerto, el tiempo esperado y una sugerencia para el OSS. Abajo, adónde va cada parte: el código y el título al OSS y a la pantalla de atención; el texto crudo de la OLT, al registro de auditoría.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-4))

## Las APIs abiertas de TM Forum, como referencia

Fibra Ejemplo podría inventar desde cero el formato de sus órdenes, y para un gestor pequeño está bien. Pero el sector ya tiene un modelo común: **TM Forum**, la asociación de la industria de telecomunicaciones que publica marcos de referencia para los sistemas del negocio, mantiene un catálogo de **APIs abiertas** (*Open APIs*) con especificaciones públicas. Dos de ellas tocan este capítulo:

- **TMF641 Service Ordering** (órdenes de servicio): una orden (`serviceOrder`) con su identificador externo (`externalId`), una lista de ítems (`serviceOrderItem`), cada uno con una acción (`add`, `modify`, `delete` o `noChange`), y estados como `acknowledged`, `inProgress`, `completed`, `failed` o `partial`. Incluye un mecanismo de suscripción (`/hub`) para que el que pide reciba avisos cuando la orden cambia de estado.
- **TMF640 Activation and Configuration** (activación y configuración), más cerca de la red, pensada para pedir la activación de un servicio a un sistema que configura equipos.

El gestor del curso no implementa TMF641 completo: sería mucho para lo que necesita. Pero toma sus ideas: órdenes con un identificador externo que viene del OSS, acciones con nombres claros, estados conocidos y avisos por suscripción. Si mañana Fibra Ejemplo compra un OSS que habla TMF641, la traducción es una capa delgada y no una reescritura. Cómo el OSS arma sus órdenes, con ítems y dependencias entre ellos, está en el curso [OSS](https://aaramirez.github.io/oss/temario.html).

## La mudanza paso a paso

La operación más delicada es la mudanza. Un año después de instalarse, Carmen se muda de Las Acacias al barrio Los Pinos, que atiende la `OLT-SUR-1` de la central Sur, también de la marca A. Su ONT, `EJMP0002D214`, viaja con ella: es la misma caja. La orden del OSS, la `OS-88210`, dice: «de `OLT-NORTE-1`, `0/5/3/5`, a `OLT-SUR-1`, puerto `0/2/4`, con el número `9` reservado en la caja `NAP-PIN-06`, mismo plan».

Para el gestor, una mudanza es un alta en una OLT y una baja en otra, con una condición: **Carmen nunca debe quedar sin registro en ninguna OLT por culpa del gestor, ni con dos registros activos para siempre**. Por eso el orden es el que el curso de OSS llama «activar primero y liberar después»:

1. **Reservar** el número 9 del puerto `0/2/4` de la `OLT-SUR-1` en el inventario.
2. **Autorizar** la serie `EJMP0002D214` en `0/2/4/9` de la `OLT-SUR-1`. La OLT acepta la serie aunque la ONT todavía no esté conectada: queda esperándola.
3. **Esperar** a que la ONT aparezca en línea en la `OLT-SUR-1`, cuando la cuadrilla de la zona Sur termina la instalación. Puede tardar horas; la orden queda en «esperando la ONT».
4. **Verificar** en destino: en línea, con potencia dentro del rango y el plan `hogar-500-voz`.
5. **Dar de baja** en origen: borrar la ONT 5 del puerto `0/5/3` de la `OLT-NORTE-1`.
6. **Liberar** el número 5 de `0/5/3` en el inventario y actualizar la ubicación de la ONT.
7. **Avisar** al OSS: mudanza completada.

Entre los pasos 2 y 5, la misma serie está autorizada en **dos OLT a la vez**. En cualquier otra orden eso es un error, el caso `serie-en-otra-olt` de la tabla; en una mudanza es justo lo esperado, y el gestor lo permite **solo** para la serie y las dos OLT de esa orden. Sin esa orden, una serie que aparece en una OLT nueva mientras sigue autorizada en otra es el caso raro del [capítulo 8](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html), y no se autoriza; con ella, la reconciliación del capítulo 11 sabe que el doble registro es temporal y no lo marca como deriva. Es un buen ejemplo de por qué la API ofrece operaciones del negocio y no comandos sueltos: con un «alta» y una «baja» separadas, el gestor no podría distinguir una mudanza de una ONT duplicada.

*Diagrama: **La mudanza de Carmen.** Cuatro participantes: el OSS, el gestor, la `OLT-SUR-1` (destino) y la `OLT-NORTE-1` (origen). ① El OSS manda la mudanza `OS-88210` y ② recibe `202`. ③ El gestor reserva `0/2/4/9` y ④ autoriza la serie `EJMP0002D214` en la `OLT-SUR-1`. ⑤ Horas después, la ONT aparece en línea en destino y ⑥ el gestor verifica potencia y plan. ⑦ Recién entonces borra la ONT 5 de `0/5/3` en la `OLT-NORTE-1` y ⑧ libera el número. ⑨ Avisa al OSS. Una franja sombreada entre ④ y ⑦ marca el tiempo en que la serie está en las dos OLT. A la derecha, las fases: activar en destino, verificar, liberar en origen y avisar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-3))

¿Qué pasa si algo falla en el medio? Con tareas idempotentes y la orden guardada en el gestor, la respuesta es casi siempre «se reintenta desde donde quedó»:

- Si la conexión con la `OLT-SUR-1` se corta en el paso 2, el trabajo reintenta; la tarea lee antes de escribir y no duplica nada. El origen no se tocó: si la instalación nueva se cae, Carmen todavía tiene su registro en Las Acacias.
- Si la ONT nunca aparece en destino (paso 3), la orden falla con `ont-no-aparecio` después del plazo, y el OSS decide: reagendar la visita o cancelar la mudanza. Cancelar es compensar el paso 2 (borrar la serie de la `OLT-SUR-1`) y el 1 (liberar la reserva), como en el capítulo 10.
- Si se corta entre el paso 5 y el 6, la reconciliación del capítulo 11 lo vería como un número ocupado en el inventario que sobra; pero antes lo arregla el propio reintento, que encuentra la ONT ya borrada en origen y sigue con la liberación.

El laboratorio pone la mudanza a prueba.

> **Laboratorio interactivo: Mudanza con falla**
>
> Muda a Carmen de la `OLT-NORTE-1` a la `OLT-SUR-1` paso a paso. Corta la conexión con la OLT de destino en el paso que elijas y mira en qué estado queda: en qué OLT está registrada su ONT, qué dice el inventario y si Carmen podría navegar. Después reintenta la orden y mira cómo se recupera. Prueba también el orden inverso, liberar primero, y compara.
>
> La ONT `EJMP0002D214` viaja con Carmen: deja de tener luz en Las Acacias cuando la desconecta, y vuelve a tenerla en Los Pinos cuando la cuadrilla la instala.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-lab-2

> **Un caso real.** Un operador FTTH de la región integró su OSS con el sistema de las OLT mediante una API que respondía recién cuando el alta terminaba. Con la ONT ya conectada tardaba unos segundos y nadie lo notó. Cuando empezaron a mandar las órdenes antes de que llegara el técnico, las llamadas quedaban abiertas minutos, se cortaban por tiempo y el OSS las reenviaba: algunas ONT terminaron con dos trabajos de alta en paralelo y números distintos en cada intento. La corrección fue la de este capítulo: responder enseguida con un número de seguimiento, avisar al terminar y exigir una clave de idempotencia derivada del número de orden.

> **En la práctica.** Antes de escribir la API, conviene escribir con el equipo del OSS la tabla de operaciones, la de estados y la de errores, con un ejemplo real de cada una, como las de este capítulo. Es un documento de dos páginas que evita semanas de idas y vueltas: lo que el OSS espera de un «cambio de plan» rara vez es lo que el gestor entiende al principio, y la diferencia aparece en la tabla, no en el código.

La idea que queda: **el negocio pide resultados, no comandos: la API acepta la orden, la sigue y avisa, y repetirla nunca duplica nada.**

### Pruébate

- **¿Por qué la API responde `202` y no espera a que el alta termine?**
  Respuesta: Porque un alta puede tardar desde segundos hasta horas, si la ONT todavía no se conectó. La API acepta, guarda, encola y devuelve un número de seguimiento enseguida; el resultado llega por un aviso o se consulta después.
- **¿Qué hace el gestor si recibe dos veces la misma orden con la misma clave de idempotencia?**
  Respuesta: Devuelve la misma respuesta que la primera vez, con el mismo número de seguimiento, sin encolar otro trabajo.
- **¿Y si llega la misma clave con otro contenido?**
  Respuesta: La rechaza con un `422`: el que pide reutilizó una clave para otra orden.
- **¿En qué se complementan la clave de idempotencia y la tarea idempotente?**
  Respuesta: La clave evita que una orden repetida genere dos trabajos; la tarea idempotente evita que un trabajo repetido deje la OLT distinta.
- **¿Por qué el gestor no devuelve el texto de la consola cuando algo falla?**
  Respuesta: Porque cambia con cada marca y firmware y el negocio no sabe qué hacer con él. La API devuelve un código estable del gestor y una explicación en palabras del negocio; el texto crudo va al registro de auditoría.
- **En la mudanza de Carmen, ¿por qué se autoriza primero en la `OLT-SUR-1` y se borra después en la `OLT-NORTE-1`?**
  Respuesta: Para que, si la instalación nueva falla, Carmen no quede sin registro en ninguna OLT por culpa del gestor. La baja en origen se hace recién cuando la ONT está en línea y verificada en destino.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es OpenAPI y cómo se usa para generar la documentación y los clientes de una API?
   Pista: busca «OpenAPI Specification».
2. ¿Cómo puede el que recibe un aviso (*webhook*) comprobar que de verdad lo mandó el gestor y no un tercero?
   Pista: busca «firma HMAC de webhooks».
3. ¿Qué significa el código HTTP `429 Too Many Requests` y cómo podría usarlo el gestor para pedirle al OSS que baje el ritmo?
   Pista: busca «[RFC 6585](https://www.rfc-editor.org/rfc/rfc6585) 429 Retry-After».
4. ¿Qué es TM Forum y qué es su Open Digital Architecture (ODA)?
   Pista: busca «TM Forum Open Digital Architecture».
5. ¿Qué es un UUID y por qué muchas APIs lo usan como clave de idempotencia cuando no hay un número de orden natural?
   Pista: busca «UUID [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562)».

### Para saber más

- [Borrador del IETF: la cabecera HTTP Idempotency-Key (inglés)](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/) · norma
- [RFC 9457: Problem Details for HTTP APIs (inglés)](https://www.rfc-editor.org/rfc/rfc9457) · norma
- [TMF641 Service Ordering, especificación pública de TM Forum en GitHub (inglés)](https://github.com/tmforum-apis/TMF641_ServiceOrder) · referencia
- [Documentación de FastAPI (inglés)](https://fastapi.tiangolo.com/) · herramienta
- [El orquestador, capítulo 38 de Cómo funciona un telco](https://aaramirez.github.io/telco/38-el-orquestador.html) · lectura

---

# Con el ACS y el BNG: el alta completa entre sistemas

*Una ONT en línea todavía no es un cliente navegando. Falta que el ACS configure el equipo de la casa y que el BNG le abra la sesión. Este capítulo sigue el alta de Carmen por los tres sistemas, muestra qué dato comparte el gestor con cada uno y en qué orden, y qué pasa cuando la llave común se rompe.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html.

Martes, 10:42. Jorge conecta la ONT de la casa 214 en Las Acacias y, en el tablero del gestor, la posición `0/5/3/5` de la `OLT-NORTE-1` pasa a verde: la ONT `EJMP0002D214` está en línea, con −21,4 dBm. El gestor cerró su trabajo en once segundos. Carmen, sin embargo, mira su celular y no ve ninguna red con su nombre, y el teléfono de la casa no tiene tono.

Valentina, la líder técnica del gestor, recibe el mensaje de Jorge: «la ONT está verde y la casa no tiene nada». Tiene razón y no la tiene. El gestor hizo su parte. Lo que falta no está en la OLT: está en otros dos sistemas que todavía no se enteraron, o que se enteraron mal. Este capítulo trata de esos dos sistemas, de lo que el gestor les cuenta y de lo único que comparten todos: una llave.

## Las tres mitades del alta

Un alta de fibra deja tres cosas hechas, en tres lugares:

1. **La ONT en la OLT.** La OLT reconoce el número de serie, le da un lugar en el puerto, le arma sus canales y sus **VLAN** (*Virtual LAN*, red local virtual), las etiquetas que separan Internet, voz y gestión. Es el trabajo del gestor y de todo lo que vimos hasta aquí.
2. **El equipo en el ACS.** El **ACS** (*Auto Configuration Server*, servidor de autoconfiguración) configura lo que está dentro de la casa: el nombre y la clave del Wi-Fi, la cuenta de la línea de voz, la versión de firmware.
3. **La sesión en el BNG.** El **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) es el router que abre la sesión de cada casa, le da su dirección IP y le aplica la velocidad del plan. Antes de abrirla le pregunta a **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), el servidor que sabe qué plan tiene cada línea.

Se les dice «mitades» aunque sean tres porque ninguna alcanza sola. Una ONT en línea sin sesión tiene luz y no navega. Una sesión sin ACS navega con el Wi-Fi de fábrica y sin teléfono. Un ACS listo sin ONT en la OLT espera una llamada que nunca llega.

> **Imagínalo así.** Piensa en un huésped que llega a un hotel. La recepción activa la tarjeta de la puerta: sin eso no entra a la habitación. El servicio de habitaciones la deja como el huésped la pidió: almohadas, minibar, la cuna del bebé. La central telefónica habilita la línea de la habitación y le asigna un número de cuenta para los cargos. Son tres áreas que no se conocen entre sí, pero las tres trabajan sobre el mismo dato: el número de la habitación. Si la recepción anota la 214 y el servicio de habitaciones prepara la 241, el huésped entra a una pieza vacía.

En Fibra Ejemplo, la recepción es el gestor de OLT, el servicio de habitaciones es el ACS y la central telefónica es RADIUS con el BNG. El número de la habitación, como verás, son en realidad dos números: el de serie de la ONT y la posición de la línea.

*Diagrama: **Tres sistemas, tres mitades, una casa.** Abajo, la red: la ONT de la casa 214, la fibra hasta la `OLT-NORTE-1` y el enlace hasta `BNG-NORTE-1`. Arriba de cada equipo, el sistema que lo configura, cada uno con su color: el ACS configura la ONT por dentro (Wi-Fi y voz), el gestor configura la OLT (la ONT en el puerto `0/5/3/5`) y RADIUS le dice al BNG qué plan tiene la línea. Sobre los tres, el OSS con la orden `OS-77120`, que reparte el trabajo. Cada caja dice, abajo, la llave con que encuentra a Carmen: el número de serie en el gestor y el ACS, la identificación de la línea en RADIUS.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-1))

### Quién reparte el trabajo

Alguien tiene que repartir el trabajo. En Fibra Ejemplo lo hace el **OSS** (*Operations Support System*, sistema de soporte de operaciones), con su **orquestador**, la pieza que convierte una orden del negocio en pasos sobre cada sistema y lleva la cuenta de cuáles terminaron. Cómo se diseña esa pieza está en el curso [OSS](https://aaramirez.github.io/oss/temario.html); aquí importa una regla de diseño que Valentina defendió desde el primer día: **el gestor de OLT no configura el ACS ni RADIUS**. Recibe su parte por su API (capítulo 12, [La API del gestor](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html)), la ejecuta y avisa cuando termina.

El orden que sigue el orquestador para el alta de Carmen, la orden `OS-77120`, es este:

1. **Primero, la OLT.** El orquestador le pide el alta al gestor y espera su aviso.
2. **Después, a la vez, RADIUS y el ACS.** Con el aviso en la mano, crea la cuenta de la línea en RADIUS y la ficha del equipo en el ACS. Las dos cosas son independientes y se hacen en paralelo.
3. **Al final, la verificación.** Comprueba en los tres sistemas que todo quedó como se pidió, y recién entonces cierra la orden.

¿Por qué la OLT primero, si RADIUS y el ACS podrían prepararse antes de que Jorge llegue? Porque la OLT es la que decide un dato que RADIUS necesita: **la posición** de la ONT. Cuando la orden se creó, se sabía la casa, la caja `NAP-ACA-14` y el puerto `0/5/3`, pero no el número que la ONT iba a tener dentro de ese puerto. Ese número lo asigna el gestor al autorizar (capítulo 8, [Autodescubrimiento y autorización](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html)), y en el caso de Carmen fue el 5. Preparar RADIUS antes obliga a adivinarlo.

*Diagrama: **El alta de Carmen entre sistemas.** Siete participantes: el OSS, el gestor, la `OLT-NORTE-1`, la ONT de la casa 214, el ACS, RADIUS y `BNG-NORTE-1`; el tiempo corre hacia abajo. **La OLT primero** (① a ④): el OSS pide el alta, el gestor autoriza `EJMP0002D214` en `0/5/3` con el número 5, la ONT se registra y recibe sus VLAN, y el gestor avisa «en línea» con la posición y la potencia. **RADIUS y el ACS a la vez** (⑤ y ⑥): el OSS crea la cuenta de la línea `OLT-NORTE-1 xpon 0/5/3:5` con `PLAN-500` y la ficha del equipo con el Wi-Fi y la línea `(02) 555-0148`. **La casa se presenta** (⑦ a ⑩): la ONT llama al ACS con `0 BOOTSTRAP` y recibe su configuración; pide dirección por DHCP, la OLT le agrega la línea, el BNG pregunta a RADIUS y entrega `100.64.12.142`. **La verificación** (⑪): el OSS consulta a los tres y cierra la orden. Las flechas rosadas son de aplicación (APIs, TR-069, RADIUS, DHCP); las verdes, de la capa de enlace entre la OLT y la ONT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-2))

Recorre esa secuencia en el laboratorio. Cambia el orden de los pasos, rompe una de las llaves y mira en qué estado queda Carmen.

> **Laboratorio interactivo: El alta completa**
>
> Elige el orden de los pasos y, si quieres, una falla. Avanza paso a paso y mira, en cada sistema, qué quedó hecho y qué espera. Abajo, el estado de la casa de Carmen: sin luz, con luz y sin Internet, navegando sin su Wi-Fi o con el servicio completo. Prueba preparar RADIUS antes que la OLT cuando el gestor asigna otro número de ONT, y prueba un ACS que guardó el número de serie en la otra forma.
>
> Los tiempos son de ejemplo. El número de serie del fabricante de la ONT de la marca A se muestra como `MRCA…`.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-lab-1

## TR-069 y el ACS: qué le avisa el gestor y cuándo

El ACS habla con el equipo de la casa con **TR-069** (*Technical Report 069*, informe técnico 069), la norma del Broadband Forum para gestionar equipos a distancia. En una línea: el equipo llama al ACS, se presenta con un mensaje **Inform** que dice quién es y por qué llama, recibe las órdenes pendientes y cuelga. La primera llamada de un equipo nuevo lleva el evento `0 BOOTSTRAP`, y con ese evento el ACS le carga la configuración completa. Todo eso, mensaje por mensaje, está en [Gestión remota de equipos](https://aaramirez.github.io/gestion-remota-de-equipos/temario.html).

Para un gestor de OLT lo importante es que **el ACS no puede hacer nada hasta que la ONT lo llame, y la ONT no puede llamar hasta que la OLT la deje salir**. Para llamar necesita tres cosas que dependen del gestor:

- **Estar en línea en la OLT**, autorizada y con sus canales armados.
- **Un camino de gestión**: el servicio en la VLAN 50, la de gestión de Fibra Ejemplo, por donde la ONT pide su dirección de gestión con **DHCP** (*Dynamic Host Configuration Protocol*, protocolo de configuración dinámica de equipos) y llega al ACS. Ese servicio lo crea la plantilla del plan (capítulo 9, [Plantillas de planes](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html)), igual que los de Internet y voz.
- **La dirección del ACS.** Muchas ONT la reciben del DHCP de gestión. Otras la reciben de la propia OLT por **OMCI** (*ONT Management and Control Interface*, interfaz de gestión y control de la ONT), el canal con que la OLT configura la ONT por dentro. En ese caso, la dirección del ACS también es un dato de la plantilla que el gestor aplica.

### El aviso

Cuando termina, el gestor publica un **evento** (*event*): un mensaje corto que dice qué pasó, sin pedirle nada a nadie. El de Carmen, tal como lo emite el gestor de Fibra Ejemplo, se ve así:

```
{
  "evento": "ont.en_linea",
  "orden": "OS-77120",
  "serie": "EJMP0002D214",
  "olt": "OLT-NORTE-1",
  "posicion": "0/5/3/5",
  "linea": "OLT-NORTE-1 xpon 0/5/3:5",
  "plan": "hogar-500-voz",
  "potencia_dbm": -21.4,
  "hora": "2026-11-24T10:42:31-04:00"
}
```

Tres decisiones de diseño viven en ese mensaje:

- **Se avisa al terminar, no al empezar.** «Mandé el comando» no sirve para nada aguas abajo. El evento sale cuando el gestor leyó la ONT en estado operativo, después de escribir (capítulo 3, la regla de leer después de escribir).
- **Lleva lo que el gestor sabe y nadie más.** La posición asignada, la identificación de la línea ya armada y la potencia medida. El nombre de Carmen, su Wi-Fi o su número de teléfono no van: no son del gestor.
- **No tiene destinatario.** El gestor no sabe si lo escucha el orquestador, el ACS, el tablero de atención o los tres. Puede publicarlo en un llamado de vuelta a una dirección registrada (*webhook*), el mismo aviso al terminar del capítulo 12, o en un **bus de mensajes** (*message bus*), un buzón compartido donde cada sistema publica y cada interesado lee; Apache Kafka y RabbitMQ son ejemplos públicos.

Con ese evento, el orquestador le crea al ACS la ficha del equipo: «cuando se presente este equipo, cárgale este Wi-Fi y esta línea de voz». El ACS la guarda y espera. Unos segundos después, la ONT de Carmen consigue su dirección de gestión, llama con `0 BOOTSTRAP`, y el ACS la reconoce. Para reconocerla, sin embargo, necesita saber que el equipo que llama es el de la casa 214. Y ahí aparece el problema de la llave.

## El número de serie como llave común

Los tres sistemas tienen una ficha de la ONT de Carmen, y en cada ficha hay un número de serie. El problema es que no siempre es el mismo número, ni está escrito igual.

**El gestor** conoce el **número de serie GPON** (*GPON serial number*), el que la ONT usa para presentarse ante la OLT: `EJMP0002D214`, cuatro letras del fabricante y ocho dígitos hexadecimales del equipo. Lo usa para autorizarla y lo guarda en su inventario como identificador estable de la ONT (capítulo 7, [El modelo de datos](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html)).

**La OLT**, según la marca y la pantalla, muestra ese mismo número de dos formas: `EJMP0002D214` o `454A4D500002D214`, con las cuatro letras pasadas a hexadecimal (`E` es `45`, `J` es `4A`, `M` es `4D` y `P` es `50`). Las dos son el mismo dato; quien las compara como texto cree que son dos equipos distintos.

**El ACS** identifica al equipo con lo que trae el Inform: el **OUI** (*Organizationally Unique Identifier*, identificador único de organización) del fabricante, el modelo (*ProductClass*) y un número de serie (*SerialNumber*). Ese número de serie lo elige el fabricante: algunas ONT informan el mismo número GPON, otras su forma hexadecimal y otras un **número de serie del fabricante** (*manufacturer serial*), distinto, que solo está en la etiqueta del equipo. Las ONT de la marca A informan este último, con la forma `MRCA…` que ya viste en «Gestión remota de equipos».

**El inventario** del OSS es el único que conoce todos: cuando el equipo llegó al almacén, alguien escaneó la etiqueta con sus dos códigos de barras, y desde entonces la ficha del activo guarda el número GPON y el del fabricante juntos. Por eso el orquestador, y no el gestor, es quien le dice al ACS qué equipo esperar: el gestor solo conoce el número GPON.

*Diagrama: **La misma ONT en cuatro fichas.** Cuatro tarjetas, una por sistema, con los campos que cada uno guarda de la ONT de Carmen. El inventario del OSS tiene la orden, la casa, la caja `NAP-ACA-14` y los dos números de la etiqueta. El gestor tiene `EJMP0002D214`, la posición `0/5/3/5`, la plantilla y la potencia. El ACS tiene el OUI, el modelo y el número de serie que informa el equipo. RADIUS tiene la línea `OLT-NORTE-1 xpon 0/5/3:5`, el número de serie como identificador remoto, `PLAN-500` y la dirección. Las líneas que unen las tarjetas dicen por qué campo se encuentran: el número GPON une el inventario, el gestor y RADIUS; el número del fabricante une el inventario y el ACS; la posición del gestor se convierte en la línea de RADIUS. Un recuadro naranja marca la trampa: `EJMP0002D214` y `454A4D500002D214` son el mismo número escrito de dos formas.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-3))

### Normalizar antes de comparar

La regla que el equipo de Valentina dejó escrita es sencilla: **cada número de serie se guarda y se compara en una sola forma, la normalizada**, y la conversión se hace una vez, en el borde, cuando el dato entra al sistema. En el gestor, eso es una función de diez líneas que se usa en un solo lugar:

```
import re

def normalizar_serie(texto: str) -> str:
    """Devuelve el número GPON en la forma EJMP0002D214."""
    s = texto.strip().upper().replace("-", "").replace(":", "")
    if re.fullmatch(r"[0-9A-F]{16}", s):          # forma hexadecimal
        letras = bytes.fromhex(s[:8]).decode("ascii")
        if letras.isalpha():
            return letras + s[8:]
    if re.fullmatch(r"[A-Z]{4}[0-9A-F]{8}", s):   # forma con letras
        return s
    raise ValueError(f"número de serie GPON inválido: {texto!r}")
```

Con esa función, `454a4d50-0002d214` y `EJMP0002D214` dan lo mismo, y un número que no es GPON, como el `MRCA…`, se rechaza. En el proyecto del curso, la reconciliación (`gestor/reconciliacion.py`, capítulo 11) normaliza así la configuración de la marca A, que escribe los números en hexadecimal (`sn-auth 454A4D500002D214`), antes de compararla con el inventario.

### Práctica (en la terminal): Las dos formas del número de Carmen y su línea

Vas a pasar el número de serie de Carmen de una forma a la otra y a armar la identificación de su línea a partir de los datos del gestor, como hace el *driver*. Necesitas Python 3 (en Windows se descarga gratis de python.org; en macOS y Linux suele venir instalado). Todo corre en tu computadora y no se conecta a nada.

```
# Windows (PowerShell)
python -c "s='EJMP0002D214'; h=s[:4].encode().hex().upper()+s[4:]; print(h); print(bytes.fromhex(h[:8]).decode()+h[8:])"
python -c "olt,m,r,p,o='OLT-NORTE-1',0,5,3,5; c=f'{olt} xpon {m}/{r}/{p}:{o}'; print(c, len(c)); print('C-VLAN', 1300+o)"

# macOS y Linux
python3 -c "s='EJMP0002D214'; h=s[:4].encode().hex().upper()+s[4:]; print(h); print(bytes.fromhex(h[:8]).decode()+h[8:])"
python3 -c "olt,m,r,p,o='OLT-NORTE-1',0,5,3,5; c=f'{olt} xpon {m}/{r}/{p}:{o}'; print(c, len(c)); print('C-VLAN', 1300+o)"
```

1. Corre la primera línea y compara las dos salidas: son el mismo número en sus dos formas.
2. Cambia `EJMP` por otras cuatro letras cualquiera y mira cómo cambian los primeros ocho caracteres de la forma hexadecimal.
3. Corre la segunda línea. Después cambia `o` de `5` a `6` y mira qué le pasa a la línea y a la C-VLAN.

**Qué observar:** la forma hexadecimal tiene dieciséis caracteres y empieza con `454A4D50`, las letras `EJMP` en código ASCII; los últimos ocho son idénticos en las dos formas. La línea `OLT-NORTE-1 xpon 0/5/3:5` tiene 24 caracteres y sale entera de cinco datos del inventario del gestor: el nombre de la OLT, el marco, la ranura, el puerto y el número de ONT. Si cualquiera de ellos cambia, la línea cambia, y RADIUS ya no reconoce la cuenta.

## La identificación de línea: lo que la OLT agrega para el BNG

Para el BNG, Carmen no tiene usuario ni clave. Las Acacias entra por **IPoE** (*IP over Ethernet*, IP sobre Ethernet): la ONT pide su dirección con DHCP y el BNG la reconoce **por la línea de la que viene**. Esa línea la escribe la OLT: mientras el pedido DHCP sube, le agrega la **opción 82** (*DHCP Relay Agent Information Option*, opción de información del agente de retransmisión, de la [RFC 3046](https://www.rfc-editor.org/rfc/rfc3046)) con dos datos:

- el **identificador del circuito** (*Agent Circuit ID*): `OLT-NORTE-1 xpon 0/5/3:5`, el nombre de la OLT y la posición de la ONT;
- el **identificador remoto** (*Agent Remote ID*): `EJMP0002D214`, el número de serie.

El BNG copia esos dos datos en los atributos `Agent-Circuit-Id` y `Agent-Remote-Id` de la [RFC 4679](https://www.rfc-editor.org/rfc/rfc4679), del Broadband Forum, y le pregunta a RADIUS por el usuario `OLT-NORTE-1 xpon 0/5/3:5`. RADIUS busca la cuenta, encuentra `PLAN-500` y el BNG le da a la casa la dirección `100.64.12.142`. En las redes con **PPPoE** (*Point-to-Point Protocol over Ethernet*, protocolo punto a punto sobre Ethernet) pasa lo mismo con otro nombre: la OLT actúa como **agente intermedio** (*PPPoE Intermediate Agent*) y agrega la misma pareja de datos. Cómo trata el BNG cada sesión está en [BNG](https://aaramirez.github.io/bng/04-ipoe.html); cómo se programa el lado de RADIUS, en [Automatizar el BNG](https://aaramirez.github.io/automatizacion-del-bng/temario.html).

### Por qué esto es asunto del gestor

El formato de esa línea es **configuración de la OLT**, y eso es del gestor. Tres consecuencias:

**El gestor escribe el formato.** Cada marca tiene su comando para decir cómo se arma el identificador del circuito: con el nombre de la OLT o con su dirección IP, con `xpon` o con `gpon`, con barras o con dos puntos. El gestor lo fija en todas las OLT con la misma plantilla y lo verifica en la reconciliación (capítulo 11, [Reconciliación y deriva](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html)). Si una OLT de la marca B escribiera `OLT-NORTE-3 gpon 1/1/3:5` y RADIUS esperara `xpon`, ningún cliente de esa OLT abriría sesión.

**El gestor sabe calcularla.** Tiene el nombre de la OLT y la posición de cada ONT, así que arma la línea exacta y la manda en su evento: el orquestador no adivina el formato de cada marca.

**Todo lo que cambia la posición cambia la cuenta.** Si el gestor mueve la ONT a otro número, si la OLT cambia de nombre o si Jorge pasa la fibra de Carmen a otro puerto, la línea cambia y la cuenta de RADIUS queda apuntando a una línea vacía. Por eso, para el gestor, renombrar una OLT, mover una ONT o reemplazarla son operaciones que **emiten un evento** con la línea vieja y la nueva, para que el orquestador actualice RADIUS. La mudanza del capítulo 12 es el caso extremo: la línea de Carmen cambia de OLT, de central y de todo.

> **Un caso real.** Un operador FTTH de la región decidió ordenar los nombres de sus OLT, que se habían ido bautizando sin regla. Cambió los nombres en el gestor un jueves a la noche y todo siguió funcionando: las sesiones abiertas no se tocan. Pero las OLT empezaron a escribir el nombre nuevo en la opción 82 y, a medida que los equipos se reiniciaban o las sesiones se renovaban, RADIUS rechazaba líneas que no conocía. El viernes a mediodía había cientos de clientes con luz y sin Internet, todos de las OLT renombradas. La corrección fue doble: actualizar las cuentas en RADIUS en lote y agregar al gestor una regla nueva: ningún cambio que altere la identificación de línea se aplica sin el evento que avisa a RADIUS antes. Desde entonces, renombrar una OLT se trata como una migración, con su piloto y su vuelta atrás.

### Práctica (en el navegador): Los atributos de la línea en un diccionario de RADIUS

RADIUS no ve nombres sino números: cada atributo tiene un código, y los de un fabricante o un foro van dentro de un atributo de fabricante con su número de empresa. Vas a ver cómo están definidos los dos datos que agrega la OLT en el diccionario de FreeRADIUS, un servidor RADIUS de código abierto. Solo necesitas el navegador.

1. Abre el [diccionario RFC 4679 de FreeRADIUS](https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc4679).
2. Busca la línea `VENDOR` y anota el nombre y el número del fabricante.
3. Busca `ADSL-Agent-Circuit-Id` y `ADSL-Agent-Remote-Id` y anota sus números y su tipo.
4. Mira el bloque de arriba, `ADSL-Forum-DHCP-Vendor-Specific`, y compara sus tres campos con los tres datos con que el ACS identifica a un equipo.

**Qué observar:** los dos atributos pertenecen al fabricante `ADSL-Forum`, número 3561, el nombre antiguo del Broadband Forum, y llevan los números 1 y 2, los mismos que las subopciones de la opción 82: el BNG los copia tal cual. Son de tipo `octets`, bytes sin interpretar, porque cada OLT escribe su propio formato. Y el bloque de arriba trae el OUI, el número de serie y la clase de producto: los mismos tres campos del `DeviceId` de TR-069, que algunos equipos también mandan por DHCP para que la red los reconozca.

## Corte y reconexión: en la sesión o en la fibra

Cuando un cliente no paga, alguien tiene que suspenderle el servicio, y la pregunta para el gestor es si ese alguien es él. Casi siempre, no.

**En la sesión.** Es lo normal. El sistema de facturación decide la suspensión, el servicio de órdenes cambia la cuenta en RADIUS a un perfil de suspensión y le manda al BNG un **CoA** (*Change of Authorization*, cambio de autorización, de la [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176)): un mensaje que cambia una sesión abierta sin cerrarla. El BNG le aplica a la casa un portal de pago o una velocidad mínima. La ONT ni se entera: sigue en línea, el ACS la sigue viendo y el gestor también. Cuando paga, otro CoA y en segundos navega; así suspendieron a Marcos, el de la casa 37. El mensaje y su flujo están en [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html); el código que lo manda, con sus reintentos, en [Automatizar el BNG](https://aaramirez.github.io/automatizacion-del-bng/temario.html). Por qué cobrar así conviene más está en el capítulo 44 de [Cómo funciona un telco](https://aaramirez.github.io/telco/44-corte-y-reconexion.html).

**En la fibra.** El orquestador le pide al gestor que **deshabilite la ONT** en la OLT. La OLT le ordena a la ONT dejar de transmitir y la casa queda a oscuras: sin Internet, sin teléfono, sin televisión y sin una sola pantalla que explique por qué. Tiene sentido en pocos casos:

- **La baja definitiva**: el contrato terminó, como la baja de Carmen, la orden `OS-91802`, cuando se mude. Ahí, además, el gestor borra la ONT y libera la posición.
- **El fraude**: una conexión conseguida con engaño o un equipo que no debería estar ahí.
- **Una red cuyo BNG no acepta CoA**: sin esa pieza, la OLT es el único lugar donde se puede apagar.
- **El último escalón** de una deuda vieja, después de semanas de portal de pago sin respuesta.

### Lo que cuesta cortar en la OLT

Si el negocio decide cortar en la fibra, el gestor puede hacerlo, pero el equipo de desarrollo tiene que poner sobre la mesa lo que cuesta:

- **Tiempo.** Un CoA se aplica en un segundo y el BNG los procesa en lote. El gestor, en cambio, configura cada OLT en su propia fila, de a un trabajo por vez (capítulo 10, [Tareas idempotentes](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html)). Mil suspensiones el día de corte, repartidas en veinte OLT, son cincuenta trabajos por fila: minutos u horas, según la marca. Y la reconexión es lenta aun si todo sale bien: habilitar, esperar que la ONT se registre, que pida dirección y que abra una sesión nueva.
- **Ceguera.** La ONT deshabilitada desaparece del ACS y del monitoreo. Si el cliente paga y llama, nadie puede diagnosticar a distancia hasta que vuelva.
- **Ruido.** Para el colector (capítulo 14, [Colectar sin saturar](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html)) una ONT apagada a propósito se ve igual que una fibra cortada. El gestor tiene que marcarla como «deshabilitada por orden» en su estado deseado, para que no dispare alarmas ni la reconciliación la «arregle» habilitándola de nuevo.

*Diagrama: **Dos formas de suspender a la misma casa.** Seis participantes: el OSS, RADIUS, el BNG, el gestor, la OLT y la casa; el tiempo corre hacia abajo. Arriba, **en la sesión**: ① el OSS cambia la cuenta a `SUSPENDIDO`, ② el servicio de órdenes manda el CoA al BNG y ③ el BNG confirma con un CoA-ACK; la casa ve el portal de pago y la ONT sigue en línea. Para reconectar, otro CoA: segundos. Abajo, **en la fibra**: ④ el OSS le pide al gestor deshabilitar la ONT, ⑤ el trabajo espera su turno en la fila de esa OLT, ⑥ el gestor manda el comando y ⑦ la OLT apaga la ONT; la casa queda a oscuras y el ACS la pierde. Para reconectar: habilitar, registro, DHCP y RADIUS otra vez, minutos. A la izquierda de cada mitad, cuánto tarda cada camino y qué ve el cliente.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-4))

## Un solo servicio de órdenes, dos destinos

En el alta de Carmen la división era clara: la ONT al gestor, la cuenta a RADIUS, el equipo al ACS. En las demás órdenes, el mismo pedido del negocio a veces toca un solo sistema y a veces todos. El **servicio de órdenes** del orquestador es el que sabe, para cada tipo de orden, a qué destinos va cada parte.

Tomemos el cambio de plan de Elena, la orden `OS-80455`: de «Hogar 200» a «Hogar 500». Para el cliente es un solo botón. Para la red, dos preguntas:

- **¿Cambia algo en la OLT?** Poco, pero sí. Como viste en el capítulo 9, las plantillas `hogar-200` y `hogar-500` solo difieren en el techo de subida de Internet en la PON, de 220 a 550 Mbps, que en la marca A es otro perfil. El gestor aplica `hogar-500` en `0/5/3/1` con `aplicar_plan`. Un operador que usara el mismo techo para todos los planes no tendría nada que pedirle al gestor.
- **¿Cambia algo en la sesión?** Siempre: la cuenta de la línea `OLT-NORTE-1 xpon 0/5/3:1` pasa de `PLAN-200` a `PLAN-500`, y un CoA a `BNG-NORTE-1` le cambia la velocidad a la sesión abierta, sin cortarla. La historia de ese CoA, que no salió a la primera, la cuenta [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html).

Cuando hay dos destinos, el orden importa, y depende de la dirección del cambio. **Para subir**, primero la OLT y después la sesión: así el BNG nunca deja pasar 500 Mbps por un canal que la OLT todavía limita. **Para bajar**, al revés: primero se baja la sesión y después la OLT. En los dos casos, el cliente nunca queda con una promesa que la red de abajo no cumple.

*Diagrama: **Cada orden, a qué destinos va.** Una tabla con siete órdenes del negocio en las filas (alta, baja, cambio de plan, suspensión por falta de pago, reconexión, mudanza y reemplazo de ONT) y tres destinos en las columnas: el gestor de OLT, RADIUS con el BNG y el ACS. Cada celda dice qué hace ese sistema, o queda gris si la orden no le toca. A la izquierda de cada fila, el orden en que el orquestador llama a los destinos. Fíjate en que la suspensión y la reconexión no pasan por el gestor, y en que la mudanza y el reemplazo de ONT tocan a los tres porque cambian la llave.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-5))

Valentina lo resume así: **el gestor no decide qué órdenes le llegan, pero garantiza que las que le llegan dejan la OLT en el estado pedido y avisa cuando lo logra**. Si mañana el operador decide cortar en la fibra, cambia una regla del orquestador y el gestor no se entera.

### Errores parciales entre sistemas

Con dos destinos vuelve un problema del capítulo 10, ahora entre sistemas: **¿qué pasa si uno responde y el otro no?** Si el gestor aplicó `hogar-500` y RADIUS no contesta, Elena sigue con lo que tenía. El orquestador reintenta y, si no puede, decide entre esperar a una persona o deshacer el paso del gestor. Cada orden lleva su **clave de idempotencia** (capítulo 12), así que repetir un paso no duplica nada.

La forma general de esta idea, una transacción larga hecha de pasos con su compensación, se conoce como **saga**, y es el patrón con que los orquestadores coordinan sistemas que no comparten una base de datos.

## Diagnóstico cruzado: una sola vista

Imagina que, meses después, Carmen llama: no tiene Internet. Lucía, la agente de atención, tiene que decidir en un par de minutos si manda a Jorge, si es un problema de la cuenta o si se arregla con un cambio de canal de Wi-Fi. Cada sistema sabe una parte de la respuesta:

- **El gestor de OLT** sabe si la ONT está en línea, con qué potencia, desde cuándo, y si se cayó: por pérdida de señal, que apunta a la fibra, o con un último aviso (*dying gasp*), que apunta a la energía de la casa.
- **El BNG y RADIUS** saben si hay una sesión abierta, con qué dirección y qué plan, y si el último intento de abrirla fue rechazado y por qué. Los registros de **contabilidad** (*accounting*) de RADIUS dicen cuándo empezó y terminó cada sesión.
- **El ACS** sabe cuándo llamó el equipo por última vez, cuántos aparatos tiene conectados al Wi-Fi, en qué canal y con qué señal.

La **vista única** es una pantalla, normalmente del OSS o de la herramienta de atención, que junta los tres por la llave: el número de serie para el gestor y el ACS, la línea para RADIUS. Lo que le toca al gestor es que su parte se pueda consultar rápido, por número de serie o por posición, sin ir a la OLT en cada llamada: el último estado y la última potencia que leyó el colector, con su hora. Si el agente necesita el dato de este segundo, la API ofrece una lectura en vivo, con un límite por minuto para que una ola de llamadas no sature la OLT.

> **Laboratorio interactivo: Vista única**
>
> Llega una llamada «no tengo Internet». Elige el caso y mira lo que dice cada sistema: el gestor, el BNG con RADIUS y el ACS. Decide si el problema es la fibra, la energía de la casa, la sesión o el Wi-Fi, y mira si acertaste y por qué. Después oculta uno de los tres sistemas y fíjate qué casos ya no se pueden resolver sin mandar a un técnico.
>
> Casos de ejemplo de Las Acacias. La lectura recomendada va de abajo hacia arriba: ¿hay luz?, ¿hay sesión?, ¿llega a los aparatos?
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-lab-2

La lectura que proponen los equipos de atención con experiencia va de abajo hacia arriba, como las capas de la red:

1. **¿Hay luz?** Si el gestor dice que la ONT está fuera de línea, el problema está en la fibra o en la casa, y la potencia y el motivo de la caída dicen cuál.
2. **¿Hay sesión?** Si la ONT está en línea pero el BNG no tiene sesión, el problema está en la cuenta, en la línea o en el BNG. Un rechazo de RADIUS con la línea en la mano es la pista: si la línea que llega no es la que tiene la cuenta, alguien movió la ONT sin avisar.
3. **¿Llega a los aparatos?** Si hay luz y sesión, el problema está dentro de la casa, y el ACS es el que puede verlo y, muchas veces, arreglarlo.

El recorrido completo de una llamada así, para todas las áreas, está en el capítulo 42 de [Cómo funciona un telco](https://aaramirez.github.io/telco/42-no-tengo-internet.html).

> **En la práctica.** Antes, Lucía abría tres sistemas y copiaba el número de serie de una pantalla a otra, a veces en la otra forma. Con una sola vista, «¿tiene luz la ONT?» se responde sola y la visita se decide con datos de los tres sistemas. Al equipo del gestor le toca algo modesto: una lectura rápida por número de serie y por posición, con la hora del dato, y un evento cada vez que una ONT cambia de estado.

Volvamos al martes de Carmen. El orquestador esperaba el aviso del gestor en una dirección vieja: el evento salió, nadie lo escuchó, y RADIUS y el ACS nunca recibieron su parte. Valentina lo encontró en dos minutos, porque el evento tenía la orden y la hora. Corregida la dirección, la ONT llamó al ACS, el BNG abrió la sesión con `100.64.12.142` y Carmen vio su red. Desde entonces, el gestor reintenta la entrega de sus eventos y alarma si nadie los recibe.

La idea con que cierra el capítulo: **cada sistema configura su parte y comparten una llave: el gestor deja la ONT en línea y avisa, no hace el trabajo del ACS ni del BNG.**

### Pruébate

- **¿Cuáles son las tres mitades de un alta de fibra y qué sistema hace cada una?**
  Respuesta: La ONT en la OLT (el gestor de OLT), el equipo de la casa en el ACS (Wi-Fi, voz, firmware) y la sesión en el BNG, que pregunta a RADIUS qué plan tiene la línea.
- **¿Por qué el orquestador hace primero la OLT y después RADIUS?**
  Respuesta: Porque la OLT, al autorizar, decide la posición de la ONT dentro del puerto, y esa posición forma parte de la identificación de línea que RADIUS usa como cuenta. Preparar RADIUS antes obliga a adivinar el número.
- **`EJMP0002D214` y `454A4D500002D214`, ¿son dos ONT?**
  Respuesta: No: es el mismo número de serie GPON, en la forma con letras y en la hexadecimal (las letras `EJMP` en ASCII son `45 4A 4D 50`). Por eso se normaliza antes de comparar.
- **¿Qué lleva el evento «en línea» del gestor y qué no?**
  Respuesta: Lleva lo que el gestor sabe: la orden, el número de serie, la OLT, la posición, la línea ya armada, la plantilla, la potencia y la hora. No lleva datos que no son suyos, como el Wi-Fi o el teléfono del cliente, ni le dice al ACS qué configurar.
- **Si una OLT cambia de nombre, ¿qué les pasa a sus clientes?**
  Respuesta: Las sesiones abiertas siguen, pero la opción 82 empieza a llevar el nombre nuevo, y a medida que las sesiones se renuevan RADIUS rechaza líneas que no conoce. Por eso un cambio que altera la línea debe avisar a RADIUS antes.
- **Una suspensión por falta de pago, ¿se hace en el gestor de OLT?**
  Respuesta: Casi nunca: se hace en RADIUS y el BNG con un CoA, en segundos y sin apagar la ONT. En la OLT se corta solo en la baja definitiva, el fraude o una red sin CoA, porque deja la casa a oscuras, ciega al ACS y tarda minutos en volver.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué entidad de OMCI permite que la OLT le diga a la ONT la dirección de su ACS, y qué otros datos de TR-069 puede escribir?
   Pista: busca «ITU-T G.988 TR-069 management server managed entity».
2. ¿Qué diferencia hay entre un *webhook* y un bus de mensajes como Kafka cuando el destinatario está caído?
   Pista: busca «webhook vs message queue delivery guarantees».
3. ¿Qué es el patrón saga y en qué se diferencia de una transacción distribuida con confirmación en dos fases?
   Pista: busca «saga pattern vs two-phase commit».
4. ¿Qué es el atributo `Error-Cause` de un CoA-NAK y qué códigos define la norma?
   Pista: busca «[RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) Error-Cause values».
5. ¿Quién asigna los OUI de los fabricantes y cómo se consulta a quién pertenece uno?
   Pista: busca «IEEE Registration Authority OUI».

### Para saber más

- [RFC 4679: atributos de la línea del DSL Forum, Agent-Circuit-Id y Agent-Remote-Id (inglés)](https://www.rfc-editor.org/rfc/rfc4679) · norma
- [RFC 5176: autorización dinámica en RADIUS, CoA y desconexión (inglés)](https://www.rfc-editor.org/rfc/rfc5176) · norma
- [TR-069: CPE WAN Management Protocol (Broadband Forum, inglés)](https://www.broadband-forum.org/pdfs/tr-069-1-6-1.pdf) · norma
- [Una instalación sin tocar nada, capítulo 40 de Cómo funciona un telco](https://aaramirez.github.io/telco/40-una-instalacion-sin-tocar-nada.html) · lectura
- [Corte y reconexión, capítulo 44 de Cómo funciona un telco](https://aaramirez.github.io/telco/44-corte-y-reconexion.html) · lectura

---

# Colectar potencias, estados y alarmas sin saturar las OLT

*El tablero quiere ver todo, siempre y al día; la OLT tiene una CPU pequeña que además tiene que atender la red. Este capítulo arma el colector del gestor: qué se pregunta, cada cuánto, a cuántas OLT a la vez, qué se deja que avise la propia OLT y qué se guarda.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html.

La primera versión del colector la escribió Valentina en una tarde, y era simple: cada minuto, recorrer las veinte OLT de las centrales Norte, Centro y Sur, entrar por consola y pedir la potencia de cada ONT. En el laboratorio, contra una OLT simulada, funcionaba de maravilla. La primera noche en la red de verdad, a las dos de la mañana, Rodrigo, el ingeniero de guardia, recibió una llamada de Daniela desde el NOC: la `OLT-NORTE-3` respondía tarde a todo, Jorge no podía entrar por consola para una reparación urgente porque «se había alcanzado el máximo de sesiones», y dos ONT recién conectadas llevaban media hora sin aparecer como nuevas.

Nada de eso era culpa de la OLT: era el colector, que la interrogaba sin pausa. Este capítulo cuenta cómo se arregló: qué se pregunta y cada cuánto, cuántas preguntas a la vez, qué avisa la OLT por su cuenta, qué se guarda y cómo un número se vuelve una alarma útil. El código vive en `gestor/colector.py`, en el esqueleto del curso.

## El inspector que recorre los pisos

Un **colector** (*collector*) es la pieza del gestor que lee datos de las OLT de forma periódica: estados, potencias, contadores y alarmas. Ya apareció en el [capítulo 2](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html), como la pieza por la que «suben» los datos, en sentido contrario a la cola de trabajos, por la que «bajan» los cambios.

> **Imagínalo así.** Piensa en el inspector de un edificio de oficinas de veinte pisos. Su trabajo es saber cómo está cada piso: si hay luz, si funciona el aire, si alguien dejó una ventana abierta. No puede estar en todos los pisos a la vez, así que los recorre. Si pasa por cada piso cada cinco minutos, los ascensores se llenan de inspector y la gente que trabaja no cabe; si pasa una vez al día, se entera del incendio por el diario. El inspector sensato hace tres cosas: revisa seguido lo que cambia rápido y es grave (las alarmas de incendio) y de vez en cuando lo que cambia lento (las manchas de humedad); manda ayudantes, pero no más de dos por piso, para no estorbar; y le pide al portero de cada piso que lo llame si pasa algo urgente, en lugar de ir a preguntar cada minuto.

Esas tres ideas son el capítulo: **el calendario** (cada dato con su ritmo), **la concurrencia con límite** (muchas OLT a la vez, pocas sesiones por OLT) y **los avisos** (lo urgente lo cuenta la OLT). El resto es qué hacer con lo que llega.

## La CPU de la tarjeta de control es poca

Una OLT tiene dos mundos adentro. Uno es el de las **tarjetas de servicio** (*service boards*), las que llevan los puertos PON y mueven el tráfico de los clientes: tienen chips especializados que reenvían millones de paquetes por segundo sin pensar. El otro es la **tarjeta de control** (*control board* o *main control board*), el cerebro del equipo, con una **CPU** (*Central Processing Unit*, unidad central de procesamiento) de propósito general, parecida a la de un router doméstico bueno, no a la de un servidor. Cómo está armado el chasis está en el capítulo de [chasis y tarjetas del curso «OLT»](https://aaramirez.github.io/olt/02-chasis-y-tarjetas.html); aquí importa lo que hace esa CPU.

Esa CPU ya tiene trabajo antes de que llegue el gestor: registrar las ONT, hablar con cada una por **OMCI** (*ONT Management and Control Interface*, interfaz de gestión y control de la ONT) y procesar los protocolos de control. Cada sesión de consola, cada pedido **SNMP** (*Simple Network Management Protocol*, protocolo simple de gestión de red) y cada conversación **NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red) se suma a esa carga.

Y hay un detalle que lo empeora: **la potencia que recibe la ONT la mide la propia ONT.** Cuando el gestor la pide, la tarjeta de control se la pregunta por OMCI y espera. Leer un puerto de 64 ONT son 64 pequeñas conversaciones dentro de la OLT, mucho más caro que leer un contador que la OLT ya tiene en la mano.

Los síntomas de una OLT a la que se le pregunta de más se repiten en todas las marcas:

- **Respuestas lentas o tiempos de espera vencidos** en el gestor, que reintenta y empeora la carga.
- **Sesiones rechazadas.** Las OLT limitan cuántas sesiones de consola aceptan a la vez (en los equipos reales suele ser un número de una cifra, que figura en el manual; en este capítulo, cuatro). Si el colector ocupa todas, el técnico se queda afuera.
- **Avisos perdidos o atrasados.** El autodescubrimiento de ONT nuevas ([capítulo 8](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html)) y los *traps* compiten por la misma CPU. Es exactamente lo que vio Daniela: ONT conectadas que tardaban media hora en aparecer.

La regla que sale de aquí tiene dos partes. Primero, **la OLT tiene un presupuesto de consultas**, y el colector lo gasta en nombre de todo el gestor: la reconciliación ([capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html)), los trabajos de la cola y el técnico que entra por consola necesitan su parte. Segundo, **el presupuesto se mide, no se adivina**: el colector lee también la CPU de la tarjeta de control (casi todas las OLT la publican por SNMP) y, si pasa de un límite, baja el ritmo él solo.

## Sondeo con calendario

**Sondear** (*polling*) es preguntar periódicamente. El error de la primera versión fue sondear todo con el mismo ritmo, el más rápido. La corrección fue un **calendario de sondeo** (*polling schedule*): una tabla que dice, para cada tipo de dato, cada cuánto se pregunta y por qué puerta.

| Dato | Cada cuánto | Por qué ese ritmo | Puerta típica |
|---|---|---|---|
| Estado de cada ONT (en línea, caída, sin energía) | 1 minuto, como respaldo de los *traps* | Un cliente caído es urgente; el *trap* avisa antes, el sondeo atrapa el que se perdió | SNMP |
| Estado de puertos PON y tarjetas | 1 minuto | Una tarjeta caída son cientos de clientes | SNMP |
| CPU y memoria de la tarjeta de control | 1 minuto | Es la que dice si el colector puede seguir | SNMP |
| Potencia de cada ONT (la que recibe la ONT y la que recibe la OLT) | 15 minutos | La fibra se degrada en días, no en segundos | SNMP o consola |
| Contadores de tráfico de los puertos de subida | 5 minutos | Para ver saturación y tendencias | SNMP |
| Versión de firmware, tarjetas instaladas, perfiles | 1 vez al día | Cambia solo cuando alguien la cambia | Consola o NETCONF |
| Configuración completa | 1 vez por noche, en la reconciliación | Es la lectura más cara de todas | Consola o NETCONF |

Los números son de ejemplo, pero las proporciones son las habituales. La luz de una fibra no cambia de un minuto al otro salvo por un corte, y un corte se detecta con el estado, no con la potencia. Leer las potencias cada minuto en lugar de cada quince multiplica por quince el trabajo de la CPU sin agregar información.

*Diagrama: **Los relojes del colector en una hora.** El tiempo corre de izquierda a derecha, de las 10:00 a las 11:00. Cada fila es un tipo de dato con su ritmo: arriba, los estados y la CPU, con una marca por minuto; luego los contadores de subida cada cinco minutos; después las potencias, cuatro rondas de quince minutos, cada una dibujada como una franja que muestra cuánto dura leer toda la OLT; abajo, la configuración, que esta hora no se lee porque toca a las 03:00. La última fila son los *traps*: flechas que llegan cuando pasa algo, sin calendario. A la derecha, cuántas consultas le cuesta a la OLT cada fila en esa hora.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html#14-diagrama-1))

Tres detalles convierten la tabla en un calendario que funciona:

**Repartir, no amontonar.** Si las veinte OLT empiezan su ronda a las 10:00:00 en punto, a esa hora se abren cuarenta sesiones y a las 10:05 ninguna. Con un desfase fijo por OLT (la `OLT-NORTE-1` en el segundo 0, la `OLT-NORTE-2` en el 45, la siguiente en el 90) el trabajo es el mismo y la carga queda pareja.

**Leer por puerto, no por ONT.** En la consola de la marca A, `display ont optical-info 0/5/3 5` trae una sola ONT: un puerto son 64 idas y vueltas, cada una esperando el *prompt*. Por SNMP, un `bulkwalk` de la columna de potencias trae el puerto entero en pocos paquetes ([capítulo 4](https://aaramirez.github.io/gestores-de-olt/04-snmp.html)). Por eso la interfaz común tiene `leer_potencias(puerto)` y no `leer_potencia(ont)`.

**El dato lleva su hora.** Cuando Lucía, desde atención, mira la potencia de Carmen, el tablero le dice «−21,4 dBm, leída a las 10:15». Si hace falta un dato fresco, el botón «leer ahora» pone un pedido con prioridad en el colector, con su propio límite por usuario.

## Concurrencia con `asyncio`: muchas OLT a la vez, pocas sesiones por OLT

Leer veinte OLT una tras otra es lento por una razón que no tiene que ver con la CPU del gestor: casi todo el tiempo **se está esperando**. Se manda un comando y se espera la respuesta; se pide un `bulkwalk` y se espera el paquete. Mientras espera la `OLT-NORTE-1`, el colector podría estar preguntándole a la `OLT-CENTRO-2`.

Python resuelve esa espera con **`asyncio`**, su biblioteca de **programación asíncrona** (*asynchronous programming*): las funciones que esperan se escriben como **corrutinas** (*coroutines*), que se pausan en cada `await` y ceden el turno, y un **bucle de eventos** (*event loop*) despierta a la que ya tiene su respuesta. Con un solo hilo, el colector lleva cientos de conversaciones a la vez; `asyncssh`, Scrapli y pysnmp tienen versión asíncrona.

Pero la concurrencia sin límite es justo lo que tumbó a la `OLT-NORTE-3`: si cada puerto es una tarea y todas arrancan a la vez, una OLT de 80 puertos recibe 80 sesiones de golpe. Hacen falta dos límites distintos, y el colector los implementa con **semáforos** (*semaphores*), contadores de lugares libres: quien quiere entrar toma un lugar y, si no hay, espera en la puerta hasta que alguien salga.

- **Un semáforo por OLT**, con pocos lugares (dos, en Fibra Ejemplo), protege a cada OLT: nunca más de dos sesiones del colector a la vez, y siempre quedan otras dos para el técnico y los trabajos de la cola.
- **Un semáforo global**, con más lugares (veinte, al principio), protege al gestor: su red de gestión, sus descriptores de archivos y su base de datos.

```
import asyncio

SESIONES_POR_OLT = 2
SESIONES_TOTALES = 20

async def leer_puerto(driver, puerto, sem_olt, sem_global):
    async with sem_olt, sem_global:   # turno en su OLT, luego lugar global
        return await asyncio.wait_for(driver.leer_potencias(puerto), timeout=30)

async def ronda_de_potencias(olts):
    sem_global = asyncio.Semaphore(SESIONES_TOTALES)
    tareas = []
    for olt in olts:
        sem_olt = asyncio.Semaphore(SESIONES_POR_OLT)
        for puerto in olt.puertos:
            tareas.append(leer_puerto(olt.driver, puerto, sem_olt, sem_global))
    return await asyncio.gather(*tareas, return_exceptions=True)
```

Tres líneas hacen el trabajo. `async with sem_olt, sem_global` toma un lugar en cada semáforo antes de abrir la sesión y lo devuelve al salir, aunque haya un error. El orden importa: primero el turno en su OLT y después el lugar global, para que una tarea que espera a una OLT ocupada no retenga un lugar global que otra OLT libre podría usar. `asyncio.wait_for(..., timeout=30)` pone un tiempo máximo: una OLT que no contesta no puede dejar a una tarea esperando para siempre con un lugar tomado. Y `return_exceptions=True` hace que una OLT con problemas no cancele la ronda de las otras diecinueve: su error vuelve como un resultado más, se registra y se reintenta en la próxima ronda.

El colector del esqueleto del curso, en `gestor/colector.py`, es una versión más corta de la misma idea: tiene solo el semáforo por OLT, con `SESIONES_POR_OLT = 4` lugares por omisión (o los que pidas con `--concurrencia`), y como sus *drivers* de consola son síncronos, cada lectura corre en un hilo aparte mientras `asyncio` reparte el trabajo. El semáforo global es el paso siguiente cuando las OLT se cuentan por decenas.

*Diagrama: **Dos semáforos entre el colector y las OLT.** A la izquierda, dentro del colector, una fila de tareas por OLT (una tarea por puerto PON) y, al final de cada fila, el semáforo de esa OLT con dos lugares: dos tareas pasan y el resto espera su turno. En el medio, el semáforo global con veinte lugares, que comparten todas las OLT. A la derecha, cuatro OLT de ejemplo (`OLT-NORTE-1`, `OLT-NORTE-3`, `OLT-CENTRO-2` y `OLT-SUR-1`), cada una con sus cuatro lugares de consola: dos ocupados por el colector y dos libres para el técnico y para la cola de trabajos.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html#14-diagrama-2))

El tiempo de una ronda depende de qué límite se llena primero. Con pocas sesiones por OLT manda la OLT más grande: 2.000 ONT leídas por consola a medio segundo cada una son 1.000 segundos; con dos sesiones, más de ocho minutos. Con un límite global bajo manda la suma de todas. Y si la ronda tarda más que el intervalo, el dato del tablero envejece sin que nadie lo note. Pruébalo.

> **Laboratorio interactivo: Planificador del colector**
>
> Mueve el número de OLT, el intervalo de las potencias, las sesiones por OLT y la concurrencia total del colector, y elige si las potencias se leen por consola (ONT por ONT) o por SNMP (el puerto entero). Mira cuánto dura una ronda, qué tan viejo queda el dato del tablero y cómo sube la CPU de la tarjeta de control mientras la sondean. Busca la combinación que mantiene el dato al día con 500 OLT sin pasar del 70 % de CPU.
>
> Modelo de ejemplo: cada OLT con 80 puertos PON y unas 2.080 ONT (las de Fibra Ejemplo en promedio), una OLT que acepta 4 sesiones de consola y una CPU que ya trabaja al 30 % por su cuenta. Los tiempos por lectura son del orden de los medidos con la OLT simulada.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html#14-lab-1

### Práctica (en la terminal): Un colector con `asyncio` contra diez OLT simuladas

Vas a levantar diez OLT simuladas de la marca A en tu computadora y a leer las potencias de todas con el colector del esqueleto, cambiando cuántas sesiones abre a la vez en cada OLT. Necesitas Python 3.11 o más nuevo y el proyecto del curso descomprimido ([gestor-olt-ejemplo.zip](https://aaramirez.github.io/gestores-de-olt/gestor-olt-ejemplo.zip)), con sus dependencias instaladas como dice su `README.md`. Todo corre en `127.0.0.1` y no toca ninguna red. Abre dos terminales en la carpeta `gestor-olt-ejemplo`: en la primera corre la flota de OLT, que queda encendida; en la segunda, el colector.

En la primera terminal, la flota:

```
python -m olt_simulada.flota --cantidad 10 --ssh-desde 2301 --max-sesiones 4
```

En la segunda, con el entorno activado, la prueba de la solución, que lee los 80 puertos de la flota con 1, 4, 5 y 20 sesiones por OLT:

```
python soluciones/cap14/colector_concurrencia.py --concurrencias 1 4 5 20
```

Y lo mismo con el colector del gestor, que guarda las potencias en el inventario:

```
python -m gestor init --borrar --flota 10
python -m gestor colectar --grupo flota --olts 10 --concurrencia 1
python -m gestor colectar --grupo flota --olts 10 --concurrencia 4
python -m gestor colectar --grupo flota --olts 10 --concurrencia 5
```

1. Lanza la flota y espera el mensaje «Flota lista»: diez OLT, de la `OLT-CENTRO-1` en el puerto 2301 a la `OLT-SUR-4` en el 2310, cada una con unas 200 ONT en 8 puertos y un máximo de cuatro sesiones de consola.
2. Corre la prueba de la solución y mira, para cada concurrencia, el tiempo total, las lecturas buenas y los errores.
3. Repite con el gestor. `init --borrar --flota 10` suma las diez OLT al inventario en el grupo `flota`, y `--grupo flota` hace que el colector lea solo esas (sin él, también intenta las dos OLT del curso). Abre `gestor/colector.py` y busca el semáforo por OLT y la constante `SESIONES_POR_OLT`, que vale 4: es el límite cuando no pasas `--concurrencia`.
4. Al terminar, detén la flota con Ctrl+C en la primera terminal.

**Qué observar:** con 1 sesión por OLT, el tiempo total es el de 8 lecturas seguidas en cada OLT (unos 4 s), aunque las diez OLT se leen a la vez; con 4, baja. Con 5 o 20, más de las 4 sesiones que acepta cada OLT, aparecen los errores `too many sessions (max 4)` y la mitad de las lecturas se pierde: el colector, sin quererlo, hace lo mismo que le hizo a la `OLT-NORTE-3`. El número exacto de segundos depende de tu computadora; la forma de la curva no.

## *Traps* y telemetría por suscripción: que la OLT avise

Sondear tiene un límite: una ONT que se cae a las 10:00:05 aparece en la ronda de las 10:01, y cada pregunta cuya respuesta es «todo igual» es CPU tirada. La alternativa es que la OLT avise.

**Los *traps* de SNMP** son la forma más vieja y más común. Un ***trap*** (trampa, en el sentido de «aviso que salta») es un mensaje que la OLT manda por su cuenta, por **UDP** (*User Datagram Protocol*, protocolo de datagramas de usuario), al puerto 162 del colector, cuando pasa algo: una ONT que se cae, una que manda su último aviso por falta de energía, una nueva que aparece sin configurar, una tarjeta que falla. El [capítulo 4](https://aaramirez.github.io/gestores-de-olt/04-snmp.html) muestra cómo se reciben. Tienen dos debilidades:

- **Pueden perderse.** UDP no confirma la entrega. Por eso el sondeo de estados cada minuto **no desaparece**: queda como respaldo.
- **Llegan en avalanchas.** Un corte de troncal tira las 64 ONT de un puerto en el mismo segundo: 64 *traps* juntos. El colector los encola y los procesa en lotes.

**La telemetría por suscripción** (*subscription-based telemetry*) es la forma moderna. En lugar de que el colector pregunte, abre una vez una **suscripción** (*subscription*): «mándame la potencia de todas las ONT cada quince minutos, y el estado de cada ONT apenas cambie». La OLT queda empujando datos por esa conexión abierta. Hay dos formas estándar de pedirlo:

- **gNMI** (*gRPC Network Management Interface*, interfaz de gestión de red sobre gRPC), del proyecto **OpenConfig**. Viaja sobre **gRPC** (*gRPC Remote Procedure Calls*, un sistema de llamadas remotas creado por Google), con los datos codificados en un formato binario compacto. Su pedido `Subscribe` admite dos modos que importan aquí: `SAMPLE`, que manda el valor cada cierto intervalo, y `ON_CHANGE`, que lo manda solo cuando cambia.
- **YANG-Push**, las suscripciones de NETCONF, definidas en la **[RFC 8641](https://www.rfc-editor.org/rfc/rfc8641)** sobre la base de las notificaciones de la [RFC 5277](https://www.rfc-editor.org/rfc/rfc5277). Hace lo mismo con los modelos **YANG** (*Yet Another Next Generation*, el lenguaje que describe los datos de un equipo, visto en el [capítulo 5](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html)): suscripciones periódicas o por cambio a una rama del modelo.

*Diagrama: **Tres formas de enterarse de que la ONT de Carmen se cayó.** Tres participantes: la ONT de Carmen (`0/5/3/5`), la `OLT-NORTE-1` y el colector; el tiempo corre hacia abajo. En el sondeo (① a ③), el colector pregunta el estado cada minuto y la OLT contesta «en línea» una y otra vez; a las 10:00:05 la ONT se apaga, y el colector recién lo ve en la pregunta de las 10:01. Con el *trap* (④ y ⑤), la OLT nota la caída y avisa en un segundo, sin que nadie pregunte; el colector confirma con una lectura. Con la suscripción (⑥ a ⑧), el colector la abre una sola vez y la OLT manda muestras de potencia cada quince minutos y el cambio de estado apenas ocurre. A la derecha, cuánto tarda el aviso y cuánto trabajo de la OLT cuesta cada forma.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html#14-diagrama-3))

¿Por qué no se usa solo la suscripción? Porque **pocas OLT la ofrecen todavía**, y muchas solo para parte de sus datos. Decide la tabla de capacidades del *driver* ([capítulo 6](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html)): si el *driver* de una marca anunciara la capacidad `"suscripcion"`, el colector cambiaría el sondeo de potencias de esas OLT por una suscripción, y el resto del gestor recibiría los mismos datos por otro camino. Donde la OLT no avisa, el sondeo sigue siendo el único recurso. La telemetría de toda la red, con sus colectores dedicados y sus formatos, es tema de [«NMS»](https://aaramirez.github.io/nms/temario.html).

## Guardar las series de tiempo y no guardar de más

Cada lectura de potencia es un punto con tres datos: qué ONT, cuándo y cuánto. Una secuencia de puntos de la misma ONT es una **serie de tiempo** (*time series*), y es lo que permite ver lo que un número suelto no dice: que una ONT estaba en −21,4 dBm el mes pasado y hoy está en −24.

Fibra Ejemplo tiene unos cien mil clientes; con dos potencias por ONT (la que recibe la ONT y la que recibe la OLT), son unas 200.000 series. Cada quince minutos son 96 puntos por serie al día: **19,2 millones de puntos diarios**, unos 7.000 millones al año.

Por eso no van a las tablas del inventario del [capítulo 7](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html), sino a una **base de datos de series de tiempo** (*time series database*), hecha para escribir muchos puntos seguidos y leer rangos de tiempo: Prometheus, InfluxDB o TimescaleDB son ejemplos públicos del mercado. Comprimen muy bien, pero lo mejor es guardar solo lo que alguien va a mirar.

**Retención por escalones.** El dato crudo de cada quince minutos sirve para mirar el último mes con detalle. Para ver un año alcanza con un resumen diario de cada ONT: la potencia mínima, la media y la máxima del día. El gestor guarda el crudo 30 días y el resumen diario tres años; un trabajo nocturno calcula los resúmenes y borra lo vencido. A eso se le llama **submuestreo** (*downsampling*) y **retención** (*retention*).

**Los estados, como cambios.** El estado de cada ONT se lee cada minuto, pero guardar «en línea, en línea, en línea» 1.440 veces al día por ONT son 144 millones de filas diarias que dicen lo mismo. El colector compara cada lectura con la anterior y guarda solo **los cambios**: «a las 10:00:05 la ONT `0/5/3/5` pasó a caída; a las 10:42:10 volvió». Unos pocos miles de eventos al día en toda la red, y con ellos se reconstruye todo lo demás: cuánto estuvo caída, cuántas veces en el mes.

**Ojo con las etiquetas.** Cada combinación distinta de etiquetas es una serie. La OLT, el puerto y el número de ONT están bien; agregar el plan, que cambia, crea series nuevas cada vez. A la cantidad de series distintas se le dice **cardinalidad** (*cardinality*), y es la causa más común de una base de series lenta. La relación entre la ONT y su cliente vive en el inventario.

*Diagrama: **Lo que llega al colector y lo que se guarda.** Barras horizontales en escala logarítmica (cada marca del eje es diez veces la anterior), con cifras de un día de Fibra Ejemplo. Arriba, los estados: 144 millones de lecturas al día llegan, pero solo se guardan unos miles de cambios. Abajo, las potencias: 19,2 millones de puntos al día se guardan crudos durante 30 días; al pasar al resumen diario quedan 600.000 puntos por día (mínima, media y máxima de 200.000 series), que se guardan tres años. A la derecha, cuánto ocupa cada escalón con una compresión típica de unos 2 bytes por punto.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html#14-diagrama-4))

## Del dato a la alarma útil

Un número guardado no sirve hasta que una regla lo mira. El gestor convierte sus datos en **alarmas** (*alarms*): avisos con una severidad, un objeto afectado (la ONT `0/5/3/5`, un puerto) y un estado (activa o despejada).

Qué umbral elegir para la potencia, y para qué sirven la **persistencia** (que el valor se quede varias lecturas bajo el umbral antes de avisar) y la **histéresis** (que la alarma se despeje recién cuando el valor vuelve con holgura), está explicado a fondo en el capítulo de [vigilar la OLT del curso «OLT»](https://aaramirez.github.io/olt/11-vigilar-la-olt.html). Fibra Ejemplo usa sus números: con la ventana de −8 a −27 dBm de la ONT clase B+, advertencia a −25 dBm con dos lecturas seguidas y despeje por encima de −24. Aquí importa dónde vive eso en el gestor.

*Diagrama: **La misma ONT, dos reglas de alarma.** Una curva de potencia de 24 horas de una ONT que oscila alrededor de −25 dBm, con la línea del umbral de advertencia a −25 y la de despeje a −24. Arriba, la regla ingenua (avisa cada vez que cruza −25 y despeja cada vez que vuelve): cinco alarmas en el día, cinco avisos al NOC. Abajo, la regla con persistencia de dos lecturas e histéresis de 1 dB: una sola alarma, que se despeja cuando la potencia vuelve de verdad. A la derecha, una tercera regla, la de tendencia, que mira la pendiente de la última semana: avisa aunque la ONT todavía esté lejos del umbral.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html#14-diagrama-5))

Tres tipos de regla viven en el gestor:

- **Umbral sobre el último valor**, con persistencia e histéresis: la potencia de una ONT bajo −25 dBm, la CPU de una tarjeta de control sobre el 80 %.
- **Tendencia**, que solo es posible con la serie guardada: «perdió más de 2 dB en siete días». Encuentra la fibra que se está degradando antes de que cruce ningún umbral.
- **Comparación con las vecinas**: si todas las ONT de un puerto bajan juntas, el problema no está en ninguna casa; está antes del primer splitter, en la fibra troncal o en el armario. Una sola alarma del puerto vale más que treinta de ONT. Cómo se lee la planta para encontrar la falla es tema del curso [«GPON»](https://aaramirez.github.io/gpon/temario.html).

Queda el problema de las **alarmas que se repiten**: un corte de troncal genera un *trap* por ONT, uno del puerto y, después, las lecturas del sondeo que confirman lo mismo. El gestor **deduplica** (una alarma ya activa con la misma causa no se crea otra vez: suma un contador) y **agrupa lo evidente**: las 64 ONT cuelgan del mismo puerto, así que manda una alarma del puerto con la lista adentro.

Lo que no hace es juntarla con la del router de agregación, la del BNG o el *ticket* de atención. Esa **correlación de toda la red** es del NMS: el gestor le entrega sus alarmas ya limpias, por *trap*, Syslog o API. Las alarmas de toda la red, su correlación y la guardia están en [«NMS»](https://aaramirez.github.io/nms/temario.html).

Para ver todo junto, mira el tablero que el colector alimenta: las 512 casas de Las Acacias, con la potencia de cada ONT y su historia del último mes. Uno de los ocho puertos tiene un problema que ningún umbral ha detectado todavía.

> **Laboratorio interactivo: Tablero de potencias de Las Acacias**
>
> Cada cuadro es una casa: gris si no tiene servicio, de color según la potencia que recibe su ONT si lo tiene. Elige el año (el primero, con el 40 % de las casas conectadas, o el tercero, con el 60 %) y la vista: la potencia actual o el cambio de las últimas dos semanas. Toca una casa para ver su historia de 30 días junto a la media de su puerto. Encuentra el puerto cuya fibra se está degradando, y distingue esa casa que está baja pero estable de las que están bajando.
>
> Datos de ejemplo: una lectura diaria (la media del día) por ONT durante 30 días. Toca un cuadro del mapa o escribe el número de una casa. Rango de la ONT clase B+: −8 a −27 dBm; advertencia del gestor: −25 dBm.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html#14-lab-2

> **Un caso real.** Un operador FTTH de la región conectó su primer monitoreo a las OLT con la configuración por defecto: recorrer por SNMP todas las tablas del fabricante cada cinco minutos. Cuando los puertos se llenaron, las OLT más cargadas tardaban minutos en mostrar las ONT nuevas y los técnicos esperaban en la casa. La mayor parte de la CPU de la tarjeta de control se iba en tablas que nadie miraba. Con un calendario de solo las columnas útiles, potencias cada quince minutos, horarios repartidos y un límite de sesiones por equipo, las ONT nuevas volvieron a aparecer en segundos.

> **En la práctica.** Para el NOC y atención, lo más visible del colector es la **hora del dato**. Un tablero que muestra «−21,4 dBm» sin decir cuándo se leyó invita a decidir con un dato de hace una hora. Conviene pedir que cada valor lleve su hora, que un dato viejo se vea distinto y que haya un botón de lectura nueva con límite por usuario. Para quien planifica la red, lo más útil es la serie de cada puerto, que dice qué fibras se degradan antes de que llamen los clientes.

Con el calendario, los dos semáforos, los *traps* y la retención por escalones, la `OLT-NORTE-3` volvió a contestar en milisegundos y Jorge pudo entrar a su consola sin pedirle permiso a nadie. La idea con la que termina el capítulo es la que Valentina dejó escrita al principio de `colector.py`: **se pregunta lo justo, cada lo justo y a pocas puertas por OLT; lo urgente lo avisa la OLT.**

### Pruébate

- **¿Por qué leer las potencias de todas las ONT cada minuto es mala idea, si un corte de fibra hay que verlo rápido?**
  Respuesta: Porque la potencia cambia en días y leerla cuesta mucho a la CPU de la tarjeta de control (la OLT tiene que pedírsela a cada ONT por OMCI). Un corte se detecta con el estado de la ONT y con los *traps*, que son baratos y llegan en segundos, no con la potencia.
- **¿Para qué sirven los dos semáforos del colector?**
  Respuesta: El de cada OLT limita las sesiones abiertas contra esa OLT, para no saturar su CPU ni ocupar las sesiones que necesitan el técnico y la cola de trabajos; el global limita el total del colector, para proteger su red de gestión y sus propios recursos.
- **Una OLT tiene 2.000 ONT y leer cada una por consola cuesta medio segundo. Con dos sesiones, ¿alcanza un intervalo de cinco minutos para las potencias?**
  Respuesta: No. Son 1.000 segundos de trabajo; con dos sesiones, unos 500 segundos, más de ocho minutos. La ronda nunca terminaría a tiempo: hay que leer por puerto (por ejemplo, con SNMP), agregar sesiones si la OLT las aguanta o alargar el intervalo.
- **Si la OLT manda *traps* cuando una ONT se cae, ¿por qué se sigue sondeando el estado cada minuto?**
  Respuesta: Porque los *traps* viajan por UDP y pueden perderse sin que nadie lo note; el sondeo es el respaldo que atrapa lo que el *trap* no contó.
- **¿Por qué el estado de las ONT se guarda como cambios y no como cada lectura?**
  Respuesta: Porque casi todas las lecturas repiten lo mismo; guardar solo las transiciones reduce millones de filas diarias a unos miles de eventos y permite reconstruir igual cuánto estuvo caída cada ONT.
- **Todas las ONT de un puerto pierden 3 dB en dos semanas. ¿Dónde está el problema más probable y qué alarma conviene?**
  Respuesta: Antes del primer splitter, en la fibra o los conectores que comparten todas (troncal, ODF o armario), no en las casas. Conviene una sola alarma del puerto, de tendencia, en lugar de una por ONT.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un dBm y por qué una diferencia de 3 dB equivale a la mitad de la potencia?
   Pista: busca «decibelio referido a un milivatio» y «escala logarítmica».
2. ¿Qué es el GIL de Python y por qué no afecta a un colector escrito con `asyncio`, pero sí a uno que hace cálculos pesados?
   Pista: busca «Global Interpreter Lock I/O bound vs CPU bound».
3. ¿Qué son los Protocol Buffers y por qué gNMI los prefiere a XML o JSON para mandar telemetría?
   Pista: busca «protobuf encoding varint».
4. ¿Cómo comprime una base de datos de series de tiempo valores que cambian poco, como la potencia de una ONT?
   Pista: busca «Gorilla compression delta-of-delta XOR».
5. Si un dato cambia de verdad en minutos, ¿cada cuánto hay que leerlo para no perderse esa variación?
   Pista: busca «teorema de muestreo de Nyquist».

### Para saber más

- [Primitivas de sincronización de asyncio: Semaphore y compañía (documentación de Python, inglés)](https://docs.python.org/3/library/asyncio-sync.html) · referencia
- [Especificación de gNMI, con los modos de suscripción SAMPLE y ON_CHANGE (OpenConfig, inglés)](https://openconfig.net/docs/gnmi/gnmi-specification/) · norma
- [RFC 8641: Subscription to YANG Notifications for Datastore Updates, YANG-Push (inglés)](https://www.rfc-editor.org/rfc/rfc8641) · norma
- [Almacenamiento y retención en Prometheus (inglés)](https://prometheus.io/docs/prometheus/latest/storage/) · referencia
- [Gestión de red: vigilar, configurar y medir miles de equipos, capítulo 27 de Cómo funciona un telco](https://aaramirez.github.io/telco/27-gestion-de-red.html) · lectura

---

# Seguridad: credenciales, roles, auditoría y varios clientes

*Quien entra al gestor puede cambiar todas las OLT. Este capítulo guarda las claves en una bóveda, le da a cada persona solo lo que necesita, anota cada comando con su dueño y, cuando el gestor atiende a varios operadores, encierra a cada uno en sus datos.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/15-seguridad.html.

El lunes en que el gestor de Fibra Ejemplo iba a pasar de las pruebas a las veinte OLT de las centrales Norte, Centro y Sur, Irene, del área de seguridad, pidió media hora antes de dar el visto bueno. Abrió el repositorio y buscó una sola palabra: `clave`. La encontró en tres lugares. En `config.py`, `OLT_CLAVE = "gestor123"`. En una tabla de la base de datos, la columna `olt.clave`, con el texto a la vista. Y en el registro de un trabajador, que al fallar una conexión imprimía el usuario y la clave «para depurar».

En el laboratorio, `gestor` / `gestor123` es la credencial de la OLT simulada y no protege nada. En producción, esa misma línea de código abría las veinte OLT. Irene no preguntó si el código funcionaba; preguntó otra cosa: «Si alguien se lleva este repositorio, o una copia de la base, o los registros de un día, ¿qué puede hacer?». La respuesta de Valentina, la líder técnica, fue honesta: «Todo».

Este capítulo es la lista de lo que hicieron después: dónde viven las claves, quién puede hacer qué, cómo queda anotado cada comando, por qué camino llega el gestor a las OLT y qué cambia cuando el mismo gestor atiende a varios operadores.

## El riesgo en una frase: un gestor comprometido es una red de acceso comprometida

Un **gestor de OLT** (*OLT manager*) es el programa que pone muchas **OLT** (*Optical Line Terminal*, terminal de línea óptica, el equipo de la central que enciende la fibra de cientos de casas) detrás de una sola pantalla y una sola API. Esa es su gracia y también su peligro: concentra en un solo lugar el poder que antes estaba repartido entre técnicos, consolas y planillas.

> **Imagínalo así.** Piensa en el llavero maestro de un edificio de departamentos. Con una llave por puerta, quien roba una entra a un departamento. Con el llavero maestro, entra a todos, y además puede cambiar las cerraduras. Nadie deja de usar llaveros maestros por eso: se guardan en una caja fuerte, se anota quién los saca y cuándo, solo los lleva quien los necesita y para lo que los necesita, y si un día faltan, el registro dice quién los tuvo por última vez.

El gestor es ese llavero. Con sus credenciales, alguien puede borrar las ONT de un puerto y dejar sin servicio a 64 casas en un segundo, o repetirlo en todos los puertos de una OLT. Puede cambiarle el plan a cualquiera, autorizar una **ONT** (*Optical Network Terminal*, terminal de red óptica, el equipo de fibra en la casa) robada, o leer la configuración completa de cada OLT, con sus comunidades SNMP y sus usuarios. Si el gestor crece a las 48 OLT de toda la red, el radio de daño son unos cien mil clientes.

Para pensarlo con orden conviene separar tres preguntas que la seguridad hace siempre:

- **¿Por dónde se puede entrar?** Es la **superficie de ataque** (*attack surface*): la pantalla web, la API que usan el OSS y el BSS, el servidor donde corre el gestor, su base de datos, sus respaldos, sus registros, las bibliotecas que importa y el camino de red hasta las OLT.
- **¿Qué puede hacer quien entra?** Depende de qué credencial consiguió y de qué permisos tiene esa credencial.
- **¿Nos daríamos cuenta, y podríamos reconstruir qué pasó?** Es la auditoría.

*Diagrama: **El radio de daño de un gestor.** En el centro, el gestor de OLT con sus piezas (API, trabajadores, base de datos y registros). A la izquierda, las cinco puertas por las que alguien puede entrar: un usuario de la pantalla con su clave robada, la clave de API de un sistema vecino, el servidor o su base de datos, un respaldo o un registro olvidado y una biblioteca de terceros con una falla. A la derecha, lo que alcanza quien entra con las credenciales del gestor: las OLT de las centrales Norte, Centro y Sur y, detrás de ellas, cada ONT de cada casa. Abajo, con borde rojo, las tres defensas de este capítulo: los roles y el segundo factor limitan lo que hace cada usuario, la bóveda hace que las claves de las OLT no estén en el servidor ni en sus copias, y la auditoría deja escrito qué hizo quien haya entrado.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-1))

La seguridad de un gestor no se arregla con una sola medida. Se arma en capas, y cada una supone que la anterior puede fallar: aunque roben la clave de un usuario, ese usuario no puede borrar; aunque alguien borre, queda escrito quién fue; aunque alguien entre al servidor, las claves de las OLT no están ahí.

## Credenciales de las OLT en una bóveda, nunca en el código ni en la base de datos

Un gestor maneja muchos **secretos** (*secrets*), los datos que dan acceso a algo: el usuario y la clave SSH de cada OLT, sus claves privadas si la OLT acepta llaves, los usuarios de **SNMPv3** (*Simple Network Management Protocol version 3*, la versión con usuarios y cifrado del protocolo de lectura de los capítulos 4 y 14) o las comunidades de las versiones viejas, la clave de la base de datos, las claves de API de los sistemas que le hablan y los certificados de sus conexiones cifradas.

Los tres lugares donde Irene encontró `gestor123` son los tres errores clásicos:

- **En el código.** Todo el que puede leer el repositorio, y toda copia que se haga de él, tiene la clave. Y la historia de Git la recuerda aunque se borre la línea mañana.
- **En la base de datos, en texto plano.** Quien consigue una copia de la base, o una consulta de solo lectura mal protegida, se lleva las claves de todas las OLT junto con el inventario.
- **En los registros.** Los registros se copian a otros sistemas, se mandan por correo cuando hay un problema y se guardan meses. Un secreto en un registro está en todas partes.

La solución es una **bóveda de secretos** (*secrets vault*): un servicio aparte cuyo único trabajo es guardar secretos cifrados y entregarlos, uno a uno, a quien demuestre que tiene derecho a pedirlos. Son ejemplos públicos del mercado HashiCorp Vault y su derivado abierto OpenBao, y los gestores de secretos de cada nube (AWS Secrets Manager, Azure Key Vault, Google Secret Manager). Todos ofrecen lo mismo en lo esencial:

1. **Los secretos se guardan cifrados** y separados de los datos del gestor. Una copia de la base del gestor no trae ninguna clave.
2. **Cada programa se identifica** ante la bóveda con su propia identidad (un certificado, un rol de la nube o un token de corta vida) y recibe solo los secretos de su **ruta** (*path*). El colector lee `olt/lectura/*`; el trabajador, `olt/escritura/*`.
3. **El secreto se entrega con un arriendo** (*lease*): vale por un tiempo y después hay que volver a pedirlo. Si un trabajador queda comprometido, el daño dura lo que dura su arriendo.
4. **Cada entrega queda anotada**: qué identidad pidió qué secreto y cuándo.
5. **Rotar es fácil**: se cambia la clave en un solo lugar y todos los programas la reciben en su próximo pedido.

*Diagrama: **Un comando con credencial prestada y auditado.** Cuatro participantes: el trabajador del gestor, la bóveda, la OLT `OLT-NORTE-1` y el registro de auditoría; el tiempo corre hacia abajo. ① El trabajador toma de la cola el trabajo de una orden y se presenta ante la bóveda con su identidad. ② La bóveda revisa que esa identidad puede leer la ruta de escritura de esa OLT y ③ le entrega usuario y clave con un arriendo de quince minutos. ④ El trabajador abre la sesión SSH y ⑤ envía el comando; ⑥ la OLT responde. ⑦ El trabajador escribe en el registro quién pidió, por qué orden, el comando enviado (sin la clave) y la respuesta. ⑧ Al vencer el arriendo, el trabajador tiene que volver a pedir la credencial, y la bóveda vuelve a revisar si puede. A la derecha, las tres fases: obtener la credencial, usarla y dejar constancia.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-2))

### Rotar sin dolor y separar lectura de escritura

Una bóveda vale poco si la clave de la OLT es la misma desde hace cuatro años. **Rotar** (*rotate*) es cambiarla cada cierto tiempo y cada vez que alguien que la conocía se va del equipo. El gestor puede hacerlo él mismo con un trabajo programado: entra a la OLT con la clave vigente, crea la nueva, comprueba que funciona con una segunda conexión, la guarda en la bóveda y recién entonces borra la vieja. Es la misma lógica de pasos verificables y vuelta atrás del [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html): si la comprobación falla, la clave vieja sigue en su lugar y nada se rompe.

La segunda idea es tener **dos cuentas por OLT**: una de solo lectura para el colector y para las pantallas de diagnóstico, y otra que puede configurar, solo para los trabajadores. Casi todas las OLT permiten usuarios con distintos niveles de privilegio (cómo se configuran está en el capítulo de [seguridad del acceso de «OLT»](https://aaramirez.github.io/olt/10-seguridad-del-acceso.html)). Así, si alguien abusa del colector, que corre todo el día y habla con todas las OLT, solo puede mirar.

Dos detalles que se olvidan. La configuración que el gestor lee para reconciliar (capítulo 11) trae los usuarios de la OLT, sus claves cifradas y las comunidades SNMP: esas copias son tan sensibles como los secretos y se guardan con el mismo cuidado. Y los comandos que llevan un dato secreto, como la clave de una cuenta de voz que se le carga a una ONT, se anotan en el registro con ese dato tachado (`****`).

### Práctica (en la terminal): Guarda la clave de la OLT simulada fuera del código

Vas a guardar la credencial de laboratorio de la OLT simulada (`gestor123`) en el almacén de claves de tu sistema operativo con **keyring**, una biblioteca libre de Python, y leerla desde un programa sin escribirla en ningún archivo. Necesitas Python 3.11 o más nuevo. Todo queda en tu computadora y al final lo borras. El comando `keyring set` te pide la clave sin mostrarla: escribe `gestor123` y Enter.

```
# Windows (PowerShell)
python -m pip install keyring
python -m keyring set gestor-olt OLT-NORTE-1
python -c "import keyring; c = keyring.get_password('gestor-olt', 'OLT-NORTE-1'); print('largo', len(c), 'termina en', c[-2:])"
cmdkey /list:gestor-olt
python -m keyring del gestor-olt OLT-NORTE-1

# macOS
python3 -m pip install keyring
python3 -m keyring set gestor-olt OLT-NORTE-1
python3 -c "import keyring; c = keyring.get_password('gestor-olt', 'OLT-NORTE-1'); print('largo', len(c), 'termina en', c[-2:])"
security find-generic-password -s gestor-olt
python3 -m keyring del gestor-olt OLT-NORTE-1

# Linux
python3 -m pip install keyring
python3 -m keyring set gestor-olt OLT-NORTE-1
python3 -c "import keyring; c = keyring.get_password('gestor-olt', 'OLT-NORTE-1'); print('largo', len(c), 'termina en', c[-2:])"
python3 -m keyring del gestor-olt OLT-NORTE-1
```

1. Después del `set`, corre la lectura: el programa obtiene la clave sin que aparezca en tu código ni en tu terminal, y solo muestra su largo y sus dos últimos caracteres, que es lo más que debería mostrar un registro.
2. Mira dónde quedó: en Windows, el Administrador de credenciales (`cmdkey` la lista sin mostrar la clave); en macOS, el llavero (*Keychain*); en Linux, el servicio de secretos del escritorio (en un servidor sin escritorio, keyring no tiene dónde guardarla y avisa con un error).
3. Si tienes el código del curso (`gestor-olt-ejemplo`), busca de dónde sale la clave con que se conecta el *driver*: `gestor/drivers/marca_a.py` le pasa `self.clave` a la consola, y esa clave llega del constructor de `Driver`, en `gestor/drivers/base.py`, con el valor por omisión `gestor123`. Piensa cómo cambiarías esa línea para que la pida con `keyring.get_password` o a una bóveda. Mira también `gestor/drivers/consola.py`: acepta cualquier clave de equipo (`paramiko.AutoAddPolicy()`), algo que solo se admite con la OLT simulada, cuya clave cambia en cada arranque; con una OLT real, la clave del equipo se verifica contra una lista conocida.
4. Borra la credencial con el último comando.

**Qué observar:** que el programa usa la clave sin que esté escrita en ningún archivo que puedas subir a un repositorio, y que el almacén del sistema la guarda cifrada con tu sesión de usuario. Un servidor de producción no usa el llavero de una persona sino una bóveda con identidades por programa, arriendos y registro de cada entrega, pero la regla es la misma: el código sabe **dónde** pedir la clave, nunca **cuál** es.

## Roles y permisos: quién ve, quién autoriza, quién cambia planes y quién borra

La segunda capa responde a «¿qué puede hacer quien entra?». La respuesta clásica es el **control de acceso basado en roles**, **RBAC** (*Role-Based Access Control*): los permisos no se le dan a cada persona sino a un **rol** (*role*), y cada persona recibe uno o más roles. Cuando Lucía entra a atención, recibe el rol de atención y con él todo lo que necesita; cuando cambia de área, se le cambia el rol y no hay que revisar permiso por permiso.

La regla que ordena todo es el **principio de mínimo privilegio** (*principle of least privilege*): cada rol tiene lo justo para su trabajo y nada más. En un gestor de OLT, los permisos se piensan por lo que puede romper cada acción:

| Permiso | Qué permite | Qué puede romper |
|---|---|---|
| Ver | Inventario, estado y alarmas | Nada en la red; sí puede exponer datos de clientes |
| Diagnosticar | Leer potencias y la tabla de ONT de un puerto en vivo | Carga sobre la OLT si se abusa (capítulo 14) |
| Autorizar ONT | Dar de alta una ONT descubierta con su orden | Una ONT ajena dentro de la red |
| Cambiar plan | Aplicar otra plantilla a una ONT | Servicios mal configurados, a una casa por vez |
| Borrar ONT | Quitar una ONT de la OLT | Una casa sin servicio, o 64 si se borra un puerto |
| Cambiar plantillas | Editar un plan que usan miles de clientes | Miles de casas a la vez (capítulo 9) |
| Administrar | Usuarios, roles y conexiones a las OLT | Todo lo anterior |

Con esa tabla, el equipo de Fibra Ejemplo armó cinco perfiles. **Atención** (Lucía) ve y diagnostica: con eso resuelve casi todas las llamadas. **NOC** (Daniela y Rodrigo) ve, diagnostica y, en una emergencia, puede borrar o volver a autorizar una ONT. El **técnico de campo** (Jorge) autoriza la ONT de la casa que está instalando, desde la aplicación de su teléfono. **Desarrollo** (Tomás) hace de todo en el ambiente de pruebas y en producción solo puede ver. Y la **integración con el OSS**, que no es una persona sino un sistema, autoriza, cambia planes y borra, pero solo a través de la API y siempre con una orden.

Tres refinamientos hacen que los roles sirvan de verdad:

- **El alcance** (*scope*). Un permiso no es «borrar», sino «borrar en estas OLT». Jorge puede autorizar en las OLT de la central donde trabaja hoy; la integración del OSS, en todas.
- **Las cuentas de servicio** (*service accounts*). Cada sistema que le habla al gestor tiene su propia cuenta, con su propia clave de API, en lugar de compartir la de una persona. Así el registro distingue a Daniela del OSS.
- **El segundo factor y las aprobaciones.** Para entrar a la pantalla, **MFA** (*Multi-Factor Authentication*, autenticación de varios factores): la clave y algo más, como un código del teléfono. Y para lo que tiene un radio de daño grande, como cambiar una plantilla de miles de clientes o borrar un puerto entero, el **principio de cuatro ojos** (*four-eyes principle*): una persona lo pide y otra lo aprueba.

En el código, la regla es una sola: **el permiso se revisa en el servidor, en cada pedido**. Ocultar el botón «Borrar» en la pantalla es comodidad, no seguridad: cualquiera puede llamar a la API directo. En el esqueleto del curso, cada ruta de FastAPI de `gestor/api.py` debería pasar por una dependencia que lea el usuario del pedido, busque sus roles y responda `403 Forbidden` (prohibido) si no alcanzan, antes de poner nada en la cola.

> **Laboratorio interactivo: Matriz de roles**
>
> Marca o desmarca los permisos de cada uno de los cinco perfiles, o empieza con un preajuste. Abajo, nueve situaciones reales del día: mira cuáles quedan permitidas y cuáles bloqueadas, cuál es el peor daño que puede hacer una clave robada de cada perfil y qué tareas necesarias dejaste sin dueño.
>
> Situaciones del día: en verde, las que salen como deberían; en rojo, una tarea necesaria bloqueada o un abuso permitido.
>
> Peor daño posible si alguien roba la clave de cada perfil:
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-lab-1

## Auditoría de cada comando: quién pidió qué, qué se envió y qué respondió la OLT

La tercera capa es la memoria. Un **registro de auditoría** (*audit log*) es la lista ordenada de todo lo que el gestor hizo y de quién se lo pidió. No es lo mismo que el registro de depuración que miran los desarrolladores: aquel se escribe para encontrar errores y se puede borrar; este se escribe para responder preguntas de personas, a veces meses después, y nadie lo puede cambiar.

Cada entrada de un buen registro contesta seis preguntas:

1. **Quién**: la persona o la cuenta de servicio, nunca «admin» ni un usuario compartido.
2. **En nombre de qué**: la orden de servicio (`OS-…`), el ticket o la pantalla desde donde se pidió.
3. **Qué intención**: la acción del gestor, en su idioma («borrar ONT 0/5/6/12»).
4. **Qué se envió**: los comandos exactos que el *driver* mandó a la OLT, con los secretos tachados.
5. **Qué respondió**: la respuesta de la OLT y el resultado («éxito», «rechazado», «sin respuesta»).
6. **Desde dónde y cuándo**: la dirección IP, la sesión y la hora, con los relojes sincronizados por **NTP** (*Network Time Protocol*, protocolo de tiempo de red) y en una sola zona horaria, o en UTC.

Una entrada del registro del gestor de Fibra Ejemplo, en el formato de una línea por evento que usan muchos sistemas, se ve así:

```
{"hora": "2026-11-18T02:59:41Z", "quien": "api:oss", "orden": "OS-81307",
 "accion": "borrar", "olt": "OLT-NORTE-1", "posicion": "0/5/6/12",
 "comandos": ["config", "ont delete 0/5/6 12"], "respuesta": "success",
 "origen": "10.10.3.5", "trabajo": "t-55190", "previo": "9f2c…e1a0"}
```

El último campo es el truco para que nadie pueda cambiar el registro sin que se note. Cada entrada guarda la huella, un **hash** (resumen criptográfico), de la entrada anterior: si alguien borra o edita una línea del medio, las huellas que siguen dejan de coincidir. Además, el registro se guarda en un lugar donde solo se puede agregar (*append-only*), fuera del servidor del gestor, y se copia a la plataforma de seguridad del operador.

### Lo que pasa por fuera del gestor

El registro del gestor solo ve lo que pasa por el gestor. Si un técnico entra a la consola de la OLT con su propio usuario, el gestor no se entera; lo descubre después como **deriva** (*drift*), en la reconciliación del [capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html), sin saber quién fue. Por eso la auditoría se completa en la propia OLT: que cada persona entre con su usuario, que la OLT pregunte a un servidor central de autenticación como **TACACS+** (*Terminal Access Controller Access-Control System Plus*, sistema de control de acceso para terminales, de la [RFC 8907](https://www.rfc-editor.org/rfc/rfc8907), a fondo en [«RADIUS y AAA»](https://aaramirez.github.io/radius-y-aaa/temario.html)), que ese servidor anote cada comando, y que la OLT mande sus eventos por **syslog** (el diario de eventos de cada equipo). Con los dos registros, el del gestor y el de la OLT, cada cambio tiene dueño.

Ahora ponlo a prueba con un caso del NOC.

> **Laboratorio interactivo: Auditoría: la ONT de las tres de la mañana**
>
> La ONT de la casa 409 (`0/5/6/12` de la `OLT-NORTE-1`) dejó de funcionar a las 3:00. Filtra el registro de la noche por OLT, por posición, por tipo de acción o por hora, y haz clic en la entrada que crees que la apagó. Después activa «solo el registro de la OLT» y mira cuánto se puede averiguar sin el registro del gestor.
>
> El registro junta el del gestor con lo que la OLT manda por syslog. Borde rojo: escribe en la OLT. Borde azul: un evento del colector. Haz clic en la entrada que crees que apagó la ONT de la casa 409.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-lab-2

> **Un caso real.** Un operador FTTH de la región descubrió una mañana que una OLT completa tenía los perfiles de velocidad cambiados. Nadie lo había pedido. El gestor no mostraba nada, porque el cambio no había pasado por él. La OLT sí lo tenía en su registro, pero el usuario que lo había hecho era `admin`, la cuenta que compartían el área de red, dos contratistas y un script viejo. Tardaron dos días en reconstruir lo que pasó, a fuerza de cruzar horarios de conexión a la VPN. Después de eso, el operador eliminó las cuentas compartidas de todas las OLT, pasó la autenticación de las personas a un servidor central con registro de comandos y dejó al gestor como única cuenta de servicio autorizada a configurar.

## Llegar a las OLT: redes de gestión, túneles y agentes dentro de la red del operador

Hasta aquí se protegió quién usa el gestor. Falta el camino entre el gestor y las OLT. Una OLT no debería poder recibir conexiones de configuración desde cualquier lugar: solo desde las direcciones del gestor y de unas pocas máquinas autorizadas.

La base es la **red de gestión** (*management network*): una red separada de la de los clientes, por donde viajan solo las conexiones de administración. En Fibra Ejemplo es `10.10.0.0/16`. Cada OLT tiene su dirección de gestión en esa red, y un **cortafuegos** (*firewall*) en la entrada solo deja pasar, hacia esas direcciones, lo que viene de las máquinas del gestor y a los puertos que hacen falta: SSH (22), NETCONF (830), SNMP (161 y, de vuelta, los *traps* al 162). Ninguna OLT es alcanzable desde Internet ni desde la red de los clientes. (La OLT simulada del curso usa puertos altos como 2201 u 8301 solo para no pedir permisos en tu computadora.)

Con esa base, hay tres formas de que el gestor llegue a las OLT, según dónde viva:

- **Directo por la red de gestión.** Si el gestor corre en el centro de datos del operador, se conecta a la red de gestión como cualquier otro sistema de administración. Es lo más simple.
- **Por un túnel.** Si el gestor corre en otro sitio, por ejemplo en una nube, se une a la red de gestión con una **VPN** (*Virtual Private Network*, red privada virtual), un túnel cifrado entre los dos lugares. Funciona, pero abre una puerta permanente entre la nube y la red de las OLT, y hay que vigilar quién más puede usarla.
- **Con un agente dentro de la red.** Un programa pequeño, el **agente** (*agent*), corre en una máquina dentro de la red de gestión del operador. El agente **llama hacia afuera** al gestor, con una conexión cifrada en la que los dos se identifican con certificados, recibe por ella los trabajos y los ejecuta contra las OLT locales. No hay que abrir ningún puerto de entrada en la red del operador: es la misma idea del equipo que llama primero en TR-069. Así trabajan muchos gestores que se ofrecen como servicio en la nube.

Para las personas que necesitan entrar a mano a una OLT, el camino recomendado es un **bastión** (*bastion host* o *jump host*): una sola máquina de entrada, con MFA, desde la que se salta a las OLT y que graba cada sesión. Nadie entra a la red de gestión desde su computadora.

*Diagrama: **Tres caminos hasta las OLT.** Tres franjas. Arriba, el gestor en el centro de datos de Fibra Ejemplo: pasa por el cortafuegos de la red de gestión `10.10.0.0/16` y llega a las OLT de la central Norte por SSH, NETCONF y SNMP. En el medio, el gestor en una nube: un túnel VPN cruza Internet y entra a la misma red de gestión. Abajo, el gestor en la nube con un agente: el agente vive dentro de la red de gestión, abre una conexión cifrada hacia afuera (la flecha sale de la red del operador) y por ella recibe los trabajos; el cortafuegos no tiene ningún puerto abierto hacia adentro. A la derecha de cada franja, qué hay que abrir en la red del operador y qué pasa si se roba la credencial de ese camino. En las tres, las personas entran por el bastión, con MFA y sesión grabada.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-3))

Cuál conviene depende de dónde viva el gestor y de quién lo opere. Lo que no cambia es que la credencial del camino (la del túnel o el certificado del agente) es otro secreto de la bóveda, con su rotación y su registro, y que el agente solo debería aceptar trabajos para las OLT de su propia red.

## Multi-cliente: cuando el gestor es un servicio en la nube para muchos operadores

Hasta aquí el gestor era de Fibra Ejemplo y para Fibra Ejemplo. Pero muchos gestores del mercado, SmartOLT entre los ejemplos públicos, se venden como servicio: una sola instalación en la nube atiende a cientos de operadores pequeños, cada uno con sus OLT. Esa forma se llama **multi-cliente** (*multi-tenant*), y a cada operador se le dice **inquilino** (*tenant*).

Al lector de este curso le interesa por dos razones: porque puede tocarle evaluar uno de esos servicios, y porque un operador grande a veces termina ofreciendo su gestor a otros, por ejemplo a operadores más chicos que alquilan su red. En los dos casos aparece un riesgo nuevo: que un operador vea, o peor, cambie, los datos o las OLT de otro. Imagina dos inquilinos inventados, «Red Río Claro» y «Cable Montaña», en el mismo gestor que Fibra Ejemplo. Si un agente de atención de Río Claro busca una ONT por número de serie y la consulta no filtra por inquilino, puede ver la potencia, el plan y la dirección de una casa de Las Acacias.

El error casi nunca es grande ni visible. Es una consulta a la base de datos a la que le falta un `WHERE operador_id = …`, o una ruta de la API como `GET /api/onts/8812` que devuelve la ONT 8812 sin comprobar que es del inquilino del usuario. **OWASP**, el proyecto abierto de seguridad de aplicaciones web, pone esta falla, el **control de acceso roto** (*broken access control*), en el primer lugar de su lista de los diez riesgos más comunes.

Hay tres formas de separar los datos, de más aislada a más compartida:

- **Una base de datos por inquilino.** El aislamiento más fuerte y el más caro de operar: cientos de bases que actualizar y respaldar.
- **Un esquema por inquilino** dentro de la misma base. Un término medio.
- **Tablas compartidas con una columna de inquilino** en cada fila. Lo más barato y lo más común, y lo que más depende de que nadie olvide el filtro.

*Diagrama: **Tres formas de separar a los inquilinos.** Tres columnas: una base de datos por inquilino, un esquema por inquilino y tablas compartidas con la columna `operador_id`. En cada una, cómo se ven las ONT de Fibra Ejemplo, Red Río Claro y Cable Montaña. Debajo, cuatro filas de comparación: qué tan aislados quedan, cuánto cuesta operar cien inquilinos, qué pasa si un programador olvida el filtro en una consulta y cuál es la defensa que falta en cada caso. En la tercera columna, la seguridad por fila de la base aparece como la red que atrapa el filtro olvidado.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-4))

Con tablas compartidas, la defensa no puede depender de que cada programador se acuerde del filtro en cada consulta. Se ponen varias redes, una debajo de otra:

1. **El filtro en una sola capa.** Toda lectura de la base pasa por una capa de acceso a datos que agrega el inquilino de la sesión, y nadie escribe consultas sueltas.
2. **La seguridad por fila en la base.** Bases como PostgreSQL ofrecen **RLS** (*Row-Level Security*, seguridad a nivel de fila): una política dice que cada sesión solo ve las filas de su `operador_id`, aunque la consulta lo olvide.
3. **Comprobar la pertenencia en cada objeto.** Antes de devolver la ONT 8812 o de encolar un trabajo sobre ella, la API comprueba que esa ONT es del inquilino del usuario; si no, responde `404` (no encontrada), para no confirmar siquiera que existe.
4. **Secretos y trabajadores separados.** Las claves de las OLT de cada inquilino viven en su propia ruta de la bóveda (`inquilinos/rio-claro/olt/…`), y un trabajador que atiende a Río Claro no puede pedir las de Cable Montaña.
5. **Pruebas que intentan cruzar.** La batería de pruebas incluye casos que, con un usuario de un inquilino, piden datos de otro y esperan un rechazo.

> **Laboratorio interactivo: Fuga entre clientes**
>
> Eres un agente de atención de Red Río Claro en un gestor que atiende a tres operadores. Elige una consulta y quita o pon cada defensa: el filtro de inquilino en la consulta, la seguridad por fila de la base y la comprobación de pertenencia en la API. Mira qué filas aparecen y cuáles son de otro operador.
>
> Red Río Claro y Cable Montaña son operadores inventados que comparten el gestor con Fibra Ejemplo. Prueba quitar el filtro de la consulta: es el olvido más común.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-lab-3

> **En la práctica.** Si tu operador evalúa un gestor que se ofrece como servicio, estas preguntas separan a un proveedor serio de uno que no pensó en el tema: ¿dónde y cómo se guardan las claves de nuestras OLT, y quién de su equipo puede verlas? ¿Cómo llega el servicio a nuestras OLT: hay que abrirle puertos o usa un agente que llama hacia afuera? ¿Cómo separan nuestros datos de los de otros clientes, y cómo lo prueban? ¿Podemos descargar el registro de auditoría con cada comando enviado a nuestras OLT? ¿Qué pasa con nuestros datos y nuestras claves si dejamos el servicio? Las respuestas valen tanto como el precio por ONT del [capítulo 1](https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html).

## La seguridad de la OLT misma y la de las aplicaciones en general

Este capítulo cubrió lo que es propio de un gestor de OLT. Dos temas vecinos tienen su propio dueño en la biblioteca y aquí solo se nombran.

**La seguridad de la OLT misma**: sus usuarios y niveles de privilegio, SSH en lugar de Telnet, listas de acceso a su plano de gestión, el aislamiento entre los clientes de un mismo puerto y la identificación de cada línea están en el capítulo de [seguridad del acceso de «OLT»](https://aaramirez.github.io/olt/10-seguridad-del-acceso.html). Un gestor bien protegido sirve de poco si la OLT acepta Telnet desde cualquier dirección con la clave de fábrica.

**La seguridad de las aplicaciones en general**: autenticación y sesiones, inyección de SQL, cifrado, dependencias con fallas conocidas y respuesta a incidentes, están en [«Seguridad informática»](https://aaramirez.github.io/seguridad-informatica/temario.html). El gestor es una aplicación web con una API y una base de datos, y todo eso le aplica. Y la visión de conjunto de la seguridad en un operador, de la planta física a la regulación, está en el capítulo 32 de [Cómo funciona un telco](https://aaramirez.github.io/telco/32-seguridad-en-un-telco.html).

Volvamos al lunes de Irene. El gestor salió a producción tres semanas después de lo previsto, con tres cambios: las claves de las veinte OLT en una bóveda, con una cuenta de lectura y otra de escritura por OLT; cinco roles con MFA y la API revisando permisos en cada pedido; y un registro de auditoría encadenado, guardado fuera del servidor, que la primera semana ya sirvió para responder una pregunta del NOC en dos minutos. Valentina lo resumió en la reunión de cierre: el gestor no se volvió más lento ni más difícil de usar; se volvió más difícil de usar mal.

La idea con la que termina este capítulo es la del llavero maestro: **ninguna credencial a la vista, cada acción con un dueño y un registro, y cada cliente encerrado en sus datos.**

### Pruébate

- **¿Por qué un secreto en un registro de depuración es tan grave como uno en el código?**
  Respuesta: Porque los registros se copian a otros sistemas, se adjuntan a tickets y correos y se guardan por meses; el secreto termina en muchos lugares que nadie controla.
- **¿Qué ganas al darle al colector una cuenta de solo lectura en cada OLT, distinta de la de los trabajadores?**
  Respuesta: Que si alguien abusa del colector, que habla con todas las OLT todo el día, solo puede mirar: no puede borrar ni cambiar nada.
- **El botón «Borrar» no aparece en la pantalla de atención. ¿Eso basta para que atención no pueda borrar?**
  Respuesta: No. Cualquiera puede llamar a la API directo; el permiso tiene que revisarse en el servidor, en cada pedido, y responder 403 si no alcanza.
- **¿Qué seis preguntas responde una entrada de auditoría completa?**
  Respuesta: Quién, en nombre de qué orden o ticket, qué intención, qué comandos se enviaron, qué respondió la OLT, y desde dónde y cuándo.
- **¿Por qué un agente dentro de la red del operador evita abrir puertos de entrada?**
  Respuesta: Porque es el agente el que llama hacia afuera al gestor y recibe los trabajos por esa conexión; el cortafuegos solo deja salir, como el equipo que llama primero en TR-069.
- **En un gestor multi-cliente con tablas compartidas, un programador olvidó el filtro de inquilino en una consulta. ¿Qué defensa evita la fuga?**
  Respuesta: La seguridad por fila de la base (RLS), que solo deja ver a cada sesión las filas de su inquilino aunque la consulta no filtre; y la comprobación de pertenencia en la API para los pedidos por identificador.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un HSM (módulo de seguridad de hardware) y por qué algunas bóvedas guardan ahí su llave maestra?
   Pista: busca «Hardware Security Module» y «auto-unseal».
2. ¿Cómo funciona la autenticación mutua con certificados (mTLS) y qué tiene que pasar para que un agente y un gestor confíen uno en el otro?
   Pista: busca «mutual TLS autoridad certificadora».
3. ¿Qué es un SIEM y qué hace con los registros de auditoría que recibe de muchos sistemas?
   Pista: busca «Security Information and Event Management correlación».
4. ¿Qué propiedades de una función de hash como SHA-256 hacen que una cadena de huellas delate un registro editado?
   Pista: busca «resistencia a colisiones» y «hash chain».
5. ¿Qué diferencia hay entre RBAC y el control de acceso basado en atributos (ABAC), y cuándo conviene cada uno?
   Pista: busca «ABAC NIST SP 800-162».

### Para saber más

- [Seguridad del acceso, capítulo 10 de «OLT: la cabecera de la red de fibra»](https://aaramirez.github.io/olt/10-seguridad-del-acceso.html) · lectura
- [Secrets Management Cheat Sheet (OWASP, inglés)](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) · referencia
- [Logging Cheat Sheet (OWASP, inglés)](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) · referencia
- [A01: Broken Access Control, OWASP Top 10 (inglés)](https://owasp.org/Top10/A01_2021-Broken_Access_Control/) · referencia
- [Row Security Policies, documentación de PostgreSQL (inglés)](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) · referencia
- [RFC 8907: The TACACS+ Protocol (inglés)](https://www.rfc-editor.org/rfc/rfc8907) · norma

---

# Escala, alta disponibilidad, pruebas y el día a día del gestor

*El gestor ya autoriza ONT, traduce planes, reconcilia y vigila potencias en veinte OLT. Falta lo que no se ve en una demostración: que crezca sin romperse, que su caída no apague a nadie, que nunca toque una OLT con un driver sin probar y que se pueda actualizar un martes a mediodía sin perder un solo trabajo.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html.

Es lunes en la oficina de sistemas de Fibra Ejemplo. El gestor de OLT, el programa que administra las **OLT** (*Optical Line Terminal*, terminal de línea óptica), los equipos de la central que encienden la fibra de cientos de casas, lleva un año en producción con las 20 OLT de las centrales Norte, Centro y Sur, y la noticia de la reunión es doble. La primera: a partir del mes que viene maneja las 48 OLT de las ocho centrales, unos cien mil clientes, cada uno con su **ONT** (*Optical Network Terminal*, terminal de red óptica), el equipo de fibra de la casa. La segunda llega del área comercial: dos operadores pequeños de otras regiones preguntaron si podrían usar el gestor como servicio, el caso multi-cliente del [capítulo 15](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html). Valentina, la líder técnica, escribe en la pizarra el número que hay que pensar: **quinientas OLT**.

Ese mismo lunes, Tomás recibe un correo del fabricante de la marca B: salió el **firmware** (el software interno del equipo) `B-22.1`, y el área de red quiere instalarlo en la `OLT-NORTE-3` en la **ventana de mantenimiento** (*maintenance window*, el horario acordado para hacer cambios con riesgo) del jueves. Tomás es el autor del **driver** (traductor) de la marca B, la pieza del gestor que sabe hablar con esas OLT. Y antes, el miércoles, toca subir una versión nueva del propio gestor. Este capítulo trata de esa semana: crecer, caerse sin hacer daño, probar antes de tocar y cambiar sin perder nada.

> **Imagínalo así.** Piensa otra vez en la cocina del [capítulo 2](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html): el mesero toma el pedido, la comanda espera en la fila y cada cocinero sabe preparar su plato. Si el restaurante se vuelve una cadena con cincuenta locales, no alcanza con contratar cocineros: la fila de comandas se atasca, la despensa se vuelve el cuello de botella y un banquete de quinientos platos no puede dejar esperando al cliente que pidió un café. Además, si la cocina se incendia, los clientes que ya comieron no se enferman: lo que se pierde es la capacidad de servir platos nuevos. Y antes de cambiar una receta, se prueba en la cocina de ensayo, no en el salón lleno.

## Escalar: más trabajadores, colas separadas y la base de datos como límite

**Escalar** (*to scale*) es hacer que un sistema aguante más trabajo sin volver a escribirlo. Hay dos maneras: **hacia arriba** (*scale up*), con una máquina más grande, y **hacia los lados** (*scale out*), con más copias de la misma pieza. El gestor del curso se diseñó desde el [capítulo 2](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html) para crecer hacia los lados, porque sus piezas tienen trabajos separados: la **API** (*Application Programming Interface*, interfaz de programación de aplicaciones), la puerta por la que otros sistemas le piden trabajo, recibe; la **cola** (*queue*) guarda los trabajos pendientes; los trabajadores ejecutan; el colector lee, y la base de datos recuerda. Cada una crece a su ritmo, y cada una se atasca por una razón distinta.

### Los trabajadores: muchos, pero una fila por OLT

El **trabajador** (*worker*, `gestor/trabajador.py`) toma un trabajo de la cola, llama al driver de la marca y anota el resultado. No guarda nada en su memoria entre un trabajo y otro: todo lo que necesita está en el trabajo y en la base. A una pieza así se le dice **sin estado** (*stateless*), y es la más fácil de multiplicar: diez trabajadores en lugar de dos, en la misma máquina o en varias.

Pero hay un límite que no se mueve con más trabajadores. El [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html) puso **una fila por OLT**: un **candado** (*lock*) que impide que dos trabajos configuren la misma OLT a la vez, porque la consola de la tarjeta de control atiende pocas sesiones y dos cambios cruzados pueden dejar basura. Así, cien trabajadores no hacen más rápida una OLT: hacen más rápidas **muchas OLT a la vez**. Con 20 OLT, más de 20 trabajadores ociosos esperan su turno; con 500 OLT, el paralelismo útil sube a 500. La regla práctica: los trabajadores crecen con el número de OLT, no con el número de trabajos.

Un detalle que en la demostración no aparece: el candado tiene que vivir en la base de datos, donde lo ven todos los trabajadores, y no en la memoria de un proceso. Con un solo proceso, un candado en memoria funciona; con dos máquinas, cada una cree que la OLT está libre.

### Colas separadas por tipo de trabajo

Con 48 OLT aparecen trabajos de tamaños muy distintos en la misma fila:

- **Interactivos**: el alta de una ONT mientras el técnico espera en la casa, el cambio de plan de un cliente que está en el teléfono con Lucía. Pocos, y cada minuto de espera se nota.
- **Masivos**: cambiar la plantilla `hogar-500` a 5.000 clientes (el [capítulo 9](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html)), migrar un puerto entero. Miles de trabajos que pueden tardar toda la noche.
- **De lectura**: la reconciliación nocturna del [capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html), que lee la configuración completa de cada OLT.

En una sola cola, el alta que llega a las nueve de la noche queda detrás de 5.000 cambios masivos y el técnico se va de la casa sin ONT en línea. La solución es **separar las colas por tipo de trabajo**, cada una con sus propios trabajadores, o dar **prioridad** a la interactiva dentro de la fila de cada OLT. En la práctica se hacen las dos cosas, y se le pone un límite a la masiva: nunca más de la mitad de las sesiones de una OLT, para que siempre quede lugar para un alta.

### La base de datos, el límite de verdad

Todos los caminos terminan en la base. La cola es una tabla; el inventario, otras; el colector escribe potencias; la API lee para contestar. El esqueleto del curso usa **SQLite**, una base de datos que vive en un solo archivo, sin servidor aparte. Para 20 OLT y un solo proceso es una gran elección: nada que instalar, nada que se caiga por separado. Su límite es conocido: muchos pueden leer a la vez, pero **escribe uno por vez**. Cuando veinte trabajadores en tres máquinas compiten por escribir la cola, se forman esperas, y un archivo compartido por red es una mala idea.

El paso siguiente es una base de datos con servidor, como **PostgreSQL**, que acepta muchas escrituras a la vez y tiene una herramienta hecha para colas: `SELECT … FOR UPDATE SKIP LOCKED`, que deja que cada trabajador tome el próximo trabajo libre saltándose los que otro ya está tomando, sin esperarse entre sí. Otras dos decisiones alivian la base:

- **Las series de potencias en otra parte.** Quinientas OLT con unas 2.000 ONT cada una, leídas cada quince minutos, son más de mil filas por segundo. Ese dato no es inventario: es una serie de tiempo, y va a una base pensada para eso (el [capítulo 14](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html) cuenta cuáles y cómo guardar sin guardar de más).
- **Réplicas de lectura.** El tablero y los reportes leen mucho; una copia de solo lectura de la base les contesta sin quitarle tiempo a la que escribe.

*Diagrama: **El gestor a escala.** De izquierda a derecha: quienes piden (el OSS, la interfaz web y el NOC) entran por dos copias de la API detrás de un balanceador. Las órdenes se reparten en tres colas: interactiva, masiva y de lectura, cada una con su grupo de trabajadores. Todos los trabajadores piden el candado de la OLT en la base antes de tocarla, y llegan a las 500 OLT por su driver. Abajo, la base principal con su réplica de lectura, y los colectores, que escriben las potencias en una base de series de tiempo aparte. La franja de sistemas es el gestor; la de red, las OLT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-diagrama-1))

Pruébalo. Empieza con las 20 OLT del primer año, sube a 48 y después a 500, y mira qué pieza se pone roja primero. Cada arreglo tiene su costo: más trabajadores castigan a la cola si la cola sigue en un archivo.

> **Laboratorio interactivo: Crece la red**
>
> Mueve el número de OLT de 20 a 500 y mira la carga de los trabajadores, la cola, el colector y la base de datos. Cuando algo pase del 100 %, arréglalo: más trabajadores, más colectores, PostgreSQL en lugar de SQLite o las potencias en una base aparte. Enciende la campaña masiva de la noche y compara cuánto espera un alta con una cola y con colas separadas.
>
> Números de ejemplo: unas 2.000 ONT por OLT, 5 trabajos por OLT en la hora pico, 20 s de consola por trabajo, 60 s para leer las potencias de una OLT, un ciclo de 15 minutos, y capacidades de ejemplo de 30 operaciones de cola por segundo y 500 escrituras por segundo para SQLite (2.000 y 5.000 para PostgreSQL).
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-lab-1

## Alta disponibilidad: si el gestor se cae, las ONT siguen navegando

**Alta disponibilidad** (*high availability*) es diseñar un sistema para que siga funcionando, o vuelva rápido, cuando una de sus piezas falla. Antes de gastar en ella hay que contestar una pregunta: **¿qué se pierde, exactamente, si el gestor se cae?**

La respuesta es la mejor noticia del curso. El gestor **no está en el camino del tráfico**. La configuración que escribió vive en la OLT: los perfiles, los puertos de servicio, las VLAN de cada ONT. La sesión del cliente la abre el **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) después de preguntarle a **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios) qué plan tiene esa línea (en [«BNG»](https://aaramirez.github.io/bng/temario.html)). Si el gestor se apaga a las tres de la tarde, Elena sigue en su videollamada, Carmen sigue hablando por teléfono y las 205 casas de Las Acacias siguen navegando, igual que el resto de la red.

Lo que se pierde es **la capacidad de cambiar y de ver**:

- Las altas nuevas: el técnico conecta la ONT y nadie la autoriza.
- Los cambios de plan, las bajas y, si el operador corta en la fibra, los cortes y las reconexiones.
- El autodescubrimiento, el tablero de potencias y las alarmas propias del gestor (el **NMS**, *Network Management System* o sistema de gestión de red, sigue vigilando la red por su cuenta).
- La reconciliación: la deriva se acumula hasta que vuelva.

Por eso la pregunta útil no es «¿cómo hacemos para que nunca se caiga?», sino **«¿cuánto tiempo sin cambios aguanta el negocio, y cuántos trabajos podemos perder?»**. Fibra Ejemplo hace unas 150 instalaciones por día; una hora sin gestor atrasa unas diez, que se recuperan solas si la cola es durable. Un día sin gestor deja cuadrillas enteras esperando. Con esas cuentas se decide cuánto invertir.

*Diagrama: **Lo que sigue y lo que se detiene.** Arriba, el camino del servicio: la ONT de Elena, la `OLT-NORTE-1`, el `BNG-NORTE-1` con RADIUS e Internet, todo en verde, con el rótulo «sigue funcionando». Abajo, el gestor apagado, unido a la OLT por una línea punteada que dice «solo configura»: de él cuelgan las cinco cosas que se detienen (altas, cambios de plan, descubrimiento, tablero de potencias y reconciliación). Al costado, la regla: el gestor está al lado del tráfico, nunca en el medio.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-diagrama-2))

### Dos copias, una sola verdad

Con esas cuentas, Fibra Ejemplo elige un diseño sencillo: **dos copias de cada pieza sin estado** (API, trabajadores y colectores) en dos máquinas distintas, y la base de datos con una **réplica** en otra máquina, lista para tomar el lugar de la principal. Si cae una máquina, la otra sigue; si cae la base principal, se promueve la réplica en minutos.

El peligro de las dos copias es que crean que las dos mandan. Si la red entre ellas se corta y cada una sigue tomando trabajos con su propia base, a la vuelta hay dos historias distintas de la misma OLT: un **cerebro partido** (*split brain*). La protección es que la verdad esté en un solo lugar: una sola base que escribe a la vez, y los candados de OLT dentro de ella. Una copia que no puede llegar a la base no trabaja.

### Peor que caído: un gestor que trabaja mal

Hay una falla más peligrosa que la caída: un gestor sano que hace algo equivocado muy rápido. Un error en una plantilla, una reconciliación que decide que «sobran» mil ONT, un driver que confunde dos posiciones. Por eso el gestor lleva un **freno de mano**: un límite de cambios destructivos por minuto y por OLT (por ejemplo, no más de diez bajas por minuto en una OLT sin una aprobación humana) y un interruptor general que deja todo en solo lectura. El [capítulo 15](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html) lo usa también como defensa ante una cuenta robada.

Ahora apágalo a propósito, con trabajos en la fila.

> **Laboratorio interactivo: El gestor se cae**
>
> Hay cincuenta trabajos en la cola: altas de Las Acacias y el cambio de plan de Elena. Elige si la cola es durable (en la base) o vive en memoria, y si las tareas son idempotentes. Aprieta «Se cae», mueve cuánto tiempo queda apagado y después «Vuelve». Mira qué les pasa a las ONT en servicio, a los trabajos que estaban en curso y a los que esperaban.
>
> Ejemplo con 4 trabajadores, 20 s por trabajo y arriendos de 5 minutos. Cuando se cae, 18 trabajos están hechos, 4 en curso (uno es el de Elena) y 28 esperan. En 2 de los 4 en curso (dos altas) el trabajador ya había creado la ONT y le faltaba el puerto de servicio.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-lab-3

## La pirámide de pruebas: unidades, drivers contra OLT simuladas y una OLT real

El gestor puede cambiar toda la red de acceso, y no hay una OLT de sobra para equivocarse. La forma de probarlo con confianza y sin tardar una semana es la **pirámide de pruebas** (*test pyramid*): muchas pruebas rápidas y baratas abajo, pocas lentas y realistas arriba.

1. **Pruebas unitarias** (*unit tests*), la base. Prueban una función sola, sin red: que la plantilla **TextFSM** (una biblioteca que convierte texto de consola en tablas con plantillas de reglas) de `B-21.4` convierta una salida guardada de `show pon onu all 1/1/3` en la lista correcta, que la plantilla `hogar-500.yaml` genere los comandos esperados para cada marca, que el decodificador del índice **SNMP** (*Simple Network Management Protocol*, protocolo simple de gestión de red) del [capítulo 4](https://aaramirez.github.io/gestores-de-olt/04-snmp.html) devuelva `0/5/3/5` para Carmen. Son cientos y corren en segundos en cada cambio.
2. **Pruebas de contrato** (*contract tests*) de cada driver contra su OLT simulada, las de `tests/contrato/` del [capítulo 6](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html). La misma batería para todas las marcas: listar, autorizar, autorizar dos veces sin duplicar, aplicar un plan, leer potencias, borrar y leer la configuración. Se corren por cada pareja de driver y firmware simulado, en minutos.
3. **Pruebas de integración** (*integration tests*): el gestor entero, con su base y varias OLT simuladas, recibiendo una orden por la API y dejándola en la OLT. Prueban que las piezas se hablan bien entre sí: la cola, los candados, los reintentos. Son pocas y tardan más.
4. **Laboratorio con una OLT real**, en la punta. Una OLT de cada marca en un rack de pruebas, con un par de ONT de verdad. Ahí aparece lo que ningún simulador imita: los tiempos reales de la tarjeta de control, un mensaje de alarma que se cuela en la mitad de una salida, una ONT que tarda en registrarse. Se corre antes de cada versión, a veces con alguien mirando.

La pirámide tiene una parte que muchos olvidan: **el simulador también se mantiene**. La OLT simulada del curso es útil mientras se comporte como la real; cada vez que el laboratorio encuentra una diferencia, se agrega al simulador y se convierte en una prueba de contrato. Las **sesiones** (*sessions*) grabadas en el laboratorio (la técnica de grabar y reproducir del [capítulo 6](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html)) son la materia prima.

*Diagrama: **La pirámide de pruebas del gestor.** Cuatro pisos, de abajo arriba: unitarias (unas 800, segundos, en cada cambio), contrato de cada driver contra su OLT simulada (unas 40 por marca y firmware, minutos), integración con el gestor entero y tres OLT simuladas (una veintena, unos diez minutos) y laboratorio con una OLT real (unos diez casos, horas, antes de cada versión). En la punta, separada, la prueba que no es prueba: el piloto en una sola OLT de producción. A la izquierda, una flecha hacia abajo: más rápidas y baratas; a la derecha, hacia arriba: más parecidas a la red.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-diagrama-3))

## La matriz de compatibilidad: marca, modelo y firmware frente a versión del gestor

Con dos marcas, varios modelos y varios firmwares en la red, la pregunta «¿el gestor funciona con esta OLT?» no tiene una respuesta de sí o no. Tiene una tabla: la **matriz de compatibilidad** (*compatibility matrix*). En las filas, cada combinación de marca, modelo y firmware que hay en la red o que va a llegar; en las columnas, cada versión del gestor. En cada celda, uno de tres estados:

- **Probado**: pasó la batería de contrato contra el simulador de ese firmware **y** el laboratorio con una OLT real.
- **Solo simulado**: pasó el contrato, pero nadie lo probó todavía con una OLT real.
- **No soportado**: falló alguna prueba o nadie la corrió.

La matriz no es un documento para leer: es un dato que el gestor **usa**. Cada vez que el driver se conecta a una OLT, lee su versión de firmware (`display version` en la marca A, `show version` en la marca B) y la busca en la matriz de su propia versión. Si la celda dice «probado», trabaja normal. Si dice otra cosa, la OLT queda en **solo lectura**: el gestor la sigue mirando y muestra sus potencias, pero no le manda un solo cambio, y avisa al **NOC** (*Network Operations Center*, centro de operaciones de red), el equipo que vigila la red día y noche. Así se cumple la regla que cierra el capítulo: nunca se toca una OLT con un driver que no pasó sus pruebas.

| OLT de ejemplo | Firmware | Gestor 1.4 (en producción) | Gestor 1.5 (candidato) |
|---|---|---|---|
| `OLT-NORTE-1` y otras de la marca A | `A-5.2` | probado | probado |
| Marca A, actualizadas en otra central | `A-5.3` | probado | probado |
| `OLT-NORTE-3` y otras de la marca B | `B-21.4` | probado | por probar |
| Marca B, firmware nuevo | `B-22.1` | no soportado | por probar |

La matriz también ordena las conversaciones entre áreas. El área de red ya no pregunta «¿puedo actualizar la OLT?»; mira la tabla. Y la fila del firmware nuevo convierte un riesgo difuso en una lista de trabajo para Tomás.

> **Laboratorio interactivo: Matriz de compatibilidad**
>
> Elige el firmware de la `OLT-NORTE-3` y la versión del gestor, y corre la batería de contrato del driver de la marca B. Mira qué pruebas fallan con `B-22.1`, qué dice la consola simulada en cada falla y cómo cambia la celda de la matriz. Prueba también la versión «borrador» de Tomás: arregla el firmware nuevo, pero fíjate qué rompe en el viejo.
>
> Las filas de la marca A vienen de los capítulos anteriores: el driver ya tiene la plantilla de `A-5.3`, la de la columna que se movió.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-lab-2

## Cuando un fabricante publica firmware nuevo: probar el driver antes que la red

Volvamos al correo del lunes. El área de red quiere `B-22.1` porque corrige una falla de la tarjeta de control. Las notas del fabricante dicen, entre otras cosas, que «se mejoró la precisión de las lecturas ópticas» y que «se normalizaron los nombres de algunos comandos». Para un técnico que entra por consola son buenas noticias. Para un driver que vive de leer texto, son tres pruebas rotas esperando a pasar.

El camino que sigue Fibra Ejemplo tiene un orden fijo:

1. **El firmware llega primero al laboratorio**, nunca a la red. Tomás lo instala en la OLT de pruebas de la marca B y corre a mano los comandos que usa el driver, grabando cada sesión.
2. **Las diferencias pasan al simulador.** Con lo grabado, la OLT simulada aprende a comportarse como `B-22.1`: con eso, cualquiera del equipo puede reproducir el problema en su computadora.
3. **La batería de contrato dice qué se rompió.** En este caso, tres pruebas: la potencia ahora llega en centésimas de **dBm** (decibelios referidos a un milivatio, la unidad de la potencia óptica) (`-2140` en lugar de `-21.40`), el comando de las ONT sin configurar cambió de nombre y borrar una ONT ahora pide confirmación (`Confirm? [y/n]`), así que el driver se queda esperando un *prompt* que nunca llega.
4. **El driver se corrige con una rama por versión.** La versión nueva del driver pregunta el firmware y elige la plantilla y los comandos de cada uno. Tiene que pasar la batería con `B-21.4` **y** con `B-22.1`, porque durante meses las dos versiones conviven en la red.
5. **La matriz se actualiza** y la versión del gestor que soporta `B-22.1` se despliega **antes** de que se actualice ninguna OLT.
6. **Piloto en una OLT.** El jueves, la red actualiza solo la `OLT-NORTE-3`. El gestor la reconoce, la celda dice «probado» y una alta de prueba la confirma. Las demás OLT de la marca B siguen en las ventanas de las semanas siguientes.

*Diagrama: **Un firmware nuevo, del correo a la red.** Seis participantes: el fabricante, Tomás, la OLT de laboratorio, la integración continua con la OLT simulada, la matriz de compatibilidad y la `OLT-NORTE-3`; el tiempo corre hacia abajo. ① El fabricante publica `B-22.1`. ② Tomás lo instala en el laboratorio y graba las sesiones. ③ Las diferencias pasan al simulador. ④ La batería de contrato marca tres fallas. ⑤ Tomás sube el driver con una rama por versión, que pasa con los dos firmwares. ⑥ La matriz marca `B-22.1` como probado con el gestor nuevo. ⑦ El área de red actualiza solo la `OLT-NORTE-3`, el gestor lee la versión y la acepta. ⑧ El resto de la marca B, en ventanas siguientes. A la derecha, las cuatro fases: descubrir, corregir, aprobar y desplegar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-diagrama-4))

El orden importa más que la velocidad. Si el área de red actualiza primero, el gestor deja la OLT en solo lectura y las altas de esa central se frenan hasta que el driver esté listo: molesto, pero sin daño. Sin la matriz, el gestor seguiría mandando comandos y leyendo mal las respuestas, y ese es el escenario del caso real que sigue.

> **Un caso real.** Un operador FTTH de la región actualizó el firmware de varias OLT un sábado de madrugada, en una ventana de mantenimiento que el equipo del gestor no conocía. El lunes, las instalaciones empezaron a fallar en silencio: el comando de autodescubrimiento devolvía un error en texto que el driver interpretaba como «no hay ONT nuevas». Las cuadrillas dejaban equipos conectados sin autorizar y atención recibía reclamos de clientes recién instalados. Nadie había roto nada a propósito. Desde entonces, el gestor lee la versión de firmware en cada conexión y deja en solo lectura cualquier OLT con una versión que no esté en su matriz, y la ventana de mantenimiento de una OLT exige que la celda correspondiente diga «probado».

## Actualizar el propio gestor sin perder trabajos en la cola

El miércoles toca el otro lado: actualizar el gestor de la versión 1.4 a la 1.5, la que trae el driver nuevo, un día antes de que la red toque la primera OLT. Si se apaga todo, se instala y se enciende, algunos trabajos quedan a la mitad y el técnico que estaba autorizando una ONT a esa hora se queda mirando el celular. Hay una forma mejor, y se apoya en tres ideas que el curso ya construyó.

**Primera: la cola es durable.** Los trabajos están en la base, no en la memoria de un proceso. Apagar un trabajador no borra nada de lo que espera.

**Segunda: cada trabajo tomado tiene un arriendo.** Cuando un trabajador toma un trabajo, lo marca como suyo por un tiempo, por ejemplo cinco minutos, y lo va renovando mientras trabaja. A ese permiso con vencimiento se le dice **arriendo** (*lease*). Si el trabajador muere a la mitad, el arriendo vence y otro trabajador retoma el trabajo. Y como las tareas son **idempotentes** (*idempotent*: repetirlas deja el mismo resultado que hacerlas una vez; [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html)), retomarlo no duplica nada: «que la ONT quede así» se puede pedir dos veces.

**Tercera: el apagado es ordenado.** Cuando el sistema le pide a un trabajador que se detenga, este no se muere en seco: deja de tomar trabajos nuevos, termina el que tiene en la mano, lo marca como hecho y recién entonces se apaga. A eso se le llama **apagado ordenado** (*graceful shutdown*).

Con esas tres piezas, la actualización es un relevo: se encienden los trabajadores 1.5, empiezan a tomar trabajos, se les pide a los 1.4 que terminen lo suyo y se apaguen. En ningún momento la cola queda sin quien la atienda.

*Diagrama: **Actualizar el gestor sin soltar la cola.** Cinco participantes: el despliegue, el trabajador 1.4, la cola en la base, el trabajador 1.5 y la OLT; el tiempo corre hacia abajo. ① El despliegue aplica el cambio de esquema compatible y enciende el trabajador 1.5. ② El 1.5 empieza a tomar trabajos nuevos. ③ El despliegue le pide al 1.4 que se detenga. ④ El 1.4 termina el alta que tenía en la OLT. ⑤ La marca como hecha y suelta su arriendo. ⑥ Se apaga. Debajo, el camino de la falla: si el 1.4 muere sin terminar, su arriendo vence, ⑦ el 1.5 lo retoma y ⑧ repite la tarea, que por ser idempotente deja la ONT igual. A la derecha, las fases: convivir, drenar y retomar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html#16-diagrama-5))

Hay dos trampas más. **El esquema de la base**: si la versión 1.5 renombra una columna, la 1.4, que sigue trabajando unos minutos, se rompe. La salida es cambiar en dos pasos: primero se agrega lo nuevo sin quitar lo viejo, y solo en una versión siguiente, cuando nadie usa lo viejo, se quita. **El formato de los trabajos**: un trabajo encolado por la 1.4 puede llegar a un trabajador 1.5. Por eso cada trabajo lleva un número de versión de formato, y la 1.5 sabe leer los dos.

## Empaquetar, desplegar y vigilar al propio gestor

Para que el relevo del miércoles sea un comando y no una tarde, el gestor se **empaqueta**: cada pieza (la API, los trabajadores, el colector) viaja con su versión de Python y con sus bibliotecas fijadas en `requirements.txt`, y corre igual en la computadora de Tomás, en el servidor de pruebas y en producción. En producción eso suele hacerse con **contenedores** (*containers*, paquetes que llevan el programa junto con todo lo que necesita para correr); en este curso cada pieza es un proceso de Python, y así corre también la práctica de abajo. La **entrega continua** (*continuous delivery*) lleva cada cambio, de forma automática, por la pirámide de pruebas y hasta un paquete listo para desplegar. Las dos cosas a fondo están en [«DevOps»](https://aaramirez.github.io/devops/temario.html); aquí importa qué significan para un gestor de OLT:

- La batería de contrato corre en cada cambio, contra todas las filas de la matriz que tienen simulador.
- La matriz es parte del paquete: una versión del gestor sabe qué firmwares soporta.
- El despliegue a producción hace el relevo de la sección anterior, nunca un apagado general.

### Vigilar al que vigila

El gestor también es un sistema que puede enfermarse, y el NOC tiene que enterarse antes que las cuadrillas. Sus señales vitales son pocas y muy concretas:

| Señal | Qué dice | Cuándo preocupa |
|---|---|---|
| Profundidad de cada cola | cuántos trabajos esperan | la interactiva crece y no baja |
| Edad del trabajo más viejo | cuánto lleva esperando el primero | un alta espera más de cinco minutos |
| Trabajos muertos por hora | cuántos agotaron sus reintentos | más de lo normal, sobre todo en una sola OLT o marca |
| Errores por driver y firmware | dónde falla | aparece una OLT con versión nueva |
| Edad del dato del colector | qué tan viejo es el tablero | potencias de más de media hora |
| OLT en solo lectura | cuántas quedaron fuera de la matriz | cualquiera que no se esperaba |
| Tamaño del reporte de deriva | cuánto se aparta la red del inventario | sube de una noche a otra |

El gestor publica estas cifras en una dirección de su API, por ejemplo `/metrics`, en un formato que entienden herramientas como **Prometheus**, un sistema libre de métricas que aparece aquí como ejemplo público del mercado. El NMS del operador las recoge como las de cualquier otro equipo, con sus umbrales y sus guardias (en [«NMS»](https://aaramirez.github.io/nms/temario.html)). Y cada línea del registro del gestor lleva el número de orden, la OLT y la posición, para que una pregunta como «¿qué pasó con la `OS-80455`?» se conteste con una búsqueda y no con una tarde de arqueología.

### Práctica (en la terminal): Levanta tres OLT simuladas en procesos aparte y corre la batería completa

Vas a descargar el código de ejemplo del curso, instalar sus bibliotecas en un entorno virtual y correr un script que levanta tres OLT simuladas, cada una en su propio proceso, y pasa contra ellas la batería completa de pruebas, tres veces. Necesitas Python 3.11 o más nuevo y nada más. Todo corre en tu computadora, en `127.0.0.1`, y no se conecta a ninguna OLT de verdad. El script, `soluciones/cap16/bateria_completa.py`, arranca `OLT-NORTE-1` con el firmware `A-5.2`, la misma OLT con `A-5.3` y `OLT-NORTE-3` (marca B, con `B-21.4`), espera a que las tres contesten y les dice a las pruebas dónde encontrarlas con las variables `OLT_A52`, `OLT_A53` y `OLT_B`. La base de datos del gestor es SQLite, un archivo: no hace falta un servidor aparte. Si ya tienes la carpeta del proyecto con su entorno de los capítulos anteriores, actívalo y corre solo la última línea.

```
# Windows (PowerShell)
Invoke-WebRequest https://aaramirez.github.io/gestores-de-olt/gestor-olt-ejemplo.zip -OutFile gestor-olt-ejemplo.zip
Expand-Archive gestor-olt-ejemplo.zip -DestinationPath .
cd gestor-olt-ejemplo
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python soluciones/cap16/bateria_completa.py

# macOS y Linux
curl -LO https://aaramirez.github.io/gestores-de-olt/gestor-olt-ejemplo.zip
unzip gestor-olt-ejemplo.zip
cd gestor-olt-ejemplo
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python soluciones/cap16/bateria_completa.py
```

1. Antes de correrlo, abre `soluciones/cap16/bateria_completa.py` con un editor de texto y busca la lista `OLTS`: cada fila es una OLT simulada con su marca, su firmware y sus puertos. Es la misma información que, en producción, describe qué piezas forman el sistema y dónde escucha cada una.
2. La primera corrida es la batería tal cual: las 10 pruebas unitarias (`tests/test_unidades.py`, sobre salidas grabadas) y las 48 de contrato (16 por cada caso: `A-5.2`, `A-5.3` y `B-21.4`). Con el *driver* B del esqueleto fallan las 11 que él todavía no sabe hacer.
3. La segunda usa la solución del *driver* B (`--driver-b soluciones.cap06.marca_b`): pasan las 58.
4. La tercera usa un *driver* A viejo, que no conoce el firmware `A-5.3` (`--driver-a soluciones.cap16.driver_a_viejo`).
5. Al terminar, el script apaga las tres OLT: no queda ningún proceso corriendo. Cada corrida también se puede hacer a mano, por ejemplo `python -m pytest tests -q --driver-b soluciones.cap06.marca_b`; sin las variables, las pruebas levantan las OLT dentro de su propio proceso.

**Qué observar:** las pruebas unitarias no cambian con el firmware, porque trabajan sobre salidas guardadas; las de contrato sí, porque le hablan a la OLT simulada. Con el *driver* A viejo fallan, solo contra `A-5.3`, las pruebas que leen `display ont info`: `test_listar_ont`, `test_listar_ont_trae_todo_el_puerto`, `test_autorizar`, `test_aplicar_plan` y `test_cambiar_descripcion`. `test_borrar` pasa por error: la ONT «no aparece» después de borrarla porque el *driver* no reconoce ninguna fila. Esa lista es exactamente la fila de la matriz de compatibilidad que el gestor necesita antes de tocar una OLT con ese firmware.

> **En la práctica.** Para el área de red, el gestor cambia la forma de pedir una ventana de mantenimiento: antes de actualizar el firmware de una OLT se mira la matriz, y si la celda no dice «probado», se coordina primero con el equipo del gestor. Para el NOC, el gestor es un equipo más en el tablero, con sus señales vitales y su guardia. Y para atención y las cuadrillas, una caída del gestor tiene un guion claro: los clientes en servicio no se ven afectados, las instalaciones del momento quedan en cola y se completan solas al volver.

El miércoles, la versión 1.5 entró con el relevo y nadie lo notó; el jueves, la `OLT-NORTE-3` pasó a `B-22.1` y el gestor la aceptó porque su celda decía «probado». Y la pizarra de Valentina tiene ahora, al lado de «quinientas OLT», una lista corta: PostgreSQL, colas separadas, colectores repartidos y las potencias en su propia base.

Con esto termina el recorrido del curso: de la primera conexión por **SSH** (*Secure Shell*, intérprete seguro, la consola cifrada) a una OLT simulada hasta un gestor que habla con varias marcas por varias puertas, guarda lo que quiere y lo que ve, autoriza solo lo que coincide con una orden, repite sin dañar, reconcilia, se integra con el **ACS** (*Auto Configuration Server*, servidor de autoconfiguración) y el BNG, colecta sin saturar, se protege y ahora crece y se actualiza sin que los clientes se enteren. La idea que lo cierra: **el gestor se diseña para crecer por piezas, caerse sin afectar a los clientes y no tocar una OLT con un driver que no pasó sus pruebas.**

### Pruébate

- **¿Por qué agregar trabajadores no hace más rápida la configuración de una sola OLT?**
  Respuesta: Porque cada OLT tiene una sola fila (un candado) para que dos trabajos no la configuren a la vez; los trabajadores extra solo sirven para atender más OLT al mismo tiempo.
- **¿Para qué se separan las colas por tipo de trabajo?**
  Respuesta: Para que un trabajo interactivo, como el alta con el técnico en la casa, no espere detrás de miles de cambios masivos o de lecturas de reconciliación.
- **Si el gestor se cae una hora, ¿qué les pasa a los clientes que ya navegan?**
  Respuesta: Nada: la configuración vive en la OLT y la sesión la maneja el BNG con RADIUS. Se pierde la capacidad de cambiar (altas, cambios de plan, bajas) y de ver (descubrimiento, tablero, reconciliación).
- **¿Qué hace el gestor cuando se conecta a una OLT cuyo firmware no figura como probado en su matriz?**
  Respuesta: La deja en solo lectura: la sigue mirando, pero no le manda cambios, y avisa al NOC.
- **¿Qué tres piezas permiten actualizar el gestor sin perder trabajos?**
  Respuesta: Una cola durable en la base, arriendos con vencimiento para que otro trabajador retome lo que quedó a medias, y un apagado ordenado que termina el trabajo en curso; las tareas idempotentes hacen que retomar no duplique nada.
- **¿Por qué el driver nuevo de la marca B tiene que pasar las pruebas con `B-21.4` y con `B-22.1`?**
  Respuesta: Porque durante meses las dos versiones conviven en la red: el driver tiene que hablar bien con las OLT viejas y con las actualizadas.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué diferencia hay entre las señales SIGTERM y SIGKILL, y cuánto espera un administrador de servicios como systemd entre una y otra al detener un programa?
   Pista: busca «systemd TimeoutStopSec SIGTERM SIGKILL».
2. ¿Qué dice el teorema CAP sobre lo que puede garantizar una base de datos repartida cuando se corta la red entre sus copias?
   Pista: busca «teorema CAP consistencia disponibilidad particiones».
3. ¿Qué es un algoritmo de consenso como Raft y por qué lo usan sistemas como etcd para elegir quién manda?
   Pista: busca «Raft consensus leader election».
4. ¿Qué indican los números de una versión como 1.5.2 según el versionado semántico?
   Pista: busca «semver.org».
5. ¿Qué son las métricas de tipo contador, medidor e histograma en Prometheus y cuándo conviene cada una?
   Pista: busca «Prometheus metric types».

### Para saber más

- [The Practical Test Pyramid, de Ham Vocke en el sitio de Martin Fowler (inglés)](https://martinfowler.com/articles/practical-test-pyramid.html) · lectura
- [subprocess: cómo Python arranca y detiene otros procesos (inglés)](https://docs.python.org/3/library/subprocess.html) · referencia
- [SELECT … FOR UPDATE SKIP LOCKED en la documentación de PostgreSQL (inglés)](https://www.postgresql.org/docs/current/sql-select.html) · referencia
- [Write-Ahead Logging: cómo SQLite deja leer mientras escribe (inglés)](https://www.sqlite.org/wal.html) · referencia
- [La aplicación de doce factores (español)](https://12factor.net/es/) · lectura
- [Automatización de red, capítulo 30 de Cómo funciona un telco](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) · lectura
