---
titulo: "Autodescubrimiento y autorización de ONT"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 08 de 16"
url: https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
