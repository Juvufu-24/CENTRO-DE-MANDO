# MEDICIONES — Centro de mando

Lo que se ha comprobado de verdad, con su orden o su fuente, para sustituir hipótesis del plan. Es el
archivo que pide `PLAN/03_HOJA_DE_RUTA.md` para los resultados de H0, H1 y H2. Solo lectura: nada de
lo de aquí cambió ningún sistema.

## 21/11/2026 (noche) — antes de la revisión de Nieto

Hecho sin clave de n8n ni permisos nuevos: lecturas locales, el conector de Notion y órdenes de
consulta en el servidor por `conectar.sh`. **H0 sigue pendiente**: necesita la clave de la API de n8n y
el cierre del 5678.

| # | Qué se comprobó | Resultado | Fuente | Qué cambia en el plan |
|---|---|---|---|---|
| M-01 | ¿`ubuntu` tiene `sudo` sin contraseña y acceso a Docker? (S-01) | **Sí a las dos.** Está en los grupos `sudo` y `docker`, y `sudo -n true` funciona sin contraseña | `id ubuntu`, `sudo -n true` | S-01 deja de ser hipótesis: el usuario propio `centro` (§ A20.1) es **obligatorio**, no una mejora |
| M-02 | ¿Cerraría el 5678 borrar la regla de `INPUT`? (S-03) | **No.** Docker lo publica con `DNAT` en `nat/DOCKER` (`! -i <puente> --dport 5678 → 172.18.0.2:5678`), y el tráfico pasa por `FORWARD → DOCKER-USER → DOCKER-FORWARD`, no por `INPUT`. `DOCKER-USER` está vacía | `iptables -t nat -S DOCKER`, `iptables -S FORWARD`, `iptables -S DOCKER-USER` | S-03 confirmado. La regla de `INPUT` para el 5678 no sirve de nada hoy. El cierre va en `DOCKER-USER` (§ A20.3) |
| M-03 | ¿Hay IPv6 pública por la que también se viera el 5678? | **No.** Ninguna dirección IPv6 global; solo IPv4 (`enp0s6`) | `ip -6 addr show scope global` | El cierre solo necesita la regla de IPv4 |
| M-04 | El puerto en el `docker-compose.yml` de n8n | `"5678:5678"` (todas las interfaces) | `grep` de la línea `ports` (no se leyó el resto del archivo) | La alternativa de publicar solo en `127.0.0.1` exige recrear el contenedor: sigue descartada (§ A20.3) |
| M-05 | **H1:** ¿el contenedor de n8n llega a la IP pública propia? | **Sí.** Desde dentro del contenedor, `https://moneys-juvufu.duckdns.org/salud` → **200**. Y `http://172.18.0.1:8000/salud` → 200 | `docker exec n8n_n8n_1 node -e "fetch(...)"` (solo `GET` a una sonda pública) | **Q-A2 se resuelve por (a):** los eventos y la verificación del puente van por el dominio público del Centro, sin tocar el cortafuegos |
| M-06 | Red del contenedor de n8n | `n8n_default`, IP `172.18.0.2`, pasarela `172.18.0.1` | `docker inspect` | Cuadra con el `DNAT` de M-02 |
| M-07 | **Q-T4:** ¿el webhook de la cola y `worker.py` usan la misma base de Notion? | **Sí, es la misma.** El flujo publicado escribe en la base «Cola de tareas», y `worker.py` lee su **fuente de datos**, que es la única de esa base. La API nueva de Notion les da ids distintos; la exportación antigua usaba el id de la fuente de datos | Comparación de ids sin imprimirlos en ningún documento + `notion-fetch` de la base | Q-T4 cerrada: no hay dos colas. Riesgo R-15 descartado |
| M-08 | Propiedades de la cola de Notion | `Título`, `Entrada`, `Estado` (Pendiente, En proceso, Pendiente de formato, Hecho, Fallido, Rechazado), `Motivo del fallo`, `Resultado` (URL a la página generada), `Lectura generada` (relación con «Lecturas pendientes»), `Origen`, `Tipo`, `Forzar Whisper`, fechas de entrada, inicio y proceso | `notion-fetch` de la base | Cierra los datos de C-TRA-AVISOS y C-TRA-COLA: motivo y enlace existen. **La base solo tiene la vista por defecto: no hay una vista de `Pendiente`**, así que el acceso directo (C-TRA-COLA) necesita que Nieto la cree, o un enlace filtrado (Q-T2) |
| M-09 | **Q-T1:** ¿está desplegada la casilla «Forzar Whisper»? | **El formulario del servidor sí la tiene** (`/var/www/entrada/entrada.html`, del 01/08, 4 apariciones de `forzar_whisper`), la base de Notion tiene la propiedad y `worker.py` la lee. Que el flujo publicado la pase a Notion es **muy probable**, pero no está comprobado: la exportación del flujo es del 27/07 | `grep` en el servidor, `notion-fetch`, `worker.py` | La pestaña «Enviar» lleva la casilla. Se confirma en H0 leyendo el flujo publicado |
| M-10 | Campos que envía el formulario | `entrada` (el link o la ruta) y `forzar_whisper`, por `POST` JSON a `/webhook/cola-transcripcion`, sin cabecera de autenticación | `entrada.html` local | C-TRA-ENVIO reenvía exactamente esos dos campos. El webhook **no pide autenticación**: cualquiera que conozca la URL puede encolar (ya pasa hoy) |
| M-11 | ¿Está el repositorio de Cerveza en GitHub? (F-14) | **Sí**: tiene un remoto `origin` en GitHub. No se pudo comprobar si es público o privado (no hay `gh` en el portátil) | `git remote -v` | Es el repositorio donde está el `X-Auth-Token` literal. Sigue la decisión de § A20.12: **ninguna rutina recibe acceso a él** hasta que se rote el token. **Nieto debería comprobar si es privado** |
| M-12 | La carpeta de trabajo de la puerta 1 de armonización | La tarea programada trabaja en `Desktop\CLAUDE CODE\CERVEZAS CODE`, que **solo tiene un prompt antiguo** de octubre. Los prompts de armonización están en `CERVEZA\CERVEZAS CODE\5. PROMPTS\` | `ls` de las dos carpetas | **La puerta 1, tal como está programada, no encontraría su prompt.** Hallazgo para Cerveza; C-CMD-ARMON debe apuntar a la carpeta buena |
| M-13 | `/api/stats` y `/salud` de la web de la colección | Existen. `/api/stats` **pide sesión** (`@login_required`) y da `total_items`, `total_marcas`, `total_familias`, `total_origenes`, `por_tipo` y `ultima_alta`. **`/salud` no pide sesión** y da `{"ok", "items"}` | `4. COMPONENTES/WEB/app.py` y `db.py` | La cifra «Piezas» de C-CAB-CER se puede leer de `/salud` por `127.0.0.1:8000` sin credenciales. Las demás (`ultima_alta` para «Último lote») necesitan un acceso de máquina a `/api/stats`: trabajo de Cerveza |
| M-14 | Cuántos días guarda n8n las ejecuciones | El contenedor no tiene variables `EXECUTIONS_*`: rige el valor por defecto, **borrado activado a las 336 h (14 días)** o a las 10.000 ejecuciones | `docker inspect` (solo nombres de variables) + [docs.n8n.io, Execution data](https://docs.n8n.io/hosting/scaling/execution-data/) | **Las ejecuciones de octubre ya no existen.** El detector `n8n.ejecucion_ok` de la guía no puede ver nada de más de 14 días: confirma que hace falta `cualquiera_de` (§ A19.7). H0 (c) solo medirá duraciones de los últimos 14 días |
| M-15 | Qué impide a RAMA LOTE procesar dos veces | `_log.csv` en PDT LISTAR (`listado` / `escrito_sheet`): nunca reprocesa una foto con estado, y si una foto de un ítem ya está, salta el ítem entero. Además mueve cada foto a ITEMS LISTADOS tras escribirla. Un `_listado.txt` que cite fotos borradas hace fallar la ejecución (`FOTO_NO_ENCONTRADA_EN_DRIVE`) | `CERVEZAS CODE\CLAUDE.md`, «Log de control en Drive» | La carrera de la rutina (§ A19.11) no duplica piezas, pero sí puede **parar** RAMA LOTE si el listado está desfasado. C-RUT-PLAYA-FALLOS ya lo trata como fallo con reintento |
| M-16 | ¿Sigue el `python3` colgado? | **Sí**: 37 días, 99,8 % de una CPU y 3,9 GB | `ps -p 1047593` | Q-A5 sigue abierta |
| M-17 | **F-02:** ¿tiene la API un endpoint para ejecutar un flujo? | **No.** La especificación de la instancia (`/api/v1/openapi.yml`, legible sin clave) solo tiene `executions/{id}/retry` y `executions/{id}/stop`, nunca «ejecutar» un flujo | `curl` a la especificación desde el servidor | Confirmado: el puente `CM · PUENTE` es necesario (§ A6.1) |
| M-18 | **H0-d:** ¿`activate` publica? | **Sí.** Su resumen es «Publish a workflow. In n8n v1, this action was termed activating a workflow», y admite un `versionId` opcional: «If not provided, the latest version is used» | Especificación de la instancia | Confirmado el riesgo R-04 **y su remedio**: el Centro debe encender pasando el `versionId` publicado, para no subir borradores. Existe además `GET /workflows/{id}/{versionId}` para leer versiones |
| M-19 | ¿Se puede «Detener» una ejecución de n8n? (C-PROC-STOP) | **Sí:** `POST /executions/{id}/stop` y `POST /executions/stop` | Especificación de la instancia | «Detener» puede entrar en v1 para n8n (sigue sin existir para Claude) |
| M-20 | ¿Se pueden leer las tablas de datos de n8n por la API? | **Sí:** `/data-tables/{id}/rows` | Especificación de la instancia | La tabla `Fase II_Procesados` de MONEYS podría ser un detector de la fase II para la guía (§ A11), en solo lectura |
| M-21 | La regla para cerrar el 5678 | `iptables -C DOCKER-USER -i enp0s6 -p tcp -m conntrack --ctorigdstport 5678 --ctdir ORIGINAL -j DROP` → «Bad rule»: **sintaxis válida y todavía no aplicada** | `iptables -C` (solo comprueba) | La orden de `GUIA_TAREAS_NIETO.md` está verificada |

## 26/11/2026 — el `python3` colgado, parado (Q-A5, con permiso expreso de Nieto)

| # | Qué se hizo | Resultado | Fuente | Qué cambia en el plan |
|---|---|---|---|---|
| M-22 | Parar el pid 1047593 (`python3 -`, de `ubuntu`, vivo desde el 14/10, 99,8 % de CPU, 4,4 GB). Era un diagnóstico que buscaba `coleccion.db` por todo el disco. Su `ps` y el de su padre están en `~/python-colgado-2026-11-26.txt`, en el servidor | **Parado** con `kill` (sin `-9`), y su padre `bash` terminó solo. Memoria disponible: **de 5,3 a 9,8 GB**. Carga a 1 minuto: de 1,26 a 0,47. Después, n8n `/healthz` → 200, la web de la colección `/salud` → 200, nginx activo | `ps`, `free -h`, `uptime`, `curl` | Q-A5 cerrada. Hay sitio para el Centro, y la línea de Whisper en el servidor vuelve a ser posible. La skill de salud del servidor (§ A23.10) debe detectar un caso así |

## 26/11/2026 — H0 con la clave propia y los flujos `CM · PRUEBA*`

Resultados completos en `H0/resultados/h0-20261126-1415-lecturas.txt` y
`h0-20261126-1552-pruebas.txt`. Solo se publicaron, ejecutaron y despublicaron flujos `CM · PRUEBA*`.

| # | Qué se midió | Resultado | Fuente | Qué cambia en el plan |
|---|---|---|---|---|
| M-23 | La clave «CENTRO DE MANDO», con ámbitos Custom (6) | Lee flujos y ejecuciones (200), publica y despublica (200) | `h0.sh lecturas` y `pruebas` | § A23.3: clave propia, no compartida |
| M-24 | **H0-a:** ¿se puede publicar un padre con su sub-flujo sin publicar? | **No.** 400: «Please publish all referenced sub-workflows first». Con el sub-flujo publicado, el padre publica (200) y la llamada responde `sub-ok` | `pruebas` 14:37 y 15:52 | «Encender todos» publica antes los sub-flujos (§ A20) |
| M-25 | ¿Puede elegirse como `errorWorkflow` un flujo sin publicar? | **No**: n8n obliga a publicarlo antes (lo vio Nieto al importar) | T8 | Los flujos de error de las fases tienen que estar publicados |
| M-26 | **H0-f:** si el sub-flujo falla dentro de una llamada, ¿salta su flujo de error? | **Sí**: 1 ejecución de `CM · PRUEBA-ERR` tras el fallo provocado | `pruebas` 15:52 | El aviso de error se puede bifurcar en el flujo de error (regla 7) |
| M-27 | **H0-e:** ¿acepta un formulario de n8n un POST multipart del servidor? | **Sí**, con los nombres de campo del formulario (`codigo`, `foto`): llega `codigo=PRUEBA-H0` y el archivo. Con `field-0`/`field-1` llega el archivo pero no el código | `pruebas` 14:21 y 15:52 | § A19.8 (a) vale: el Centro reenvía a 9C directamente |
| M-28 | **H0-d:** versión guardada y publicada | Cada flujo trae `versionId` (última guardada) y `activeVersionId` (publicada). Solo «4. MONEYS - FASE IV_Report» tiene cambios sin publicar | `lecturas` 14:15 | El Centro puede mostrar «cambios sin publicar»; encender pasa el `versionId` publicado (R-04) |
| M-29 | **H0-c:** duraciones de las fases | **Sin medir**: no hay ejecuciones en los últimos 14 días (solo moneys-fase-3, 7 s) | `lecturas` 14:15 | Se miden en la primera semana de uso; hasta entonces, las de § A18 son hipótesis |
| M-30 | **H0-h:** el 5678 desde fuera | Responde (abierto, como decidió Nieto, Q-A7) | `lecturas` 14:15 | Nada; se vuelve a preguntar antes de publicar el puente |

Fuera de las pruebas, en solo lectura: los flujos programados de Cerveza (3, 4, 5, 6 y RAMA LOTE) y la
fase I de MONEYS están sin publicar a propósito; la fase IV existe y queda fuera del Centro.

## 01/12/2026 — H2: la rutina de prueba «CM · prueba H2»

Resultados en `H0/resultados/h0-20261201-2044-h2.txt` (red cerrada) y `h0-20261201-2156-h2.txt` (red abierta), y en las sesiones de la rutina. Carpeta de prueba
`CM PRUEBA H2` en Drive, con 3 fotos copiadas.

| # | Qué se midió | Resultado | Fuente | Qué cambia en el plan |
|---|---|---|---|---|
| M-31 | ¿Se puede lanzar una rutina por su API desde fuera? | **Sí**: `POST …/routines/<trig>/fire` con el token de la rutina y `anthropic-beta: experimental-cc-routine-2026-04-01` → 200, devuelve el id y la URL de la sesión | `h0.sh h2` | § A7.2: el Centro guarda esa URL de sesión con el lanzamiento, para abrirla desde el botón |
| M-32 | ¿Tiene la rutina el conector de Drive, y cuánto tarda en arrancar? | **Sí**: contó 3 imágenes (correcto) y escribió `_prueba_h2.txt` con el `lanzamiento_id` recibido. Lanzada 19:45:55 UTC, archivo escrito 19:46:17: **22 s** de principio a fin | Drive | El arranque cabe en los 120 s de § A7 (un caso; hay que repetirlo) |
| M-33 | ¿Puede la rutina avisar por HTTP al terminar? | **No con la red por defecto**: el proxy del entorno devuelve 403 para `juvufu.duckdns.org`. La rutina lo explica en su sesión | Sesión de la rutina | Cada entorno de rutina del Centro necesita en su lista de red `central-juvufu.duckdns.org` (y `juvufu.duckdns.org` si avisa a n8n) |
| M-34 | Con la red del entorno en **Limited** y esos dos dominios en **Allowed domains**, ¿llega el aviso? | **Sí**: lanzada 21:22:04 UTC, aviso en CM · PRUEBA-ECO a las 21:22:33, **29 s**, con el cuerpo `{"lanzamiento_id": "prueba-h2-1", "imagenes": 3}` | `h0.sh h2` | § A7.2 confirmado: la rutina recibe el `lanzamiento_id` en el texto y lo devuelve al avisar. Sin medir todavía: el conector de Notion (la rutina no lo usó) y el límite de ejecuciones por día |

## 02/12/2026 (noche) — hito 1 desplegado en solo lectura

Registro completo en la rama de construcción: `despliegue/DESPLIEGUE.md`. Autorizado por Nieto en el chat.

| # | Qué se midió | Resultado | Fuente | Qué cambia en el plan |
|---|---|---|---|---|
| M-35 | ¿Pasa la suite en el servidor (Python 3.10)? | **Sí, 160 tests**, tras añadir `webauthn==3.0.1` a `requirements.txt` (faltaba: en el PC estaba instalada a mano) | `instalar.sh codigo` | Los tests se pasan en el servidor en cada despliegue |
| M-36 | ¿Lee el Centro n8n de verdad? | **Sí**: `centro-n8n` → `GET /api/v1/workflows` y `/executions` 200; 26 flujos del registro y 147 ejecuciones. El Lanzador v2 (`6t8kjfoPJ44p9Fmh`) y ACTUALIZAR (`5iTlYzYHWyadO7Z1`) existen y están publicados | Base del Centro, en solo lectura | § A24.1 comprobado contra n8n |
| M-37 | ¿Siguen bien las otras apps tras la recarga de nginx y certbot? | **Sí**, desde fuera: colección 302, n8n 200, MONEYS 200 | `instalar.sh nginx`, `certbot` | — |
| M-38 | HTTPS y acceso | `https://central-juvufu.duckdns.org/salud` 200; `http` → 301; certificado hasta el 01/03/2027; contraseña equivocada → 401; API sin sesión → 401 | `curl` desde el PC | — |
| M-39 | ¿Hay en n8n ejecuciones de antes del Centro que se queden abiertas? | **Sí**: una espera de `04. Núcleo Procesar Correo` desde el **06/09/2026**. Daba un «Sin señal» falso | Base del Centro | El vigilante ignora lo anterior al 01/11/2026 (§ A23.4). Hallazgo para Cerveza: esa ejecución sigue abierta en n8n |
| M-40 | ¿Está en GitHub el commit desplegado? | Al desplegar, **no** (el clasificador de permisos de la sesión paró el `git push`). **Subido por Nieto el 02/12**: `origin/claude/dazzling-hawking-45fba6` contiene `26639ee` (comprobado con `git branch -r --contains`) | `git fetch` | Regla 3 cumplida a posteriori |
| M-41 | **Caso de control del hito 1:** Nieto publica `CM · PRUEBA` en n8n; ¿lo refleja el Centro? | **Sí**: Nieto entró con su contraseña (02/12, 01:03) y el Centro guarda `CM · PRUEBA` publicado, leído a las 01:09 por el ciclo de 60 s. El Registro enseña sus ejecuciones reales del 26/11. Falta: verlo despublicarse, y entrar desde el Android con la llave (0 llaves registradas todavía) | Captura de Nieto y base del Centro | El hito 1 queda hecho cuando se vea desde el Android |
| M-42 | ¿Sirve el Centro sus iconos y el manifiesto? (despliegue de `9b8b408`, 02/12 01:31) | **Sí**: `/favicon.ico`, `/apple-touch-icon.png`, `/manifest.webmanifest`, `/static/iconos/favicon.svg` y el maskable dan **200** con su tipo, sin sesión; la página los enlaza. 163 tests en verde en el servidor; las otras apps siguen respondiendo (colección 302, n8n 200, MONEYS 200). Copia previa en `/home/ubuntu/backups/pre-centro-20261202-003100` y `/opt/centro.bak-20261202-003100`. Falta: instalar la PWA en el Android y ver el icono en el lanzador | `curl` desde el PC e `instalar.sh comprobar` | Diseño en `identidad/` |
| M-43 | ¿Puede un flujo publicado llamar (Execute Workflow, id por expresión) a un sub-flujo **sin publicar**? | **No.** El nodo sale por error: «Workflow is not active and cannot be executed.» (publicar el padre sí deja, porque el id va por expresión) | ejecución 3642 de `CM · PRUEBA-PADRE-M43` (producción), 09/12; los dos flujos de prueba, archivados | El Centro no lanza un proceso cuyo flujo sabe apagado (`lanzar.apagado`, con `n8n.via` para las fases de MONEYS, que van por el Lanzador); el puente convierte ese error en «fallido». 3, 4 y RAMA LOTE no se lanzan hasta que Nieto los encienda (P10) |
| M-44 | En un bucle de n8n, ¿a qué vuelta apunta `$('Bucle').first(1, $runIndex)` desde una rama que no corre siempre? | **A la equivocada**: falla la 3 y lee la 1 (`$runIndex` es el del nodo que pregunta). Sin índice, `first(1)` lee la vuelta actual | 3648 de `CM · PRUEBA-RUNINDEX` (archivado), 09/12 | 9B apuntaba los errores en otra solicitud; corregido en cuatro nodos |
| M-45 | Horario real de 9B y 9D | 9B, cada día a las 00:00; 9D, a las 00:00 y a las 12:00 (Madrid) | ejecuciones 3579–3619 | La regla vacía de 9B equivale a diario a medianoche |
| M-46 | Columnas y tamaño reales del Sheet maestro de Cerveza | Cabecera en la fila 1, de `CODE ITEM` (A) a `ID ORIGEN` (AD); `ESTADO` en Q. **1.857 piezas** (las 2.357 del inventario eran filas de la cuadrícula). En protocolo, **22**: 15 `pdt_identificación`, 6 `pendiente_revision`, 1 `pdt_revisión`. Las otras 1.835, `publicado` | Conector de Sheets, solo lectura, 09/12 | `config/protocolo.yaml` busca las columnas por nombre. Control: al encender la lectura, Protocolo debe decir 22 si nadie toca el Sheet |
| M-47 | ¿Por qué el Centro podía decir «n8n no responde» con n8n en marcha? | Miraba la lectura **más antigua** de todos los flujos: uno borrado de n8n la dejaba vieja para siempre | Visto en local el 09/12 con una fila del 25/11; test `test_un_flujo_borrado_de_n8n_no_deja_la_lectura_vieja` | Vale la más reciente, y lo que n8n ya no devuelve se borra de `flujos` |
| M-48 | ¿Se contaba dos veces lo que lanza el Centro? | **Sí**: el puente avisa con su id de ejecución, y la lectura de n8n creaba a los 2 minutos otro evento con el id del flujo llamado. En ACTUALIZAR habría abierto otra vez la revisión, y sin mes | Leído en `cm-puente.sdk.js` y `n8n_cliente.py`, y reproducido en un test que falla sin el arreglo (10/12). **Hipótesis:** que la API de n8n enseñe las sub-ejecuciones de ACTUALIZAR igual que las demás | Una ejecución dentro de un lanzamiento que ya tuvo su final no se cuenta otra vez |
| M-49 | ¿Deja pasar el Lanzador v2 noviembre de 2026 tras reabrirlo, y sigue cerrado octubre? | **Sí**, con el código del nodo ejecutado fuera de n8n: antes del cambio, «noviembre 2026 está cerrado»; después, `lanzar 2026-11`; octubre, rechazado en los dos casos. Entre la copia y el borrador solo cambia una línea de `Parsear_Orden` | `node`, 10/12 | **Visto en real** (Nieto, 10/12, 13:03, desde el Centro): puente 3660 → Lanzador 3661 → ACTUALIZAR 3662 → II 3663 y III 3664, 8 s, las dos «completado»; primera ejecución real por el puente, y abrió su revisión |
| M-50 | ¿Se puede **ver** una foto de Drive con el conector? | **Sí, pero no con `read_file_content`**: con un JPEG devuelve texto vacío y un HEIC lo rechaza. Con `download_file_content`, el JPEG se ve (copa «Stads Haven») y el HEIC queda como archivo; convertido con `pillow-heif`, se ve (vaso «Saint James», CP-01753) | Conector de Drive desde esta sesión, 10/12/2026 | La skill `inventario-visual-drive` dice `read_file_content`: la rutina usa el otro camino. En la nube, igual (M-54) |
| M-51 | ¿Avanza la rutina de una colección con la pantalla cerrada? | **No avanzaba**: `centro-tareas` no cargaba la guía del mes y `crear_lanzamiento` fallaba (`KeyError: 'CICLO'`) en cuanto tocaba lanzar un paso. Corregido | `test_centro_tareas_tambien_avanza_la_rutina`, que falla al quitar el arreglo | Sin desplegar esta versión, la rutina solo avanza con Mandos abierto |
| M-52 | ¿Hace lo debido RAMA LOTE con horario en lugar del sondeo de Drive? | **Sí, con datos pinados**: sin fotos ni listado → «sin pendientes»; foto sin `_listado.txt` → error que lo dice; listado ya tramitado → «sin pendientes», sin tocar el Sheet; foto nueva → su fila y su línea en `_log.csv` | Ejecuciones 3668 a 3671, 10/12/2026 (manuales, nada real escrito) | Sin publicar: el horario no corre hasta que Nieto lo encienda. Copia previa en `n8n/copias/2026-12-10/` |
| M-53 | ¿Llega la rutina de identificar al Centro desde el entorno `CERVEZAS JUVUFU NUBE`? | **La red, sí**: lanzada a mano desde claude.ai, vio PDT LISTAR (sin fotos) y el Centro le contestó 401 cuatro veces, porque la clave nueva aún no estaba dada de alta en el servidor | Registro de la sesión `cse_014p65t1…`, 10/12/2026, 121 s | La prueba completa, en M-54. «Ejecutar ahora» en claude.ai no lleva `lanzamiento_id` ni `modo=prueba`: siempre va a PDT LISTAR |
| M-54 | ¿Hace la rutina de identificar todo el recorrido, lanzada por el Centro? | **Sí**: con `CM PRUEBA H2` (3 JPEG y 1 HEIC), 56 s desde el lanzamiento hasta el aviso «completado · 4 fotos» (201). Vio el HEIC, escribió un solo `_listado.txt` y no tocó PDT LISTAR. Tres piezas bien identificadas y una, con la marca cortada, a SIN IDENTIFICAR. El lector de RAMA LOTE, fuera de n8n y con el archivo real, saca los 4 ítems con sus fotos | Sesión `cse_014p65sz…`, evento `prueba-wlsoEAnS7xM`, 10/12/2026; fotos vistas una a una desde esta sesión (los 3 JPEG) | El tiempo con un lote grande sigue sin medir. Lo que va a SIN IDENTIFICAR también se da de alta, con ESTADO `pdt_identificación` |

### Lo que queda para H0 (necesita a Nieto)

H0 y H2 están hechos. Sin medir: las duraciones de las fases (M-29), el conector de Notion en una
rutina y el límite diario de ejecuciones de rutinas (M-34).

### Para la revisión de Nieto

Las preguntas abiertas están también en una hoja para contestar de un toque, con la recomendación
marcada: https://claude.ai/artifact/4yfe9rHTMJ3fMu552viPXX (privada). Las respuestas se guardan en la
base del artifact, en la colección `respuestas`, y desde ahí se aplican a `PLAN/PREGUNTAS.md`, al
plan y a los documentos de cada proyecto.

Lo que solo puede hacer Nieto para empezar (dominio, cierre del 5678, clave de n8n, flujos de prueba,
rutina de prueba…) está paso a paso en `GUIA_TAREAS_NIETO.md`, y como lista de seguimiento con
casillas en https://claude.ai/artifact/ENDp4V9KGa4Kf4vRRJBxRL (privada; colección `tareas`). El kit de
H0 está en `H0/`: los cinco flujos de prueba validados y `h0.sh`, que guarda sus resultados en
`H0/resultados/`.
