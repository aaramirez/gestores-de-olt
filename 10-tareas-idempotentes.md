---
titulo: "Tareas idempotentes, transacciones y vuelta atrás"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 10 de 16"
url: https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
