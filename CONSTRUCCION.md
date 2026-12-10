# CONSTRUCCIÓN — Centro de mando (tandas del 23–24/11/2026 y del 25/11/2026)

Construcción **solo en local, contra simulados**. No se ha desplegado nada ni se ha hecho ninguna
llamada a un sistema real (Oracle, n8n, Notion, Sheets, Drive, Splitwise, Telegram). No se han abierto
los JSON de `JSON N8N */` ni archivos de claves. Rama: `claude/dazzling-hawking-45fba6`, sin push.

Arranque y pruebas: `app/LEEME.md` (`python app/arrancar_local.py`; `python -m pytest app -q -p no:anyio`).
En local, las sondas de salud usan `config/salud.local.yaml` (solo el n8n simulado). Si se para
`arrancar_local.py` matando el proceso en vez de con Ctrl+C, sus cinco hijos siguen vivos en Windows y
hay que pararlos a mano.

## Cambio del 25/11/2026: sin Windows Hello en el ordenador

Decisión de Nieto: la huella se queda solo en el Android.

- **Ordenador:** se entra con la contraseña y las acciones de riesgo se reconfirman **volviendo a
  escribirla** (`POST /api/acceso/reconfirmar/contrasena`). El permiso es el mismo: un solo uso, atado a la
  acción y sus parámetros, 5 minutos (§ A19.1, § A20.7). La pantalla del ordenador no ofrece registrar una
  llave ni «Entrar con huella».
- **Android:** igual que antes, la llave con la huella para entrar y para reconfirmar.
- **Cómo se distingue: por la sesión, no por el navegador.** Una sesión abierta con la llave, o en la que
  se acaba de registrar una, guarda su `llave_id` y confirma con la huella; cualquier otra confirma con la
  contraseña. El servidor lo dice en `GET /api/acceso/llaves` (`confirma_con`) y no acepta la contraseña en
  una sesión con llave. Así un ordenador no puede «hacerse pasar» por móvil cambiando el user-agent para
  saltarse nada: el user-agent (o un puntero táctil) solo decide si la pantalla *ofrece* registrar una
  llave. Es una variante más estricta de la propuesta («llave si el aparato tiene una, contraseña si no»):
  el «aparato» es la sesión de esa cookie.
- **Contrapesos (S-07):** cada reconfirmación con contraseña cuenta en el mismo freno que la entrada (10
  fallos por IP cada 15 min y el tope de 50 al día); cada intento, bueno o malo, queda en el Registro
  (`reconfirmacion.contrasena`); tres fallos seguidos cierran la sesión (y queda `sesion.cerrada`).
  Además: **la contraseña no sirve para dar de alta otra llave** si ya hay una (§ A20.6), y revocar una
  llave cierra las sesiones abiertas con ella (si se pierde el móvil, se revoca desde el ordenador).
- `--autenticador-prueba` queda **apagado por defecto**, solo para probar desde el ordenador el flujo del
  Android (con él, la pantalla ofrece registrar la llave como en el móvil).

Comprobado en el navegador de la app (25/11/2026, `--desplazar 100 --base app/local/prueba-tanda3.db`):
- **Sin `--autenticador-prueba`:** la pantalla de acceso solo ofrece la contraseña; al entrar no ofrece
  registrar el aparato; apagar y encender 5. FOTOS WEB pide la contraseña (con una equivocada: «2 intentos
  más y se cierra la sesión»; con la buena, el simulado cambia); la rutina de «la playa» con JORGE arranca
  con la contraseña y avanza (importar 40 en 3 tandas, identificar, dar de alta…).
- La rutina terminó entera con esa única confirmación por contraseña (importar 40, identificar, dar de
  alta, esperar al BARRIDO que ya estaba en curso, enriquecer 31, subir 31).
- **Con `--autenticador-prueba`** (base limpia `app/local/prueba-tanda4.db`): la pantalla ofrece «Entrar con
  huella»; tras entrar con la contraseña ofrece registrar la llave «de este móvil»; registrada, la misma
  sesión pasa a confirmar con la huella (`confirma_con: llave`) y apagar y encender FOTOS WEB pide la
  huella; al salir y volver, «Entrar con huella» abre una sesión de llave.

Al probar salió una carrera en la rutina (su propio lanzamiento contado como «ejecución ajena en curso»
durante un instante): corregida y con su test.

Suite: **151 tests en verde**.

## Segunda tanda: la app se puede usar (25/11/2026)

| # | Pieza | Dónde | § / ficha | Casos de control que pasan |
|---|---|---|---|---|
| 6 | Llave de acceso WebAuthn: primera llave tras entrar con la contraseña, entrar con la llave, reconfirmar con ella (único camino a los permisos de un solo uso), lista de aparatos y revocar; la segunda llave exige la huella de una que exista | `app/centro/llaves.py`, `app/tests/autenticador.py` | A2, A19.1, A20.6, C-ARM-ACCESO | Firma alterada, de otro origen, de otro dominio o de una llave no registrada → rechazada; sin verificación de usuario → rechazada; reto de un solo uso y 3 min; la revocada no entra; el permiso sale atado a la acción; llave nueva y entrada con contraseña avisan |
| 7 | Avisos desde eventos y sondas: agrupación a 30 min, resolución sola al terminar bien, revisión nunca sola, visto / resuelto / reabierto con registro, reglas de qué suena y silencio nocturno | `app/centro/avisos.py` | A9, C-AV-PEST, C-AV-N8N, C-AV-REGLAS | Un `fallido` crea un aviso y su reenvío no otro; 3 fallos en 20 min → «3 errores»; un `completado` de otro proceso no lo resuelve; la revisión sigue abierta; MONEYS sin detalle; sonda roja avisa y verde resuelve |
| 8 | Lanzar por motor: puente (n8n), rutina de Claude en la nube y cola del portátil (caduca a las 24 h y avisa); ruta de recogida del agente; las fases de MONEYS, solo desde la guía | `app/centro/lanzar.py` | A6.1, A7.2, A19.9, A11.3, A20.9 | La fase III no se lanza sin la guía; un lanzamiento con su evento terminado deja de contar como «en curso» |
| 9 | Rutina «Publicar las fotos de una colección» | `config/rutinas/cerveza.publicar-coleccion.yaml`, `app/centro/rutinas.py` | A8, A19.11, A20.14, C-RUT, C-RUT-PLAYA, C-RUT-PLAYA-FALLOS | Huella una vez; tandas hasta `sin_pendientes`; un paso con su proceso ya en curso espera y, si acaba bien, cuenta; fallo → parada con aviso grave y «Reintentar desde este paso» con huella; sin confirmación en su tiempo máximo → parada; cancelar no lanza el siguiente; nunca toca un interruptor; el fin avisa y enseña la suma de procesados |
| 10 | Enviar a la cola de Transcripciones | `app/centro/enviar.py` | C-TRA-ENVIO, M-10 | Los dos campos del formulario, sin huella; rechazada por el flujo; repetido en 24 h pregunta; flujo apagado lo dice |
| 11 | Mandos y Registro (lectura); horario en palabras | `app/centro/mandos.py`, `app/centro/cron.py` | C-SW-FLUJO, C-REG | «0 3,14 * * *» → «cada día a las 03:00 y 14:00»; lo no reconocido, tal cual; Registro de MONEYS sin detalle |
| 12 | **Interfaz v2** conectada a la API: navegación (abajo en el móvil, selector en escritorio), Procesos con detalle, Mandos, Avisos, Enviar, Registro, Preferencias y salud | `app/centro/static/`, `app/centro/templates/` | `INTERFAZ_V2.md`, C-ARM-* | Sin `innerHTML` ni estilos o scripts en línea (CSP de § A20.10); contadores con nombre accesible («Sin señal: 1 proceso») |
| 13 | Simulados con vida: puente falso (verifica cada lanzamiento con el Centro antes de ejecutar, § A20.4), rutina de Claude simulada, webhook de la cola; n8n con datos de ejemplo y ejecuciones que terminan solas | `app/simulados/` | — | Marcados como datos de ejemplo en la pantalla y en el código |

Suite: **143 tests en verde**.

### Comprobado en el navegador (25/11/2026, arranque local con `--autenticador-prueba`)

En el navegador de la app de escritorio, con `arrancar_local.py --autenticador-prueba --desplazar 100
--base app/local/prueba-tanda2.db` (otro arranque local, de otra sesión, ocupaba los puertos de siempre):

- Entrar con la contraseña → la app pide registrar la llave → registrada → la llave entra.
- Mandos: **apagar y volver a encender 5. FOTOS WEB** con la huella; el simulado lo refleja (`publicado`
  false y luego true) y el maestro de Cerveza pasa de «mixto: 8 de 10» a «7 de 10» y vuelve.
- **Lanzar 6. SQL** con la huella: el puente verifica, llega «en curso» y luego «Confirmado · 12 procesados».
- **Reintentar 5. FOTOS WEB** desde el detalle de la fila: pasa a «Confirmado» y su aviso de error queda
  «resuelto solo a las 00:59».
- **La rutina de «la playa», entera**, con EDU: comprobación previa (RAMA LOTE apagado, API de pago, el
  BARRIDO ya en curso), una sola huella, importar 40 en 4 tandas, identificar en la nube (40 fotos · 6 sin
  identificar), dar de alta, el paso 4 esperando a que terminara el BARRIDO que ya estaba en curso
  (§ A20.14) y luego enriqueciendo en tandas (31, con un parcial), y subir y sincronizar (31). Termina
  «con avisos», con su resultado en la hoja y su aviso de fin (de noche no suena: desviación 16).
- Interruptor de «todos» de Cerveza con la huella: hoja con la lista y el riesgo, resultado flujo a flujo.
- En el ancho de un móvil (375 px): Procesos, Avisos (detalle en hoja inferior), Enviar (aceptado), Mandos
  y Preferencias, en tema claro y oscuro.

(Windows Hello quedó descartado después: ver «Cambio del 25/11/2026».)

## Primera tanda: piezas hechas (cada una con sus tests y su commit)

| # | Pieza | Dónde | § / ficha | Casos de control que pasan |
|---|---|---|---|---|
| 1 | Esqueleto: `centro-web`, `centro-tareas` y `centro-n8n` como procesos aparte; registro de procesos (29 archivos, uno por flujo o tarea del inventario) y su validador | `app/centro/registro.py`, `config/procesos/` | A1, A3, A20.7 | Quitar la huella a FOTOS WEB hace que el Centro no arranque; «todos» = 13 (10 + 2 + 1, § A21); candados fuera; orden del ciclo |
| 2 | Almacén de eventos `POST /api/eventos` | `app/centro/eventos.py`, `config/emisores.yaml` | A4, A20.5, A20.10 | Token atado a sus procesos (403 fuera de ellos); idempotencia por `(emisor, id_evento)`; MONEYS sin `resumen` ni `procesados`; 16 KB; `execution_url` solo de n8n |
| 3 | Vigilante de «Sin señal» y latido | `app/centro/vigilante.py`, `app/centro/tareas.py` | A5, A19.6, A20.9 | 6. SQL publicado sin señal a las 04:21 → «Sin señal»; despublicado → no suena; en curso pasado su máximo; `/salud` 503 a los 3 min sin latido |
| 4 | Adaptador de n8n: `centro-n8n` con la clave y lista cerrada, cliente, red de seguridad, n8n simulado | `app/centro_n8n/`, `app/centro/n8n_cliente.py`, `app/simulados/n8n_falso.py` | A6.2, A6.4, A20.2, M-17 a M-20 | Solo flujos del registro; nunca candados; encender con el `versionId` publicado; borrador → 409; ejecuciones siempre con `includeData=false` y solo 5 campos; evento mínimo de éxito de la fase I sin duplicar el de `10.` |
| 5a | Calculador de los siete estados y `GET /api/procesos` | `app/centro/estados.py` | C-PROC-LISTA, A19.2, A19.5 | Tabla de 14 casos con precedencia; Error → Confirmado solo; contadores suman Todos; «cuándo» con los cambios de hora del 25/10/2026 y 28/03/2027; MONEYS sin detalle; `fuente_estado` viejo a los 3 min |
| 5b | Acceso: contraseña de respaldo, sesión de 30 días, frenos, permisos de un solo uso | `app/centro/acceso.py` | A2, A19.1, A20.6 | Cookie `HttpOnly; Secure; SameSite=Strict`; 10 fallos/IP/15 min → 429; 50 al día → bloqueo hasta reactivar por SSH; permiso atado a acción y parámetros, un uso, 5 min |
| 5c | Interruptores: uno por flujo y «todos» (por proyecto y global) | `app/centro/interruptores.py` | C-SW-FLUJO, C-SW-TODOS, A6.3, P10 | Sin huella no cambia nada; candado intocable; apagar todo deja 0 publicados y los receptores encendidos; encender excluye el borrador y queda «mixto: 9 de 10»; uno que falla no para a los demás ni se deshace; el maestro es el real si alguien toca n8n |
| 5d | Pantalla mínima de Procesos | `app/centro/templates/`, `app/centro/static/` | C-PROC-LISTA, C-ARM-PANT, A20.10 | Sin `<script>` ni estilos en línea; textos con `textContent`; comprobada en el navegador contra el arranque local |
| 5e | Pie de salud: sondas HTTP y TCP con el umbral único y `GET /api/salud` | `app/centro/salud.py`, `config/salud.yaml` | C-ARM-PIE, A12, A20.9 | Colección caída: ámbar a 1 min, rojo a 2, verde sola al volver; sin latido, «el vigilante no responde» y pie rojo; umbral por motor; nunca se guarda el cuerpo de una respuesta |

| 5f | Lanzar (y acuse del puente en 60 s en el vigilante): `POST /api/procesos/<id>/lanzar` y `GET /api/lanzamientos/<id>/verificar` contra un puente simulado | `app/centro/lanzar.py` | A6.1, A20.4, A20.14, C-LAN-N8N | Sin huella no sale nada; parámetros cerrados (lista, rango, sin texto ni de más); el permiso de EDU no lanza JORGE; no se lanza lo que está en curso; con el token del puente y un `lanzamiento_id` inventado, «no válido»; verificación de un solo uso, para esa acción y esos parámetros, y caduca a los 2 min |

| 5g | Retención de 90 días y copia diaria de la base (14 días) | `app/centro/mantenimiento.py` | A4, A20.12 | Poda sin perder el último evento de cada proceso; una copia por día con la API de backup de SQLite, 14 guardadas y legibles |

Suite: **98 tests en verde** al cerrar.

## A medias

- **Guía de MONEYS y Protocolo de Cerveza:** vistas con «próximamente». Por eso las fases II y III no se
  lanzan desde el Centro: el backend las bloquea, porque § A11.3 pide comprobar el bloqueo en la guía.
- **Avisos en el móvil (push) y app instalable** (C-ARM-PWA): no están. «Suena» hoy solo se guarda y se
  enseña en la pestaña; tampoco hay aviso por el chat del vigía (§ A20.6).
- **Alta de una segunda llave sin la primera** (código al chat del vigía y 24 h, § A20.6): no está; solo la
  vía «con la huella de una llave existente».
- **Canal en vivo (SSE):** la pantalla pregunta cada 5 s y solo se repinta si cambian los datos.
- **Cifras de cada proyecto** (piezas, tesorería, cola de Notion): «próximamente», a falta del acceso de
  lectura de cada proyecto. Canal de consultas a Splitwise, «Cambiar la foto» (9C) y Telegram: no están.
- **Salud:** solo las sondas de n8n, colección, MONEYS y el conversor a PDF. Faltan servidor (carga,
  memoria, disco y el proceso > 90 % de CPU), certificados, Notion, Claude y portátil.
- **Agente del portátil:** existe la cola y la ruta de recogida (`/api/portatil/cola`); el agente no.
- **El puente real (`CM · PUENTE`)**, la rutina real de Claude y su disparador no existen: están
  simulados. El caso de control «un `POST` desde fuera no ejecuta ningún destino» solo se cierra con el
  puente real.
- **Mantenimiento:** falta la copia semanal fuera de la VM (§ A20.12) y no borrar los avisos sin resolver.

## Desviaciones del plan y su motivo

1. **`centro-n8n` escucha en `127.0.0.1:8021` con un token interno, no en un socket local** (§ A20.2).
   En Windows no hay sockets Unix de forma práctica. En el servidor debe pasar a socket con permisos de
   grupo (`centro` puede escribir, nadie más) y quitar el token; el resto no cambia.
2. **`centro-n8n` recuerda en memoria la última versión publicada de cada flujo.** Hipótesis (H0-b,
   H0-d): el campo de la versión publicada se llama `activeVersionId` y se vacía al despublicar. Si es así,
   sin recordarla no se podría volver a encender la versión publicada en vez del borrador. Se pierde al
   reiniciar: tras un reinicio, encender un flujo apagado pide «aceptar borrador» (falla del lado seguro).
   H0 dirá si hace falta guardarla.
3. **Campos nuevos del registro: `escribe`, `gasta` y `nota`.** § A20.7 habla de `escribe:`; `gasta:`
   (con `anthropic_api` y `cuota_claude`) es el nombre que le he dado a «lo que gasta API de pago o cuota».
   Qué flujo gasta qué sale del inventario; en 0.4 (Procesar correo) es **hipótesis** (llama a 2 y
   probablemente al modelo).
4. **Sub-flujos (0.1, 0.2, 0.3, 2, fases II y III) fuera de «todos»** hasta H0-a: es la recomendación de
   § A6.3 mientras no se mida.
5. **Horarios que son hipótesis:** 9D «cada 12 h» como `0 */12 * * *`; fase I «lunes 14:00» (sale del
   sticky, no del nodo); 9B sin horario (regla vacía `[{}]`); 0.4 y RAMA LOTE sin horario (sondeo). Se
   corrigen con la lectura de ejecuciones de H0 (c).
6. **El vigilante solo vigila flujos de n8n.** Las tareas de Claude están hoy `enabled:false` y saldrían
   todas «Sin señal»; se vigilan cuando exista su adaptador (§ A7).
7. **No están en el registro:** `CM · PUENTE` y `CM · VIGÍA` (no existen: no tienen id; § A20.9 pide el
   vigía en el registro en cuanto se cree), la fase IV (Q-M2) y `worker.py` de Transcripciones (es una
   tarea de Windows sin Claude y ningún motor de § A3 le cuadra; hay que decidir si es `servidor`, un motor
   `portatil` o se vigila solo por la cola de Notion, C-TRA-COLA).
8. **El campo `proceso` de un evento es el id del registro** (`cerveza.fotos-web`). El contrato de `10.`
   usa sus propios nombres; si en H0 resultan distintos, hará falta una tabla de nombres por emisor.
9. **Estados de ejecución de n8n → contrato** (`success` → completado; `error`, `crashed`, `canceled` →
   fallido): hipótesis sobre la lista de 2.30.8. La red de seguridad espera 2 minutos antes de crear el
   evento mínimo, para no adelantarse al de `10.`; empareja por `ejecucion_id` o por `id_evento` que
   empiece por `<id de ejecución>:` (§ A4).
10. **«Revisión» solo sale de un `parcial`**: las revisiones de P16 no están construidas.
11. **Los cambios de interruptor se anotan en una tabla `acciones`**, no como eventos: los eventos de
    § A19.4 (`interruptor`, `lanzamiento`…) no caben en los seis estados del contrato y romperían el
    calculador. Cuando se haga el registro (C-REG) habrá que unir las dos fuentes.
12. **El lanzamiento caduca a los 2 minutos** si el puente no lo verifica (el plan no da la cifra; § A5.5
    da 60 s para el acuse). Y el puente se identifica en `/verificar` con un token propio
    (`CENTRO_TOKEN_PUENTE_SHA256`), distinto del de emisor de n8n.
13. **Sub-flujos sin interruptor en el Centro** (0.1, 0.2, 0.3, 2, fases II y III: `interruptor: ninguno`)
    hasta H0-a, como dibuja la maqueta v2. En la primera tanda tenían interruptor y estaban fuera de «todos».
14. **RAMA LOTE con la acción `cerveza.lote`** en el registro: es la recomendación de Q-C1 (Cerveza le da
    una entrada invocable). Hasta que exista de verdad, el puente real la rechazaría.
15. **La rutina avisa, no se para, si el flujo de un paso está apagado** (`si_flujo_apagado: avisar`), como
    la maqueta v2; § A8 dice «se para y lo dice». Depende de H0-a (si el puente puede ejecutar un flujo
    apagado); con `parar` en el YAML se cumple § A8 al pie de la letra.
16. **El fin de la rutina respeta el silencio nocturno** (de 23:00 a 08:00 solo suena lo grave), aunque
    § A19.11 dice que suena «aunque salga bien»: de noche queda en la pestaña sin sonar.
17. **Disparador de las rutinas de Claude:** `POST <CENTRO_CLAUDE_NUBE_URL>/rutina/<tarea>/lanzar` con un
    token. Es una forma inventada para el simulado: la real se mide en H2.
18. **Encender un flujo cuya versión publicada no se conoce** (no se ha visto nunca encendido; hipótesis
    H0-b) pide confirmación expresa, «publicando la versión guardada», y el encendido en bloque lo excluye.
19. **Una ejecución «en curso» que n8n ya no devuelve** pasa a `desaparecida` y deja de contar como en
    curso. No genera evento: no se sabe cómo acabó.
20. **Autenticador WebAuthn de prueba** (`--autenticador-prueba`): una llave de software en el navegador,
    solo para local y apagada por defecto, para probar desde el ordenador el flujo del Android.
21. **Acciones anotadas también para avisos y ajustes** (`aviso.resuelto_a_mano`, `aviso.reabierto`,
    `ajuste`), en la tabla `acciones` (ver 11). El Registro une eventos y acciones.
22. **Reconfirmación con contraseña en el ordenador** (decisión de Nieto del 25/11/2026, que cambia
    § A2.3 y § A20.7 en el ordenador: allí «la huella» es volver a escribir la contraseña). Lo que el plan
    temía de esto (S-07) se contrapesa como se cuenta arriba.
23. **Preguntas abiertas usadas con su recomendación:** Q-A3 (sesión de 30 días), Q-A4 (sin PIN),
    Q-A8 (todo lo que escribe en Cerveza pide huella), Q-N1 (un borrador queda fuera del encendido en
    bloque y pide permiso expreso de uno en uno), Q-N2 (7, 9A y 9C fuera de «todos»), Q-N3 (receptores con
    candado), Q-M5 (MONEYS sin resumen ni procesados), Q-C1 (entrada invocable de RAMA LOTE), Q-T1
    (casilla «Forzar Whisper» en Enviar, que M-09 da por desplegada en el formulario), Q-A2 resuelta por M-05.

## Lo que falta para desplegar (depende de Nieto)

Por orden (`PLAN/03_HOJA_DE_RUTA.md`, «Antes de empezar», y `GUIA_TAREAS_NIETO.md`):

1. **Dominio** del Centro (Q-A1, propuesta `mando-juvufu.duckdns.org`). Va antes que la primera llave de
   acceso y las suscripciones de push, que quedan atadas a él (§ A19.1).
2. **Cerrar el 5678** con la regla de `DOCKER-USER` ya verificada (M-21, § A20.3), con copia y aprobación.
3. **Clave de la API de n8n** (Q-N4), que solo tendrá `centro-n8n`.
4. **H0** (a–h) con los flujos de prueba de `H0/`, y **H2** (rutina de prueba de Claude).
5. El **`python3` colgado** (Q-A5).

Y del lado de la construcción, antes de subir nada: usuarios `centro` y `centro-n8n` sin privilegios
(§ A20.1), unidades de systemd, socket de `centro-n8n`, bloque de nginx propio con `limit_req` y los
tamaños de § A20.8, certificado, copia `/opt/centro.bak-<fecha>` (regla dura 3).

## Por dónde seguir

**El orden lo manda `PLAN/03_HOJA_DE_RUTA.md`, «Orden vigente» (10/12/2026).** Esta lista solo dice qué falta.

1. **Probar la llave en el Android de verdad** cuando haya dominio (C-ARM-ACCESO punto 1: la huella entra
   en menos de 5 s y la sesión sigue tras cerrar y abrir la app).
2. ~~Guía de MONEYS~~: hecha el 10/12/2026 (§ A26). No mirará Splitwise ni el Sheet (§ A27).
3. **Push y app instalable** (C-ARM-PWA, § A13), para que los avisos suenen con la app cerrada.
4. **SSE** (`/api/vivo`) y las sondas que faltan del pie (C-ARM-PIE).
5. ~~Protocolo de Cerveza~~ y sus cifras de cabecera: hechos el 10/12/2026 (§ A26). Faltan las cifras de MONEYS y de
   Transcripciones.
6. El agente del portátil (§ A19.9) y el canal de consultas (C-CON-CANAL).
