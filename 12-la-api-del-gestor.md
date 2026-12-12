---
titulo: "La API: altas, bajas, cambios de plan y mudanzas"
curso: "Gestores de OLT: el software que administra la red de fibra"
posicion: "Capítulo 12 de 16"
url: https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# La API: altas, bajas, cambios de plan y mudanzas

*El OSS no quiere saber qué comando entiende la marca B: quiere pedir «da de alta a Carmen» y enterarse cuando esté hecho. Este capítulo diseña la puerta por la que el resto del operador le pide trabajo al gestor: órdenes que tardan, que a veces fallan y que pueden llegar dos veces.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html.

Hasta aquí, el gestor de Fibra Ejemplo recibe trabajo por su línea de comandos: `python -m gestor alta --orden OS-77120 …`. Sirve para el equipo de Valentina, pero no para el resto del operador. El **OSS** (*Operations Support Systems*, sistemas de soporte de la operación), que lleva las órdenes de servicio, necesita pedirle trabajo al gestor sin que nadie escriba un comando. Y lo necesita de una forma que aguante lo que pasa en la vida real: la red entre los dos sistemas se corta, el OSS reintenta, una ONT tarda veinte minutos en aparecer porque el técnico todavía está pelando la fibra.

Irene, de seguridad, y Tomás se sientan con el equipo del OSS a acordar la puerta. La primera discusión no es técnica: es de idioma. El OSS habla de órdenes, clientes y planes; el gestor, de puertos, series y perfiles. La **API** (*Application Programming Interface*, interfaz de programación de aplicaciones), el contrato con que un programa le pide cosas a otro, tiene que hablar el idioma del que pide. Este capítulo cuenta cómo queda ese contrato.

## Lo general de las APIs está en otro curso

Este capítulo no explica qué es **REST** (*Representational State Transfer*, transferencia de estado representacional), el estilo de API más común en la web, ni los métodos de **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto), ni cómo se documenta una API con OpenAPI. Todo eso está en el curso [Backend y APIs](https://aaramirez.github.io/backend/temario.html). Aquí se usa lo justo, y en una línea: un recurso es una «cosa» con dirección propia (`/ordenes/T-000123`), `POST` crea, `GET` lee, y cada respuesta trae un **código de estado** (*status code*) de tres cifras que dice cómo salió.

Lo propio de un gestor de OLT es otra cosa: sus órdenes **tardan**, **pueden fallar a la mitad** y **pueden llegar repetidas**. Esas tres propiedades ordenan todo el diseño.

> **Imagínalo así.** Piensa en una tintorería. Llevas un traje, la persona del mostrador lo revisa, te da un **ticket** con un número y te dice «el jueves». No te quedas parado en el mostrador hasta el jueves: te vas, y con el número puedes llamar a preguntar cómo va, o la tintorería te avisa cuando está listo. Si vuelves al otro día con el mismo traje y el mismo ticket, nadie lo lava dos veces: «este ya lo tenemos». Y si algo sale mal, no te explican la química de la mancha: te dicen «la mancha no salió, ¿lo intentamos con otro método?». La API del gestor funciona igual: recibe, da un número, avisa al terminar, reconoce lo repetido y explica los errores en palabras del cliente.

## Las operaciones del negocio

La API del gestor no ofrece «manda este comando a la OLT». Ofrece **operaciones del negocio**, las mismas que el OSS ya conoce, y cada una se traduce por dentro a trabajos en la cola del capítulo 10:

| Operación | Qué pide el OSS | Qué hace el gestor por dentro |
|---|---|---|
| Alta | «Activa la ONT `EJMP0002D214` de la orden `OS-77120` en `0/5/3` con `hogar-500-voz`» | Espera que la ONT aparezca, elige el número, la autoriza y verifica (capítulo 8) |
| Baja | «Desactiva el servicio de la casa 214» | Borra la ONT de la OLT y libera su número en el inventario |
| Cambio de plan | «Elena pasa a `hogar-500` (`OS-80455`)» | `aplicar_plan` sobre `0/5/3/1`: solo el perfil de la OLT (capítulo 9) |
| Suspensión | «Suspende por falta de pago» | Casi siempre no es del gestor: la hace el BNG por RADIUS (capítulo 13); si el operador la hace en la OLT, desactiva la ONT sin borrarla |
| Mudanza | «Carmen se va a Los Pinos» | Alta en la OLT nueva y baja en la vieja, en ese orden (al final del capítulo) |
| Reemplazo de ONT | «Cambia la ONT dañada por una nueva» | Borra la serie vieja y autoriza la nueva en la misma posición, con el mismo plan |

Cada operación recibe datos del negocio, no de la red: la orden, la serie, la OLT, el puerto PON y el plan. El número de ONT dentro del puerto, el nombre del perfil en la marca B o el formato de la posición son problema del gestor. Esa es la frontera que hace que el OSS no cambie una línea cuando Fibra Ejemplo compra OLT de una tercera marca.

*Diagrama: **Quién le habla a la API del gestor.** A la izquierda, sobre la franja de sistemas del negocio, tres clientes de la API: el BSS, el OSS y el orquestador. En el medio, el gestor: su API (`POST /ordenes`, `GET /ordenes/{id}`), la cola y los *drivers*. A la derecha, sobre la franja de la red del operador, las OLT de las marcas A y B. Las flechas de la izquierda llevan órdenes del negocio («alta», «mudanza»); las de la derecha, comandos de cada marca. Una flecha punteada vuelve del gestor al OSS: el aviso al terminar. Abajo, una nota: ningún sistema del negocio habla con una OLT.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-1))

## Órdenes que tardan: aceptar, dar un número y avisar

Un alta puede tomar segundos, si la ONT ya está conectada, o una hora, si el técnico todavía no llegó. Ninguna API puede dejar al OSS esperando una hora con la conexión abierta. La solución es la del ticket de la tintorería, y HTTP ya la trae: el código **`202 Accepted`** (aceptado), que quiere decir «recibí tu pedido, lo voy a procesar, todavía no terminó».

El diálogo completo tiene tres momentos:

1. **Aceptar.** El OSS manda `POST /ordenes` con la orden. El gestor la valida (¿existe la OLT?, ¿existe el plan?, ¿la serie tiene formato válido?), la guarda, la pone en la cola y responde enseguida con `202`, un **número de seguimiento** (`T-000123`) y una cabecera `Location` con la dirección donde consultarla.
2. **Consultar.** Cuando quiera, el OSS pregunta `GET /ordenes/T-000123` y recibe el estado: `aceptada`, `en curso`, `esperando la ONT`, `completada` o `fallida`.
3. **Avisar.** Al terminar, el gestor no espera a que le pregunten: llama él a una dirección que el OSS registró antes, con un **aviso** (*webhook* o *callback*), un `POST` con el número de seguimiento, el resultado y los datos que el OSS necesita guardar, como el número de ONT asignado.

*Diagrama: **Una orden de alta que tarda.** Cuatro participantes: el OSS, la API del gestor, la cola con su trabajador y la `OLT-NORTE-1`. ① El OSS manda `POST /ordenes` con la clave de idempotencia `OS-77120-alta`. ② La API valida, guarda y encola, y ③ responde `202` con el seguimiento `T-000123`. ④ El trabajador toma el trabajo y ⑤ consulta la OLT: la ONT todavía no apareció. ⑥ El OSS pregunta por `T-000123` y recibe «esperando la ONT». ⑦ La red entre el OSS y el gestor se corta y el OSS repite el `POST` con la misma clave: ⑧ la API devuelve la misma respuesta, sin encolar nada. ⑨ La ONT aparece, el trabajador la autoriza y verifica. ⑩ El gestor llama al aviso del OSS: «completada, ONT 5». A la derecha, las fases: aceptar (milisegundos), trabajar (minutos) y avisar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-2))

El aviso tiene sus propias reglas, porque ahora es el gestor el que llama a otro sistema que puede estar caído: reintenta con espera creciente, como la cola del capítulo 10, y el aviso lleva el número de seguimiento para que el OSS pueda reconocer uno que le llega dos veces. Consultar y avisar no compiten: el aviso es lo rápido y lo normal, y la consulta es la red de seguridad cuando un aviso se pierde.

## Claves de idempotencia: la misma orden dos veces es una sola alta

El paso ⑦ del diagrama es el que más importa. El OSS mandó la orden, la conexión se cortó y no recibió la respuesta. Exactamente la duda del capítulo 10, ahora entre dos sistemas: ¿el gestor la recibió o no? El OSS no puede saberlo, así que reintenta. Si el gestor tratara cada `POST` como una orden nueva, Carmen terminaría con dos trabajos de alta en la cola.

La solución habitual es una **clave de idempotencia** (*idempotency key*): un identificador único que el que pide pone en una cabecera, `Idempotency-Key`, y que repite tal cual en cada reintento de la **misma** orden. El IETF tiene un borrador de norma que describe esta cabecera, y muchas APIs públicas de pagos la usan desde hace años. Las reglas del gestor son cuatro:

- **Clave nueva**: es una orden nueva. Se guarda la clave junto con una huella del contenido y la respuesta que se dio.
- **Clave conocida y mismo contenido**: es un reintento. Se devuelve **la misma respuesta** que la primera vez, con el mismo número de seguimiento, y no se encola nada.
- **Clave conocida y otro contenido**: es un error del que pide, que reutilizó una clave para otra cosa. Se rechaza con `422`, como propone el borrador.
- **Clave conocida, primera vez todavía procesándose**: llegaron dos copias casi a la vez. La segunda recibe `409 Conflict` y puede reintentar en un momento.

¿Qué usa el OSS como clave? Lo más natural es algo que ya identifica la orden en su mundo, como el número de orden más la operación: `OS-77120-alta`. Así, aunque el propio OSS se reinicie y pierda la memoria de lo que mandó, al reintentar genera la misma clave. Las claves se guardan un tiempo, por ejemplo unos días, y después se pueden borrar.

La clave de idempotencia y la tarea idempotente del capítulo 10 son dos capas de la misma defensa. La clave evita que **una orden repetida** genere dos trabajos; la tarea idempotente evita que **un trabajo repetido** deje la OLT distinta. Con las dos, un alta pedida tres veces termina siendo una sola ONT bien configurada.

> **Laboratorio interactivo: Consola de la API**
>
> Manda altas, cambios de plan, bajas y mudanzas al gestor simulado. Mira la respuesta `202` con su número de seguimiento y cómo avanza cada orden hasta el aviso final. Después repite una orden con la misma clave, manda otra con la misma clave y distinto contenido, y una sin clave, y compara las respuestas y la cola.
>
> El gestor simulado procesa cada orden en unos segundos; un alta de verdad puede esperar horas a que aparezca la ONT.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-lab-1

### Práctica (en la terminal): Agrega `POST /ordenes` al gestor

Vas a escribir el recurso que acepta un alta, la pone en la cola y devuelve un número de seguimiento, con su clave de idempotencia. Para probarlo sin el resto del proyecto, empieza con un archivo suelto, `api_ordenes.py`, en una carpeta vacía, que guarda todo en memoria. Después lo comparas con la versión del proyecto `gestor-olt-ejemplo`, que encola el trabajo de verdad. Necesitas Python 3.11 o más nuevo.

```
from hashlib import sha256
from itertools import count
from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel

app = FastAPI(title="Gestor de OLT de Fibra Ejemplo")
numeros = count(123)
vistas = {}      # clave -> (huella del contenido, respuesta); en el gestor, una tabla de SQLite
ordenes = {}     # seguimiento -> estado

class Alta(BaseModel):
    orden: str
    serie: str
    olt: str
    puerto: str
    plan: str

@app.post("/ordenes", status_code=202)
def crear_orden(alta: Alta, response: Response, idempotency_key: str = Header()):
    huella = sha256(alta.model_dump_json().encode()).hexdigest()
    if idempotency_key in vistas:
        huella_previa, respuesta = vistas[idempotency_key]
        if huella_previa != huella:
            raise HTTPException(422, "Esa clave ya se usó con otra orden")
        response.headers["Location"] = f"/ordenes/{respuesta['seguimiento']}"
        return respuesta
    seguimiento = f"T-{next(numeros):06d}"
    # en el gestor: cola.encolar(con, "alta", alta.olt, alta.model_dump(), clave=idempotency_key)
    ordenes[seguimiento] = "aceptada"
    respuesta = {"seguimiento": seguimiento, "estado": "aceptada", "orden": alta.orden}
    vistas[idempotency_key] = (huella, respuesta)
    response.headers["Location"] = f"/ordenes/{seguimiento}"
    return respuesta

@app.get("/ordenes/{seguimiento}")
def ver_orden(seguimiento: str):
    if seguimiento not in ordenes:
        raise HTTPException(404, "No hay una orden con ese número")
    return {"seguimiento": seguimiento, "estado": ordenes[seguimiento]}
```

Instala las bibliotecas y levanta la API en una terminal; en otra, manda la misma alta dos veces con la misma clave y una tercera con la misma clave y otro plan.

```
# Windows (PowerShell)
python -m pip install fastapi uvicorn
python -m uvicorn api_ordenes:app --port 8000
$alta = '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-500"}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="OS-90011-alta"} -ContentType "application/json" -Body $alta
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="OS-90011-alta"} -ContentType "application/json" -Body $alta
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ordenes -Headers @{"Idempotency-Key"="OS-90011-alta"} -ContentType "application/json" -Body $alta.Replace("hogar-500","hogar-200")

# macOS y Linux
python3 -m pip install fastapi uvicorn
python3 -m uvicorn api_ordenes:app --port 8000
curl -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: OS-90011-alta" -H "Content-Type: application/json" -d '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-500"}'
curl -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: OS-90011-alta" -H "Content-Type: application/json" -d '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-500"}'
curl -i -X POST http://127.0.0.1:8000/ordenes -H "Idempotency-Key: OS-90011-alta" -H "Content-Type: application/json" -d '{"orden":"OS-90011","serie":"EJMP0003A0F1","olt":"OLT-NORTE-1","puerto":"0/5/3","plan":"hogar-200"}'
```

1. Compara las dos primeras respuestas: el número de seguimiento.
2. Mira la tercera: el código y el mensaje.
3. Abre `http://127.0.0.1:8000/docs` en el navegador: FastAPI arma sola la documentación interactiva de la API a partir del código.
4. Manda un `POST` sin la cabecera `Idempotency-Key` y mira qué responde.
5. Detén la API (Ctrl+C) y pasa al proyecto `gestor-olt-ejemplo`, con su entorno activado y la OLT simulada de la marca A corriendo. Allí, `gestor/api.py` solo lee (`GET /olts`, `GET /ordenes/{codigo}`, `GET /trabajos/{id}`…); la solución, `soluciones/cap12/api.py`, le agrega `POST /ordenes`. Corre la prueba de la solución, que no necesita levantar nada más que la OLT, y después la API completa:

```
python soluciones/cap12/probar_api.py
uvicorn soluciones.cap12.api:app --port 8000
```

En el proyecto, `POST /ordenes` recibe `{"orden", "tipo" (alta, cambio_plan o baja), "serie", "olt", "puerto", "plan", "descripcion"}` y la cabecera `Idempotency-Key`, y guarda las claves en una tabla de SQLite, en la misma transacción que encola el trabajo. Clave nueva: `202` con `{"seguimiento", "orden", "estado": "en_cola", "consultar": "/trabajos/N"}`, donde el seguimiento es el número del trabajo en la cola. Misma clave y mismo contenido: `202` con el mismo seguimiento y la cabecera `Idempotent-Replayed: true`, sin encolar nada. El trabajo se consulta en `GET /trabajos/{n}` y la orden, en `GET /ordenes/{codigo}`.

**Qué observar:** las dos primeras respuestas traen el mismo número de seguimiento, `T-000123`: la segunda no creó una orden nueva. La tercera recibe un `422`, porque la clave ya se usó con otro contenido. Sin la cabecera, FastAPI responde `422` sola, porque la declaraste obligatoria. Fíjate en que el diccionario `vistas` se pierde si reinicias la API: por eso, en el gestor, las claves se guardan en la base de datos, en la misma transacción que encola el trabajo. En `probar_api.py`, cuenta los trabajos de la cola después de mandar la misma orden dos veces: hay uno solo.

## Errores que el negocio entiende

Cuando un alta falla, la primera versión del gestor devolvía lo que había dicho la OLT: `Failure: The ONT does not exist` en la marca A, `%Error 4012: onu not found` en la marca B. Para el OSS eso no sirve: no sabe qué hacer con un texto que cambia según la marca y el firmware, y no se lo puede mostrar a una agente de atención como Lucía.

La regla es que **la API traduce los errores igual que traduce las órdenes**. Cada falla posible tiene un código estable, propio del gestor, y una explicación en palabras del negocio:

| Código del gestor | Qué quiere decir | Qué puede hacer el OSS |
|---|---|---|
| `ont-no-aparecio` | La ONT no se conectó en el puerto esperado en el plazo de la orden | Revisar con el técnico; reintentar después |
| `ont-en-otro-puerto` | La serie apareció, pero en otro puerto PON | Corregir el puerto en la orden o mover la fibra |
| `serie-en-otra-olt` | La serie ya está autorizada en otra OLT | Si es una mudanza, usar la operación de mudanza |
| `puerto-lleno` | No quedan números de ONT libres en ese puerto | Factibilidad: otro puerto u otra caja |
| `plan-desconocido` | El plan no tiene plantilla en el gestor | Revisar el catálogo (capítulo 9) |
| `olt-inalcanzable` | El gestor no llega a la OLT después de varios intentos | Nada: el gestor sigue reintentando y avisa |

Para el formato, hay una norma que viene bien: los **detalles de problema** (*Problem Details*, [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)), un JSON con campos fijos como `type`, `title`, `status` y `detail`, al que se le pueden agregar campos propios. Así, cualquier sistema que llame a la API sabe dónde buscar el código y el mensaje, y el texto crudo de la OLT queda guardado en el registro de auditoría del gestor (capítulo 15) para quien tenga que investigar, no en la respuesta al negocio.

*Diagrama: **El mismo error, dos maneras de contarlo.** A la izquierda, lo que devolvía la primera versión: el texto de la consola de la marca B (`%Error 4012: onu not found`), distinto al de la marca A, sin pista de qué hacer. A la derecha, la respuesta de la API con detalles de problema: tipo `ont-no-aparecio`, título «La ONT no apareció en el puerto esperado», la orden `OS-77120`, la OLT y el puerto, el tiempo esperado y una sugerencia para el OSS. Abajo, adónde va cada parte: el código y el título al OSS y a la pantalla de atención; el texto crudo de la OLT, al registro de auditoría.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-4))

## Las APIs abiertas de TM Forum, como referencia

Fibra Ejemplo podría inventar desde cero el formato de sus órdenes, y para un gestor pequeño está bien. Pero el sector ya tiene un modelo común: **TM Forum**, la asociación de la industria de telecomunicaciones que publica marcos de referencia para los sistemas del negocio, mantiene un catálogo de **APIs abiertas** (*Open APIs*) con especificaciones públicas. Dos de ellas tocan este capítulo:

- **TMF641 Service Ordering** (órdenes de servicio): una orden (`serviceOrder`) con su identificador externo (`externalId`), una lista de ítems (`serviceOrderItem`), cada uno con una acción (`add`, `modify`, `delete` o `noChange`), y estados como `acknowledged`, `inProgress`, `completed`, `failed` o `partial`. Incluye un mecanismo de suscripción (`/hub`) para que el que pide reciba avisos cuando la orden cambia de estado.
- **TMF640 Activation and Configuration** (activación y configuración), más cerca de la red, pensada para pedir la activación de un servicio a un sistema que configura equipos.

El gestor del curso no implementa TMF641 completo: sería mucho para lo que necesita. Pero toma sus ideas: órdenes con un identificador externo que viene del OSS, acciones con nombres claros, estados conocidos y avisos por suscripción. Si mañana Fibra Ejemplo compra un OSS que habla TMF641, la traducción es una capa delgada y no una reescritura. Cómo el OSS arma sus órdenes, con ítems y dependencias entre ellos, está en el curso [OSS](https://aaramirez.github.io/oss/temario.html).

## La mudanza paso a paso

La operación más delicada es la mudanza. Un año después de instalarse, Carmen se muda de Las Acacias al barrio Los Pinos, que atiende la `OLT-SUR-1` de la central Sur, también de la marca A. Su ONT, `EJMP0002D214`, viaja con ella: es la misma caja. La orden del OSS, la `OS-88210`, dice: «de `OLT-NORTE-1`, `0/5/3/5`, a `OLT-SUR-1`, puerto `0/2/4`, con el número `9` reservado en la caja `NAP-PIN-06`, mismo plan».

Para el gestor, una mudanza es un alta en una OLT y una baja en otra, con una condición: **Carmen nunca debe quedar sin registro en ninguna OLT por culpa del gestor, ni con dos registros activos para siempre**. Por eso el orden es el que el curso de OSS llama «activar primero y liberar después»:

1. **Reservar** el número 9 del puerto `0/2/4` de la `OLT-SUR-1` en el inventario.
2. **Autorizar** la serie `EJMP0002D214` en `0/2/4/9` de la `OLT-SUR-1`. La OLT acepta la serie aunque la ONT todavía no esté conectada: queda esperándola.
3. **Esperar** a que la ONT aparezca en línea en la `OLT-SUR-1`, cuando la cuadrilla de la zona Sur termina la instalación. Puede tardar horas; la orden queda en «esperando la ONT».
4. **Verificar** en destino: en línea, con potencia dentro del rango y el plan `hogar-500-voz`.
5. **Dar de baja** en origen: borrar la ONT 5 del puerto `0/5/3` de la `OLT-NORTE-1`.
6. **Liberar** el número 5 de `0/5/3` en el inventario y actualizar la ubicación de la ONT.
7. **Avisar** al OSS: mudanza completada.

Entre los pasos 2 y 5, la misma serie está autorizada en **dos OLT a la vez**. En cualquier otra orden eso es un error, el caso `serie-en-otra-olt` de la tabla; en una mudanza es justo lo esperado, y el gestor lo permite **solo** para la serie y las dos OLT de esa orden. Sin esa orden, una serie que aparece en una OLT nueva mientras sigue autorizada en otra es el caso raro del [capítulo 8](https://aaramirez.github.io/gestores-de-olt/08-descubrimiento-y-autorizacion.html), y no se autoriza; con ella, la reconciliación del capítulo 11 sabe que el doble registro es temporal y no lo marca como deriva. Es un buen ejemplo de por qué la API ofrece operaciones del negocio y no comandos sueltos: con un «alta» y una «baja» separadas, el gestor no podría distinguir una mudanza de una ONT duplicada.

*Diagrama: **La mudanza de Carmen.** Cuatro participantes: el OSS, el gestor, la `OLT-SUR-1` (destino) y la `OLT-NORTE-1` (origen). ① El OSS manda la mudanza `OS-88210` y ② recibe `202`. ③ El gestor reserva `0/2/4/9` y ④ autoriza la serie `EJMP0002D214` en la `OLT-SUR-1`. ⑤ Horas después, la ONT aparece en línea en destino y ⑥ el gestor verifica potencia y plan. ⑦ Recién entonces borra la ONT 5 de `0/5/3` en la `OLT-NORTE-1` y ⑧ libera el número. ⑨ Avisa al OSS. Una franja sombreada entre ④ y ⑦ marca el tiempo en que la serie está en las dos OLT. A la derecha, las fases: activar en destino, verificar, liberar en origen y avisar.* ([ver el diagrama](https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-diagrama-3))

¿Qué pasa si algo falla en el medio? Con tareas idempotentes y la orden guardada en el gestor, la respuesta es casi siempre «se reintenta desde donde quedó»:

- Si la conexión con la `OLT-SUR-1` se corta en el paso 2, el trabajo reintenta; la tarea lee antes de escribir y no duplica nada. El origen no se tocó: si la instalación nueva se cae, Carmen todavía tiene su registro en Las Acacias.
- Si la ONT nunca aparece en destino (paso 3), la orden falla con `ont-no-aparecio` después del plazo, y el OSS decide: reagendar la visita o cancelar la mudanza. Cancelar es compensar el paso 2 (borrar la serie de la `OLT-SUR-1`) y el 1 (liberar la reserva), como en el capítulo 10.
- Si se corta entre el paso 5 y el 6, la reconciliación del capítulo 11 lo vería como un número ocupado en el inventario que sobra; pero antes lo arregla el propio reintento, que encuentra la ONT ya borrada en origen y sigue con la liberación.

El laboratorio pone la mudanza a prueba.

> **Laboratorio interactivo: Mudanza con falla**
>
> Muda a Carmen de la `OLT-NORTE-1` a la `OLT-SUR-1` paso a paso. Corta la conexión con la OLT de destino en el paso que elijas y mira en qué estado queda: en qué OLT está registrada su ONT, qué dice el inventario y si Carmen podría navegar. Después reintenta la orden y mira cómo se recupera. Prueba también el orden inverso, liberar primero, y compara.
>
> La ONT `EJMP0002D214` viaja con Carmen: deja de tener luz en Las Acacias cuando la desconecta, y vuelve a tenerla en Los Pinos cuando la cuadrilla la instala.
>
> Se usa en la página: https://aaramirez.github.io/gestores-de-olt/12-la-api-del-gestor.html#12-lab-2

> **Un caso real.** Un operador FTTH de la región integró su OSS con el sistema de las OLT mediante una API que respondía recién cuando el alta terminaba. Con la ONT ya conectada tardaba unos segundos y nadie lo notó. Cuando empezaron a mandar las órdenes antes de que llegara el técnico, las llamadas quedaban abiertas minutos, se cortaban por tiempo y el OSS las reenviaba: algunas ONT terminaron con dos trabajos de alta en paralelo y números distintos en cada intento. La corrección fue la de este capítulo: responder enseguida con un número de seguimiento, avisar al terminar y exigir una clave de idempotencia derivada del número de orden.

> **En la práctica.** Antes de escribir la API, conviene escribir con el equipo del OSS la tabla de operaciones, la de estados y la de errores, con un ejemplo real de cada una, como las de este capítulo. Es un documento de dos páginas que evita semanas de idas y vueltas: lo que el OSS espera de un «cambio de plan» rara vez es lo que el gestor entiende al principio, y la diferencia aparece en la tabla, no en el código.

La idea que queda: **el negocio pide resultados, no comandos: la API acepta la orden, la sigue y avisa, y repetirla nunca duplica nada.**

### Pruébate

- **¿Por qué la API responde `202` y no espera a que el alta termine?**
  Respuesta: Porque un alta puede tardar desde segundos hasta horas, si la ONT todavía no se conectó. La API acepta, guarda, encola y devuelve un número de seguimiento enseguida; el resultado llega por un aviso o se consulta después.
- **¿Qué hace el gestor si recibe dos veces la misma orden con la misma clave de idempotencia?**
  Respuesta: Devuelve la misma respuesta que la primera vez, con el mismo número de seguimiento, sin encolar otro trabajo.
- **¿Y si llega la misma clave con otro contenido?**
  Respuesta: La rechaza con un `422`: el que pide reutilizó una clave para otra orden.
- **¿En qué se complementan la clave de idempotencia y la tarea idempotente?**
  Respuesta: La clave evita que una orden repetida genere dos trabajos; la tarea idempotente evita que un trabajo repetido deje la OLT distinta.
- **¿Por qué el gestor no devuelve el texto de la consola cuando algo falla?**
  Respuesta: Porque cambia con cada marca y firmware y el negocio no sabe qué hacer con él. La API devuelve un código estable del gestor y una explicación en palabras del negocio; el texto crudo va al registro de auditoría.
- **En la mudanza de Carmen, ¿por qué se autoriza primero en la `OLT-SUR-1` y se borra después en la `OLT-NORTE-1`?**
  Respuesta: Para que, si la instalación nueva falla, Carmen no quede sin registro en ninguna OLT por culpa del gestor. La baja en origen se hace recién cuando la ONT está en línea y verificada en destino.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es OpenAPI y cómo se usa para generar la documentación y los clientes de una API?
   Pista: busca «OpenAPI Specification».
2. ¿Cómo puede el que recibe un aviso (*webhook*) comprobar que de verdad lo mandó el gestor y no un tercero?
   Pista: busca «firma HMAC de webhooks».
3. ¿Qué significa el código HTTP `429 Too Many Requests` y cómo podría usarlo el gestor para pedirle al OSS que baje el ritmo?
   Pista: busca «[RFC 6585](https://www.rfc-editor.org/rfc/rfc6585) 429 Retry-After».
4. ¿Qué es TM Forum y qué es su Open Digital Architecture (ODA)?
   Pista: busca «TM Forum Open Digital Architecture».
5. ¿Qué es un UUID y por qué muchas APIs lo usan como clave de idempotencia cuando no hay un número de orden natural?
   Pista: busca «UUID [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562)».

### Para saber más

- [Borrador del IETF: la cabecera HTTP Idempotency-Key (inglés)](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/) · norma
- [RFC 9457: Problem Details for HTTP APIs (inglés)](https://www.rfc-editor.org/rfc/rfc9457) · norma
- [TMF641 Service Ordering, especificación pública de TM Forum en GitHub (inglés)](https://github.com/tmforum-apis/TMF641_ServiceOrder) · referencia
- [Documentación de FastAPI (inglés)](https://fastapi.tiangolo.com/) · herramienta
- [El orquestador, capítulo 38 de Cómo funciona un telco](https://aaramirez.github.io/telco/38-el-orquestador.html) · lectura
