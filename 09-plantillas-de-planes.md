---
titulo: "Plantillas de planes: de «500 Mbps» a los comandos de cada marca"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 09 de 16"
url: https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Plantillas de planes: de «500 Mbps» a los comandos de cada marca

*Ventas vende «Hogar 500»; la OLT de la marca A quiere un perfil de línea y la de la marca B quiere otra cosa. Este capítulo escribe el plan una sola vez, en el idioma del gestor, y deja que el software lo traduzca a cada marca, a cada firmware y a cada versión.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html.

Es lunes en la oficina del equipo del gestor de Fibra Ejemplo. Valentina, la líder técnica, abre la planilla que el área de red usa desde hace años para saber qué perfil va con cada plan. Tiene tres pestañas, una por marca, y en la pestaña de la marca B alguien escribió a mano «hogar-500 (ojo: en la NORTE-3 se llama distinto)». Nadie recuerda por qué.

Tomás, que escribe el *driver* de la marca B, lo resume así: «Si el gestor copia esa planilla, copia también sus errores». La decisión del equipo es otra: el plan se escribe **una sola vez**, en un formato propio del gestor que no sabe de marcas, y lo que necesita cada OLT se **genera** desde ahí. Este capítulo cuenta cómo es ese formato, cómo se traduce, qué pasa cuando cambia y por qué hay cosas del plan que la OLT ni siquiera ve.

## Los perfiles de la OLT en una línea

Una **OLT** (*Optical Line Terminal*, terminal de línea óptica), el equipo de la central que atiende las fibras de cientos de casas, no se configura cliente por cliente desde cero. Guarda **perfiles** (*profiles*): recetas con nombre que muchas **ONT** (*Optical Network Terminal*, terminal de red óptica), los equipos de las casas, comparten. Casi todas las marcas reparten esa receta en tres familias:

- el **perfil de línea** (*line profile*): qué canales viajan por la fibra y qué turnos de subida reciben;
- el **perfil de servicio** (*service profile*): por qué puertos de la ONT sale cada servicio;
- el **perfil de tráfico** (*traffic profile*): cuánto y con qué prioridad pasa por cada canal.

Detrás de esas palabras hay piezas de GPON que este curso no vuelve a explicar: los **T-CONT** (*Transmission Container*, contenedor de transmisión), las colas de subida de cada ONT; los **puertos GEM** (de *GPON Encapsulation Method*, método de encapsulado de GPON), los canales; la **DBA** (*Dynamic Bandwidth Allocation*, asignación dinámica de ancho de banda), que reparte los turnos, y las **VLAN** (*Virtual Local Area Network*, red local virtual), las etiquetas que separan cada servicio. Todo eso está a fondo en el capítulo de perfiles del curso [OLT: la cabecera de la red de fibra](https://aaramirez.github.io/olt/temario.html). Aquí importa una sola consecuencia: **cada marca corta la receta a su manera**, y el gestor tiene que hablar con todas.

> **Imagínalo así.** Piensa en una canción que va a tocar una banda. El compositor no escribe una canción distinta para la trompeta, otra para el saxofón y otra para el piano: escribe una sola **partitura** y después se sacan las **partes** de cada instrumento, transportadas a su tono. Si el compositor cambia un compás, nadie corrige las partes a mano: se vuelven a sacar de la partitura. El plan comercial es la partitura; los comandos de la marca A y de la marca B son las partes. Y el *driver* es el copista que sabe en qué tono toca cada instrumento.

## La plantilla del gestor: el plan en un formato neutro

Una **plantilla de plan** (*plan template*) es un archivo de texto que describe **qué** necesita una casa con ese plan, sin decir **cómo** lo escribe cada marca. En el proyecto del curso viven en la carpeta `planes/` y están en **YAML** (*YAML Ain't Markup Language*, un formato de datos legible por personas, con sangrías en lugar de llaves), el mismo formato que usan muchas herramientas de automatización de redes.

Esta es la plantilla del plan de Carmen, «Hogar 500 + Voz», tal como la escribe Fibra Ejemplo en su versión 3:

```
plan: hogar-500-voz
nombre_comercial: "Hogar 500 + Voz"
version: 3
oss: acceso-500-250          # el nombre del mismo plan en el catálogo del OSS
velocidad:                   # informativa: la aplica el BNG, no la OLT
  bajada_mbps: 500
  subida_mbps: 250
equipo: hgu                  # ONT con router (HGU) o puente (SFU)
servicios:
  internet:
    vlan: 100
    clase: mejor-esfuerzo
    techo_subida_mbps: 550
  voz:
    vlan: 30
    clase: asegurada
    asegurado_mbps: 2
    puertos_telefonicos: 1
  gestion:
    vlan: 50
    clase: asegurada
    asegurado_mbps: 2
```

El archivo del proyecto, `planes/hogar-500-voz.yaml`, es más corto: no trae el nombre del OSS, el equipo, la clase de turno ni el techo, ni el servicio de gestión. Agrega en cambio un bloque `marcas` con el nombre del perfil de cada marca, porque la OLT simulada ya trae esos perfiles creados:

```
nombre: hogar-500-voz
version: 1
comercial: "Hogar 500 + Voz"
bajada_mbps: 500
subida_mbps: 250
servicios:
  - tipo: internet
    vlan: 100
  - tipo: voz
    vlan: 30
marcas:
  A:
    perfil: hogar-500-voz
  B:
    perfil: hogar-500-voz
```

La idea es la misma. `gestor/planes.py` lee esos archivos y hace las dos traducciones: `perfil_para("hogar-500-voz", "B")` da el perfil de la marca y `plan_de_perfil("HOGAR-500-VOZ", "B")` hace el camino de vuelta, sin importar las mayúsculas.

Fíjate en lo que **sí** dice: los servicios, la VLAN de cada uno, la clase de turno que necesita (asegurada para la voz y la gestión, de **mejor esfuerzo**, *best effort*, para Internet), un techo de subida en la PON y el tipo de equipo. Y fíjate en lo que **no** dice: ningún comando, ningún número de T-CONT, ningún nombre de perfil de una marca. Tampoco dice nada de una casa en particular: el número de serie, la posición en el puerto y la etiqueta de cliente los pone la orden de alta, no el plan.

Tres reglas hacen que una plantilla sirva por años:

- **Un plan, un archivo, un dueño.** El catálogo comercial vive en el **BSS** (*Business Support Systems*, sistemas de soporte del negocio) y el catálogo de servicios, en el **OSS** (*Operations Support Systems*, sistemas de soporte de la operación). La plantilla del gestor es la traducción de ese plan a la red de acceso, y el campo `oss` guarda el nombre que usa el OSS (`acceso-500-250`) para que una orden que llega con ese nombre encuentre su plantilla. El ACS tiene su propio perfil para el equipo de la casa, también llamado `hogar-500-voz`: el plan es la llave común, cada sistema guarda su parte.
- **Datos, no lógica.** La plantilla no tiene condiciones ni bucles. Si un plan necesita «si es marca B, haz esto», eso es trabajo del *driver*, no del plan.
- **Validada antes de usarse.** Un **esquema** (*schema*), la lista de campos permitidos con su tipo y su rango, rechaza la plantilla que trae una VLAN 5000 (las VLAN van de 1 a 4094) o dos servicios en la misma VLAN. Es mucho más barato que lo note el gestor al cargar el archivo que el cliente al no tener teléfono.

## Los planes de Fibra Ejemplo escritos como plantillas

Fibra Ejemplo vende tres planes: «Hogar 200», «Hogar 500» y «Hogar 1000», cada uno con telefonía opcional. El gestor empieza con los que hay en Las Acacias, y en el proyecto del curso están en `hogar-200.yaml`, `hogar-500.yaml`, `hogar-500-voz.yaml` y `hogar-1000.yaml`.

Lo interesante es **cuánto se parecen**. Entre el plan de 200 y el de 500 cambian tres números: la velocidad comercial (200/100 frente a 500/250 Mbps) y el techo de subida de Internet en la PON (220 frente a 550 Mbps, un 10 % por encima del plan para que la PON nunca sea la que frena al cliente, como en el curso OLT). Entre «Hogar 500» y «Hogar 500 + Voz» cambia un solo bloque: el servicio de voz con su VLAN 30. La gestión, con su VLAN 50, está en los tres, porque sin ella el operador no puede administrar el equipo.

*Diagrama: **Tres planes, una forma.** Tres columnas, una por plantilla: `hogar-200`, `hogar-500` y `hogar-500-voz`. Cada fila es un campo de la plantilla: velocidad comercial, equipo, servicio de Internet (VLAN y techo de subida), servicio de voz y servicio de gestión. Las celdas iguales a la columna de la izquierda van en gris; las que cambian van resaltadas. Se ve que pasar de 200 a 500 toca solo la velocidad y el techo, y que agregar la voz suma un bloque sin tocar los demás. Abajo, en violeta, lo que esos cambios significan para la OLT: un perfil de línea distinto para 200 y 500, y un servicio más en la ONT para la voz.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-2))

Ese parecido no es casualidad: es diseño. Cuantos menos campos cambian entre planes, más fácil es el **cambio de plan**, la orden que más se repite después del alta. Cuando Elena pasa de 200 a 500 con la orden `OS-80455`, el gestor compara las dos plantillas, ve que en la OLT solo cambia el techo de subida de Internet y manda un único cambio: `aplicar_plan(posicion, plan)` sobre la ONT `0/5/3/1`. Nada de borrar y volver a crear la ONT.

Plantillas parecidas también permiten **herencia** (*inheritance*): `hogar-500-voz` podría decir «soy `hogar-500` más el bloque de voz». Ahorra texto, pero obliga a leer dos archivos para saber qué tiene un plan. El proyecto del curso escribe cada plan completo, que es más largo y más fácil de revisar; las dos decisiones son defendibles mientras el equipo elija una y la respete.

## De la plantilla a la marca: perfiles que existen y perfiles que hay que crear

La traducción la hace el *driver* de cada marca, el mismo del capítulo 6, con su operación `aplicar_plan`. Pero antes de asignarle un perfil a una ONT, el perfil tiene que **existir** en esa OLT. Ahí aparece la diferencia entre las marcas inventadas del curso, que copian lo que se ve en el mercado:

- **La marca A** guarda perfiles con nombre y los reutiliza: en la OLT simulada del curso, un perfil por plan, `hogar-500`, que se asigna en el alta con `ont add 0/5/3 9 sn EJMP0003A0F1 profile hogar-500`. Si se modifica un perfil en uso, el cambio llega a todas las ONT que lo usan cuando se confirma.
- **La marca B** separa más: un perfil de servicio con nombre (`onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500`), pero los canales se escriben en cada ONT. Y **no deja modificar un perfil que tiene ONT asignadas**: hay que crear uno nuevo y mover a los clientes.

La OLT simulada del curso simplifica esta parte: en las dos marcas trae ya creados los perfiles de los planes (`hogar-200`, `hogar-500`, `hogar-500-voz`, `hogar-1000` y `hogar-1000-voz`) y el alta solo los nombra. Los comandos para crear perfiles y canales que aparecen en este capítulo y en su laboratorio son ilustrativos, con la sintaxis inventada de cada marca.

*Diagrama: **Una plantilla, dos traducciones.** A la izquierda, la plantilla neutra `hogar-500-voz` con sus tres servicios. En el medio, los dos *drivers*, cada uno con su regla de traducción. Arriba, la marca A: la plantilla se convierte en un perfil con nombre en la `OLT-NORTE-1`, que muchas ONT comparten, y el alta de cada casa es una línea que lo nombra. Abajo, la marca B: la plantilla se convierte en un perfil de servicio en la `OLT-NORTE-3` más los canales escritos en cada ONT. A la derecha, el resultado en las dos OLT: la misma casa queda con los mismos servicios y las mismas VLAN, escritos de dos maneras.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-1))

Para que nada dependa de la memoria de nadie, el gestor sigue un procedimiento fijo cada vez que va a usar un plan en una OLT. Se llama **asegurar el perfil** (*ensure profile*) y tiene cuatro pasos:

1. **Leer** los perfiles que ya tiene la OLT.
2. **Comparar** cada uno con lo que la plantilla genera para esa marca y ese firmware. La forma práctica es una **huella** (*fingerprint* o *hash*): un resumen corto, como `9c41e2`, calculado sobre el contenido generado. Si la huella del perfil de la OLT coincide con la de la plantilla, el perfil está bien.
3. **Crear** el perfil solo si falta, con un nombre que lleva la versión (`hogar-500-v3`; los que trae la OLT simulada, como `hogar-500`, son de antes del gestor y no la llevan). Si existe con el mismo nombre pero otra huella, alguien lo cambió a mano: no se pisa, se avisa (el capítulo 11 trata esas diferencias).
4. **Asignar** el perfil a la ONT y **verificar** leyendo de vuelta lo que quedó.

*Diagrama: **Asegurar el perfil antes de usarlo.** Cuatro participantes: el trabajador del gestor, el *driver* de la marca A, la OLT `OLT-NORTE-1` y el inventario. ① El trabajador pide aplicar `hogar-500-voz` a la ONT `0/5/3/5`. ② El *driver* genera el perfil de la marca A desde la plantilla y calcula su huella. ③ y ④ Lee los perfiles de la OLT y recibe la lista. ⑤ Compara: el perfil `hogar-500-voz-v3` no existe, así que ⑥ lo crea. ⑦ Asigna el perfil a la ONT. ⑧ y ⑨ Lee la ONT de vuelta y confirma. ⑩ El trabajador guarda en el inventario la plantilla y la versión que quedaron aplicadas. A la derecha, las fases: preparar (sin tocar la OLT), comprobar, crear si falta y aplicar. Si el perfil ya existía con la misma huella, los pasos ⑤ y ⑥ se saltan.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-3))

Este procedimiento es la primera aparición de una idea que el capítulo 10 convierte en regla: **antes de escribir, leer; escribir solo lo que falta; después, comprobar**. Gracias a eso, asegurar el perfil diez veces seguidas deja la OLT igual que asegurarlo una.

Hay un tercer eje además de la marca: el **firmware**, el programa interno de la OLT. La marca A con firmware `A-5.2` y con `A-5.3` acepta los mismos perfiles, pero un firmware nuevo puede pedir un parámetro más o rechazar uno viejo. Por eso el traductor no es «marca A» sino «marca A, firmware `A-5.2`», y la batería de pruebas de contrato del capítulo 6 incluye generar los perfiles de todos los planes con cada versión. Un plan que no se puede traducir para una OLT se detecta en las pruebas, no en el alta de un cliente.

Pruébalo: arma el plan y mira lo que genera cada *driver*.

> **Laboratorio interactivo: Editor de plantillas**
>
> Elige la velocidad, el tipo de equipo y los servicios, y cambia las VLAN. A la izquierda queda la plantilla YAML y a la derecha, en vivo, lo que generan el *driver* de la marca A y el de la marca B para una ONT nueva. Mira qué perfiles ya existen en cada OLT y cuáles hay que crear. Después pon la voz en la misma VLAN que Internet y mira qué dice el validador.
>
> La sintaxis de las marcas A y B es la inventada del curso. Las OLT ya tienen los perfiles publicados de cada plan; si la plantilla no coincide con ninguno, el driver crea una versión nueva.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-lab-1

### Práctica (en la terminal): Traduce una plantilla a dos marcas con Python

Vas a escribir un traductor mínimo, sin el resto del gestor: lee una plantilla YAML y genera los comandos de la marca A y de la marca B del curso para una ONT. Necesitas Python 3.11 o más nuevo y la biblioteca PyYAML. Guarda el programa como `traducir_plan.py` en una carpeta vacía.

```
# Windows (PowerShell)
python -m pip install pyyaml
python traducir_plan.py

# macOS y Linux
python3 -m pip install pyyaml
python3 traducir_plan.py
```

```
import hashlib, json
import yaml

PLANTILLA = """
plan: hogar-500-voz
version: 3
servicios:
  internet: {vlan: 100, clase: mejor-esfuerzo, techo_subida_mbps: 550}
  voz:      {vlan: 30,  clase: asegurada, asegurado_mbps: 2}
  gestion:  {vlan: 50,  clase: asegurada, asegurado_mbps: 2}
"""

def validar(p):
    vlans = [s["vlan"] for s in p["servicios"].values()]
    assert all(1 <= v <= 4094 for v in vlans), "VLAN fuera de rango"
    assert len(vlans) == len(set(vlans)), "dos servicios en la misma VLAN"

def huella(texto):
    return hashlib.sha256(texto.encode()).hexdigest()[:6]

def marca_a(p, puerto, numero, serie):
    nombre = f"{p['plan']}-v{p['version']}"
    lineas = [f"profile add {nombre}"]
    for i, (srv, s) in enumerate(p["servicios"].items(), start=1):
        tcont = 1 if s["clase"] == "asegurada" else 2
        lineas.append(f"profile {nombre} gem {i} vlan {s['vlan']} tcont {tcont}  # {srv}")
    lineas.append(f"ont add {puerto} {numero} sn {serie} profile {nombre}")
    return nombre, lineas

def marca_b(p, puerto, numero, serie):
    nombre = f"{p['plan']}-v{p['version']}"
    lineas = [f"service-profile {nombre} create"]
    lineas.append(f"onu set {puerto}:{numero} serial {serie} service-profile {nombre}")
    for srv, s in p["servicios"].items():
        lineas.append(f"onu {puerto}:{numero} service {srv} vlan {s['vlan']}")
    return nombre, lineas

plan = yaml.safe_load(PLANTILLA)
validar(plan)
print("huella de la plantilla:", huella(json.dumps(plan, sort_keys=True)))
for marca, (nombre, lineas) in {
    "A": marca_a(plan, "0/5/3", 9, "EJMP0003A0F1"),
    "B": marca_b(plan, "1/1/3", 6, "EJMP0003B001"),
}.items():
    print(f"\n# marca {marca}: perfil {nombre}, huella {huella(chr(10).join(lineas))}")
    print("\n".join(lineas))
```

1. Corre el programa y compara las dos salidas: la misma plantilla, dos formas de escribirla.
2. Cambia `vlan: 30` por `vlan: 100` en la voz y vuelve a correrlo.
3. Devuelve la VLAN a 30, cambia `version: 3` por `version: 4` y mira qué pasa con el nombre del perfil y con las huellas.

**Qué observar:** la huella de la plantilla no cambia si cambias el orden de los servicios en el texto (por el `sort_keys`), pero sí si cambias cualquier valor; con eso el gestor sabe si dos perfiles son «el mismo» sin compararlos campo por campo. El validador detiene la plantilla con dos servicios en la misma VLAN antes de que llegue a ninguna OLT. La sintaxis de las marcas A y B es la inventada del curso: con una OLT real, cada línea sale del manual del fabricante, y la estructura del programa es la misma.

## Versiones de plantilla: los clientes que se quedan atrás

Un plan cambia con los años. Fibra Ejemplo sube el techo de subida, agrega la TV en la VLAN 40, cambia la clase de la gestión. Cada cambio de la plantilla es una **versión** nueva: el campo `version` sube de 2 a 3 y el archivo viejo no se borra, porque hay clientes que todavía lo tienen.

Esa es la parte que una planilla nunca resuelve: **saber qué versión tiene cada cliente**. En el gestor, el inventario del capítulo 7 guarda, para cada servicio, el plan y la versión con que se configuró (en la columna del estado observado) y el plan y la versión que debería tener (en la del estado deseado). Cuando sale `hogar-500` versión 3, el deseado de todos los clientes de ese plan pasa a 3, pero el observado sigue en 2 hasta que el gestor los migra. La diferencia entre las dos columnas es, literalmente, la lista de trabajo.

Las versiones tienen otra ventaja: dicen **qué tipo de cambio** es. Una convención útil, inspirada en el **versionado semántico** (*semantic versioning*), separa dos clases:

- **Cambios compatibles**: un techo un poco más alto, una prioridad distinta. Se aplican sobre el servicio en marcha, el cliente no lo nota y se pueden migrar a todos sin apuro.
- **Cambios que cortan**: una VLAN distinta, un servicio que cambia de puerto en la ONT. Durante unos segundos la casa pierde ese servicio, a veces hay que tocar también el **BNG** (*Broadband Network Gateway*, pasarela de red de banda ancha) o la plataforma de voz, y conviene hacerlos de madrugada, por lotes y con aviso.

Mira qué pasa con los clientes cuando la plantilla cambia.

> **Laboratorio interactivo: Nueva versión**
>
> Elige qué cambia en la plantilla de «Hogar 500»: el techo de subida, la VLAN de gestión o la TV. Mira cuántos clientes de cada OLT quedan en la versión vieja y qué lote propone el gestor para empezar. Después migra lote por lote, sube la tasa de fallas y mira cuándo se detiene solo.
>
> Las 20 OLT de las centrales Norte, Centro y Sur con sus clientes de «Hogar 500» (números de ejemplo). La A y la B al lado de cada OLT son su marca. Las fallas se sortean en cada lote.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-lab-2

## Cambiar una plantilla para miles de clientes

Cambiar una plantilla en el archivo toma un minuto. Llevar el cambio a todos los clientes de ese plan en las 20 OLT de las centrales Norte, Centro y Sur, que son miles, es otra cosa. La forma segura tiene cuatro piezas:

**Piloto.** El primer lote es chico y elegido a propósito: unas pocas decenas de clientes, de **las dos marcas** y de los firmwares que hay en la red, idealmente en una OLT donde el equipo del NOC pueda mirar de cerca. Un cambio que funciona en la marca A y falla en la B se descubre con 20 clientes y no con 2.000.

**Lotes que crecen.** Si el piloto sale bien, el siguiente lote es más grande (el 10 %, después el 25 %, después el resto), siempre **una OLT a la vez por trabajador**, porque la OLT es la que pone el límite: el capítulo 10 explica por qué dos trabajos no deben configurar la misma OLT a la vez.

**Verificación después de cada lote.** No alcanza con que el comando se haya aceptado. Después de cada lote, el gestor lee las ONT migradas y comprueba lo que se puede comprobar: que la ONT sigue en línea, que su potencia no cambió, que tiene el perfil nuevo. Si la plataforma lo permite, también mira señales de los otros sistemas, como las sesiones del BNG de esas casas.

**Una regla para detenerse.** Antes de empezar se fija un **umbral de error**: por ejemplo, si más del 2 % de un lote falla, el despliegue se detiene solo y espera a una persona. Detenerse no es fracasar; es lo que evita que un error en la plantilla llegue a todos.

*Diagrama: **Un cambio de plantilla en olas.** De izquierda a derecha, cuatro olas: piloto (unos 20 clientes de las dos marcas), 10 %, 25 % y el resto. Entre una ola y la siguiente hay una compuerta de verificación: ONT en línea, potencia igual y perfil nuevo leído de vuelta. Si una compuerta encuentra más fallas que el umbral, una flecha rosada baja a «detener y avisar», con la opción de volver los clientes del lote a la versión anterior. Debajo de cada ola, cuántos clientes quedan en la versión vieja y en la nueva.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html#09-diagrama-4))

> **Un caso real.** Un operador FTTH de la región cambió el perfil de una marca de OLT para mejorar la prioridad de la voz y lo aplicó a todas las OLT de esa marca en una noche, directo en el perfil compartido. En los firmwares nuevos funcionó; en una versión vieja, el equipo aceptó el comando pero dejó a las ONT con el canal de voz sin turno asegurado, y los teléfonos empezaron a cortarse al día siguiente, en horario de llamadas. Volver atrás llevó otra noche. Desde entonces ese operador no modifica un perfil compartido: crea uno nuevo con la versión en el nombre, lo prueba en un piloto por cada firmware de la red y mueve a los clientes por lotes.

## Lo que la OLT no configura: la velocidad que siente el cliente

Queda una pregunta que el área comercial siempre hace: si el plan es de 500 Mbps, ¿dónde está ese 500 en la OLT? La respuesta corta es que **no está**, o no está como límite.

La OLT pone un **techo** generoso a la subida de Internet en la PON (los 550 Mbps de la plantilla) y reparte turnos, pero el límite exacto que siente el cliente, los 500 de bajada y los 250 de subida, lo aplica el BNG, el equipo que abre la sesión de cada casa hacia Internet, con una **política** (*policy*) por plan: `PLAN-200`, `PLAN-500`. Es una decisión de diseño de Fibra Ejemplo, explicada en el curso [OLT](https://aaramirez.github.io/olt/temario.html), y tiene una ventaja clara: una promoción de «doble velocidad por un mes» se resuelve en el BNG, sin tocar ninguna OLT. Cómo se cambia esa política en caliente está en el curso [BNG](https://aaramirez.github.io/bng/temario.html), y el software que lo hace, en [Automatizar el BNG](https://aaramirez.github.io/automatizacion-del-bng/temario.html).

Por eso la plantilla del gestor guarda la velocidad comercial como dato **informativo**: el gestor no la configura, pero la conoce, para mostrarla en la pantalla y para que el servicio de órdenes sepa qué parte de un cambio de plan va a la OLT y qué parte va al RADIUS y al BNG. El capítulo 13 arma esa división completa.

> **En la práctica.** Cuando alguien pide «crear el plan de 750 megas para mañana», la pregunta útil para el equipo del gestor es cuál de las tres piezas cambia. Si solo cambia la velocidad comercial, es un trabajo del BNG y el gestor solo agrega una plantilla que reutiliza el techo de 1000. Si cambia el techo de la PON o un servicio, es una plantilla nueva, su traducción para cada marca y firmware, la batería de pruebas y un piloto. Saberlo de antemano evita prometer en un día lo que lleva una semana.

El plan de 500 Mbps de Carmen, entonces, vive en cuatro lugares: en el catálogo del BSS como producto, en el OSS como `acceso-500-250`, en el gestor como `hogar-500-voz` versión 3 y en el BNG como `PLAN-500`. Lo que hace este capítulo es que, al menos en la red de acceso, exista **una sola fuente**.

La idea que queda: **el plan se escribe una vez en el idioma del gestor; los perfiles de cada marca son una traducción generada, no una copia a mano.**

### Pruébate

- **¿Qué dice una plantilla del gestor y qué no dice?**
  Respuesta: Dice los servicios, sus VLAN, la clase de turno, el techo de subida en la PON, el tipo de equipo y la velocidad comercial como dato informativo. No dice comandos ni nombres de perfiles de ninguna marca, ni datos de una casa (serie, posición, etiqueta de cliente).
- **¿Qué cambia en la OLT cuando Elena pasa de Hogar 200 a Hogar 500?**
  Respuesta: Solo el techo de subida de Internet en la PON (de 220 a 550 Mbps), que en la marca A es un perfil distinto. La velocidad que ella siente la cambia el BNG con su política.
- **¿Qué son los cuatro pasos de «asegurar el perfil»?**
  Respuesta: Leer los perfiles de la OLT, compararlos por su huella con lo que genera la plantilla, crear solo el que falta y asignarlo a la ONT verificando después.
- **La marca B no deja modificar un perfil en uso. ¿Cómo se lleva a sus clientes a la versión nueva de un plan?**
  Respuesta: Se crea un perfil nuevo con la versión en el nombre (por ejemplo `hogar-500-v4`) y se mueve a los clientes a ese perfil por lotes; el viejo se borra cuando ya nadie lo usa.
- **¿Por qué el piloto de un cambio de plantilla debe incluir las dos marcas y los distintos firmwares?**
  Respuesta: Porque la traducción es distinta para cada combinación, y un error que solo aparece en una de ellas se descubre con pocos clientes en lugar de con miles.
- **¿Para qué sirve guardar la versión de la plantilla en el estado deseado y en el observado?**
  Respuesta: Para saber qué clientes quedaron en la versión vieja: la diferencia entre las dos columnas es la lista de clientes que falta migrar.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es un esquema JSON (JSON Schema) y cómo se usa para validar archivos YAML?
   Pista: busca «JSON Schema validar YAML Python».
2. ¿Qué es Jinja2 y por qué muchas herramientas de automatización de redes generan configuraciones con plantillas de texto?
   Pista: busca «Jinja2 network configuration templates».
3. ¿Qué garantiza y qué no garantiza una función de resumen como SHA-256 cuando se usa para comparar dos configuraciones?
   Pista: busca «función hash colisiones SHA-256».
4. ¿Qué es un despliegue «canario» y de dónde viene el nombre?
   Pista: busca «canary deployment origen del término».
5. ¿Qué diferencia hay entre una VLAN de servicio por cliente (1:1) y una por servicio (N:1)?
   Pista: busca «VLAN 1:1 vs N:1 GPON».

### Para saber más

- [Perfiles de la OLT, en «OLT: la cabecera de la red de fibra»](https://aaramirez.github.io/olt/temario.html) · curso
- [Cambio de plan, capítulo 43 de Cómo funciona un telco](https://aaramirez.github.io/telco/43-cambio-de-plan.html) · lectura
- [Especificación de YAML 1.2.2 (inglés)](https://yaml.org/spec/1.2.2/) · norma
- [Versionado semántico](https://semver.org/lang/es/) · referencia
- [Documentación de plantillas de Jinja (inglés)](https://jinja.palletsprojects.com/en/stable/templates/) · referencia
