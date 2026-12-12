---
titulo: "El driver por marca: una interfaz, muchas traducciones"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 06 de 16"
url: https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# El driver por marca: una interfaz, muchas traducciones

*El gestor dice «autoriza esta ONT con este plan» siempre con las mismas palabras. El driver de cada marca lo convierte en los comandos exactos de esa OLT y ese firmware. Este capítulo arma esa pieza, le pone una batería de pruebas y muestra cuánto cuesta sumar una marca nueva.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html.

Tomás tiene una tarea con fecha: que el gestor de Fibra Ejemplo maneje también la `OLT-NORTE-3`, de la marca B. El *driver* de la marca A ya funciona: autoriza ONT, cambia planes, lee potencias y borra. El de la marca B está a medio hacer: sabe conectarse y listar ONT, y nada más.

La primera idea de Tomás fue copiar el *driver* A y cambiar los comandos. Valentina lo frenó con una pregunta: «¿Y cómo vas a saber que el tuyo hace lo mismo que el otro?». La respuesta de este capítulo tiene dos partes. Una **interfaz común**, que dice qué debe saber hacer cualquier *driver*, con qué datos entra y qué devuelve. Y una **batería de pruebas de contrato**, la misma para todas las marcas, que un *driver* nuevo tiene que pasar antes de tocar una OLT de verdad.

El [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html) presentó el *driver* como la única pieza que sabe con qué marca habla. Los capítulos [03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html) a [05](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) mostraron las puertas por las que puede hablar: consola, SNMP, NETCONF y REST. Aquí se arma la pieza completa.

## El intérprete: un idioma para el gestor, uno por marca para la OLT

> **Imagínalo así.** Piensa en una reunión de negocios con socios de tres países. La directora habla en español, siempre con las mismas frases: «propongan precio», «firmen el contrato». Detrás de cada socio hay un intérprete que conoce su idioma y también sus costumbres: a uno hay que pedirle las cosas con fórmulas de cortesía, a otro hay que confirmarle todo por escrito, el tercero contesta «sí» cuando quiere decir «lo voy a pensar». La directora no aprende tres idiomas ni tres costumbres: confía en que cada intérprete traduce bien, y para eso, antes de contratarlo, le tomó el mismo examen a los tres.

En el gestor, la directora es el resto del programa: la API, la cola, el descubrimiento, la reconciliación. Los socios son las OLT. Cada intérprete es un ***driver*** (controlador, traductor por marca): una clase de Python que recibe pedidos en el idioma del gestor y los convierte en lo que entiende una marca y una versión de firmware. Y el examen es la batería de pruebas de contrato.

La palabra *driver* viene de los sistemas operativos, donde un controlador de impresora traduce «imprime esta página» al lenguaje de cada modelo. La idea es la misma, y también la regla que la hace funcionar: **todo lo que depende de la marca vive en el *driver*, y nada fuera del *driver* depende de la marca.**

*Diagrama: **Una interfaz, varios *drivers*.** Arriba, las piezas del gestor que piden trabajo: la API, el trabajador de la cola, el descubrimiento, la reconciliación y el colector. Todas hablan con una sola caja, la interfaz `Driver`, con sus métodos y el atributo `capacidades`. Debajo, tres *drivers* que la implementan: marca A por consola (y con NETCONF disponible), marca B por consola y un futuro *driver* para OLT detrás de VOLTHA, en gris. Cada uno baja por su propia puerta hasta su OLT. A la derecha, la batería de pruebas de contrato apunta a los tres: el mismo examen para todos.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-1))

## La interfaz común en Python

La interfaz vive en `gestor/drivers/base.py`. En Python se escribe como una **clase abstracta** (*abstract base class*): una clase que declara métodos pero no los implementa, y que obliga a cada subclase a implementarlos. Si al *driver* de la marca B le falta un método, Python se niega a crearlo, antes de que llegue a una OLT.

```
from abc import ABC, abstractmethod

class Driver(ABC):
    """Lo que el gestor sabe pedirle a cualquier OLT, de cualquier marca."""

    capacidades: set[str] = set()        # {"autofind", "potencias", "netconf", "tv"}

    @abstractmethod
    def conectar(self) -> None: ...      # abre la sesión y averigua self.firmware

    @abstractmethod
    def cerrar(self) -> None: ...

    @abstractmethod
    def listar_ont(self, puerto: str) -> list[dict]:
        """Las ONT de un puerto: posicion, numero, serie, plan, estado, descripcion."""

    @abstractmethod
    def listar_sin_configurar(self) -> list[dict]: ...          # [{puerto, serie}]

    @abstractmethod
    def autorizar(self, puerto: str, numero: int, serie: str, plan: str,
                  descripcion: str = "") -> None:
        """Deja la ONT autorizada con su plan. Si la OLT se niega, lanza ErrorOLT."""

    @abstractmethod
    def aplicar_plan(self, posicion: str, plan: str) -> None: ...

    @abstractmethod
    def cambiar_descripcion(self, posicion: str, descripcion: str) -> None: ...

    @abstractmethod
    def leer_potencias(self, puerto: str) -> list[dict]: ...    # [{posicion, rx_dbm, ...}]

    @abstractmethod
    def borrar(self, posicion: str) -> None: ...

    @abstractmethod
    def leer_configuracion(self) -> dict: ...                   # {texto, onts}
```

Hay cuatro decisiones de diseño escondidas en esas pocas líneas, y cada una ahorra errores después.

**Los datos entran y salen en el idioma del gestor.** El puerto siempre se escribe `marco/ranura/puerto` (`0/5/3` o `1/1/3`) y la posición de una ONT siempre `marco/ranura/puerto/número` (`0/5/3/9`). Que la marca B escriba `1/1/3:6` en su consola es asunto de su *driver*: lo traduce al bajar y lo destraduce al subir. Igual con los estados: el gestor solo conoce `en-linea` y `fuera-de-linea`, aunque una marca diga `online` y otra `working`.

**El plan es el nombre del gestor.** El *driver* recibe `hogar-500` y decide cómo se llama eso en su OLT. En Fibra Ejemplo, por ahora, los perfiles tienen el mismo nombre en las dos marcas; el [capítulo 09](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html) muestra qué pasa cuando no.

**Los errores se traducen también.** La marca A contesta `Failure: the ONT ID already exists`; la marca B, `%Error 20302`. Ninguno de los dos textos debe salir del *driver*. Los dos se convierten en el mismo error del gestor, `ErrorOLT` («la OLT contestó, pero se negó»), que guarda el texto crudo solo para la auditoría. Su hermano `ErrorConexion` («no se pudo hablar con la OLT») se marca como reintentable. Así la cola decide si reintenta y la API le dice al negocio algo que entienda ([capítulo 12](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html)).

**Escribir no basta: el *driver* verifica.** `autorizar` no termina cuando la OLT dice «listo», sino cuando el *driver* vuelve a leer la ONT y la encuentra con la serie y el perfil pedidos. Por consola es la única forma de estar seguro ([capítulo 03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html)); por NETCONF es una lectura barata que confirma el `commit`.

Así se ve `autorizar` en el *driver* de la marca A cuando usa la consola, recortado a lo esencial:

```
class DriverMarcaA(Driver):
    capacidades = {"autofind", "potencias", "netconf", "tv"}

    def autorizar(self, puerto, numero, serie, plan, descripcion=""):
        validar_puerto(puerto)                       # "0/5/3", la forma neutral
        perfil = self.perfil_de(plan)                # el perfil de esta marca para el plan
        self._modo_config()                          # enable + config
        self._enviar(f"ont add {puerto} {numero} sn {serie} profile {perfil}")
        if descripcion:                              # «Failure:» se convierte en ErrorOLT
            self._enviar(f'ont modify {puerto} {numero} desc "{descripcion}"')
        self._verificar(puerto, numero, serie=serie, plan=plan)   # leer después de escribir
```

*Diagrama: **El *driver* de la marca B autoriza una ONT.** Tres participantes: el trabajador del gestor, el *driver* B y la `OLT-NORTE-3`. ① El trabajador llama `autorizar("1/1/3", 6, "EJMP0003B001", "hogar-500")`. ② El *driver* traduce la posición a `1/1/3:6` y entra al modo de configuración con `configure`. ③ Manda `onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500` y ④ la OLT contesta `%Info: onu 1/1/3:6 created`. ⑤ Sin salir del modo de configuración, ⑥ verifica con `show pon onu all 1/1/3`, ⑦ lee la fila de la ONT 6 y ⑧ le devuelve al trabajador un resultado sin rastro de la marca. A la derecha, las fases: traducir, escribir, verificar y responder.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-2))

## Capacidades: lo que una marca puede y otra no

No todas las OLT saben hacer lo mismo. Una tiene NETCONF y otra no; una lista las ONT sin configurar con un comando y otra solo las avisa por *trap*; una maneja TV multicast y otra no se usa para TV. El gestor necesita saberlo **sin preguntar la marca**, porque en cuanto aparece un `if marca == "B"` fuera del *driver*, la regla de oro se rompió y la próxima marca obliga a buscar todos esos `if` por el código.

Para eso está el atributo `capacidades`: un conjunto de palabras que cada *driver* declara. El resto del gestor pregunta por la capacidad, no por la marca:

```
if "autofind" in driver.capacidades:
    nuevas = driver.listar_sin_configurar()   # [{puerto, serie}] de toda la OLT
else:
    nuevas = esperar_traps()                  # capítulo 08
```

Las capacidades del curso son pocas y con nombre fijo: `autofind` (lista las ONT sin configurar), `potencias` (lee las potencias ópticas), `netconf` (tiene la puerta con transacciones) y `tv` (configura multicast). En el proyecto, la marca A declara las cuatro y la marca B solo `autofind` y `potencias`. Una capacidad nueva se agrega a la lista común, con su significado escrito, antes de que un *driver* la declare.

Las capacidades también deciden qué pruebas se corren. Si un *driver* no declara `tv`, la batería salta las pruebas de TV en lugar de marcarlas como fallidas; si la declara, tienen que pasar. Declarar una capacidad es una promesa que se comprueba.

> **En la práctica.** En la pantalla del gestor, las capacidades se ven como botones que aparecen o no. Si Lucía, en atención, abre una ONT de una OLT sin capacidad `tv`, el botón «revisar TV» no está, en lugar de estar y fallar. Para el NOC, la lista de capacidades por OLT es también un inventario técnico: dice qué OLT quedarán atrás cuando se lance un servicio nuevo.

## Versiones de firmware: el mismo comando que cambia de forma

La marca no alcanza para saber cómo hablarle a una OLT: hay que saber también la **versión de firmware** (*firmware version*), el software que corre dentro del equipo. El fabricante lo actualiza para corregir fallas o agregar funciones, y a veces, sin avisar, cambia la forma de una salida. La OLT simulada del curso trae casos inventados, parecidos a los que se ven en las OLT reales:

- **Una columna que se mueve.** En la marca A, el firmware `A-5.3` cambia el orden de las columnas de `display ont info`: el estado (`Run-state`) pasa antes del número de serie. Un *parser* escrito para `A-5.2` lee el estado donde esperaba la serie y viceversa. Es la trampa del [capítulo 03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html).
- **Un dato que se escribe distinto según dónde se lea.** La marca A muestra la serie como `EJMP0003A0F1` en `display ont info`, pero en su configuración (`display current-configuration`) la guarda con las cuatro letras en hexadecimal: `sn-auth 454A4D500003A0F1`. Quien compare las dos sin saberlo ve dos ONT distintas.
- **Mayúsculas.** La marca B muestra el perfil `hogar-500` en sus listados, pero en `show running-config` lo escribe `HOGAR-500`. Y como su consola no acepta espacios en el nombre de la ONT, «Casa 306» queda `Casa_306`.

La respuesta del *driver* es elegir la traducción por versión. Al conectarse, lee la versión (`display version` en la marca A, `show version` en la B) y elige la plantilla de lectura que corresponde: `plantillas/textfsm/` tiene una plantilla TextFSM por marca y por versión, y el *driver* usa la más nueva que no sea posterior al firmware de la OLT. Si la versión es desconocida, el *driver* no adivina: se niega a escribir y avisa. Leer con una plantilla vieja puede ser un error molesto; escribir con una suposición vieja puede borrar la ONT de otra casa.

*Diagrama: **El mismo dato en tres firmwares.** Tres columnas, `A-5.2`, `A-5.3` y `B-21.4`, y tres filas: la fila de la ONT en el listado, la serie en la configuración y el perfil en la configuración. En `A-5.2`, la fila dice número, serie y estado en ese orden; en `A-5.3`, el estado se adelantó a la serie (en naranja, la columna que se movió). En la configuración de la marca A, la serie aparece en hexadecimal. En la marca B, el perfil en mayúsculas. Abajo, lo que entrega el *driver* en los tres casos: el mismo diccionario, con la serie `EJMP0003A0F1`, el plan `hogar-500` y el estado `en-linea`.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-3))

Pruébalo: elige una orden y mira qué envía cada *driver*.

> **Laboratorio interactivo: Traductor de órdenes**
>
> Elige una orden del gestor (autorizar una ONT con el plan de 500 Mbps, cambiar el plan, leer potencias o borrar) y mira, lado a lado, lo que envía el *driver* de la marca A con el firmware `A-5.2`, el de la marca B y el de la marca A con un firmware viejo, `A-4.8`, que todavía tiene una OLT de la central Sur. Después cambia la posición o el plan y mira qué partes de cada traducción cambian.
>
> Las tres OLT reciben la misma orden en el puerto 3 de su tarjeta de acceso: `0/5/3` en la marca A y `1/1/3` en la marca B. El firmware `A-4.8` es inventado, como las dos marcas. En azul, la verificación; en naranja, las confirmaciones y lo que cambia respecto del `A-5.2`.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-lab-1

## Pruebas de contrato: el mismo examen para todos los *drivers*

Una **prueba de contrato** (*contract test*) comprueba que una pieza cumple lo que su interfaz promete, sin mirar cómo lo hace por dentro. Para los *drivers*, el contrato es la clase `Driver` más sus reglas escritas: qué devuelve cada método, qué error lanza en cada caso y qué estado deja en la OLT.

En el proyecto del curso, la batería está en `tests/contrato/` y se corre con **pytest**, la herramienta de pruebas más usada en Python. Cada prueba recibe un *driver* ya conectado a una OLT simulada de su marca, y la misma prueba se repite en tres casos: la marca A con `A-5.2`, la marca A con `A-5.3` (el firmware que mueve la columna) y la marca B con `B-21.4`. Antes de cada prueba, la OLT vuelve a sus datos de fábrica. Así se ven dos de las pruebas de `tests/contrato/test_contrato.py`; `caso` trae los datos de cada OLT (el puerto, un número libre, uno ocupado, una serie nueva):

```
def test_autorizar(driver, caso):
    driver.autorizar(caso["puerto"], caso["libre"], caso["nueva"], "hogar-500", "Casa nueva")
    ont = _en(driver, caso["puerto"], caso["libre"])
    assert ont is not None
    assert (ont["serie"], ont["plan"], ont["descripcion"]) == (caso["nueva"], "hogar-500", "Casa nueva")

def test_autorizar_numero_ocupado_falla(driver, caso):
    with pytest.raises(ErrorOLT):
        driver.autorizar(caso["puerto"], caso["ocupado"], caso["nueva"], "hogar-500")
```

Lo que importa no es la sintaxis sino lo que la batería exige, que se puede leer como una lista de preguntas:

- **Lo básico.** ¿Autoriza, lista, cambia el plan y la descripción, lee potencias, lee la configuración, lista las ONT sin configurar y borra? ¿Lo que lista coincide con lo que se autorizó?
- **Los errores.** ¿Un número ocupado, una serie repetida, un plan que no existe o borrar una ONT que no existe dan el error del gestor correcto, y no un texto de la marca?
- **El idioma común.** ¿Las posiciones vuelven como `0/5/3/9`, los estados como `en-linea`, las potencias como números en dBm?
- **Las trampas de la consola.** ¿Funciona con paginación (`--More--`), con la confirmación de borrado de la marca A y con el firmware `A-5.3`, que mueve una columna?
- **Las capacidades.** Para cada capacidad declarada, ¿pasa sus pruebas?

La batería corre contra la **OLT simulada**, no contra una real. Así es rápida (unos segundos), repetible (la OLT arranca siempre igual) y segura (nadie se queda sin servicio si una prueba borra la ONT equivocada). La OLT simulada se puede poner difícil a propósito: el control `firmware A-5.3` cambia la versión en caliente (la batería tiene un caso entero con ese firmware) y `cortar-conexiones` corta la sesión a la mitad, que es la prueba del [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html).

> **Laboratorio interactivo: Batería de contrato**
>
> Elige un *driver*: el de la marca A, el de la marca B a medio hacer o uno nuevo para una marca C. Marca qué métodos tiene implementados y qué capacidades declara, y corre la batería. Mira qué pruebas pasan, cuáles fallan y por qué, y cuáles se saltan porque la capacidad no está declarada.
>
> La batería es la misma para los tres drivers. Lo que la OLT de cada marca sabe hacer de verdad no se puede cambiar: si declaras una capacidad que la OLT no tiene, sus pruebas fallan.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-lab-2

### Práctica (en la terminal): Completa el *driver* de la marca B y hazlo pasar la batería de contrato

Vas a completar `gestor/drivers/marca_b.py`, que hoy solo sabe conectarse y listar ONT, a partir de la interfaz común y del *driver* de la marca A como ejemplo. Necesitas el proyecto `gestor-olt-ejemplo` instalado como en el [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html), con su entorno virtual activado. La batería levanta sola sus propias OLT simuladas en puertos libres; no hace falta tener ninguna corriendo.

```
# Windows (PowerShell)
cd gestor-olt-ejemplo
.venv\Scripts\Activate.ps1
python -m pytest tests/contrato -k B-21 -v

# macOS y Linux
cd gestor-olt-ejemplo
source .venv/bin/activate
python -m pytest tests/contrato -k B-21 -v
```

1. Corre la batería antes de tocar nada: de las 16 pruebas del caso `B-21.4`, pasan 5 (`test_capacidades`, `test_firmware` y las tres que solo usan `listar_ont`: `test_listar_ont`, `test_listar_ont_trae_todo_el_puerto` y `test_posiciones_neutrales`) y fallan 11 con `NotImplementedError`, cuyo mensaje dice qué comando usar en cada método.
2. Abre `gestor/drivers/marca_b.py` y completa `autorizar` primero: traduce la posición a `1/1/3:6`, entra con `configure`, manda `onu set 1/1/3:6 serial … service-profile … name Casa_306` (el nombre, con `_` en lugar de espacios) y verifica con `show pon onu all 1/1/3`. Vuelve a correr la batería.
3. Sigue con `aplicar_plan` y `cambiar_descripcion` (`onu modify 1/1/3:6 service-profile …` y `onu modify 1/1/3:6 name …`), `borrar` (`no onu 1/1/3:6`, que no pide confirmación), `leer_potencias` (`show pon power onu 1/1/3`, con `N/A` para las ONT fuera de línea), `listar_sin_configurar` (`show pon onu uncfg`), `leer_configuracion` (`show running-config`) y la traducción de errores (`%Error 20302` es «la ONT ya existe»).
4. Cuando todo pase, corre la batería completa de los tres casos con `python -m pytest tests/contrato -v`: son 48 pruebas. Para probar la solución del curso en lugar de tu versión, agrega `--driver-b soluciones.cap06.marca_b`.

```
python -m pytest tests/contrato -q
python -m pytest tests/contrato -q --driver-b soluciones.cap06.marca_b
```

**Qué observar:** qué pruebas fallan primero: las de lectura que no son `listar_ont` (potencias, configuración, ONT sin configurar) y después todas las de escritura. Mira también las traducciones que hay que hacer: `1/1/3/6` ↔ `1/1/3:6`, «Casa 306» ↔ `Casa_306` y los errores `%Error` de la marca B convertidos en `ErrorOLT`. Si te trabas, la solución está en `soluciones/cap06/marca_b.py`. Para que el resto del gestor use tu *driver* B sin copiarlo encima del original, define la variable `GESTOR_DRIVER_B=soluciones.cap06.marca_b` (o el módulo donde esté el tuyo).

## Grabar y reproducir: sesiones reales como casos de prueba

La OLT simulada imita a las OLT de verdad, pero las imita como alguien las escribió. El día que una OLT real conteste algo que la simulada no conoce, por ejemplo un aviso que llega a destiempo en medio de una tabla, la batería no lo va a descubrir. Para cerrar esa brecha se usa una técnica de prueba que viene del desarrollo web: **grabar y reproducir** (*record and replay*).

La idea tiene dos tiempos. **Grabar**: en el laboratorio, con una OLT real de la marca y la versión que importan, el *driver* corre sus operaciones normales y un grabador guarda cada comando enviado y cada respuesta recibida, con sus tiempos, en un archivo de texto (en la jerga, un *cassette*). **Reproducir**: en las pruebas, un servidor falso lee el archivo y contesta exactamente lo mismo, en el mismo orden. El *driver* cree que habla con la OLT real.

*Diagrama: **Grabar una vez, reproducir siempre.** Arriba, la grabación en el laboratorio: el *driver* le habla a una OLT real de la marca B y, en el medio, el grabador copia cada comando y cada respuesta a un archivo. Abajo, la reproducción en las pruebas: el mismo *driver* le habla a un reproductor que lee el archivo y contesta igual que la OLT real, sin red. Si el *driver* manda un comando que no está en la grabación, el reproductor falla la prueba: el *driver* cambió su conversación y alguien tiene que revisar si fue a propósito.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html#06-diagrama-4))

Tres reglas hacen útiles las grabaciones. **Se limpian antes de guardarse**: nada de claves, direcciones reales ni nombres de clientes, que se reemplazan por los de ejemplo antes de entrar al repositorio. **Se etiquetan por marca y firmware**: una grabación de `B-21.4` sirve para probar el *driver* contra `B-21.4`, no contra la versión siguiente. **Se vuelven a grabar** cuando llega un firmware nuevo: la diferencia entre la grabación vieja y la nueva es, literalmente, la lista de cosas que cambiaron.

Para las APIs HTTP hay bibliotecas listas, como **VCR.py** en Python, que graban y reproducen pedidos web. Para la consola por SSH lo habitual es un grabador propio de pocas decenas de líneas, que guarda pares «comando, respuesta». El gestor del curso usa los dos tipos de prueba: la OLT simulada para las situaciones que se quieren provocar (cortes, firmware nuevo, números ocupados) y las grabaciones para las respuestas reales que nadie imaginó.

## Agregar una marca nueva: la lista de trabajo y cuánto cuesta

Un año después, Fibra Ejemplo compra OLT de una tercera marca para la central Valle. Con la interfaz y la batería en su lugar, sumar la marca C es una lista de trabajo conocida:

1. **Conseguir una OLT de laboratorio** de la marca C, con el firmware que se va a instalar, y los manuales de su consola y de su API.
2. **Llenar la tabla de capacidades** ([capítulo 05](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html)): qué puertas tiene y qué tarea conviene hacer por cada una.
3. **Grabar sesiones** de las operaciones del contrato contra la OLT de laboratorio.
4. **Escribir el *driver***, método por método, con la batería como guía: se escribe hasta que pasa.
5. **Agregar la marca a la OLT simulada**, con su sintaxis, para poder provocar fallas.
6. **Escribir sus plantillas** de lectura y de planes ([capítulo 09](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html)).
7. **Piloto**: una OLT real de la marca C en producción, con pocos clientes, y la reconciliación ([capítulo 11](https://aaramirez.github.io/gestores-de-olt/11-reconciliacion-y-deriva.html)) vigilando que lo que el gestor cree coincida con lo que hay.

¿Cuánto cuesta? Depende sobre todo de la puerta. Un *driver* por NETCONF con un modelo bien implementado son días de trabajo. Uno por consola, con sus plantillas, sus errores en texto libre y sus casos raros, son semanas. El costo que más se olvida es el de después: cada firmware nuevo de cada marca hay que probarlo antes de instalarlo en la red ([capítulo 16](https://aaramirez.github.io/gestores-de-olt/16-escala-y-operacion.html)), y un gestor con cinco marcas tiene cinco calendarios de firmware.

> **Un caso real.** Un operador FTTH de la región heredó, al comprar otra empresa, OLT de una marca que su gestor no conocía. La primera versión del *driver* nuevo se escribió en dos semanas copiando y adaptando el de otra marca, sin pruebas comunes. Funcionó con las altas, pero los errores de la marca nueva llegaban al sistema de órdenes como texto crudo, y una ONT con serie repetida quedaba «en proceso» para siempre. Cuando el equipo escribió la batería de contrato y se la aplicó a los dos *drivers*, aparecieron once diferencias de comportamiento, tres de ellas en el *driver* viejo, que llevaba años en producción. La lección: la batería no solo prueba el *driver* nuevo, también descubre lo que los viejos hacían mal sin que nadie lo notara.

Tomás terminó el *driver* de la marca B en una semana. El último día no escribió código: corrió la batería contra las dos marcas, vio todo en verde y le mandó a Valentina una sola línea con el resultado. La regla que el equipo dejó escrita en la primera página del repositorio es la de este capítulo: **todo lo que depende de la marca vive en el *driver*, detrás de una interfaz común y de una batería de pruebas que cada *driver* debe pasar.**

### Pruébate

- **¿Por qué el gestor le pasa al *driver* de la marca B la posición `1/1/3/6` y no `1/1/3:6`?**
  Respuesta: Porque los datos entran y salen en el idioma del gestor. La forma `1/1/3:6` es de la consola de la marca B y su traducción vive solo dentro de su *driver*; si se filtrara, el resto del gestor tendría que saber de marcas.
- **¿Qué gana el gestor preguntando `"autofind" in driver.capacidades` en lugar de preguntar la marca?**
  Respuesta: Que ninguna pieza fuera del *driver* depende de la marca. Una marca nueva que declare la capacidad funciona sin tocar el resto del código, y la batería comprueba que la promesa se cumple.
- **¿Por qué `autorizar` vuelve a leer la ONT después de escribir?**
  Respuesta: Porque «la OLT contestó sin error» no garantiza que la ONT haya quedado como se pidió, sobre todo por consola. El *driver* termina cuando ve la serie y el perfil pedidos.
- **Una OLT de la marca A pasa del firmware `A-5.2` al `A-5.3`. ¿Qué cambia y qué hace el *driver*?**
  Respuesta: Cambia el orden de las columnas de `display ont info`. El *driver* lee la versión al conectarse y usa la plantilla TextFSM de esa versión; si la versión fuera desconocida, no escribiría y avisaría.
- **¿Qué diferencia hay entre probar contra la OLT simulada y contra una grabación?**
  Respuesta: La OLT simulada sirve para provocar situaciones (cortes, firmware nuevo, números ocupados). La grabación reproduce respuestas reales de una OLT de verdad, incluso las que nadie imaginó al escribir el simulador.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el «principio de sustitución de Liskov» y qué tiene que ver con que todos los *drivers* se puedan usar en lugar de otros?
   Pista: busca «Liskov substitution principle».
2. ¿Qué son los «protocolos» de Python (`typing.Protocol`) y en qué se diferencian de una clase abstracta para declarar una interfaz?
   Pista: busca «PEP 544 structural subtyping».
3. ¿Cómo funcionan los *fixtures* parametrizados de pytest para correr la misma prueba con varios objetos?
   Pista: busca «pytest parametrize fixtures».
4. ¿Qué son las pruebas de contrato dirigidas por el consumidor, como las de la herramienta Pact?
   Pista: busca «consumer-driven contract testing».
5. ¿Qué es la versión semántica (*semantic versioning*) y por qué muchos fabricantes de equipos de red no la usan para su firmware?
   Pista: busca «semver».

### Para saber más

- [Documentación de pytest (inglés)](https://docs.pytest.org/) · referencia
- [abc: clases base abstractas, documentación de Python (inglés)](https://docs.python.org/3/library/abc.html) · referencia
- [VCR.py: grabar y reproducir pedidos HTTP en las pruebas (inglés)](https://vcrpy.readthedocs.io/) · herramienta
- [NAPALM: una interfaz común en Python para equipos de red de varias marcas (inglés)](https://napalm.readthedocs.io/) · referencia
- [OLT: la cabecera de la red de fibra, el curso sobre la OLT por dentro](https://aaramirez.github.io/olt/temario.html) · lectura
