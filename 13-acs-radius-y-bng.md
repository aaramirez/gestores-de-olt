---
titulo: "Con el ACS y el BNG: el alta completa entre sistemas"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 13 de 16"
url: https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Con el ACS y el BNG: el alta completa entre sistemas

*Una ONT en línea todavía no es un cliente navegando. Falta que el ACS configure el equipo de la casa y que el BNG le abra la sesión. Este capítulo sigue el alta de Carmen por los tres sistemas, muestra qué dato comparte el gestor con cada uno y en qué orden, y qué pasa cuando la llave común se rompe.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html.

Martes, 10:42. Jorge conecta la ONT de la casa 214 en Las Acacias y, en el tablero del gestor, la posición `0/5/3/5` de la `OLT-NORTE-1` pasa a verde: la ONT `EJMP0002D214` está en línea, con −21,4 dBm. El gestor cerró su trabajo en once segundos. Carmen, sin embargo, mira su celular y no ve ninguna red con su nombre, y el teléfono de la casa no tiene tono.

Valentina, la líder técnica del gestor, recibe el mensaje de Jorge: «la ONT está verde y la casa no tiene nada». Tiene razón y no la tiene. El gestor hizo su parte. Lo que falta no está en la OLT: está en otros dos sistemas que todavía no se enteraron, o que se enteraron mal. Este capítulo trata de esos dos sistemas, de lo que el gestor les cuenta y de lo único que comparten todos: una llave.

## Las tres mitades del alta

Un alta de fibra deja tres cosas hechas, en tres lugares:

1. **La ONT en la OLT.** La OLT reconoce el número de serie, le da un lugar en el puerto, le arma sus canales y sus **VLAN** (*Virtual LAN*, red local virtual), las etiquetas que separan Internet, voz y gestión. Es el trabajo del gestor y de todo lo que vimos hasta aquí.
2. **El equipo en el ACS.** El **ACS** (*Auto Configuration Server*, servidor de autoconfiguración) configura lo que está dentro de la casa: el nombre y la clave del Wi-Fi, la cuenta de la línea de voz, la versión de firmware.
3. **La sesión en el BNG.** El **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) es el router que abre la sesión de cada casa, le da su dirección IP y le aplica la velocidad del plan. Antes de abrirla le pregunta a **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), el servidor que sabe qué plan tiene cada línea.

Se les dice «mitades» aunque sean tres porque ninguna alcanza sola. Una ONT en línea sin sesión tiene luz y no navega. Una sesión sin ACS navega con el Wi-Fi de fábrica y sin teléfono. Un ACS listo sin ONT en la OLT espera una llamada que nunca llega.

> **Imagínalo así.** Piensa en un huésped que llega a un hotel. La recepción activa la tarjeta de la puerta: sin eso no entra a la habitación. El servicio de habitaciones la deja como el huésped la pidió: almohadas, minibar, la cuna del bebé. La central telefónica habilita la línea de la habitación y le asigna un número de cuenta para los cargos. Son tres áreas que no se conocen entre sí, pero las tres trabajan sobre el mismo dato: el número de la habitación. Si la recepción anota la 214 y el servicio de habitaciones prepara la 241, el huésped entra a una pieza vacía.

En Fibra Ejemplo, la recepción es el gestor de OLT, el servicio de habitaciones es el ACS y la central telefónica es RADIUS con el BNG. El número de la habitación, como verás, son en realidad dos números: el de serie de la ONT y la posición de la línea.

*Diagrama: **Tres sistemas, tres mitades, una casa.** Abajo, la red: la ONT de la casa 214, la fibra hasta la `OLT-NORTE-1` y el enlace hasta `BNG-NORTE-1`. Arriba de cada equipo, el sistema que lo configura, cada uno con su color: el ACS configura la ONT por dentro (Wi-Fi y voz), el gestor configura la OLT (la ONT en el puerto `0/5/3/5`) y RADIUS le dice al BNG qué plan tiene la línea. Sobre los tres, el OSS con la orden `OS-77120`, que reparte el trabajo. Cada caja dice, abajo, la llave con que encuentra a Carmen: el número de serie en el gestor y el ACS, la identificación de la línea en RADIUS.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-1))

### Quién reparte el trabajo

Alguien tiene que repartir el trabajo. En Fibra Ejemplo lo hace el **OSS** (*Operations Support System*, sistema de soporte de operaciones), con su **orquestador**, la pieza que convierte una orden del negocio en pasos sobre cada sistema y lleva la cuenta de cuáles terminaron. Cómo se diseña esa pieza está en el curso [OSS](https://aaramirez.github.io/oss/temario.html); aquí importa una regla de diseño que Valentina defendió desde el primer día: **el gestor de OLT no configura el ACS ni RADIUS**. Recibe su parte por su API (capítulo 12, [La API del gestor](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html)), la ejecuta y avisa cuando termina.

El orden que sigue el orquestador para el alta de Carmen, la orden `OS-77120`, es este:

1. **Primero, la OLT.** El orquestador le pide el alta al gestor y espera su aviso.
2. **Después, a la vez, RADIUS y el ACS.** Con el aviso en la mano, crea la cuenta de la línea en RADIUS y la ficha del equipo en el ACS. Las dos cosas son independientes y se hacen en paralelo.
3. **Al final, la verificación.** Comprueba en los tres sistemas que todo quedó como se pidió, y recién entonces cierra la orden.

¿Por qué la OLT primero, si RADIUS y el ACS podrían prepararse antes de que Jorge llegue? Porque la OLT es la que decide un dato que RADIUS necesita: **la posición** de la ONT. Cuando la orden se creó, se sabía la casa, la caja `NAP-ACA-14` y el puerto `0/5/3`, pero no el número que la ONT iba a tener dentro de ese puerto. Ese número lo asigna el gestor al autorizar (capítulo 8, [Autodescubrimiento y autorización](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html)), y en el caso de Carmen fue el 5. Preparar RADIUS antes obliga a adivinarlo.

*Diagrama: **El alta de Carmen entre sistemas.** Siete participantes: el OSS, el gestor, la `OLT-NORTE-1`, la ONT de la casa 214, el ACS, RADIUS y `BNG-NORTE-1`; el tiempo corre hacia abajo. **La OLT primero** (① a ④): el OSS pide el alta, el gestor autoriza `EJMP0002D214` en `0/5/3` con el número 5, la ONT se registra y recibe sus VLAN, y el gestor avisa «en línea» con la posición y la potencia. **RADIUS y el ACS a la vez** (⑤ y ⑥): el OSS crea la cuenta de la línea `OLT-NORTE-1 xpon 0/5/3:5` con `PLAN-500` y la ficha del equipo con el Wi-Fi y la línea `(02) 555-0148`. **La casa se presenta** (⑦ a ⑩): la ONT llama al ACS con `0 BOOTSTRAP` y recibe su configuración; pide dirección por DHCP, la OLT le agrega la línea, el BNG pregunta a RADIUS y entrega `100.64.12.142`. **La verificación** (⑪): el OSS consulta a los tres y cierra la orden. Las flechas rosadas son de aplicación (APIs, TR-069, RADIUS, DHCP); las verdes, de la capa de enlace entre la OLT y la ONT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-2))

Recorre esa secuencia en el laboratorio. Cambia el orden de los pasos, rompe una de las llaves y mira en qué estado queda Carmen.

> **Laboratorio interactivo: El alta completa**
>
> Elige el orden de los pasos y, si quieres, una falla. Avanza paso a paso y mira, en cada sistema, qué quedó hecho y qué espera. Abajo, el estado de la casa de Carmen: sin luz, con luz y sin Internet, navegando sin su Wi-Fi o con el servicio completo. Prueba preparar RADIUS antes que la OLT cuando el gestor asigna otro número de ONT, y prueba un ACS que guardó el número de serie en la otra forma.
>
> Los tiempos son de ejemplo. El número de serie del fabricante de la ONT de la marca A se muestra como `MRCA…`.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-lab-1

## TR-069 y el ACS: qué le avisa el gestor y cuándo

El ACS habla con el equipo de la casa con **TR-069** (*Technical Report 069*, informe técnico 069), la norma del Broadband Forum para gestionar equipos a distancia. En una línea: el equipo llama al ACS, se presenta con un mensaje **Inform** que dice quién es y por qué llama, recibe las órdenes pendientes y cuelga. La primera llamada de un equipo nuevo lleva el evento `0 BOOTSTRAP`, y con ese evento el ACS le carga la configuración completa. Todo eso, mensaje por mensaje, está en [Gestión remota de equipos](https://aaramirez.github.io/gestion-remota-de-equipos/temario.html).

Para un gestor de OLT lo importante es que **el ACS no puede hacer nada hasta que la ONT lo llame, y la ONT no puede llamar hasta que la OLT la deje salir**. Para llamar necesita tres cosas que dependen del gestor:

- **Estar en línea en la OLT**, autorizada y con sus canales armados.
- **Un camino de gestión**: el servicio en la VLAN 50, la de gestión de Fibra Ejemplo, por donde la ONT pide su dirección de gestión con **DHCP** (*Dynamic Host Configuration Protocol*, protocolo de configuración dinámica de equipos) y llega al ACS. Ese servicio lo crea la plantilla del plan (capítulo 9, [Plantillas de planes](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html)), igual que los de Internet y voz.
- **La dirección del ACS.** Muchas ONT la reciben del DHCP de gestión. Otras la reciben de la propia OLT por **OMCI** (*ONT Management and Control Interface*, interfaz de gestión y control de la ONT), el canal con que la OLT configura la ONT por dentro. En ese caso, la dirección del ACS también es un dato de la plantilla que el gestor aplica.

### El aviso

Cuando termina, el gestor publica un **evento** (*event*): un mensaje corto que dice qué pasó, sin pedirle nada a nadie. El de Carmen, tal como lo emite el gestor de Fibra Ejemplo, se ve así:

```
{
  "evento": "ont.en_linea",
  "orden": "OS-77120",
  "serie": "EJMP0002D214",
  "olt": "OLT-NORTE-1",
  "posicion": "0/5/3/5",
  "linea": "OLT-NORTE-1 xpon 0/5/3:5",
  "plan": "hogar-500-voz",
  "potencia_dbm": -21.4,
  "hora": "2026-11-24T10:42:31-04:00"
}
```

Tres decisiones de diseño viven en ese mensaje:

- **Se avisa al terminar, no al empezar.** «Mandé el comando» no sirve para nada aguas abajo. El evento sale cuando el gestor leyó la ONT en estado operativo, después de escribir (capítulo 3, la regla de leer después de escribir).
- **Lleva lo que el gestor sabe y nadie más.** La posición asignada, la identificación de la línea ya armada y la potencia medida. El nombre de Carmen, su Wi-Fi o su número de teléfono no van: no son del gestor.
- **No tiene destinatario.** El gestor no sabe si lo escucha el orquestador, el ACS, el tablero de atención o los tres. Puede publicarlo en un llamado de vuelta a una dirección registrada (*webhook*), el mismo aviso al terminar del capítulo 12, o en un **bus de mensajes** (*message bus*), un buzón compartido donde cada sistema publica y cada interesado lee; Apache Kafka y RabbitMQ son ejemplos públicos.

Con ese evento, el orquestador le crea al ACS la ficha del equipo: «cuando se presente este equipo, cárgale este Wi-Fi y esta línea de voz». El ACS la guarda y espera. Unos segundos después, la ONT de Carmen consigue su dirección de gestión, llama con `0 BOOTSTRAP`, y el ACS la reconoce. Para reconocerla, sin embargo, necesita saber que el equipo que llama es el de la casa 214. Y ahí aparece el problema de la llave.

## El número de serie como llave común

Los tres sistemas tienen una ficha de la ONT de Carmen, y en cada ficha hay un número de serie. El problema es que no siempre es el mismo número, ni está escrito igual.

**El gestor** conoce el **número de serie GPON** (*GPON serial number*), el que la ONT usa para presentarse ante la OLT: `EJMP0002D214`, cuatro letras del fabricante y ocho dígitos hexadecimales del equipo. Lo usa para autorizarla y lo guarda en su inventario como identificador estable de la ONT (capítulo 7, [El modelo de datos](https://aaramirez.github.io/gestores-de-olt/07-modelo-de-datos.html)).

**La OLT**, según la marca y la pantalla, muestra ese mismo número de dos formas: `EJMP0002D214` o `454A4D500002D214`, con las cuatro letras pasadas a hexadecimal (`E` es `45`, `J` es `4A`, `M` es `4D` y `P` es `50`). Las dos son el mismo dato; quien las compara como texto cree que son dos equipos distintos.

**El ACS** identifica al equipo con lo que trae el Inform: el **OUI** (*Organizationally Unique Identifier*, identificador único de organización) del fabricante, el modelo (*ProductClass*) y un número de serie (*SerialNumber*). Ese número de serie lo elige el fabricante: algunas ONT informan el mismo número GPON, otras su forma hexadecimal y otras un **número de serie del fabricante** (*manufacturer serial*), distinto, que solo está en la etiqueta del equipo. Las ONT de la marca A informan este último, con la forma `MRCA…` que ya viste en «Gestión remota de equipos».

**El inventario** del OSS es el único que conoce todos: cuando el equipo llegó al almacén, alguien escaneó la etiqueta con sus dos códigos de barras, y desde entonces la ficha del activo guarda el número GPON y el del fabricante juntos. Por eso el orquestador, y no el gestor, es quien le dice al ACS qué equipo esperar: el gestor solo conoce el número GPON.

*Diagrama: **La misma ONT en cuatro fichas.** Cuatro tarjetas, una por sistema, con los campos que cada uno guarda de la ONT de Carmen. El inventario del OSS tiene la orden, la casa, la caja `NAP-ACA-14` y los dos números de la etiqueta. El gestor tiene `EJMP0002D214`, la posición `0/5/3/5`, la plantilla y la potencia. El ACS tiene el OUI, el modelo y el número de serie que informa el equipo. RADIUS tiene la línea `OLT-NORTE-1 xpon 0/5/3:5`, el número de serie como identificador remoto, `PLAN-500` y la dirección. Las líneas que unen las tarjetas dicen por qué campo se encuentran: el número GPON une el inventario, el gestor y RADIUS; el número del fabricante une el inventario y el ACS; la posición del gestor se convierte en la línea de RADIUS. Un recuadro naranja marca la trampa: `EJMP0002D214` y `454A4D500002D214` son el mismo número escrito de dos formas.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-3))

### Normalizar antes de comparar

La regla que el equipo de Valentina dejó escrita es sencilla: **cada número de serie se guarda y se compara en una sola forma, la normalizada**, y la conversión se hace una vez, en el borde, cuando el dato entra al sistema. En el gestor, eso es una función de diez líneas que se usa en un solo lugar:

```
import re

def normalizar_serie(texto: str) -> str:
    """Devuelve el número GPON en la forma EJMP0002D214."""
    s = texto.strip().upper().replace("-", "").replace(":", "")
    if re.fullmatch(r"[0-9A-F]{16}", s):          # forma hexadecimal
        letras = bytes.fromhex(s[:8]).decode("ascii")
        if letras.isalpha():
            return letras + s[8:]
    if re.fullmatch(r"[A-Z]{4}[0-9A-F]{8}", s):   # forma con letras
        return s
    raise ValueError(f"número de serie GPON inválido: {texto!r}")
```

Con esa función, `454a4d50-0002d214` y `EJMP0002D214` dan lo mismo, y un número que no es GPON, como el `MRCA…`, se rechaza. En el proyecto del curso, la reconciliación (`gestor/reconciliacion.py`, capítulo 11) normaliza así la configuración de la marca A, que escribe los números en hexadecimal (`sn-auth 454A4D500002D214`), antes de compararla con el inventario.

### Práctica (en la terminal): Las dos formas del número de Carmen y su línea

Vas a pasar el número de serie de Carmen de una forma a la otra y a armar la identificación de su línea a partir de los datos del gestor, como hace el *driver*. Necesitas Python 3 (en Windows se descarga gratis de python.org; en macOS y Linux suele venir instalado). Todo corre en tu computadora y no se conecta a nada.

```
# Windows (PowerShell)
python -c "s='EJMP0002D214'; h=s[:4].encode().hex().upper()+s[4:]; print(h); print(bytes.fromhex(h[:8]).decode()+h[8:])"
python -c "olt,m,r,p,o='OLT-NORTE-1',0,5,3,5; c=f'{olt} xpon {m}/{r}/{p}:{o}'; print(c, len(c)); print('C-VLAN', 1300+o)"

# macOS y Linux
python3 -c "s='EJMP0002D214'; h=s[:4].encode().hex().upper()+s[4:]; print(h); print(bytes.fromhex(h[:8]).decode()+h[8:])"
python3 -c "olt,m,r,p,o='OLT-NORTE-1',0,5,3,5; c=f'{olt} xpon {m}/{r}/{p}:{o}'; print(c, len(c)); print('C-VLAN', 1300+o)"
```

1. Corre la primera línea y compara las dos salidas: son el mismo número en sus dos formas.
2. Cambia `EJMP` por otras cuatro letras cualquiera y mira cómo cambian los primeros ocho caracteres de la forma hexadecimal.
3. Corre la segunda línea. Después cambia `o` de `5` a `6` y mira qué le pasa a la línea y a la C-VLAN.

**Qué observar:** la forma hexadecimal tiene dieciséis caracteres y empieza con `454A4D50`, las letras `EJMP` en código ASCII; los últimos ocho son idénticos en las dos formas. La línea `OLT-NORTE-1 xpon 0/5/3:5` tiene 24 caracteres y sale entera de cinco datos del inventario del gestor: el nombre de la OLT, el marco, la ranura, el puerto y el número de ONT. Si cualquiera de ellos cambia, la línea cambia, y RADIUS ya no reconoce la cuenta.

## La identificación de línea: lo que la OLT agrega para el BNG

Para el BNG, Carmen no tiene usuario ni clave. Las Acacias entra por **IPoE** (*IP over Ethernet*, IP sobre Ethernet): la ONT pide su dirección con DHCP y el BNG la reconoce **por la línea de la que viene**. Esa línea la escribe la OLT: mientras el pedido DHCP sube, le agrega la **opción 82** (*DHCP Relay Agent Information Option*, opción de información del agente de retransmisión, de la [RFC 3046](https://www.rfc-editor.org/rfc/rfc3046)) con dos datos:

- el **identificador del circuito** (*Agent Circuit ID*): `OLT-NORTE-1 xpon 0/5/3:5`, el nombre de la OLT y la posición de la ONT;
- el **identificador remoto** (*Agent Remote ID*): `EJMP0002D214`, el número de serie.

El BNG copia esos dos datos en los atributos `Agent-Circuit-Id` y `Agent-Remote-Id` de la [RFC 4679](https://www.rfc-editor.org/rfc/rfc4679), del Broadband Forum, y le pregunta a RADIUS por el usuario `OLT-NORTE-1 xpon 0/5/3:5`. RADIUS busca la cuenta, encuentra `PLAN-500` y el BNG le da a la casa la dirección `100.64.12.142`. En las redes con **PPPoE** (*Point-to-Point Protocol over Ethernet*, protocolo punto a punto sobre Ethernet) pasa lo mismo con otro nombre: la OLT actúa como **agente intermedio** (*PPPoE Intermediate Agent*) y agrega la misma pareja de datos. Cómo trata el BNG cada sesión está en [BNG](https://aaramirez.github.io/bng/04-ipoe.html); cómo se programa el lado de RADIUS, en [Automatizar el BNG](https://aaramirez.github.io/automatizacion-del-bng/temario.html).

### Por qué esto es asunto del gestor

El formato de esa línea es **configuración de la OLT**, y eso es del gestor. Tres consecuencias:

**El gestor escribe el formato.** Cada marca tiene su comando para decir cómo se arma el identificador del circuito: con el nombre de la OLT o con su dirección IP, con `xpon` o con `gpon`, con barras o con dos puntos. El gestor lo fija en todas las OLT con la misma plantilla y lo verifica en la reconciliación (capítulo 11, [Reconciliación y deriva](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html)). Si una OLT de la marca B escribiera `OLT-NORTE-3 gpon 1/1/3:5` y RADIUS esperara `xpon`, ningún cliente de esa OLT abriría sesión.

**El gestor sabe calcularla.** Tiene el nombre de la OLT y la posición de cada ONT, así que arma la línea exacta y la manda en su evento: el orquestador no adivina el formato de cada marca.

**Todo lo que cambia la posición cambia la cuenta.** Si el gestor mueve la ONT a otro número, si la OLT cambia de nombre o si Jorge pasa la fibra de Carmen a otro puerto, la línea cambia y la cuenta de RADIUS queda apuntando a una línea vacía. Por eso, para el gestor, renombrar una OLT, mover una ONT o reemplazarla son operaciones que **emiten un evento** con la línea vieja y la nueva, para que el orquestador actualice RADIUS. La mudanza del capítulo 12 es el caso extremo: la línea de Carmen cambia de OLT, de central y de todo.

> **Un caso real.** Un operador FTTH de la región decidió ordenar los nombres de sus OLT, que se habían ido bautizando sin regla. Cambió los nombres en el gestor un jueves a la noche y todo siguió funcionando: las sesiones abiertas no se tocan. Pero las OLT empezaron a escribir el nombre nuevo en la opción 82 y, a medida que los equipos se reiniciaban o las sesiones se renovaban, RADIUS rechazaba líneas que no conocía. El viernes a mediodía había cientos de clientes con luz y sin Internet, todos de las OLT renombradas. La corrección fue doble: actualizar las cuentas en RADIUS en lote y agregar al gestor una regla nueva: ningún cambio que altere la identificación de línea se aplica sin el evento que avisa a RADIUS antes. Desde entonces, renombrar una OLT se trata como una migración, con su piloto y su vuelta atrás.

### Práctica (en el navegador): Los atributos de la línea en un diccionario de RADIUS

RADIUS no ve nombres sino números: cada atributo tiene un código, y los de un fabricante o un foro van dentro de un atributo de fabricante con su número de empresa. Vas a ver cómo están definidos los dos datos que agrega la OLT en el diccionario de FreeRADIUS, un servidor RADIUS de código abierto. Solo necesitas el navegador.

1. Abre el [diccionario RFC 4679 de FreeRADIUS](https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/share/dictionary.rfc4679).
2. Busca la línea `VENDOR` y anota el nombre y el número del fabricante.
3. Busca `ADSL-Agent-Circuit-Id` y `ADSL-Agent-Remote-Id` y anota sus números y su tipo.
4. Mira el bloque de arriba, `ADSL-Forum-DHCP-Vendor-Specific`, y compara sus tres campos con los tres datos con que el ACS identifica a un equipo.

**Qué observar:** los dos atributos pertenecen al fabricante `ADSL-Forum`, número 3561, el nombre antiguo del Broadband Forum, y llevan los números 1 y 2, los mismos que las subopciones de la opción 82: el BNG los copia tal cual. Son de tipo `octets`, bytes sin interpretar, porque cada OLT escribe su propio formato. Y el bloque de arriba trae el OUI, el número de serie y la clase de producto: los mismos tres campos del `DeviceId` de TR-069, que algunos equipos también mandan por DHCP para que la red los reconozca.

## Corte y reconexión: en la sesión o en la fibra

Cuando un cliente no paga, alguien tiene que suspenderle el servicio, y la pregunta para el gestor es si ese alguien es él. Casi siempre, no.

**En la sesión.** Es lo normal. El sistema de facturación decide la suspensión, el servicio de órdenes cambia la cuenta en RADIUS a un perfil de suspensión y le manda al BNG un **CoA** (*Change of Authorization*, cambio de autorización, de la [RFC 5176](https://www.rfc-editor.org/rfc/rfc5176)): un mensaje que cambia una sesión abierta sin cerrarla. El BNG le aplica a la casa un portal de pago o una velocidad mínima. La ONT ni se entera: sigue en línea, el ACS la sigue viendo y el gestor también. Cuando paga, otro CoA y en segundos navega; así suspendieron a Marcos, el de la casa 37. El mensaje y su flujo están en [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html); el código que lo manda, con sus reintentos, en [Automatizar el BNG](https://aaramirez.github.io/automatizacion-del-bng/temario.html). Por qué cobrar así conviene más está en el capítulo 44 de [Cómo funciona un telco](https://aaramirez.github.io/telco/44-corte-y-reconexion.html).

**En la fibra.** El orquestador le pide al gestor que **deshabilite la ONT** en la OLT. La OLT le ordena a la ONT dejar de transmitir y la casa queda a oscuras: sin Internet, sin teléfono, sin televisión y sin una sola pantalla que explique por qué. Tiene sentido en pocos casos:

- **La baja definitiva**: el contrato terminó, como la baja de Carmen, la orden `OS-91802`, cuando se mude. Ahí, además, el gestor borra la ONT y libera la posición.
- **El fraude**: una conexión conseguida con engaño o un equipo que no debería estar ahí.
- **Una red cuyo BNG no acepta CoA**: sin esa pieza, la OLT es el único lugar donde se puede apagar.
- **El último escalón** de una deuda vieja, después de semanas de portal de pago sin respuesta.

### Lo que cuesta cortar en la OLT

Si el negocio decide cortar en la fibra, el gestor puede hacerlo, pero el equipo de desarrollo tiene que poner sobre la mesa lo que cuesta:

- **Tiempo.** Un CoA se aplica en un segundo y el BNG los procesa en lote. El gestor, en cambio, configura cada OLT en su propia fila, de a un trabajo por vez (capítulo 10, [Tareas idempotentes](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html)). Mil suspensiones el día de corte, repartidas en veinte OLT, son cincuenta trabajos por fila: minutos u horas, según la marca. Y la reconexión es lenta aun si todo sale bien: habilitar, esperar que la ONT se registre, que pida dirección y que abra una sesión nueva.
- **Ceguera.** La ONT deshabilitada desaparece del ACS y del monitoreo. Si el cliente paga y llama, nadie puede diagnosticar a distancia hasta que vuelva.
- **Ruido.** Para el colector (capítulo 14, [Colectar sin saturar](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html)) una ONT apagada a propósito se ve igual que una fibra cortada. El gestor tiene que marcarla como «deshabilitada por orden» en su estado deseado, para que no dispare alarmas ni la reconciliación la «arregle» habilitándola de nuevo.

*Diagrama: **Dos formas de suspender a la misma casa.** Seis participantes: el OSS, RADIUS, el BNG, el gestor, la OLT y la casa; el tiempo corre hacia abajo. Arriba, **en la sesión**: ① el OSS cambia la cuenta a `SUSPENDIDO`, ② el servicio de órdenes manda el CoA al BNG y ③ el BNG confirma con un CoA-ACK; la casa ve el portal de pago y la ONT sigue en línea. Para reconectar, otro CoA: segundos. Abajo, **en la fibra**: ④ el OSS le pide al gestor deshabilitar la ONT, ⑤ el trabajo espera su turno en la fila de esa OLT, ⑥ el gestor manda el comando y ⑦ la OLT apaga la ONT; la casa queda a oscuras y el ACS la pierde. Para reconectar: habilitar, registro, DHCP y RADIUS otra vez, minutos. A la izquierda de cada mitad, cuánto tarda cada camino y qué ve el cliente.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-4))

## Un solo servicio de órdenes, dos destinos

En el alta de Carmen la división era clara: la ONT al gestor, la cuenta a RADIUS, el equipo al ACS. En las demás órdenes, el mismo pedido del negocio a veces toca un solo sistema y a veces todos. El **servicio de órdenes** del orquestador es el que sabe, para cada tipo de orden, a qué destinos va cada parte.

Tomemos el cambio de plan de Elena, la orden `OS-80455`: de «Hogar 200» a «Hogar 500». Para el cliente es un solo botón. Para la red, dos preguntas:

- **¿Cambia algo en la OLT?** Poco, pero sí. Como viste en el capítulo 9, las plantillas `hogar-200` y `hogar-500` solo difieren en el techo de subida de Internet en la PON, de 220 a 550 Mbps, que en la marca A es otro perfil. El gestor aplica `hogar-500` en `0/5/3/1` con `aplicar_plan`. Un operador que usara el mismo techo para todos los planes no tendría nada que pedirle al gestor.
- **¿Cambia algo en la sesión?** Siempre: la cuenta de la línea `OLT-NORTE-1 xpon 0/5/3:1` pasa de `PLAN-200` a `PLAN-500`, y un CoA a `BNG-NORTE-1` le cambia la velocidad a la sesión abierta, sin cortarla. La historia de ese CoA, que no salió a la primera, la cuenta [BNG](https://aaramirez.github.io/bng/06-cambiar-en-caliente.html).

Cuando hay dos destinos, el orden importa, y depende de la dirección del cambio. **Para subir**, primero la OLT y después la sesión: así el BNG nunca deja pasar 500 Mbps por un canal que la OLT todavía limita. **Para bajar**, al revés: primero se baja la sesión y después la OLT. En los dos casos, el cliente nunca queda con una promesa que la red de abajo no cumple.

*Diagrama: **Cada orden, a qué destinos va.** Una tabla con siete órdenes del negocio en las filas (alta, baja, cambio de plan, suspensión por falta de pago, reconexión, mudanza y reemplazo de ONT) y tres destinos en las columnas: el gestor de OLT, RADIUS con el BNG y el ACS. Cada celda dice qué hace ese sistema, o queda gris si la orden no le toca. A la izquierda de cada fila, el orden en que el orquestador llama a los destinos. Fíjate en que la suspensión y la reconexión no pasan por el gestor, y en que la mudanza y el reemplazo de ONT tocan a los tres porque cambian la llave.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-diagrama-5))

Valentina lo resume así: **el gestor no decide qué órdenes le llegan, pero garantiza que las que le llegan dejan la OLT en el estado pedido y avisa cuando lo logra**. Si mañana el operador decide cortar en la fibra, cambia una regla del orquestador y el gestor no se entera.

### Errores parciales entre sistemas

Con dos destinos vuelve un problema del capítulo 10, ahora entre sistemas: **¿qué pasa si uno responde y el otro no?** Si el gestor aplicó `hogar-500` y RADIUS no contesta, Elena sigue con lo que tenía. El orquestador reintenta y, si no puede, decide entre esperar a una persona o deshacer el paso del gestor. Cada orden lleva su **clave de idempotencia** (capítulo 12), así que repetir un paso no duplica nada.

La forma general de esta idea, una transacción larga hecha de pasos con su compensación, se conoce como **saga**, y es el patrón con que los orquestadores coordinan sistemas que no comparten una base de datos.

## Diagnóstico cruzado: una sola vista

Imagina que, meses después, Carmen llama: no tiene Internet. Lucía, la agente de atención, tiene que decidir en un par de minutos si manda a Jorge, si es un problema de la cuenta o si se arregla con un cambio de canal de Wi-Fi. Cada sistema sabe una parte de la respuesta:

- **El gestor de OLT** sabe si la ONT está en línea, con qué potencia, desde cuándo, y si se cayó: por pérdida de señal, que apunta a la fibra, o con un último aviso (*dying gasp*), que apunta a la energía de la casa.
- **El BNG y RADIUS** saben si hay una sesión abierta, con qué dirección y qué plan, y si el último intento de abrirla fue rechazado y por qué. Los registros de **contabilidad** (*accounting*) de RADIUS dicen cuándo empezó y terminó cada sesión.
- **El ACS** sabe cuándo llamó el equipo por última vez, cuántos aparatos tiene conectados al Wi-Fi, en qué canal y con qué señal.

La **vista única** es una pantalla, normalmente del OSS o de la herramienta de atención, que junta los tres por la llave: el número de serie para el gestor y el ACS, la línea para RADIUS. Lo que le toca al gestor es que su parte se pueda consultar rápido, por número de serie o por posición, sin ir a la OLT en cada llamada: el último estado y la última potencia que leyó el colector, con su hora. Si el agente necesita el dato de este segundo, la API ofrece una lectura en vivo, con un límite por minuto para que una ola de llamadas no sature la OLT.

> **Laboratorio interactivo: Vista única**
>
> Llega una llamada «no tengo Internet». Elige el caso y mira lo que dice cada sistema: el gestor, el BNG con RADIUS y el ACS. Decide si el problema es la fibra, la energía de la casa, la sesión o el Wi-Fi, y mira si acertaste y por qué. Después oculta uno de los tres sistemas y fíjate qué casos ya no se pueden resolver sin mandar a un técnico.
>
> Casos de ejemplo de Las Acacias. La lectura recomendada va de abajo hacia arriba: ¿hay luz?, ¿hay sesión?, ¿llega a los aparatos?
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/13-acs-radius-y-bng.html#13-lab-2

La lectura que proponen los equipos de atención con experiencia va de abajo hacia arriba, como las capas de la red:

1. **¿Hay luz?** Si el gestor dice que la ONT está fuera de línea, el problema está en la fibra o en la casa, y la potencia y el motivo de la caída dicen cuál.
2. **¿Hay sesión?** Si la ONT está en línea pero el BNG no tiene sesión, el problema está en la cuenta, en la línea o en el BNG. Un rechazo de RADIUS con la línea en la mano es la pista: si la línea que llega no es la que tiene la cuenta, alguien movió la ONT sin avisar.
3. **¿Llega a los aparatos?** Si hay luz y sesión, el problema está dentro de la casa, y el ACS es el que puede verlo y, muchas veces, arreglarlo.

El recorrido completo de una llamada así, para todas las áreas, está en el capítulo 42 de [Cómo funciona un telco](https://aaramirez.github.io/telco/42-no-tengo-internet.html).

> **En la práctica.** Antes, Lucía abría tres sistemas y copiaba el número de serie de una pantalla a otra, a veces en la otra forma. Con una sola vista, «¿tiene luz la ONT?» se responde sola y la visita se decide con datos de los tres sistemas. Al equipo del gestor le toca algo modesto: una lectura rápida por número de serie y por posición, con la hora del dato, y un evento cada vez que una ONT cambia de estado.

Volvamos al martes de Carmen. El orquestador esperaba el aviso del gestor en una dirección vieja: el evento salió, nadie lo escuchó, y RADIUS y el ACS nunca recibieron su parte. Valentina lo encontró en dos minutos, porque el evento tenía la orden y la hora. Corregida la dirección, la ONT llamó al ACS, el BNG abrió la sesión con `100.64.12.142` y Carmen vio su red. Desde entonces, el gestor reintenta la entrega de sus eventos y alarma si nadie los recibe.

La idea con que cierra el capítulo: **cada sistema configura su parte y comparten una llave: el gestor deja la ONT en línea y avisa, no hace el trabajo del ACS ni del BNG.**

### Pruébate

- **¿Cuáles son las tres mitades de un alta de fibra y qué sistema hace cada una?**
  Respuesta: La ONT en la OLT (el gestor de OLT), el equipo de la casa en el ACS (Wi-Fi, voz, firmware) y la sesión en el BNG, que pregunta a RADIUS qué plan tiene la línea.
- **¿Por qué el orquestador hace primero la OLT y después RADIUS?**
  Respuesta: Porque la OLT, al autorizar, decide la posición de la ONT dentro del puerto, y esa posición forma parte de la identificación de línea que RADIUS usa como cuenta. Preparar RADIUS antes obliga a adivinar el número.
- **`EJMP0002D214` y `454A4D500002D214`, ¿son dos ONT?**
  Respuesta: No: es el mismo número de serie GPON, en la forma con letras y en la hexadecimal (las letras `EJMP` en ASCII son `45 4A 4D 50`). Por eso se normaliza antes de comparar.
- **¿Qué lleva el evento «en línea» del gestor y qué no?**
  Respuesta: Lleva lo que el gestor sabe: la orden, el número de serie, la OLT, la posición, la línea ya armada, la plantilla, la potencia y la hora. No lleva datos que no son suyos, como el Wi-Fi o el teléfono del cliente, ni le dice al ACS qué configurar.
- **Si una OLT cambia de nombre, ¿qué les pasa a sus clientes?**
  Respuesta: Las sesiones abiertas siguen, pero la opción 82 empieza a llevar el nombre nuevo, y a medida que las sesiones se renuevan RADIUS rechaza líneas que no conoce. Por eso un cambio que altera la línea debe avisar a RADIUS antes.
- **Una suspensión por falta de pago, ¿se hace en el gestor de OLT?**
  Respuesta: Casi nunca: se hace en RADIUS y el BNG con un CoA, en segundos y sin apagar la ONT. En la OLT se corta solo en la baja definitiva, el fraude o una red sin CoA, porque deja la casa a oscuras, ciega al ACS y tarda minutos en volver.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué entidad de OMCI permite que la OLT le diga a la ONT la dirección de su ACS, y qué otros datos de TR-069 puede escribir?
   Pista: busca «ITU-T G.988 TR-069 management server managed entity».
2. ¿Qué diferencia hay entre un *webhook* y un bus de mensajes como Kafka cuando el destinatario está caído?
   Pista: busca «webhook vs message queue delivery guarantees».
3. ¿Qué es el patrón saga y en qué se diferencia de una transacción distribuida con confirmación en dos fases?
   Pista: busca «saga pattern vs two-phase commit».
4. ¿Qué es el atributo `Error-Cause` de un CoA-NAK y qué códigos define la norma?
   Pista: busca «[RFC 5176](https://www.rfc-editor.org/rfc/rfc5176) Error-Cause values».
5. ¿Quién asigna los OUI de los fabricantes y cómo se consulta a quién pertenece uno?
   Pista: busca «IEEE Registration Authority OUI».

### Para saber más

- [RFC 4679: atributos de la línea del DSL Forum, Agent-Circuit-Id y Agent-Remote-Id (inglés)](https://www.rfc-editor.org/rfc/rfc4679) · norma
- [RFC 5176: autorización dinámica en RADIUS, CoA y desconexión (inglés)](https://www.rfc-editor.org/rfc/rfc5176) · norma
- [TR-069: CPE WAN Management Protocol (Broadband Forum, inglés)](https://www.broadband-forum.org/pdfs/tr-069-1-6-1.pdf) · norma
- [Una instalación sin tocar nada, capítulo 40 de Cómo funciona un telco](https://aaramirez.github.io/telco/40-una-instalacion-sin-tocar-nada.html) · lectura
- [Corte y reconexión, capítulo 44 de Cómo funciona un telco](https://aaramirez.github.io/telco/44-corte-y-reconexion.html) · lectura
