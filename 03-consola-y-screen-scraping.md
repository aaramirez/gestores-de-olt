---
titulo: "La consola por SSH: comandos, pantallas y screen scraping"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 03 de 16"
url: https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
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
