---
titulo: "SNMP: leer estados y potencias, y escuchar traps"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 04 de 16"
url: https://aaramirez.github.io/gestores-de-olt/04-snmp.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
