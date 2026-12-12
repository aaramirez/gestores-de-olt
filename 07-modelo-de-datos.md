---
titulo: "El modelo de datos: OLT, tarjeta, puerto, ONT y servicio"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 07 de 16"
url: https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
