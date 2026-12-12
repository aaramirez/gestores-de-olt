---
titulo: "Colectar potencias, estados y alarmas sin saturar las OLT"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 14 de 16"
url: https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
