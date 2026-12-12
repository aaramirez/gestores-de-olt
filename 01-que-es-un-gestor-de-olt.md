---
titulo: "Qué hace un gestor de OLT y qué no"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 01 de 16"
url: https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
