---
titulo: "Seguridad: credenciales, roles, auditoría y varios clientes"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 15 de 16"
url: https://aaramirez.github.io/gestores-de-olt/15-seguridad.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Seguridad: credenciales, roles, auditoría y varios clientes

*Quien entra al gestor puede cambiar todas las OLT. Este capítulo guarda las claves en una bóveda, le da a cada persona solo lo que necesita, anota cada comando con su dueño y, cuando el gestor atiende a varios operadores, encierra a cada uno en sus datos.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/15-seguridad.html.

El lunes en que el gestor de Fibra Ejemplo iba a pasar de las pruebas a las veinte OLT de las centrales Norte, Centro y Sur, Irene, del área de seguridad, pidió media hora antes de dar el visto bueno. Abrió el repositorio y buscó una sola palabra: `clave`. La encontró en tres lugares. En `config.py`, `OLT_CLAVE = "gestor123"`. En una tabla de la base de datos, la columna `olt.clave`, con el texto a la vista. Y en el registro de un trabajador, que al fallar una conexión imprimía el usuario y la clave «para depurar».

En el laboratorio, `gestor` / `gestor123` es la credencial de la OLT simulada y no protege nada. En producción, esa misma línea de código abría las veinte OLT. Irene no preguntó si el código funcionaba; preguntó otra cosa: «Si alguien se lleva este repositorio, o una copia de la base, o los registros de un día, ¿qué puede hacer?». La respuesta de Valentina, la líder técnica, fue honesta: «Todo».

Este capítulo es la lista de lo que hicieron después: dónde viven las claves, quién puede hacer qué, cómo queda anotado cada comando, por qué camino llega el gestor a las OLT y qué cambia cuando el mismo gestor atiende a varios operadores.

## El riesgo en una frase: un gestor comprometido es una red de acceso comprometida

Un **gestor de OLT** (*OLT manager*) es el programa que pone muchas **OLT** (*Optical Line Terminal*, terminal de línea óptica, el equipo de la central que enciende la fibra de cientos de casas) detrás de una sola pantalla y una sola API. Esa es su gracia y también su peligro: concentra en un solo lugar el poder que antes estaba repartido entre técnicos, consolas y planillas.

> **Imagínalo así.** Piensa en el llavero maestro de un edificio de departamentos. Con una llave por puerta, quien roba una entra a un departamento. Con el llavero maestro, entra a todos, y además puede cambiar las cerraduras. Nadie deja de usar llaveros maestros por eso: se guardan en una caja fuerte, se anota quién los saca y cuándo, solo los lleva quien los necesita y para lo que los necesita, y si un día faltan, el registro dice quién los tuvo por última vez.

El gestor es ese llavero. Con sus credenciales, alguien puede borrar las ONT de un puerto y dejar sin servicio a 64 casas en un segundo, o repetirlo en todos los puertos de una OLT. Puede cambiarle el plan a cualquiera, autorizar una **ONT** (*Optical Network Terminal*, terminal de red óptica, el equipo de fibra en la casa) robada, o leer la configuración completa de cada OLT, con sus comunidades SNMP y sus usuarios. Si el gestor crece a las 48 OLT de toda la red, el radio de daño son unos cien mil clientes.

Para pensarlo con orden conviene separar tres preguntas que la seguridad hace siempre:

- **¿Por dónde se puede entrar?** Es la **superficie de ataque** (*attack surface*): la pantalla web, la API que usan el OSS y el BSS, el servidor donde corre el gestor, su base de datos, sus respaldos, sus registros, las bibliotecas que importa y el camino de red hasta las OLT.
- **¿Qué puede hacer quien entra?** Depende de qué credencial consiguió y de qué permisos tiene esa credencial.
- **¿Nos daríamos cuenta, y podríamos reconstruir qué pasó?** Es la auditoría.

*Diagrama: **El radio de daño de un gestor.** En el centro, el gestor de OLT con sus piezas (API, trabajadores, base de datos y registros). A la izquierda, las cinco puertas por las que alguien puede entrar: un usuario de la pantalla con su clave robada, la clave de API de un sistema vecino, el servidor o su base de datos, un respaldo o un registro olvidado y una biblioteca de terceros con una falla. A la derecha, lo que alcanza quien entra con las credenciales del gestor: las OLT de las centrales Norte, Centro y Sur y, detrás de ellas, cada ONT de cada casa. Abajo, con borde rojo, las tres defensas de este capítulo: los roles y el segundo factor limitan lo que hace cada usuario, la bóveda hace que las claves de las OLT no estén en el servidor ni en sus copias, y la auditoría deja escrito qué hizo quien haya entrado.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-1))

La seguridad de un gestor no se arregla con una sola medida. Se arma en capas, y cada una supone que la anterior puede fallar: aunque roben la clave de un usuario, ese usuario no puede borrar; aunque alguien borre, queda escrito quién fue; aunque alguien entre al servidor, las claves de las OLT no están ahí.

## Credenciales de las OLT en una bóveda, nunca en el código ni en la base de datos

Un gestor maneja muchos **secretos** (*secrets*), los datos que dan acceso a algo: el usuario y la clave SSH de cada OLT, sus claves privadas si la OLT acepta llaves, los usuarios de **SNMPv3** (*Simple Network Management Protocol version 3*, la versión con usuarios y cifrado del protocolo de lectura de los capítulos 4 y 14) o las comunidades de las versiones viejas, la clave de la base de datos, las claves de API de los sistemas que le hablan y los certificados de sus conexiones cifradas.

Los tres lugares donde Irene encontró `gestor123` son los tres errores clásicos:

- **En el código.** Todo el que puede leer el repositorio, y toda copia que se haga de él, tiene la clave. Y la historia de Git la recuerda aunque se borre la línea mañana.
- **En la base de datos, en texto plano.** Quien consigue una copia de la base, o una consulta de solo lectura mal protegida, se lleva las claves de todas las OLT junto con el inventario.
- **En los registros.** Los registros se copian a otros sistemas, se mandan por correo cuando hay un problema y se guardan meses. Un secreto en un registro está en todas partes.

La solución es una **bóveda de secretos** (*secrets vault*): un servicio aparte cuyo único trabajo es guardar secretos cifrados y entregarlos, uno a uno, a quien demuestre que tiene derecho a pedirlos. Son ejemplos públicos del mercado HashiCorp Vault y su derivado abierto OpenBao, y los gestores de secretos de cada nube (AWS Secrets Manager, Azure Key Vault, Google Secret Manager). Todos ofrecen lo mismo en lo esencial:

1. **Los secretos se guardan cifrados** y separados de los datos del gestor. Una copia de la base del gestor no trae ninguna clave.
2. **Cada programa se identifica** ante la bóveda con su propia identidad (un certificado, un rol de la nube o un token de corta vida) y recibe solo los secretos de su **ruta** (*path*). El colector lee `olt/lectura/*`; el trabajador, `olt/escritura/*`.
3. **El secreto se entrega con un arriendo** (*lease*): vale por un tiempo y después hay que volver a pedirlo. Si un trabajador queda comprometido, el daño dura lo que dura su arriendo.
4. **Cada entrega queda anotada**: qué identidad pidió qué secreto y cuándo.
5. **Rotar es fácil**: se cambia la clave en un solo lugar y todos los programas la reciben en su próximo pedido.

*Diagrama: **Un comando con credencial prestada y auditado.** Cuatro participantes: el trabajador del gestor, la bóveda, la OLT `OLT-NORTE-1` y el registro de auditoría; el tiempo corre hacia abajo. ① El trabajador toma de la cola el trabajo de una orden y se presenta ante la bóveda con su identidad. ② La bóveda revisa que esa identidad puede leer la ruta de escritura de esa OLT y ③ le entrega usuario y clave con un arriendo de quince minutos. ④ El trabajador abre la sesión SSH y ⑤ envía el comando; ⑥ la OLT responde. ⑦ El trabajador escribe en el registro quién pidió, por qué orden, el comando enviado (sin la clave) y la respuesta. ⑧ Al vencer el arriendo, el trabajador tiene que volver a pedir la credencial, y la bóveda vuelve a revisar si puede. A la derecha, las tres fases: obtener la credencial, usarla y dejar constancia.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-2))

### Rotar sin dolor y separar lectura de escritura

Una bóveda vale poco si la clave de la OLT es la misma desde hace cuatro años. **Rotar** (*rotate*) es cambiarla cada cierto tiempo y cada vez que alguien que la conocía se va del equipo. El gestor puede hacerlo él mismo con un trabajo programado: entra a la OLT con la clave vigente, crea la nueva, comprueba que funciona con una segunda conexión, la guarda en la bóveda y recién entonces borra la vieja. Es la misma lógica de pasos verificables y vuelta atrás del [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html): si la comprobación falla, la clave vieja sigue en su lugar y nada se rompe.

La segunda idea es tener **dos cuentas por OLT**: una de solo lectura para el colector y para las pantallas de diagnóstico, y otra que puede configurar, solo para los trabajadores. Casi todas las OLT permiten usuarios con distintos niveles de privilegio (cómo se configuran está en el capítulo de [seguridad del acceso de «OLT»](https://aaramirez.github.io/olt/10-seguridad-del-acceso.html)). Así, si alguien abusa del colector, que corre todo el día y habla con todas las OLT, solo puede mirar.

Dos detalles que se olvidan. La configuración que el gestor lee para reconciliar (capítulo 11) trae los usuarios de la OLT, sus claves cifradas y las comunidades SNMP: esas copias son tan sensibles como los secretos y se guardan con el mismo cuidado. Y los comandos que llevan un dato secreto, como la clave de una cuenta de voz que se le carga a una ONT, se anotan en el registro con ese dato tachado (`****`).

### Práctica (en la terminal): Guarda la clave de la OLT simulada fuera del código

Vas a guardar la credencial de laboratorio de la OLT simulada (`gestor123`) en el almacén de claves de tu sistema operativo con **keyring**, una biblioteca libre de Python, y leerla desde un programa sin escribirla en ningún archivo. Necesitas Python 3.11 o más nuevo. Todo queda en tu computadora y al final lo borras. El comando `keyring set` te pide la clave sin mostrarla: escribe `gestor123` y Enter.

```
# Windows (PowerShell)
python -m pip install keyring
python -m keyring set gestor-olt OLT-NORTE-1
python -c "import keyring; c = keyring.get_password('gestor-olt', 'OLT-NORTE-1'); print('largo', len(c), 'termina en', c[-2:])"
cmdkey /list:gestor-olt
python -m keyring del gestor-olt OLT-NORTE-1

# macOS
python3 -m pip install keyring
python3 -m keyring set gestor-olt OLT-NORTE-1
python3 -c "import keyring; c = keyring.get_password('gestor-olt', 'OLT-NORTE-1'); print('largo', len(c), 'termina en', c[-2:])"
security find-generic-password -s gestor-olt
python3 -m keyring del gestor-olt OLT-NORTE-1

# Linux
python3 -m pip install keyring
python3 -m keyring set gestor-olt OLT-NORTE-1
python3 -c "import keyring; c = keyring.get_password('gestor-olt', 'OLT-NORTE-1'); print('largo', len(c), 'termina en', c[-2:])"
python3 -m keyring del gestor-olt OLT-NORTE-1
```

1. Después del `set`, corre la lectura: el programa obtiene la clave sin que aparezca en tu código ni en tu terminal, y solo muestra su largo y sus dos últimos caracteres, que es lo más que debería mostrar un registro.
2. Mira dónde quedó: en Windows, el Administrador de credenciales (`cmdkey` la lista sin mostrar la clave); en macOS, el llavero (*Keychain*); en Linux, el servicio de secretos del escritorio (en un servidor sin escritorio, keyring no tiene dónde guardarla y avisa con un error).
3. Si tienes el código del curso (`gestor-olt-ejemplo`), busca de dónde sale la clave con que se conecta el *driver*: `gestor/drivers/marca_a.py` le pasa `self.clave` a la consola, y esa clave llega del constructor de `Driver`, en `gestor/drivers/base.py`, con el valor por omisión `gestor123`. Piensa cómo cambiarías esa línea para que la pida con `keyring.get_password` o a una bóveda. Mira también `gestor/drivers/consola.py`: acepta cualquier clave de equipo (`paramiko.AutoAddPolicy()`), algo que solo se admite con la OLT simulada, cuya clave cambia en cada arranque; con una OLT real, la clave del equipo se verifica contra una lista conocida.
4. Borra la credencial con el último comando.

**Qué observar:** que el programa usa la clave sin que esté escrita en ningún archivo que puedas subir a un repositorio, y que el almacén del sistema la guarda cifrada con tu sesión de usuario. Un servidor de producción no usa el llavero de una persona sino una bóveda con identidades por programa, arriendos y registro de cada entrega, pero la regla es la misma: el código sabe **dónde** pedir la clave, nunca **cuál** es.

## Roles y permisos: quién ve, quién autoriza, quién cambia planes y quién borra

La segunda capa responde a «¿qué puede hacer quien entra?». La respuesta clásica es el **control de acceso basado en roles**, **RBAC** (*Role-Based Access Control*): los permisos no se le dan a cada persona sino a un **rol** (*role*), y cada persona recibe uno o más roles. Cuando Lucía entra a atención, recibe el rol de atención y con él todo lo que necesita; cuando cambia de área, se le cambia el rol y no hay que revisar permiso por permiso.

La regla que ordena todo es el **principio de mínimo privilegio** (*principle of least privilege*): cada rol tiene lo justo para su trabajo y nada más. En un gestor de OLT, los permisos se piensan por lo que puede romper cada acción:

| Permiso | Qué permite | Qué puede romper |
|---|---|---|
| Ver | Inventario, estado y alarmas | Nada en la red; sí puede exponer datos de clientes |
| Diagnosticar | Leer potencias y la tabla de ONT de un puerto en vivo | Carga sobre la OLT si se abusa (capítulo 14) |
| Autorizar ONT | Dar de alta una ONT descubierta con su orden | Una ONT ajena dentro de la red |
| Cambiar plan | Aplicar otra plantilla a una ONT | Servicios mal configurados, a una casa por vez |
| Borrar ONT | Quitar una ONT de la OLT | Una casa sin servicio, o 64 si se borra un puerto |
| Cambiar plantillas | Editar un plan que usan miles de clientes | Miles de casas a la vez (capítulo 9) |
| Administrar | Usuarios, roles y conexiones a las OLT | Todo lo anterior |

Con esa tabla, el equipo de Fibra Ejemplo armó cinco perfiles. **Atención** (Lucía) ve y diagnostica: con eso resuelve casi todas las llamadas. **NOC** (Daniela y Rodrigo) ve, diagnostica y, en una emergencia, puede borrar o volver a autorizar una ONT. El **técnico de campo** (Jorge) autoriza la ONT de la casa que está instalando, desde la aplicación de su teléfono. **Desarrollo** (Tomás) hace de todo en el ambiente de pruebas y en producción solo puede ver. Y la **integración con el OSS**, que no es una persona sino un sistema, autoriza, cambia planes y borra, pero solo a través de la API y siempre con una orden.

Tres refinamientos hacen que los roles sirvan de verdad:

- **El alcance** (*scope*). Un permiso no es «borrar», sino «borrar en estas OLT». Jorge puede autorizar en las OLT de la central donde trabaja hoy; la integración del OSS, en todas.
- **Las cuentas de servicio** (*service accounts*). Cada sistema que le habla al gestor tiene su propia cuenta, con su propia clave de API, en lugar de compartir la de una persona. Así el registro distingue a Daniela del OSS.
- **El segundo factor y las aprobaciones.** Para entrar a la pantalla, **MFA** (*Multi-Factor Authentication*, autenticación de varios factores): la clave y algo más, como un código del teléfono. Y para lo que tiene un radio de daño grande, como cambiar una plantilla de miles de clientes o borrar un puerto entero, el **principio de cuatro ojos** (*four-eyes principle*): una persona lo pide y otra lo aprueba.

En el código, la regla es una sola: **el permiso se revisa en el servidor, en cada pedido**. Ocultar el botón «Borrar» en la pantalla es comodidad, no seguridad: cualquiera puede llamar a la API directo. En el esqueleto del curso, cada ruta de FastAPI de `gestor/api.py` debería pasar por una dependencia que lea el usuario del pedido, busque sus roles y responda `403 Forbidden` (prohibido) si no alcanzan, antes de poner nada en la cola.

> **Laboratorio interactivo: Matriz de roles**
>
> Marca o desmarca los permisos de cada uno de los cinco perfiles, o empieza con un preajuste. Abajo, nueve situaciones reales del día: mira cuáles quedan permitidas y cuáles bloqueadas, cuál es el peor daño que puede hacer una clave robada de cada perfil y qué tareas necesarias dejaste sin dueño.
>
> Situaciones del día: en verde, las que salen como deberían; en rojo, una tarea necesaria bloqueada o un abuso permitido.
>
> Peor daño posible si alguien roba la clave de cada perfil:
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-lab-1

## Auditoría de cada comando: quién pidió qué, qué se envió y qué respondió la OLT

La tercera capa es la memoria. Un **registro de auditoría** (*audit log*) es la lista ordenada de todo lo que el gestor hizo y de quién se lo pidió. No es lo mismo que el registro de depuración que miran los desarrolladores: aquel se escribe para encontrar errores y se puede borrar; este se escribe para responder preguntas de personas, a veces meses después, y nadie lo puede cambiar.

Cada entrada de un buen registro contesta seis preguntas:

1. **Quién**: la persona o la cuenta de servicio, nunca «admin» ni un usuario compartido.
2. **En nombre de qué**: la orden de servicio (`OS-…`), el ticket o la pantalla desde donde se pidió.
3. **Qué intención**: la acción del gestor, en su idioma («borrar ONT 0/5/6/12»).
4. **Qué se envió**: los comandos exactos que el *driver* mandó a la OLT, con los secretos tachados.
5. **Qué respondió**: la respuesta de la OLT y el resultado («éxito», «rechazado», «sin respuesta»).
6. **Desde dónde y cuándo**: la dirección IP, la sesión y la hora, con los relojes sincronizados por **NTP** (*Network Time Protocol*, protocolo de tiempo de red) y en una sola zona horaria, o en UTC.

Una entrada del registro del gestor de Fibra Ejemplo, en el formato de una línea por evento que usan muchos sistemas, se ve así:

```
{"hora": "2026-11-18T02:59:41Z", "quien": "api:oss", "orden": "OS-81307",
 "accion": "borrar", "olt": "OLT-NORTE-1", "posicion": "0/5/6/12",
 "comandos": ["config", "ont delete 0/5/6 12"], "respuesta": "success",
 "origen": "10.10.3.5", "trabajo": "t-55190", "previo": "9f2c…e1a0"}
```

El último campo es el truco para que nadie pueda cambiar el registro sin que se note. Cada entrada guarda la huella, un **hash** (resumen criptográfico), de la entrada anterior: si alguien borra o edita una línea del medio, las huellas que siguen dejan de coincidir. Además, el registro se guarda en un lugar donde solo se puede agregar (*append-only*), fuera del servidor del gestor, y se copia a la plataforma de seguridad del operador.

### Lo que pasa por fuera del gestor

El registro del gestor solo ve lo que pasa por el gestor. Si un técnico entra a la consola de la OLT con su propio usuario, el gestor no se entera; lo descubre después como **deriva** (*drift*), en la reconciliación del [capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html), sin saber quién fue. Por eso la auditoría se completa en la propia OLT: que cada persona entre con su usuario, que la OLT pregunte a un servidor central de autenticación como **TACACS+** (*Terminal Access Controller Access-Control System Plus*, sistema de control de acceso para terminales, de la [RFC 8907](https://www.rfc-editor.org/rfc/rfc8907), a fondo en [«RADIUS y AAA»](https://aaramirez.github.io/radius-y-aaa/temario.html)), que ese servidor anote cada comando, y que la OLT mande sus eventos por **syslog** (el diario de eventos de cada equipo). Con los dos registros, el del gestor y el de la OLT, cada cambio tiene dueño.

Ahora ponlo a prueba con un caso del NOC.

> **Laboratorio interactivo: Auditoría: la ONT de las tres de la mañana**
>
> La ONT de la casa 409 (`0/5/6/12` de la `OLT-NORTE-1`) dejó de funcionar a las 3:00. Filtra el registro de la noche por OLT, por posición, por tipo de acción o por hora, y haz clic en la entrada que crees que la apagó. Después activa «solo el registro de la OLT» y mira cuánto se puede averiguar sin el registro del gestor.
>
> El registro junta el del gestor con lo que la OLT manda por syslog. Borde rojo: escribe en la OLT. Borde azul: un evento del colector. Haz clic en la entrada que crees que apagó la ONT de la casa 409.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-lab-2

> **Un caso real.** Un operador FTTH de la región descubrió una mañana que una OLT completa tenía los perfiles de velocidad cambiados. Nadie lo había pedido. El gestor no mostraba nada, porque el cambio no había pasado por él. La OLT sí lo tenía en su registro, pero el usuario que lo había hecho era `admin`, la cuenta que compartían el área de red, dos contratistas y un script viejo. Tardaron dos días en reconstruir lo que pasó, a fuerza de cruzar horarios de conexión a la VPN. Después de eso, el operador eliminó las cuentas compartidas de todas las OLT, pasó la autenticación de las personas a un servidor central con registro de comandos y dejó al gestor como única cuenta de servicio autorizada a configurar.

## Llegar a las OLT: redes de gestión, túneles y agentes dentro de la red del operador

Hasta aquí se protegió quién usa el gestor. Falta el camino entre el gestor y las OLT. Una OLT no debería poder recibir conexiones de configuración desde cualquier lugar: solo desde las direcciones del gestor y de unas pocas máquinas autorizadas.

La base es la **red de gestión** (*management network*): una red separada de la de los clientes, por donde viajan solo las conexiones de administración. En Fibra Ejemplo es `10.10.0.0/16`. Cada OLT tiene su dirección de gestión en esa red, y un **cortafuegos** (*firewall*) en la entrada solo deja pasar, hacia esas direcciones, lo que viene de las máquinas del gestor y a los puertos que hacen falta: SSH (22), NETCONF (830), SNMP (161 y, de vuelta, los *traps* al 162). Ninguna OLT es alcanzable desde Internet ni desde la red de los clientes. (La OLT simulada del curso usa puertos altos como 2201 u 8301 solo para no pedir permisos en tu computadora.)

Con esa base, hay tres formas de que el gestor llegue a las OLT, según dónde viva:

- **Directo por la red de gestión.** Si el gestor corre en el centro de datos del operador, se conecta a la red de gestión como cualquier otro sistema de administración. Es lo más simple.
- **Por un túnel.** Si el gestor corre en otro sitio, por ejemplo en una nube, se une a la red de gestión con una **VPN** (*Virtual Private Network*, red privada virtual), un túnel cifrado entre los dos lugares. Funciona, pero abre una puerta permanente entre la nube y la red de las OLT, y hay que vigilar quién más puede usarla.
- **Con un agente dentro de la red.** Un programa pequeño, el **agente** (*agent*), corre en una máquina dentro de la red de gestión del operador. El agente **llama hacia afuera** al gestor, con una conexión cifrada en la que los dos se identifican con certificados, recibe por ella los trabajos y los ejecuta contra las OLT locales. No hay que abrir ningún puerto de entrada en la red del operador: es la misma idea del equipo que llama primero en TR-069. Así trabajan muchos gestores que se ofrecen como servicio en la nube.

Para las personas que necesitan entrar a mano a una OLT, el camino recomendado es un **bastión** (*bastion host* o *jump host*): una sola máquina de entrada, con MFA, desde la que se salta a las OLT y que graba cada sesión. Nadie entra a la red de gestión desde su computadora.

*Diagrama: **Tres caminos hasta las OLT.** Tres franjas. Arriba, el gestor en el centro de datos de Fibra Ejemplo: pasa por el cortafuegos de la red de gestión `10.10.0.0/16` y llega a las OLT de la central Norte por SSH, NETCONF y SNMP. En el medio, el gestor en una nube: un túnel VPN cruza Internet y entra a la misma red de gestión. Abajo, el gestor en la nube con un agente: el agente vive dentro de la red de gestión, abre una conexión cifrada hacia afuera (la flecha sale de la red del operador) y por ella recibe los trabajos; el cortafuegos no tiene ningún puerto abierto hacia adentro. A la derecha de cada franja, qué hay que abrir en la red del operador y qué pasa si se roba la credencial de ese camino. En las tres, las personas entran por el bastión, con MFA y sesión grabada.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-3))

Cuál conviene depende de dónde viva el gestor y de quién lo opere. Lo que no cambia es que la credencial del camino (la del túnel o el certificado del agente) es otro secreto de la bóveda, con su rotación y su registro, y que el agente solo debería aceptar trabajos para las OLT de su propia red.

## Multi-cliente: cuando el gestor es un servicio en la nube para muchos operadores

Hasta aquí el gestor era de Fibra Ejemplo y para Fibra Ejemplo. Pero muchos gestores del mercado, SmartOLT entre los ejemplos públicos, se venden como servicio: una sola instalación en la nube atiende a cientos de operadores pequeños, cada uno con sus OLT. Esa forma se llama **multi-cliente** (*multi-tenant*), y a cada operador se le dice **inquilino** (*tenant*).

Al lector de este curso le interesa por dos razones: porque puede tocarle evaluar uno de esos servicios, y porque un operador grande a veces termina ofreciendo su gestor a otros, por ejemplo a operadores más chicos que alquilan su red. En los dos casos aparece un riesgo nuevo: que un operador vea, o peor, cambie, los datos o las OLT de otro. Imagina dos inquilinos inventados, «Red Río Claro» y «Cable Montaña», en el mismo gestor que Fibra Ejemplo. Si un agente de atención de Río Claro busca una ONT por número de serie y la consulta no filtra por inquilino, puede ver la potencia, el plan y la dirección de una casa de Las Acacias.

El error casi nunca es grande ni visible. Es una consulta a la base de datos a la que le falta un `WHERE operador_id = …`, o una ruta de la API como `GET /api/onts/8812` que devuelve la ONT 8812 sin comprobar que es del inquilino del usuario. **OWASP**, el proyecto abierto de seguridad de aplicaciones web, pone esta falla, el **control de acceso roto** (*broken access control*), en el primer lugar de su lista de los diez riesgos más comunes.

Hay tres formas de separar los datos, de más aislada a más compartida:

- **Una base de datos por inquilino.** El aislamiento más fuerte y el más caro de operar: cientos de bases que actualizar y respaldar.
- **Un esquema por inquilino** dentro de la misma base. Un término medio.
- **Tablas compartidas con una columna de inquilino** en cada fila. Lo más barato y lo más común, y lo que más depende de que nadie olvide el filtro.

*Diagrama: **Tres formas de separar a los inquilinos.** Tres columnas: una base de datos por inquilino, un esquema por inquilino y tablas compartidas con la columna `operador_id`. En cada una, cómo se ven las ONT de Fibra Ejemplo, Red Río Claro y Cable Montaña. Debajo, cuatro filas de comparación: qué tan aislados quedan, cuánto cuesta operar cien inquilinos, qué pasa si un programador olvida el filtro en una consulta y cuál es la defensa que falta en cada caso. En la tercera columna, la seguridad por fila de la base aparece como la red que atrapa el filtro olvidado.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-diagrama-4))

Con tablas compartidas, la defensa no puede depender de que cada programador se acuerde del filtro en cada consulta. Se ponen varias redes, una debajo de otra:

1. **El filtro en una sola capa.** Toda lectura de la base pasa por una capa de acceso a datos que agrega el inquilino de la sesión, y nadie escribe consultas sueltas.
2. **La seguridad por fila en la base.** Bases como PostgreSQL ofrecen **RLS** (*Row-Level Security*, seguridad a nivel de fila): una política dice que cada sesión solo ve las filas de su `operador_id`, aunque la consulta lo olvide.
3. **Comprobar la pertenencia en cada objeto.** Antes de devolver la ONT 8812 o de encolar un trabajo sobre ella, la API comprueba que esa ONT es del inquilino del usuario; si no, responde `404` (no encontrada), para no confirmar siquiera que existe.
4. **Secretos y trabajadores separados.** Las claves de las OLT de cada inquilino viven en su propia ruta de la bóveda (`inquilinos/rio-claro/olt/…`), y un trabajador que atiende a Río Claro no puede pedir las de Cable Montaña.
5. **Pruebas que intentan cruzar.** La batería de pruebas incluye casos que, con un usuario de un inquilino, piden datos de otro y esperan un rechazo.

> **Laboratorio interactivo: Fuga entre clientes**
>
> Eres un agente de atención de Red Río Claro en un gestor que atiende a tres operadores. Elige una consulta y quita o pon cada defensa: el filtro de inquilino en la consulta, la seguridad por fila de la base y la comprobación de pertenencia en la API. Mira qué filas aparecen y cuáles son de otro operador.
>
> Red Río Claro y Cable Montaña son operadores inventados que comparten el gestor con Fibra Ejemplo. Prueba quitar el filtro de la consulta: es el olvido más común.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/15-seguridad.html#15-lab-3

> **En la práctica.** Si tu operador evalúa un gestor que se ofrece como servicio, estas preguntas separan a un proveedor serio de uno que no pensó en el tema: ¿dónde y cómo se guardan las claves de nuestras OLT, y quién de su equipo puede verlas? ¿Cómo llega el servicio a nuestras OLT: hay que abrirle puertos o usa un agente que llama hacia afuera? ¿Cómo separan nuestros datos de los de otros clientes, y cómo lo prueban? ¿Podemos descargar el registro de auditoría con cada comando enviado a nuestras OLT? ¿Qué pasa con nuestros datos y nuestras claves si dejamos el servicio? Las respuestas valen tanto como el precio por ONT del [capítulo 1](https://aaramirez.github.io/gestores-de-olt/01-que-es-un-gestor-de-olt.html).

## La seguridad de la OLT misma y la de las aplicaciones en general

Este capítulo cubrió lo que es propio de un gestor de OLT. Dos temas vecinos tienen su propio dueño en la biblioteca y aquí solo se nombran.

**La seguridad de la OLT misma**: sus usuarios y niveles de privilegio, SSH en lugar de Telnet, listas de acceso a su plano de gestión, el aislamiento entre los clientes de un mismo puerto y la identificación de cada línea están en el capítulo de [seguridad del acceso de «OLT»](https://aaramirez.github.io/olt/10-seguridad-del-acceso.html). Un gestor bien protegido sirve de poco si la OLT acepta Telnet desde cualquier dirección con la clave de fábrica.

**La seguridad de las aplicaciones en general**: autenticación y sesiones, inyección de SQL, cifrado, dependencias con fallas conocidas y respuesta a incidentes, están en [«Seguridad informática»](https://aaramirez.github.io/seguridad-informatica/temario.html). El gestor es una aplicación web con una API y una base de datos, y todo eso le aplica. Y la visión de conjunto de la seguridad en un operador, de la planta física a la regulación, está en el capítulo 32 de [Cómo funciona un telco](https://aaramirez.github.io/telco/32-seguridad-en-un-telco.html).

Volvamos al lunes de Irene. El gestor salió a producción tres semanas después de lo previsto, con tres cambios: las claves de las veinte OLT en una bóveda, con una cuenta de lectura y otra de escritura por OLT; cinco roles con MFA y la API revisando permisos en cada pedido; y un registro de auditoría encadenado, guardado fuera del servidor, que la primera semana ya sirvió para responder una pregunta del NOC en dos minutos. Valentina lo resumió en la reunión de cierre: el gestor no se volvió más lento ni más difícil de usar; se volvió más difícil de usar mal.

La idea con la que termina este capítulo es la del llavero maestro: **ninguna credencial a la vista, cada acción con un dueño y un registro, y cada cliente encerrado en sus datos.**

### Pruébate

- **¿Por qué un secreto en un registro de depuración es tan grave como uno en el código?**
  Respuesta: Porque los registros se copian a otros sistemas, se adjuntan a tickets y correos y se guardan por meses; el secreto termina en muchos lugares que nadie controla.
- **¿Qué ganas al darle al colector una cuenta de solo lectura en cada OLT, distinta de la de los trabajadores?**
  Respuesta: Que si alguien abusa del colector, que habla con todas las OLT todo el día, solo puede mirar: no puede borrar ni cambiar nada.
- **El botón «Borrar» no aparece en la pantalla de atención. ¿Eso basta para que atención no pueda borrar?**
  Respuesta: No. Cualquiera puede llamar a la API directo; el permiso tiene que revisarse en el servidor, en cada pedido, y responder 403 si no alcanza.
- **¿Qué seis preguntas responde una entrada de auditoría completa?**
  Respuesta: Quién, en nombre de qué orden o ticket, qué intención, qué comandos se enviaron, qué respondió la OLT, y desde dónde y cuándo.
- **¿Por qué un agente dentro de la red del operador evita abrir puertos de entrada?**
  Respuesta: Porque es el agente el que llama hacia afuera al gestor y recibe los trabajos por esa conexión; el cortafuegos solo deja salir, como el equipo que llama primero en TR-069.
- **En un gestor multi-cliente con tablas compartidas, un programador olvidó el filtro de inquilino en una consulta. ¿Qué defensa evita la fuga?**
  Respuesta: La seguridad por fila de la base (RLS), que solo deja ver a cada sesión las filas de su inquilino aunque la consulta no filtre; y la comprobación de pertenencia en la API para los pedidos por identificador.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un HSM (módulo de seguridad de hardware) y por qué algunas bóvedas guardan ahí su llave maestra?
   Pista: busca «Hardware Security Module» y «auto-unseal».
2. ¿Cómo funciona la autenticación mutua con certificados (mTLS) y qué tiene que pasar para que un agente y un gestor confíen uno en el otro?
   Pista: busca «mutual TLS autoridad certificadora».
3. ¿Qué es un SIEM y qué hace con los registros de auditoría que recibe de muchos sistemas?
   Pista: busca «Security Information and Event Management correlación».
4. ¿Qué propiedades de una función de hash como SHA-256 hacen que una cadena de huellas delate un registro editado?
   Pista: busca «resistencia a colisiones» y «hash chain».
5. ¿Qué diferencia hay entre RBAC y el control de acceso basado en atributos (ABAC), y cuándo conviene cada uno?
   Pista: busca «ABAC NIST SP 800-162».

### Para saber más

- [Seguridad del acceso, capítulo 10 de «OLT: la cabecera de la red de fibra»](https://aaramirez.github.io/olt/10-seguridad-del-acceso.html) · lectura
- [Secrets Management Cheat Sheet (OWASP, inglés)](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) · referencia
- [Logging Cheat Sheet (OWASP, inglés)](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) · referencia
- [A01: Broken Access Control, OWASP Top 10 (inglés)](https://owasp.org/Top10/A01_2021-Broken_Access_Control/) · referencia
- [Row Security Policies, documentación de PostgreSQL (inglés)](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) · referencia
- [RFC 8907: The TACACS+ Protocol (inglés)](https://www.rfc-editor.org/rfc/rfc8907) · norma
