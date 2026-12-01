# gestor-olt-ejemplo

El código de ejemplo del curso **«Gestores de OLT: el software que administra la red de fibra»**. Tiene dos partes:

- **`olt_simulada/`**: una OLT falsa que responde por consola SSH, SNMP, NETCONF y REST, cargada con el barrio Las Acacias de Fibra Ejemplo. Las marcas A y B son inventadas: no imitan a ningún fabricante.
- **`gestor/`**: el esqueleto del gestor que el curso va completando: inventario, *drivers* por marca, cola de trabajos, descubrimiento, reconciliación, colector y API.

Todo corre en tu computadora, en `127.0.0.1`, con puertos altos (no pide permisos de administrador). Este README es la referencia: si un capítulo y este archivo no coinciden, manda este archivo.

```
gestor-olt-ejemplo/
  README.md               este archivo
  requirements.txt        asyncssh, paramiko, pysnmp, netmiko, scrapli, ncclient, textfsm, fastapi, uvicorn, httpx, pytest, pyyaml
  pytest.ini
  olt_simulada/           la OLT falsa (consola A y B, SNMP, NETCONF, REST, control, flota)
    yang/ejemplo-acceso.yang   el modelo YANG del curso
  gestor/
    modelo.py             inventario en SQLite: OLT, tarjeta, puerto, ONT, plantilla, servicio; columnas deseado/observado
    planes.py             lee planes/*.yaml
    drivers/base.py       la interfaz común (clase Driver) y los errores
    drivers/consola.py    el «robot» que escribe en la consola (paramiko)
    drivers/marca_a.py    driver completo de la marca A (consola)
    drivers/marca_b.py    driver de la marca B a medio hacer (capítulo 06)
    cola.py               cola de trabajos en SQLite con reintentos y trabajos muertos
    trabajador.py         toma trabajos de la cola y llama al driver
    descubrimiento.py     busca ONT sin configurar y las empareja con órdenes
    reconciliacion.py     compara inventario y OLT y arma el reporte de deriva
    colector.py           lee potencias con asyncio y límite de sesiones por OLT
    api.py                FastAPI (POST /ordenes es la práctica del capítulo 12)
    __main__.py           línea de comandos: python -m gestor ...
  plantillas/textfsm/     plantillas TextFSM de cada marca y firmware
  planes/                 hogar-200.yaml, hogar-500.yaml, hogar-500-voz.yaml, hogar-1000.yaml
  tests/contrato/         la batería de contrato que todo driver debe pasar (pytest)
  tests/test_unidades.py  pruebas sin OLT (plantillas contra sesiones grabadas, cola, comparación)
  tests/grabaciones/      salidas de consola grabadas de cada firmware
  soluciones/             la solución de cada práctica: cap02, cap03, cap04, cap05, cap06, cap08, cap10, cap11, cap12, cap14, cap16
```

## Instalación

Necesitas **Python 3.11 o más nuevo**. Descomprime `gestor-olt-ejemplo.zip`, abre una terminal en la carpeta `gestor-olt-ejemplo` y crea un entorno virtual. **Todos los comandos de este README se corren desde esa carpeta y con el entorno activado.**

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Si PowerShell no deja activar el entorno, corre una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. En la consola clásica (cmd) se activa con `.venv\Scripts\activate.bat`.

macOS y Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Comprueba que todo quedó bien con las pruebas que no necesitan ninguna OLT:

```
python -m pytest tests/test_unidades.py -q
```

## Levantar las dos OLT simuladas

Cada OLT ocupa una terminal (déjala abierta; Ctrl+C la apaga). Usuario y clave de todas las puertas: `gestor` / `gestor123`.

```
python -m olt_simulada --marca A --nombre OLT-NORTE-1 --firmware A-5.2 --ssh 2201 --snmp 1161 --netconf 8301 --rest 8081
python -m olt_simulada --marca B --nombre OLT-NORTE-3 --firmware B-21.4 --ssh 2202 --snmp 1162 --netconf 8302 --rest 8082
```

Cuando está lista, cada una escribe una línea como `[OLT-NORTE-1] marca A, firmware A-5.2, 200 ONT y 3 sin configurar...` (la primera vez puede tardar unos segundos).

| Puerta | OLT-NORTE-1 (marca A) | OLT-NORTE-3 (marca B) |
|---|---|---|
| Consola SSH | 2201 | 2202 |
| SNMP (UDP) | 1161, comunidad `publico`; SNMPv3 usuario `gestor` (SHA y AES, claves `gestor123`) | 1162, igual |
| NETCONF (subsistema SSH) | 8301 | 8302 |
| REST y control | http://127.0.0.1:8081 (`/docs` para verla) | http://127.0.0.1:8082 |
| *Traps* | salen hacia **127.0.0.1:1620** | igual |

Los *traps* van al puerto **1620** y no al 1162: el 1162 es el SNMP de OLT-NORTE-3. Se cambia con `--traps host:puerto` (o `--traps no`).

Otras opciones: `--max-sesiones 5` (sesiones de consola y NETCONF a la vez), `--latencia 0.05` (segundos por respuesta; la OLT responde más lento cuantas más sesiones tiene), `--host 0.0.0.0` (para recibir conexiones desde otra máquina). Un puerto en 0 deja esa puerta cerrada.

### Probarla a mano

Con cualquier cliente SSH (en Windows 10 y 11 ya viene `ssh`):

```
ssh -p 2201 gestor@127.0.0.1
```

Escribe `help`. La marca A tiene tres modos: `OLT-NORTE-1>` (usuario), `enable` → `OLT-NORTE-1#` y `config` → `OLT-NORTE-1(config)#`. Las tablas largas se cortan con `--More--` cada 20 líneas (barra espaciadora: otra página; Enter: una línea; `q`: cortar); `screen-length 0` apaga la paginación.

| Marca A (prompt `OLT-NORTE-1>`, `#`, `(config)#`) | Marca B (prompt `OLT-NORTE-3$`, `(config)$`) |
|---|---|
| `display version` | `show version` |
| `display ont info 0/5/3` (y `display ont info 0/5/3 5`) | `show pon onu all 1/1/3` |
| `display ont autofind` | `show pon onu uncfg` |
| `display ont optical-info 0/5/3 5` (o `... 0/5/3 all`) | `show pon power onu 1/1/3:5` (o `... 1/1/3`) |
| `display current-configuration` (en `#`) | `show running-config` |
| `ont add 0/5/3 9 sn EJMP0003A001 profile hogar-500 [desc "Casa 240"]` (en config) | `onu set 1/1/3:6 serial EJMP0003B001 service-profile hogar-500 [name Casa_306]` (en `configure`) |
| `ont modify 0/5/3 9 profile hogar-200` / `ont modify 0/5/3 9 desc "texto"` | `onu modify 1/1/3:6 service-profile hogar-200` / `onu modify 1/1/3:6 name Texto` |
| `ont delete 0/5/3 9` (pregunta `(y/n)`) | `no onu 1/1/3:6` (no pregunta) |
| `screen-length 0` | `terminal length 0` |
| errores: `Failure: ...` y `% ...` | errores: `%Error 20302: ...` |

El firmware **A-5.3** cambia una columna de lugar en `display ont info`: `Run-state` pasa delante de `SN`. Es la trampa del capítulo 03.

### El control de los laboratorios

Una OLT real no tiene esto: sirve para provocar lo que en la red pasa solo. `--olt` es el puerto REST (8081 o 8082) o `host:puerto`.

```
python -m olt_simulada.control --olt 8081 estado
python -m olt_simulada.control --olt 8081 conectar-ont 0/5/3 EJMP0003A001   # alguien enchufa una ONT: aparece sin configurar (y manda un trap)
python -m olt_simulada.control --olt 8081 apagar-ont 0/5/3/5                 # la ONT de Carmen se cae (trap «ONT caída»)
python -m olt_simulada.control --olt 8081 encender-ont 0/5/3/5
python -m olt_simulada.control --olt 8081 cortar-conexiones                  # corta todas las sesiones abiertas ya
python -m olt_simulada.control --olt 8081 cortar-conexiones --tras-cambios 1 # corta justo después del próximo cambio de configuración
python -m olt_simulada.control --olt 8081 firmware A-5.3
python -m olt_simulada.control --olt 8081 latencia 0.3
python -m olt_simulada.control --olt 8081 reiniciar                          # vuelve a los datos de fábrica del curso
```

## Los datos de ejemplo

**OLT-NORTE-1** (marca A, central Norte): Las Acacias en la tarjeta 5, puertos `0/5/0` a `0/5/7`, 200 ONT autorizadas (tres apagadas) y tres sin configurar.

| Qué | Dónde | Serie | Plan |
|---|---|---|---|
| Elena (Los Sauces 14) | `0/5/3/1` | `EJMP0001A2B3` | hogar-200 (su cambio a 500 es la orden `OS-80455`) |
| Carmen (casa 214), −21,40 dBm | `0/5/3/5` | `EJMP0002D214` | hogar-500-voz (su alta fue la orden `OS-77120`) |
| Casa 231, −20,80 dBm | `0/5/3/6` | `EJMP0002E531` | hogar-500 |
| Colegio Los Álamos | `0/5/7/1` | — | hogar-1000 |
| Números libres del puerto `0/5/3` | **9** y 17 | | |
| Sin configurar (autofind) | `0/5/3`, `0/5/1`, `0/5/6` | `EJMP0003A0F1`, `EJMP0003A0F2`, `EJMP0003A0F3` | |

**OLT-NORTE-3** (marca B): puertos `1/1/1` a `1/1/4`, 41 ONT (series `EJMP0003C001` en adelante). El puerto `1/1/3` tiene las ONT 1 a 5 (la 6 está libre; la 5 es `EJMP0003C01D`). Sin configurar: `EJMP0003B0F1` en `1/1/2` y `EJMP0003B0F2` en `1/1/4`.

Series libres para practicar: `EJMP0003A001` en adelante (marca A) y `EJMP0003B001` en adelante (marca B).

Al crear el inventario (`python -m gestor init`) se cargan tres órdenes de alta pendientes: `OS-95001` (`EJMP0003A0F1` en `0/5/3`, coincide), `OS-95002` (`EJMP0003A0F2` esperada en `0/5/2`, pero apareció en `0/5/1`) y `OS-95003` (`EJMP0003B0F1` en OLT-NORTE-3 `1/1/2`). `EJMP0003A0F3` no tiene orden.

## El gestor

```
python -m gestor init                    # crea gestor.db con Las Acacias, las dos OLT, los planes y 3 órdenes
python -m gestor init --borrar           # empieza de cero
python -m gestor alta --orden OS-90001 --serie EJMP0003A0F1 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500 --descripcion "Casa 240"
python -m gestor cambio-plan --orden OS-80455 --serie EJMP0001A2B3 --plan hogar-500
python -m gestor baja --orden OS-90009 --serie EJMP0003A0F1
python -m gestor trabajador              # procesa la cola hasta vaciarla (--continuo para quedarse esperando)
python -m gestor cola                    # los trabajos y su estado (--estado muerto)
python -m gestor onts --olt OLT-NORTE-1 --puerto 0/5/3
python -m gestor descubrir
python -m gestor reconciliar --olt OLT-NORTE-1
python -m gestor colectar --concurrencia 4
uvicorn gestor.api:app --port 8000       # la API: http://127.0.0.1:8000/docs
```

`-v` antes del comando (`python -m gestor -v trabajador`) muestra cada comando que el *driver* escribe en la consola. La base se llama `gestor.db` en la carpeta donde corres el comando; otra ruta con `--db` o con la variable `GESTOR_DB`. Las esperas entre reintentos se ajustan con `GESTOR_ESPERA_BASE` (segundos, 2 por omisión).

El alta no toca la OLT: anota la orden y encola un trabajo. El que habla con la OLT es el trabajador. Si la serie ya está en el inventario (por ejemplo `OS-77120`, el alta de Carmen), el alta avisa y no encola nada; `--forzar` la encola igual.

### La interfaz común de los *drivers*

En `gestor/drivers/base.py`. El resto del gestor solo conoce esto:

| Método | Qué hace |
|---|---|
| `conectar()`, `cerrar()` (o `with Driver(...) as d:`) | abre y cierra la sesión; `conectar` averigua `firmware` |
| `listar_ont(puerto)` | `[{"posicion", "puerto", "numero", "serie", "plan", "estado", "descripcion"}]` |
| `listar_sin_configurar()` | `[{"puerto", "serie"}]` |
| `autorizar(puerto, numero, serie, plan, descripcion="")` | autoriza y verifica leyendo después de escribir |
| `aplicar_plan(posicion, plan)` | cambia el plan |
| `cambiar_descripcion(posicion, descripcion)` | cambia la descripción |
| `leer_potencias(puerto)` | `[{"posicion", "rx_dbm", "tx_dbm", "olt_rx_dbm"}]` (`None` si está fuera de línea) |
| `borrar(posicion)` | borra la ONT |
| `leer_configuracion()` | `{"texto", "onts": [{"posicion", "serie", "perfil", "descripcion"}]}` con los valores como los escribe la OLT |
| `capacidades` | un conjunto: marca A `{"autofind", "potencias", "netconf", "tv"}`, marca B `{"autofind", "potencias"}` |

Las posiciones son siempre neutrales: puerto `0/5/3`, posición `0/5/3/5`; en la marca B, `1/1/3` y `1/1/3/5` (el *driver* escribe `1/1/3:5` en su consola). Los planes también: `hogar-500`. Errores: `ErrorConexion` (reintentable: corte, tiempo de espera, demasiadas sesiones), `ErrorOLT` (la OLT se negó) y `SinCapacidad`; todos heredan de `ErrorDriver`.

### La cola

Estados: `pendiente` → `en_proceso` → `hecho`, o de vuelta a `pendiente` si la falla es reintentable (espera creciente: 2, 4, 8, 16 s con la base por omisión), o `muerto` si no es reintentable o se acabaron los 5 intentos. Una OLT, una fila: no se toma un trabajo de una OLT que ya tiene otro `en_proceso`.

## Las prácticas, capítulo por capítulo

Para todas: las dos OLT levantadas (sección anterior) y el entorno activado. Las soluciones que crean un inventario usan una base temporal y no tocan tu `gestor.db`.

### Capítulo 02. Las piezas de un gestor

**Práctica:** correr el esqueleto y dar de alta una ONT ficticia desde la línea de comandos.

```
python -m gestor init --borrar
python -m olt_simulada.control --olt 8081 conectar-ont 0/5/3 EJMP0003A0F1    # (ya está en autofind; no hace falta si recién arrancaste)
python -m gestor alta --orden OS-90001 --serie EJMP0003A0F1 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500 --descripcion "Casa 240"
python -m gestor -v trabajador
python -m gestor onts --olt OLT-NORTE-1 --puerto 0/5/3
```

**Qué observar:** el orden de los registros: `[cli]` recibe la orden, `[cola]` la encola (ahí termina lo que ve quien la pidió), `[cola]` la entrega al `[trabajador]`, el inventario le da el número 9, `[driver A]` escribe `enable`, `screen-length 0`, `display version`, `config`, `ont add 0/5/3 9 ...`, `ont modify ... desc` y vuelve a leer el puerto; al final `[cola]` marca el trabajo `hecho`. Solución con todos los pasos: `python soluciones/cap02/alta_de_punta_a_punta.py` (usa la serie `EJMP0003A001`; también queda en el número 9).

### Capítulo 03. La consola y el *screen scraping*

**Práctica:** con Netmiko o Scrapli, listar las ONT de un puerto y convertirlas en una lista de diccionarios con TextFSM.

```
python soluciones/cap03/netmiko_listar.py --puerto 0/5/3
python soluciones/cap03/scrapli_listar.py --puerto 0/5/3
```

Plantillas: `plantillas/textfsm/marca_a_A-5.2_display_ont_info.textfsm` y `marca_a_A-5.3_display_ont_info.textfsm`. Para ver la trampa del firmware: `python -m olt_simulada.control --olt 8081 firmware A-5.3`, vuelve a correr el script (elige la plantilla según `display version`) y prueba a mano la plantilla de A-5.2 con la salida nueva: no reconoce ninguna fila. Vuelve con `firmware A-5.2`.

**Qué observar:** con la paginación encendida la respuesta llega en 2 páginas y el texto trae restos del `--More--`; Scrapli y Netmiko esperan el *prompt*, así que lo prolijo es `screen-length 0`. Con una línea inesperada (un aviso en medio de la tabla), TextFSM la ignora y una expresión regular ingenua la convierte en una ONT falsa. Con Netmiko, el patrón del *prompt* debe ir sin grupos (`(?:...)`): Netmiko parte el texto con él.

### Capítulo 04. SNMP

**Práctica:** con pysnmp, leer estados y potencias de un puerto y recibir un *trap* al apagar una ONT.

```
python soluciones/cap04/snmp_olt.py leer --puerto 0/5/3
python soluciones/cap04/snmp_olt.py leer --puerto 0/5/3 --v3
python soluciones/cap04/snmp_olt.py leer --marca B --snmp 1162 --puerto 1/1/3
python soluciones/cap04/snmp_olt.py prueba-trap --apagar 0/5/3/5
python soluciones/cap04/snmp_olt.py traps            # solo escuchar, en 127.0.0.1:1620
```

La MIB (inventada, bajo `1.3.6.1.4.1.32473`, el número reservado para documentación):

| | Marca A (`.32473.1`) | Marca B (`.32473.2`) |
|---|---|---|
| Tabla de ONT | `.1.1.1.<col>.<índice>` | `.1.1.1.<col>.<índice>` |
| Índice | `marco*2^24 + ranura*2^16 + puerto*2^8 + ont` (Carmen `0/5/3/5` = 328453, Elena `0/5/3/1` = 328449) | `ranura*1000 + puerto*100 + ont` (`1/1/3:5` = 1305) |
| Columnas | 1 serie, 2 perfil, 3 estado (1 en línea, 2 caída), 4 rx, 5 tx, 6 rx en la OLT (**centésimas** de dBm), 7 descripción | 1 serie, 2 fase (1 working, 2 los), 3 rx, 4 tx (**décimas** de dBm), 5 nombre, 6 perfil |
| ONT sin configurar | `.1.2.1.<col>.<n>`: 1 índice del puerto, 2 serie | igual |
| *Traps* | `.2.0.1` ONT caída, `.2.0.2` ONT sin configurar | igual |

También responden `sysDescr` (`1.3.6.1.2.1.1.1.0`), `sysUpTime` y `sysName`. La OLT no acepta `set`.

**Importante en Windows:** con pysnmp 7, el cliente tiene que ligar su socket a una dirección local o la consulta se queda sin respuesta (*timeout*), aunque la OLT funcione:

```python
destino = await UdpTransportTarget.create(("127.0.0.1", 1161))
destino.set_local_address(("127.0.0.1", 0))   # en Linux y macOS no hace falta, pero no molesta
```

**Qué observar:** el índice de cada fila (y cómo se decodifica en cada marca), que la marca B redondea a décimas, cuántas respuestas cuesta la tabla entera con *getbulk* y cuántos milisegundos pasan entre el apagado y el *trap*.

### Capítulo 05. NETCONF y YANG

**Práctica:** con ncclient, pedir la configuración, cambiar la descripción de una ONT en el almacén candidato y confirmar con `commit`.

```
python soluciones/cap05/netconf_descripcion.py --puerto 0/5/3 --ont 5 --descripcion "Casa 214 - Carmen"
```

El modelo está en `olt_simulada/yang/ejemplo-acceso.yang` (espacio de nombres `urn:ejemplo:gestores-de-olt:acceso`): `acceso/puertos-pon/puerto-pon[nombre]/ont[id]` con `serie`, `perfil`, `descripcion` (0 a 64 caracteres) y, solo para leer, `estado` y `rx-dbm`. La OLT acepta `get`, `get-config` (running y candidate, con filtro por nombre de puerto e id de ONT), `edit-config` solo sobre `candidate`, `commit`, `discard-changes`, `lock` y `unlock`. Para conectarse con ncclient: `hostkey_verify=False, look_for_keys=False, allow_agent=False`.

**Qué observar:** que `running` no cambia hasta el `commit`, que una descripción de 80 caracteres vuelve como `rpc-error` `invalid-value` con la ruta del dato (y el candidato queda como estaba) y que editar `running` directo se rechaza.

### Capítulo 06. El *driver* por marca

**Práctica:** completar `gestor/drivers/marca_b.py` y hacerlo pasar la batería de contrato.

```
python -m pytest tests/contrato -q                    # levanta sus propias OLT en puertos libres
python -m pytest tests/contrato -q -k B-21.4          # solo la marca B
python -m pytest tests/contrato -q --driver-b soluciones.cap06.marca_b   # la solución
```

Cada prueba corre tres veces: marca A con A-5.2, marca A con A-5.3 y marca B. El *driver* A pasa todo. El B, tal como viene, pasa las pruebas de lectura de ONT (ya hace `conectar` y `listar_ont`) y falla 11 con `NotImplementedError`; cada mensaje dice qué comando usar. Pruebas: `test_capacidades`, `test_firmware`, `test_listar_ont`, `test_listar_ont_trae_todo_el_puerto`, `test_posiciones_neutrales`, `test_leer_potencias`, `test_leer_configuracion`, `test_listar_sin_configurar`, `test_autorizar`, `test_autorizar_numero_ocupado_falla`, `test_autorizar_serie_repetida_falla`, `test_plan_desconocido_falla`, `test_aplicar_plan`, `test_cambiar_descripcion`, `test_borrar` y `test_borrar_inexistente_falla`.

**Qué observar:** qué pruebas fallan primero (las de lectura que no son `listar_ont`, después las de escritura) y las traducciones que hay que hacer: `1/1/3/6` ↔ `1/1/3:6`, «Casa 306» ↔ `Casa_306`, errores `%Error`. Para que el gestor use tu *driver* B sin copiarlo: variable `GESTOR_DRIVER_B=soluciones.cap06.marca_b`.

### Capítulo 07. El modelo de datos (sin práctica)

El esquema está en `gestor/modelo.py`: `olt`, `tarjeta`, `puerto`, `plantilla`, `ont` (con `plan_deseado`/`plan_observado`, `estado_deseado`/`estado_observado`, `descripcion_deseada`/`descripcion_observada`), `servicio`, `orden`, `historial` y `medicion`. `numero_libre` reparte el número de ONT dentro de una transacción `BEGIN IMMEDIATE`.

### Capítulo 08. Descubrir y autorizar ONT

**Práctica:** la tarea que recorre la OLT, encuentra las ONT sin configurar y autoriza las que tienen orden.

```
python -m gestor init --borrar
python -m gestor descubrir                               # solo mira y clasifica
python soluciones/cap08/descubrir_y_autorizar.py         # la solución: descubre dos veces, encola y autoriza
```

**Qué observar:** `EJMP0003A0F1` coincide con `OS-95001` y se autoriza en `0/5/3/9`; `EJMP0003A0F2` está en el puerto equivocado y `EJMP0003A0F3` no tiene orden: se muestran, no se adivinan. La segunda corrida no encola nada nuevo (la orden ya está `en_cola` y la clave `alta:OS-95001` no deja duplicar el trabajo). OLT-NORTE-3 no se puede descubrir hasta completar su *driver*.

### Capítulo 09. Plantillas de planes (sin práctica)

Los planes están en `planes/*.yaml`: velocidades, servicios con su VLAN (Internet 100, voz 30) y el perfil de cada marca. `gestor/planes.py` los traduce (`perfil_para`, `plan_de_perfil`).

### Capítulo 10. Tareas idempotentes

**Práctica:** convertir la tarea de alta en idempotente y correrla tres veces, cortando la conexión a la mitad de la segunda. La `tarea_alta` de `gestor/trabajador.py` **no** es idempotente a propósito.

```
python soluciones/cap10/probar.py
```

O a mano, con la cola:

```
python -m gestor init --borrar
python -m olt_simulada.control --olt 8081 cortar-conexiones --tras-cambios 1
python -m gestor alta --orden OS-95001 --serie EJMP0003A0F1 --olt OLT-NORTE-1 --puerto 0/5/3 --plan hogar-500 --descripcion "Casa 240"
python -m gestor trabajador                              # la original: el trabajo termina MUERTO
```

Repite los tres primeros comandos (con `init --borrar` y `reiniciar` antes) y en lugar del último corre `python soluciones/cap10/trabajador_idempotente.py`: el reintento ve la ONT ya creada, le pone la descripción y termina `hecho`. La tarea está en `soluciones/cap10/alta_idempotente.py`.

**Qué observar:** con la tarea idempotente la ONT `0/5/3/9` termina igual que con una sola corrida (`EJMP0003A0F1`, hogar-500, «Casa 240»). Si el corte se arma antes de la segunda corrida, ni llega a dispararse: la tarea no tiene nada que cambiar. Con la original, cada repetición falla con `the ONT ID already exists` y, si el corte cae entre `ont add` y la descripción, la ONT queda a medias para siempre.

### Capítulo 11. Reconciliación y deriva

**Práctica:** comparar el inventario con la configuración leída de la OLT y generar el reporte de diferencias.

```
python -m gestor init --borrar
python -m gestor reconciliar --olt OLT-NORTE-1           # la versión ingenua del esqueleto
python soluciones/cap11/reconciliar.py                   # cambios a mano + comparación ingenua y normalizada
```

**Qué observar:** la versión ingenua informa unas 200 diferencias en la marca A (la marca A escribe la serie en hexadecimal: `454A4D500001A2B3` es `EJMP0001A2B3`) y 41 en la B (perfiles en mayúsculas y `_` en los nombres). Con las funciones `normalizar_serie`, `normalizar_perfil` y `normalizar_descripcion` de la solución quedan solo los tres cambios hechos a mano: un plan distinto, una ONT que falta y una que sobra.

### Capítulo 12. La API del gestor

**Práctica:** agregar `POST /ordenes` con FastAPI, que acepte un alta, la encole y devuelva un número de seguimiento, con clave de idempotencia.

```
python soluciones/cap12/probar_api.py                    # sin levantar nada más que la OLT
uvicorn soluciones.cap12.api:app --port 8000             # la API completa, con /ordenes
```

`POST /ordenes` recibe `{"orden", "tipo" (alta, cambio_plan o baja), "serie", "olt", "puerto", "plan", "descripcion"}` y la cabecera `Idempotency-Key`. Sin clave: 422. Clave nueva: **202** con `{"seguimiento", "orden", "estado": "en_cola", "consultar": "/trabajos/N"}`. Misma clave y mismo contenido: 202 con el mismo seguimiento y la cabecera `Idempotent-Replayed: true`, sin encolar nada. Misma clave con otro contenido: 422. El seguimiento se consulta en `GET /trabajos/{n}` y la orden en `GET /ordenes/{codigo}`.

**Qué observar:** cuántos trabajos hay en la cola después de mandar la misma orden dos veces (uno).

### Capítulo 13. Con el ACS y el BNG (sin práctica)

### Capítulo 14. Colectar sin saturar

**Práctica:** un colector con `asyncio` que lea las potencias de diez OLT con un límite de sesiones por OLT.

```
python -m olt_simulada.flota --cantidad 10 --ssh-desde 2301 --max-sesiones 4     # en otra terminal
python soluciones/cap14/colector_concurrencia.py --concurrencias 1 4 5 20
```

O con el gestor: `python -m gestor init --borrar --flota 10` y `python -m gestor colectar --grupo flota --olts 10 --concurrencia 4`. El límite por omisión es la constante `SESIONES_POR_OLT = 4` de `gestor/colector.py`.

**Qué observar:** con 1 sesión por OLT el tiempo total es el de 8 lecturas seguidas (unos 4 s); con 4 baja; con 5 o 20, más que las 4 que acepta cada OLT, aparecen los errores `too many sessions (max 4)` y la mitad de las lecturas se pierde.

### Capítulo 15. Seguridad (sin práctica)

`gestor/drivers/marca_a.py` (credenciales y verificación de la clave del equipo, ver `drivers/consola.py`) y `gestor/api.py` (sin usuarios ni roles todavía) son los puntos de partida que cita el capítulo.

### Capítulo 16. Escala y operación

**Práctica:** levantar tres OLT simuladas, cada una en su propio proceso, y correr la batería completa contra ellas. Solo hace falta Python y el entorno del proyecto.

```
python soluciones/cap16/bateria_completa.py
```

El script arranca `OLT-NORTE-1` con A-5.2 (SSH 2241, REST 8141), la misma OLT con A-5.3 (2243, 8143) y `OLT-NORTE-3` con B-21.4 (2242, 8142), espera a que contesten y les pasa a las pruebas las variables `OLT_A52`, `OLT_A53` y `OLT_B` (`host:puerto_ssh:puerto_rest`). Corre la batería tres veces: con el esqueleto, con la solución del *driver* B (`--driver-b soluciones.cap06.marca_b`) y con un *driver* A viejo (`--driver-a soluciones.cap16.driver_a_viejo`). Al terminar apaga las tres OLT. La base de datos del gestor es SQLite, un archivo: no necesita un servidor aparte.

Cada corrida también se puede hacer a mano: sin las variables, `python -m pytest tests -q --driver-b soluciones.cap06.marca_b` levanta las OLT dentro del mismo proceso de las pruebas.

**Qué observar:** con el *driver* A que no conoce A-5.3 (`soluciones/cap16/driver_a_viejo.py`) fallan, solo contra A-5.3, las pruebas que leen `display ont info`: `test_listar_ont`, `test_listar_ont_trae_todo_el_puerto`, `test_autorizar`, `test_aplicar_plan` y `test_cambiar_descripcion`. `test_borrar` pasa por error (la ONT «no aparece» porque el *driver* no reconoce ninguna fila).

## Cambios respecto del contrato original del curso

- Los *traps* van a `127.0.0.1:1620` (no a 1162, que es el SNMP de OLT-NORTE-3). Opción `--traps`.
- El número libre del puerto `0/5/3` es el **9** (el 6 es la casa 231 de la ficha de ejemplos): el ejemplo es `ont add 0/5/3 9 sn EJMP0003A001 profile hogar-500`. En la marca B, `onu set 1/1/3:6 ...` funciona tal cual.
- La interfaz `Driver` suma `listar_sin_configurar()` y `cambiar_descripcion(posicion, descripcion)`, y `autorizar` acepta `descripcion`.
- `leer_configuracion()` devuelve `{"texto", "onts"}` con los valores como los escribe la OLT.
- La línea de comandos suma `cambio-plan`, `baja`, `cola`, `onts`, `init --flota/--borrar`, `colectar --grupo/--concurrencia` y la opción `-v`.
- `requirements.txt` suma `paramiko` y `pyyaml`, y fija `scrapli==2025.1.30`.
- Los planes incluyen `hogar-1000.yaml`.
- La práctica del capítulo 16 corre solo con Python: `soluciones/cap16/bateria_completa.py` levanta las OLT en procesos aparte, con una OLT de laboratorio más (`OLT-NORTE-1` con A-5.3). La base de datos es SQLite, no un servidor aparte.
- Comandos de consola que el contrato no nombraba: `screen-length 0` y `ont modify` (marca A), `terminal length 0`, `configure` y `onu modify` (marca B), `help` en las dos.
