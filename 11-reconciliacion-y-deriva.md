---
titulo: "Reconciliación: cuando el inventario y la OLT no dicen lo mismo"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 11 de 16"
url: https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
