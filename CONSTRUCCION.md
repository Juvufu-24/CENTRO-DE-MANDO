# CONSTRUCCIÓN — Centro de mando, primera tanda (23–24/11/2026)

Construcción **solo en local, contra simulados**. No se ha desplegado nada ni se ha hecho ninguna
llamada a un sistema real (Oracle, n8n, Notion, Sheets, Drive, Splitwise, Telegram). No se han abierto
los JSON de `JSON N8N */` ni archivos de claves. Rama: `claude/dazzling-hawking-45fba6`, sin push.

Arranque y pruebas: `app/LEEME.md` (`python app/arrancar_local.py`; `python -m pytest app -q -p no:anyio`).
En local, las sondas de salud usan `config/salud.local.yaml` (solo el n8n simulado). Si se para
`arrancar_local.py` matando el proceso en vez de con Ctrl+C, sus cuatro hijos siguen vivos en Windows y
hay que pararlos a mano.

## Piezas hechas (cada una con sus tests y su commit)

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

- **Acceso:** falta la **llave de acceso WebAuthn** (la forma normal de entrar y la única que debe emitir
  permisos de reconfirmación). Hoy `acceso.emitir_permiso` solo lo llaman las pruebas: en local, los
  interruptores no se pueden usar desde la pantalla. Faltan también la lista de aparatos y su
  revocación (§ A19.1), el alta de una segunda llave con huella o código del vigía (§ A20.6) y los avisos
  de cada entrada con contraseña.
- **Pantalla:** solo la vista Procesos, con el pie de salud. Sin SSE (`/api/vivo`): pregunta cada 15 s.
  Sin navegación al pie del móvil de la maqueta v2, sin Mandos ni Avisos.
- **Salud:** solo las sondas de n8n, colección, MONEYS y el conversor a PDF (sin `systemctl is-active`).
  Faltan servidor (carga, memoria, disco y el proceso > 90 % de CPU, que hoy señalaría el `python3`
  colgado), certificados, Notion, Claude y portátil. Las sondas aún no generan avisos (hito 2).
- **Lanzar:** sin el bloqueo de la guía de MONEYS (§ A11.3: la guía no está construida). El acuse de 60 s
  (§ A5.5) sí está: lo que el puente no verifica en ese tiempo queda en Error. El puente real (`CM · PUENTE`) no existe: hay que crearlo en
  n8n, con su credencial, cuando Nieto apruebe tocar n8n. El caso de control «un `POST` desde fuera no
  ejecuta ningún destino» solo se puede cerrar con el puente real.
- **Mantenimiento:** falta la copia semanal fuera de la VM (§ A20.12) y no borrar los avisos sin resolver
  (no hay avisos todavía).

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
13. **Preguntas abiertas usadas con su recomendación:** Q-A3 (sesión de 30 días), Q-A4 (sin PIN),
    Q-A8 (todo lo que escribe en Cerveza pide huella), Q-N1 (un borrador queda fuera del encendido en
    bloque y pide permiso expreso de uno en uno), Q-N2 (7, 9A y 9C fuera de «todos»), Q-N3 (receptores con
    candado), Q-M5 (MONEYS sin resumen ni procesados), Q-A2 resuelta por M-05.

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

1. **WebAuthn** (C-ARM-ACCESO): registro de la primera llave con contraseña, entrada con huella y
   emisión de permisos de reconfirmación (la tabla y el consumo ya están).
2. **SSE** (`/api/vivo`), las sondas que faltan del pie (C-ARM-PIE) y lo que queda de C-ARM-PANT.
3. **Hito 2, avisos:** productores por tipo y fusión de duplicados (C-AV-N8N), pestaña (C-AV-PEST),
   reglas (C-AV-REGLAS), push (C-ARM-PWA).
4. **Hito 3:** los eventos del puente con `lanzamiento_id` y el botón
   «Lanzar ahora» en la fila (C-PROC-ACC), en cuanto WebAuthn emita permisos.
5. Interruptores en la pantalla (Mandos), en cuanto WebAuthn emita permisos.
