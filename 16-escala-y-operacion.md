---
titulo: "Escala, alta disponibilidad, pruebas y el día a día del gestor"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 16 de 16"
url: https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
