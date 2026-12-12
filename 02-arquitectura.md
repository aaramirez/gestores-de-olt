---
titulo: "Las piezas de un gestor: del clic al comando en la OLT"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 02 de 16"
url: https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
