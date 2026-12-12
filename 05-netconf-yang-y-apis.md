---
titulo: "NETCONF, YANG, APIs REST y VOLTHA: las puertas modernas"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 05 de 16"
url: https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# NETCONF, YANG, APIs REST y VOLTHA: las puertas modernas

*La consola obliga al gestor a escribir como un técnico y a leer como un adivino. Las puertas modernas cambian el texto libre por datos con nombre y tipo, y el «ojalá funcione» por una transacción. Este capítulo las abre una por una y termina con la tabla que hay que llenar antes de elegir.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html.

Es lunes y Tomás, el desarrollador del *driver* de la marca B, tiene en pantalla dos ventanas. En una, la consola de la `OLT-NORTE-1`: para dar de alta una ONT escribe `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500` y la OLT contesta con una línea de texto que hay que leer con una expresión regular. En la otra, la misma alta hecha por NETCONF: un documento XML con campos que tienen nombre, la OLT lo valida contra un modelo y, si algo no cumple, devuelve un error con la ruta exacta del campo que falló. Nada se aplica hasta que Tomás dice `commit`.

Valentina, la líder técnica del gestor, le hace la pregunta que ordena este capítulo: «¿Cuál de las dos usamos?». La respuesta corta es «la segunda, siempre que la OLT la tenga de verdad». La larga ocupa las páginas que siguen.

Las dos puertas que casi todas las OLT tienen, la consola por SSH y SNMP, están en los capítulos [03](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html) y [04](https://aaramirez.github.io/gestores-de-olt/04-snmp.html). El [capítulo 30 de «Cómo funciona un telco»](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) presenta NETCONF y YANG en dos páginas; aquí se abren con el detalle que necesita quien programa un gestor.

## El formulario frente a la carta

> **Imagínalo así.** Imagina que tienes que pedirle a una oficina pública que cambie la dirección de tu casa. Puedes mandar una **carta**: «Estimados, me mudé a la calle Los Sauces, casa 14, y quisiera…». Quien la recibe tiene que leerla, entender qué pides, adivinar si «casa 14» es el número o el lote y contestarte con otra carta que tú también tienes que interpretar. O puedes llenar el **formulario oficial**: casillas con nombre («calle», «número», «código postal»), cada una con su formato, y una ventanilla que te lo devuelve en el acto si dejaste una casilla obligatoria vacía o escribiste letras donde van números. Con el formulario, además, el trámite se aprueba entero o no se aprueba: nunca queda la calle cambiada y el número viejo.

La consola es la carta. El gestor escribe frases pensadas para personas, y la OLT contesta con más frases: tablas alineadas con espacios, mensajes de error en texto libre, avisos que cambian de redacción entre versiones de firmware. Todo el trabajo de interpretar recae en el gestor, y cualquier cambio en la redacción lo rompe.

Las puertas modernas son el formulario. Tienen tres piezas que conviene separar desde el principio:

- **El modelo de datos** (*data model*): la lista de casillas, con su nombre, su tipo y sus reglas. En las redes, ese modelo se escribe en **YANG**.
- **El protocolo** (*protocol*): la ventanilla, es decir, cómo se entrega el formulario lleno, cómo se pide una copia y cómo se confirma el trámite. Los dos más usados con YANG son **NETCONF** y **RESTCONF**.
- **La codificación** (*encoding*): en qué papel se escribe el formulario. NETCONF usa **XML** (*Extensible Markup Language*, lenguaje de marcado extensible), etiquetas que abren y cierran como cajas una dentro de otra; RESTCONF acepta XML y **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript), el formato de llaves y comillas de casi todas las APIs web.

*Diagrama: **Cuatro puertas hacia la misma OLT.** Cuatro columnas, una por puerta: la consola por SSH, SNMP, NETCONF con YANG y una API REST. Cada fila responde una pregunta que le importa al gestor: qué viaja (texto, números de un árbol, XML con un modelo, JSON), si la OLT valida el pedido antes de aplicarlo, si hay transacción (todo o nada), cómo se sabe si funcionó y qué se rompe con un firmware nuevo. Las celdas verdes son ventajas para el gestor y las naranjas, trabajo extra. La consola y SNMP están a la izquierda porque son las que casi todas las OLT tienen; NETCONF es la única con transacción de verdad.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-1))

## YANG: el modelo que dice qué se puede configurar

**YANG** (*Yet Another Next Generation*, «otra nueva generación más») es un lenguaje para describir modelos de datos de equipos de red. Lo publica el **IETF** (*Internet Engineering Task Force*, Grupo de Trabajo de Ingeniería de Internet), el organismo que escribe las normas de Internet: la versión 1.1, la actual, está en la **[RFC 7950](https://www.rfc-editor.org/rfc/rfc7950)** (*Request for Comments*, el nombre histórico de las normas del IETF).

Un archivo YANG se llama **módulo** (*module*) y describe un árbol. Las piezas son pocas:

- **`container`** (contenedor): una caja con nombre que agrupa otras cosas, como una carpeta.
- **`list`** (lista): una colección de elementos del mismo tipo, cada uno identificado por una **clave** (*key*). Las ONT de una OLT son una lista cuya clave puede ser el nombre o la posición.
- **`leaf`** (hoja): un dato suelto con su **tipo** (*type*): un número, un texto, un sí o no, una dirección IP.
- **`leaf-list`**: una hoja con varios valores, como la lista de VLAN de un puerto.
- **`typedef`** (definición de tipo): un tipo con nombre y reglas, que se reutiliza. Por ejemplo, «número de serie de ONT = cuatro caracteres más ocho dígitos hexadecimales».

Además, cada hoja puede llevar restricciones: **`mandatory`** (obligatoria), **`range`** (rango de números permitidos), **`pattern`** (un patrón de texto, escrito como expresión regular), **`default`** (valor por omisión) y **`must`** (una condición que debe cumplirse entre varios campos). Las hojas se marcan también como **configuración** (*config true*: lo que el gestor escribe) o **estado** (*config false*: lo que la OLT informa y nadie puede escribir, como la potencia que recibe una ONT).

Así se ve, simplificado, el modelo de la OLT simulada del curso, cuyo espacio de nombres es `urn:ejemplo:gestores-de-olt:acceso`. El archivo completo está en el proyecto, en `olt_simulada/yang/ejemplo-acceso.yang`.

```
module ejemplo-acceso {
  namespace "urn:ejemplo:gestores-de-olt:acceso";
  prefix acc;

  typedef serie-ont {
    type string { pattern 'EJMP[0-9A-F]{8}'; }   // en el curso, solo series de ejemplo
  }

  container acceso {
    container puertos-pon {
      list puerto-pon {
        key "nombre";
        leaf nombre { type string; }               // 0/5/3
        list ont {
          key "id";
          leaf id          { type uint8 { range "1..128"; } }
          leaf serie       { type serie-ont; mandatory true; }
          leaf perfil      { type enumeration { enum hogar-200; enum hogar-500; ... }
                             mandatory true; }
          leaf descripcion { type string { length "0..64"; } }
          leaf estado      { type enumeration { enum en-linea; enum fuera-de-linea; } config false; }
          leaf rx-dbm      { type decimal64 { fraction-digits 2; } config false; }
        }
      }
    }
  }
}
```

Con ese modelo, la OLT puede rechazar una ONT sin perfil o con un perfil que no está en la lista, un número de ONT 200 en un puerto que admite 128, un número de serie con una letra de menos o una descripción de 80 caracteres, **antes** de tocar nada. Y el gestor puede leer `rx-dbm`, la potencia que recibe la ONT, sin una sola expresión regular: el dato llega con su nombre.

*Diagrama: **Un modelo YANG es un árbol.** A la izquierda, el árbol del modelo de acceso del curso: los contenedores `acceso` y `puertos-pon`, la lista `puerto-pon` con su clave `nombre`, y dentro la lista `ont` con su clave `id` y sus hojas. Las hojas de configuración van en negro; las de estado (`estado` y `rx-dbm`), en gris: son de solo lectura. A la derecha, la ONT nueva del puerto `0/5/3` escrita en XML; las líneas punteadas unen cada nodo con su etiqueta. Abajo, tres reglas que la OLT comprueba antes de aceptar: número de ONT entre 1 y 128, serie con el patrón y perfil obligatorio.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-3))

YANG tiene dos herramientas más que importan cuando hay varias marcas. **`augment`** (aumentar) permite que un fabricante agregue ramas propias a un modelo estándar sin tocarlo: «al nodo ONT del modelo común le agrego mi hoja `modo-ahorro`». **`deviation`** (desviación) permite que un fabricante declare en qué **no** cumple: «la hoja `descripcion` no la soporto» o «en mi equipo el rango es más corto». Un gestor serio lee las desviaciones de cada OLT antes de confiar en el modelo estándar.

Para explorar módulos existe **pyang**, una herramienta libre en Python que los valida y los dibuja como árbol de texto (`pyang -f tree modulo.yang`).

> **Laboratorio interactivo: Explorador YANG**
>
> Recorre el árbol del modelo de acceso del curso y haz clic en cada nodo para ver su tipo y sus reglas. Después llena el formulario de una ONT nueva para el puerto `0/5/3` y mira el XML que se arma. El validador te marca en rojo lo que falta o lo que no cumple el modelo: prueba con un número de serie de once caracteres, sin perfil, con un número de ONT fuera de rango o con uno que ya está ocupado.
>
> Es el modelo de juguete del curso (`urn:ejemplo:gestores-de-olt:acceso`), inspirado en la v-ANI de TR-385. En la marca A, el número de ONT va de 0 a 127 y los perfiles existentes son hogar-200, hogar-500 y hogar-500-voz.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-lab-2

### Práctica (en la terminal): Lee un modelo YANG de verdad del Broadband Forum

El Broadband Forum publica sus modelos YANG en GitHub. Vas a descargar el que describe la ONT tal como la ve la OLT (la «v-ANI», que se explica en la sección de TR-385) y buscar la hoja del número de serie esperado y el patrón que debe cumplir. Solo se lee un archivo público.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xponvani-v-ani-body.yang | Select-String "leaf expected-serial-number" -Context 0,8
curl.exe -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xpon-types.yang | Select-String "typedef onu-serial-number" -Context 0,4

# macOS y Linux
curl -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xponvani-v-ani-body.yang | grep -A8 "leaf expected-serial-number"
curl -s https://raw.githubusercontent.com/BroadbandForum/yang/master/standard/interface/bbf-xpon-types.yang | grep -A4 "typedef onu-serial-number"
```

1. En la primera salida, lee la descripción de `expected-serial-number`: cuántos bytes tiene el número de serie y qué significa cada mitad.
2. En la segunda, copia el `pattern` del tipo `onu-serial-number` y compáralo con `EJMP0003A0F1`.
3. Opcional: si tienes Python, instala pyang con `pip install pyang`, descarga la carpeta completa del repositorio y dibuja el árbol con `pyang -f tree`.

**Qué observar:** el número de serie de una ONT son cuatro caracteres del fabricante más ocho dígitos hexadecimales, y el modelo lo exige con el patrón `[ -~]{4}[0-9a-fA-F]{8}`: el mismo dato que la consola acepta como texto suelto, aquí tiene regla. Fíjate también en las referencias a las normas UIT-T al pie de la hoja: el modelo no inventa los números, los toma de la norma. Si el archivo cambió de lugar, busca su nombre en el repositorio `BroadbandForum/yang`.

## NETCONF: leer y escribir configuración con transacciones

**NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red) es la ventanilla que recibe esos formularios. Lo define la **[RFC 6241](https://www.rfc-editor.org/rfc/rfc6241)** del IETF. Viaja dentro de **SSH** (*Secure Shell*, intérprete de comandos seguro), el mismo canal cifrado de la consola, pero no como una sesión de texto: el gestor pide el **subsistema** (*subsystem*) `netconf` y desde ahí todo son mensajes XML. El puerto asignado es el 830 ([RFC 6242](https://www.rfc-editor.org/rfc/rfc6242)); la OLT simulada del curso usa el 8301 para no pedir permisos de administrador.

Cada mensaje es una **RPC** (*Remote Procedure Call*, llamada a procedimiento remoto): el gestor manda un `<rpc>` con una operación y la OLT contesta con un `<rpc-reply>` que trae `<ok/>`, los datos pedidos o un `<rpc-error>` con la ruta del campo que falló.

### Los almacenes: lo que corre, el borrador y el arranque

Lo más valioso de NETCONF es que separa la configuración en **almacenes** (*datastores*), varias copias con distinto papel:

- **`running`** (en ejecución): la configuración activa, la que la OLT está usando ahora mismo.
- **`candidate`** (candidata): un borrador. El gestor escribe ahí todo lo que quiera; la OLT no cambia nada mientras tanto.
- **`startup`** (arranque): la que la OLT carga al encenderse, en los equipos que la separan de `running`.

Las operaciones principales son pocas: **`get-config`** lee un almacén (con un **filtro** para pedir solo una rama, por ejemplo una ONT), **`get`** lee configuración y estado juntos, **`edit-config`** escribe cambios en un almacén, **`validate`** pide que la OLT revise el borrador sin aplicarlo, **`commit`** copia el borrador a `running` de una sola vez, **`discard-changes`** tira el borrador, y **`lock`** y **`unlock`** bloquean y liberan un almacén para que nadie más escriba mientras tanto.

El resultado es una **transacción** (*transaction*): un grupo de cambios que se aplica entero o no se aplica. Si el gestor tiene que dar de alta una ONT, crear su puerto de servicio y asignarle una VLAN, escribe las tres cosas en `candidate` y hace un solo `commit`. Si la tercera no cumple el modelo, el `commit` falla y **ninguna** de las tres llega a `running`. Con la consola, en cambio, los dos primeros comandos ya se aplicaron cuando falla el tercero, y el gestor tiene que limpiar a mano (el [capítulo 10](https://aaramirez.github.io/gestores-de-olt/10-tareas-idempotentes.html) trata esas compensaciones).

Muchas OLT ofrecen además el **commit confirmado** (*confirmed commit*): el cambio se aplica, pero si el gestor no lo confirma en unos minutos, la OLT vuelve sola a la configuración anterior. Es la red de seguridad para un cambio que podría dejar a la OLT inalcanzable, como tocar su propia red de gestión.

### Una sesión paso a paso

*Diagrama: **Una sesión NETCONF para dar de alta una ONT.** Dos participantes: el gestor, a la izquierda, y una OLT con NETCONF, a la derecha; el tiempo corre hacia abajo. En la apertura, la conexión SSH y el subsistema `netconf`. En el saludo (① y ②), cada lado manda un `<hello>` con sus capacidades: la OLT anuncia que tiene almacén candidato y validación. En el trabajo (③ a ⑥), el gestor bloquea el borrador, escribe la ONT `0/5/3/9` con `edit-config`, pide `validate` y, con todo en orden, `commit`; cada paso vuelve con un `<ok/>`. En el cierre (⑦ y ⑧), libera el bloqueo y cierra la sesión. A la derecha, la barra de fases y, abajo en naranja, el camino alternativo: si `validate` devuelve un error, el gestor manda `discard-changes` y `running` queda intacto.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-2))

No todas las OLT ofrecen `validate` por separado. La OLT simulada del curso, por ejemplo, no lo anuncia: revisa cada `edit-config` en el momento en que llega y vuelve a revisar todo en el `commit`, y el efecto para el gestor es el mismo.

Así se ve el pedido de la ONT nueva, el que viaja en el paso ④ del diagrama:

```
<rpc message-id="105" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <edit-config>
    <target><candidate/></target>
    <config>
      <acceso xmlns="urn:ejemplo:gestores-de-olt:acceso">
        <puertos-pon>
          <puerto-pon>
            <nombre>0/5/3</nombre>
            <ont>
              <id>9</id>
              <serie>EJMP0003A0F1</serie>
              <perfil>hogar-500</perfil>
              <descripcion>alta de prueba</descripcion>
            </ont>
          </puerto-pon>
        </puertos-pon>
      </acceso>
    </config>
  </edit-config>
</rpc>
```

Y así contesta la OLT simulada si el número de serie no cumple el patrón (los mensajes vienen en inglés, como en casi todos los equipos). Fíjate en `error-path`: dice exactamente qué hoja falló, algo que la consola nunca da.

```
<rpc-reply message-id="105" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <rpc-error>
    <error-type>application</error-type>
    <error-tag>invalid-value</error-tag>
    <error-severity>error</error-severity>
    <error-path>/acceso/puertos-pon/puerto-pon[nombre='0/5/3']/ont[id='9']/serie</error-path>
    <error-message>serie EJMP0003A0F: must match EJMP[0-9A-F]{8}</error-message>
  </rpc-error>
</rpc-reply>
```

En Python, la biblioteca libre **ncclient** se encarga del SSH, del saludo y de armar y desarmar el XML. El gestor del curso la usa en el *driver* de cualquier marca que tenga NETCONF.

### Práctica (en la terminal): Cambia la descripción de una ONT con NETCONF y confírmala con `commit`

Vas a conectarte por NETCONF a la OLT simulada del curso, leer la configuración de Carmen, cambiar su descripción en el almacén candidato y comprobar que `running` no cambia hasta el `commit`. Necesitas el proyecto `gestor-olt-ejemplo` instalado como en el [capítulo 02](https://aaramirez.github.io/gestores-de-olt/02-arquitectura.html), con su entorno virtual activado. Deja la OLT simulada corriendo en una terminal:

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

En otra terminal, con el entorno activado, guarda este programa como `netconf_carmen.py` en la carpeta del proyecto:

```
from ncclient import manager

NS = "urn:ejemplo:gestores-de-olt:acceso"
CARMEN = "<puerto-pon><nombre>0/5/3</nombre><ont><id>5</id>{}</ont></puerto-pon>"
FILTRO = f'<acceso xmlns="{NS}"><puertos-pon>{CARMEN.format("")}</puertos-pon></acceso>'
NUEVA = "<descripcion>Casa 214, orden OS-77120</descripcion>"
CAMBIO = f'<config><acceso xmlns="{NS}"><puertos-pon>{CARMEN.format(NUEVA)}</puertos-pon></acceso></config>'

with manager.connect(host="127.0.0.1", port=8301, username="gestor",
                     password="gestor123", hostkey_verify=False,
                     look_for_keys=False, allow_agent=False) as olt:
    print("Capacidades:", [c for c in olt.server_capabilities if "candidate" in c])
    print("ANTES, running:", olt.get_config("running", filter=("subtree", FILTRO)))
    olt.edit_config(target="candidate", config=CAMBIO)
    print("DESPUÉS DE edit-config, running:", olt.get_config("running", filter=("subtree", FILTRO)))
    print("DESPUÉS DE edit-config, candidate:", olt.get_config("candidate", filter=("subtree", FILTRO)))
    olt.commit()
    print("DESPUÉS DE commit, running:", olt.get_config("running", filter=("subtree", FILTRO)))
```

```
python netconf_carmen.py
```

1. Compara las tres lecturas de `running`: antes, después de `edit-config` y después de `commit`.
2. Cambia en el programa el texto de `NUEVA` por una descripción de más de 64 caracteres y vuelve a correrlo.
3. Prueba también a quitar la línea del `commit` y a leer la ONT de Carmen por la consola (`display ont info 0/5/3 5`) mientras el cambio está solo en el borrador.

**Qué observar:** la descripción nueva aparece en `candidate` pero no en `running` hasta que se hace el `commit`; ese es el borrador en acción. Con un texto que no cumple el modelo, la OLT contesta con un `rpc-error` `invalid-value` con la ruta del dato (`.../ont[id='5']/descripcion`) y no aplica nada; ncclient lo muestra como una excepción `RPCError: descripcion: longer than 64 characters (model: length 0..64)`. La solución del proyecto hace los mismos pasos, muestra el `error-path` y prueba además editar `running` directo, que la OLT rechaza (`operation-not-supported`):

```
python soluciones/cap05/netconf_descripcion.py --puerto 0/5/3 --ont 5 --descripcion "Casa 214 - Carmen"
```

Para conectarse con ncclient a la OLT simulada hacen falta `hostkey_verify=False, look_for_keys=False, allow_agent=False`, como en el programa. Al terminar, si quieres devolverle a Carmen su descripción original, corre `python -m olt_simulada.control --olt 8081 reiniciar`.

## Los modelos del Broadband Forum para el acceso: TR-383 y TR-385

Un modelo YANG solo sirve entre marcas si todas usan el mismo. Para las redes de acceso, ese trabajo lo hace el **Broadband Forum**, el consorcio de operadores y fabricantes que también publica TR-069 para los equipos de la casa. Sus modelos se publican como informes técnicos (*Technical Reports*, TR) y el código YANG, en un repositorio público de GitHub. Los dos que le importan a un gestor de OLT son:

- **TR-383** (*Common YANG Modules for Access Networks*, módulos YANG comunes para redes de acceso): lo que comparte cualquier equipo de acceso, sea de fibra, de cobre o de otra tecnología. Interfaces, subinterfaces con sus VLAN, reenvío de capa 2, calidad de servicio, multicast para la TV, hardware (tarjetas, puertos y transceptores). Se amplía con enmiendas periódicas.
- **TR-385** (*YANG Modules for PON Management*, módulos YANG para la gestión de PON): lo propio de las redes ópticas pasivas de la UIT-T, como GPON, XGS-PON y sus sucesoras. Puertos PON, canales, T-CONT y puertos GEM, la activación y la autenticación de las ONT.

TR-385 describe la ONT con dos objetos que vale la pena conocer por su nombre, porque aparecen en todas las OLT que lo implementan. La **v-ANI** (*virtual Access Network Interface*, interfaz virtual de red de acceso) es la ONT **tal como la ve la OLT**: la que se configura en el puerto PON, con su número de ONT y el número de serie esperado (`expected-serial-number`, el de la práctica anterior). La **ANI** es la interfaz óptica de la ONT **tal como la ve la propia ONT**. Unir una con otra es, en el idioma del modelo, «autorizar» la ONT.

Fibra Ejemplo no implementa TR-385 completo en su OLT simulada: el modelo del curso es una versión de juguete, con la misma idea (por cada puerto PON, una lista de ONT con su número, el número de serie esperado, el perfil y el estado) en unas pocas hojas. Un modelo estándar real tiene decenas de módulos y miles de líneas.

### Las extensiones de cada fabricante

En la práctica, ninguna OLT habla «TR-385 puro». Los fabricantes implementan el estándar **y** agregan módulos propios con `augment` para lo que el estándar no cubre (sus perfiles de línea, sus alarmas, sus funciones especiales), y declaran `deviation` para lo que no soportan. Algunos, además, ofrecen solo su modelo propio por NETCONF, sin el estándar.

Para el gestor esto tiene una consecuencia de diseño: aunque dos marcas hablen NETCONF, **siguen necesitando dos *drivers***, porque el XML que aceptan no es idéntico. Lo que cambia es el tamaño del *driver*: traducir entre dos árboles con nombre es mucho más corto y más seguro que leer tablas de texto. El [capítulo 06](https://aaramirez.github.io/gestores-de-olt/06-el-driver-por-marca.html) arma esa interfaz común.

> **En la práctica.** Antes de confiar en el modelo estándar de una OLT, el equipo de Valentina lee de la propia OLT tres listas: los módulos que implementa (los anuncia en su `<hello>`), las desviaciones declaradas y la versión de cada módulo. Van a la tabla de capacidades del final del capítulo. Un módulo «soportado» con veinte desviaciones es, para el gestor, un módulo propio con otro nombre.

## APIs REST de fabricantes y RESTCONF

La tercera puerta se parece a la web. Una **API** (*Application Programming Interface*, interfaz de programación de aplicaciones) es un contrato para que un programa le pida cosas a otro. Las APIs **REST** (*Representational State Transfer*, transferencia de estado representacional) son el estilo más común: cada cosa tiene una dirección web (un **recurso**, *resource*) y se usan los métodos de **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto) para leerla o cambiarla: `GET` lee, `POST` crea, `PUT` o `PATCH` cambian y `DELETE` borra.

**Las APIs REST propias de cada fabricante.** Muchas OLT nuevas, o el sistema del fabricante que está delante de ellas, ofrecen una API REST con recursos propios. La OLT simulada del curso tiene una así: `GET /api/onts?puerto=0/5/3` lista las ONT de un puerto, `GET /api/onts/0/5/3/5` devuelve la de Carmen, `POST /api/onts` da de alta una nueva, `PATCH` le cambia el perfil y `DELETE /api/onts/{posicion}` la borra. Son fáciles de usar, pero cada fabricante las diseña a su manera y casi ninguna tiene transacciones: si un alta son tres pedidos y falla el tercero, los dos primeros ya quedaron.

**RESTCONF** ([RFC 8040](https://www.rfc-editor.org/rfc/rfc8040)). Es el hermano web de NETCONF: los mismos modelos YANG, pero con pedidos HTTP sueltos en lugar de una sesión SSH. Cada nodo del árbol YANG tiene su dirección bajo `/restconf/data/`, y los datos pueden ir en XML o en JSON (con el tipo `application/yang-data+json`). La ONT de Carmen en el modelo del curso sería algo como `GET /restconf/data/ejemplo-acceso:acceso/puertos-pon/puerto-pon=0%2F5%2F3/ont=5` (las barras del nombre del puerto van codificadas). La OLT simulada no tiene RESTCONF; su API es del primer tipo. RESTCONF valida contra el modelo como NETCONF, pero cada pedido se aplica solo: no tiene almacén candidato ni `commit` de varios pedidos juntos.

|  | API REST del fabricante | RESTCONF | NETCONF |
|---|---|---|---|
| Modelo publicado | a veces, en un PDF | sí, YANG | sí, YANG |
| Formato | JSON, casi siempre | JSON o XML | XML |
| Validación previa | según el fabricante | contra el modelo | contra el modelo |
| Varios cambios como uno | rara vez | no | sí, con `candidate` y `commit` |
| Facilidad para empezar | alta | alta | media |
| Igual entre marcas | no | si comparten modelo | si comparten modelo |

> **Laboratorio interactivo: La misma alta, tres puertas**
>
> Elige una puerta (consola, NETCONF o REST) y avanza paso a paso el alta de la ONT `EJMP0003A0F1` en la posición `0/5/3/9` de la OLT simulada. Mira cada mensaje que sale y cada respuesta que vuelve. Después elige dónde se corta la conexión (antes de un paso, o durante un paso con la respuesta perdida) y repite: compara en qué estado queda la OLT en cada puerta y qué cree el gestor que pasó.
>
> La OLT, los comandos y los recursos son los de la OLT simulada del curso (marca A, firmware A-5.2), salvo el paso del puerto de servicio, que es propio de este laboratorio: muestra qué pasa cuando un alta necesita más de un pedido.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-lab-1

## VOLTHA y SEBA: la OLT convertida en un equipo sencillo

Las tres puertas anteriores suponen que la OLT es una caja inteligente, con su sistema operativo y su consola, a la que el gestor le habla desde afuera. Hay otra idea, que viene del mundo de las **SDN** (*Software-Defined Networking*, redes definidas por software): sacar la inteligencia de la caja y ponerla en un software central.

**VOLTHA** (*Virtual OLT Hardware Abstraction*, abstracción de hardware de OLT virtual) es un proyecto de código abierto que hace eso con las OLT. Nació en la **ONF** (*Open Networking Foundation*, Fundación de Redes Abiertas) y desde fines de 2023 lo cuida **LF Broadband**, un fondo de la Linux Foundation, junto con **SEBA** (*SDN-Enabled Broadband Access*, acceso de banda ancha habilitado por SDN), el diseño de referencia que lo usa. Según el propio proyecto, VOLTHA está en producción en operadores grandes de Europa y Asia.

La idea, simplificada, tiene tres capas:

- **Abajo, la OLT** es una «caja blanca» (*white box*): hardware con chips PON y un programa pequeño, el **agente** (*agent*), que solo sabe obedecer. En el adaptador más usado, el agente se llama OpenOLT y habla con VOLTHA por **gRPC** (*gRPC Remote Procedure Calls*, un sistema de llamadas remotas de código abierto).
- **En el medio, VOLTHA** tiene un **adaptador** (*adapter*) por tipo de OLT y otro por tipo de ONT, que se ocupa de **OMCI** (*ONU Management and Control Interface*, la interfaz de gestión de la ONT que define la UIT-T, a fondo en [«ONT»](https://aaramirez.github.io/ont/temario.html)). Hacia arriba, VOLTHA presenta todo el sistema PON, con sus cientos de ONT, como si fuera **un switch Ethernet programable**.
- **Arriba, un controlador SDN** (en SEBA, ONOS, un controlador de código abierto) maneja ese «switch» con **OpenFlow**, un protocolo estándar para programar switches, y los sistemas del operador le piden servicios a través de una capa de mediación.

*Diagrama: **VOLTHA y SEBA en capas.** Tres franjas, de arriba hacia abajo. Arriba, los sistemas del negocio (OSS y BSS) y el controlador SDN, que ve un único switch programable. En el medio, VOLTHA: su núcleo, un adaptador de OLT y un adaptador de ONT que habla OMCI. Abajo, en la red del operador, la OLT de caja blanca con su agente y las ONT de las casas, unidas por la fibra. A la derecha, para comparar, el camino del gestor de este curso: el gestor con un *driver* por marca que habla directo con cada OLT completa. Las flechas indican qué protocolo usa cada tramo: OpenFlow arriba, gRPC hacia la OLT, OMCI hacia la ONT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-4))

¿Por qué no lo usa todo el mundo? Exige OLT compatibles con un agente abierto, un equipo que opere una plataforma de **contenedores** (*containers*, programas empaquetados con todo lo que necesitan) y asumir el soporte de punta a punta. Para un operador mediano con OLT de dos marcas ya instaladas, como Fibra Ejemplo, VOLTHA es una opción para las OLT que compre en el futuro, no una forma de manejar las que ya tiene. Por eso el gestor del curso trata a VOLTHA como **una marca más**: si algún día hay OLT detrás de VOLTHA, tendrán su *driver* que hable con VOLTHA por su API, y el resto del gestor no se entera.

> **Un caso real.** Un operador FTTH de la región probó en un mismo año una OLT de caja blanca con VOLTHA y un gestor propio para sus OLT existentes. VOLTHA funcionó en el laboratorio, pero pedía un equipo de plataforma que el operador no tenía. El gestor propio empezó por consola en todas las OLT y pasó a NETCONF en las que lo tenían bien implementado. La lección: elegir la puerta por OLT, no por moda, y dejar que el *driver* esconda la diferencia.

## Qué soporta cada OLT de verdad: la tabla antes de elegir puerta

Que el folleto de una OLT diga «soporta NETCONF/YANG» no significa que sirva para todo. Hay OLT con NETCONF solo para leer, o solo para una parte de la configuración (las interfaces sí, las ONT no), o sin TR-385, o con un `commit` que tarda un minuto. Por eso, antes de escribir un *driver*, el equipo arma una **tabla de capacidades** por marca, modelo y versión de firmware, y la llena probando contra una OLT de laboratorio, no leyendo folletos.

Para la marca A con el firmware `A-5.2`, la tabla de Fibra Ejemplo quedó así. La de la marca B la arma Tomás en el próximo capítulo.

| Tarea | Consola | SNMP | NETCONF | REST |
|---|---|---|---|---|
| Listar las ONT de un puerto | sí, con plantilla TextFSM | sí, con `bulkwalk` | sí | sí |
| Ver ONT sin configurar | sí (`display ont autofind`) | sí, y *trap* | no, no está en el modelo | sí (`/api/sin-configurar`) |
| Autorizar una ONT con su perfil | sí | no | sí, con `commit` | sí, sin transacción |
| Cambiar el perfil (el plan) | sí | no | sí, con `commit` | sí |
| Leer potencias | sí | sí, la más barata | sí | sí |
| Leer la configuración completa | sí (`display current-configuration`) | no | sí (`get-config`) | solo las ONT |
| Volver atrás si falla | a mano | — | `discard-changes` | a mano |

Cada fila tiene una **puerta elegida** y una de respaldo. En la `OLT-NORTE-1`, el gestor escribe por NETCONF, lee potencias por SNMP porque es lo que menos carga a la OLT ([capítulo 14](https://aaramirez.github.io/gestores-de-olt/14-colectar-sin-saturar.html)) y usa la consola solo para lo que ninguna otra puerta permite. Esa decisión vive dentro del *driver*: el resto del gestor pide «autorizar» y no sabe por qué puerta salió.

*Diagrama: **Elegir puerta por tarea.** Una matriz con las tareas del gestor en filas (autorizar, cambiar el perfil, leer potencias, ver ONT sin configurar, leer la configuración completa) y las cuatro puertas en columnas. En cada celda, un círculo lleno marca la puerta elegida para la marca A, un círculo vacío la de respaldo y una raya lo que esa puerta no permite. Debajo, la regla con que se elige: primero la que tiene modelo y transacción, después la que menos carga a la OLT, y la consola al final.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html#05-diagrama-5))

Valentina cerró la reunión del lunes con la respuesta a su propia pregunta. Tomás escribiría el alta de la marca A por NETCONF y dejaría la consola como respaldo, y el *driver* de la marca B empezaría por la consola, la puerta que ya conocía, hasta llenar la tabla de la marca B. La regla que se llevaron es la de este capítulo: **cuando la OLT ofrece un modelo de datos y transacciones, se usan; la consola queda para lo que ninguna otra puerta permite.**

### Pruébate

- **¿Qué diferencia hay entre YANG y NETCONF?**
  Respuesta: YANG es el modelo de datos: dice qué se puede configurar, cómo se llama cada cosa y qué reglas cumple. NETCONF es el protocolo que transporta esos datos para leerlos y escribirlos. RESTCONF usa los mismos modelos con otro protocolo.
- **¿Para qué sirve el almacén `candidate` de NETCONF?**
  Respuesta: Es un borrador: el gestor escribe ahí todos los cambios, la OLT los valida y solo se aplican juntos con `commit`. Si algo falla, `discard-changes` los descarta y `running` queda intacto.
- **Una OLT rechaza un `edit-config` y devuelve un `rpc-error`. ¿Qué dato del error le ahorra trabajo al gestor frente a la consola?**
  Respuesta: El `error-path`, que dice exactamente qué hoja del modelo falló, junto con un `error-tag` estándar. En la consola el error es texto libre que cambia entre versiones.
- **¿Qué cubren TR-383 y TR-385?**
  Respuesta: TR-383, los módulos YANG comunes a cualquier red de acceso (interfaces, VLAN, reenvío, QoS, multicast, hardware). TR-385, los propios de las PON de la UIT-T (puertos PON, canales, T-CONT, GEM, activación y autenticación de las ONT).
- **¿Qué hace VOLTHA con la OLT y por qué Fibra Ejemplo no lo adopta para su red actual?**
  Respuesta: Convierte una OLT de caja blanca en un equipo sencillo y presenta todo el sistema PON como un switch programable para un controlador SDN. Exige OLT compatibles con su agente y un equipo de plataforma; sirve para OLT futuras, no para las que ya están instaladas.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es el «marco» de mensajes de NETCONF y por qué la versión 1.1 cambió el separador `]]>]]>` por bloques con longitud?
   Pista: busca «NETCONF chunked framing [RFC 6242](https://www.rfc-editor.org/rfc/rfc6242)».
2. ¿Qué es la arquitectura NMDA y qué almacenes agrega, como `operational`?
   Pista: busca «[RFC 8342](https://www.rfc-editor.org/rfc/rfc8342) Network Management Datastore Architecture».
3. ¿Qué es gNMI y en qué se diferencia de NETCONF para leer datos de los equipos?
   Pista: busca «gNMI OpenConfig specification».
4. ¿Qué es un controlador SDN como ONOS y qué diferencia hay entre su interfaz «hacia el norte» y «hacia el sur»?
   Pista: busca «ONOS northbound southbound».

### Para saber más

- [RFC 6241: Network Configuration Protocol, NETCONF (IETF, inglés)](https://www.rfc-editor.org/rfc/rfc6241) · norma
- [RFC 7950: The YANG 1.1 Data Modeling Language (IETF, inglés)](https://www.rfc-editor.org/rfc/rfc7950) · norma
- [RFC 8040: RESTCONF Protocol (IETF, inglés)](https://www.rfc-editor.org/rfc/rfc8040) · norma
- [Modelos YANG del Broadband Forum, con TR-383 y TR-385 (GitHub, inglés)](https://github.com/BroadbandForum/yang) · referencia
- [VOLTHA en LF Broadband (inglés)](https://lfbroadband.org/voltha/) · lectura
- [Documentación de ncclient, la biblioteca NETCONF de Python (inglés)](https://ncclient.readthedocs.io/) · referencia
- [Automatización de red, capítulo 30 de Cómo funciona un telco](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) · lectura
