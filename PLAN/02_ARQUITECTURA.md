# 02 · Arquitectura transversal — Centro de mando (fase 2)

20/11/2026. Las piezas comunes que comparten las fichas, decididas una vez. Cada decisión lleva sus
razones y lo descartado; lo que necesita a Nieto remite a `PREGUNTAS.md` (`Q-…`). Las citas
`[INV …]` son a `00_INVENTARIO.md`; las `C-…`, a `01_CATALOGO.md`.

## A0. La idea en una página

```
   móvil de Nieto (Android, Chrome, app instalada)
        │  HTTPS · sesión + huella · push · «Compartir»
        ▼
   nginx ── central-juvufu.duckdns.org (bloque propio, log propio)          [Q-A1]
        │
        ▼
   centro-web  (Flask + gunicorn, 127.0.0.1:8020)      centro-tareas (un proceso)
   · pantallas y API                                    · vigilante «Sin señal»
   · entrada de eventos  ◄─────────────┐                · lectura de ejecuciones de n8n
   · canal de consultas (en memoria)   │                · rutinas · guía de ciclos
        │                              │                · vigilancia de la cola de Notion
        │  SQLite /data/centro.db ◄────┼────────────────· salud de los motores · push
        │                              │
        ├──► n8n (API pública: publicar, despublicar, leer ejecuciones)
        ├──► n8n «CM · PUENTE» (webhook) ──► Execute Workflow ──► los flujos de siempre
        │                                              │
        │       10. CONTROL…  ·  ERRORES MONEYS  ·  LANZADOR ── avisos ──► Telegram (igual que hoy)
        │                                              └────── el mismo aviso ──► entrada de eventos
        ├──► rutinas de Claude en la nube (API) ─── al terminar ──► entrada de eventos
        └──► cola del portátil ◄── el portátil pregunta cada 10 min ── y devuelve el resultado
```

**Cómo crece sin rediseñar** (requisito de § 1 del encargo y de la D):

- Un **proceso nuevo** (de cualquier proyecto) es un archivo de declaración en el registro (§ A3).
- Un **proyecto nuevo** es una carpeta más en el registro y una pestaña: ninguna pieza cambia.
- Un **elemento de interfaz nuevo** es una fila en `01_CATALOGO.md` y una ficha que usa las piezas
  de aquí. Si necesita una pieza común que no existe, se añade aquí, no dentro de la ficha.
- Una **fase o una regla nueva** de la guía de MONEYS es configuración (§ A11).

---

## A1. El servidor del Centro de mando

**Decisión.** La quinta app del servidor Oracle (P3), con todo propio:

| | Valor | Por qué |
|---|---|---|
| Código | `/opt/centro` (venv en `.venv/`) | Mismo patrón que `/opt/moneys` y `/opt/coleccion` [INV, servidor] |
| Lenguaje | Python 3 + Flask + gunicorn con **un solo trabajador** e hilos (`-w 1 --threads 16`, `gthread`) | Es lo que ya corre y se sabe desplegar (MONEYS, colección). Los hilos son para el canal en vivo (SSE), que deja abierta una conexión por pantalla. **Un trabajador, y no dos**, porque el canal de consultas guarda la respuesta en la memoria del proceso (§ A7.4): con dos, la respuesta podía llegar a uno y la pantalla escuchar en el otro (hallazgo de C-CON-CANAL). Para un usuario sobra |
| Puerto | `127.0.0.1:8020` | Libre según `ss -tlnp` del 20/11 [INV]; los otros usan 8000 y 8010 |
| Servicios | `centro-web.service`, `centro-tareas.service` y `centro-n8n.service` (§ A20.2) | El trabajo de fondo no puede ir dentro de gunicorn; la clave de n8n, en un proceso aparte con su propio usuario |
| Datos | `/data/centro.db` (SQLite en modo WAL) | Como la colección. Un solo usuario y pocas escrituras por minuto: no justifica otro motor |
| Secretos | `/opt/centro/.env`, `chmod 600`, dueño `centro` (§ A20.1); la clave de n8n, en el `.env` propio de `centro-n8n` | Mismo patrón que MONEYS, con usuarios sin privilegios (§ A16) |
| nginx | `sites-available/centro`, dominio propio, log `/var/log/nginx/centro.*.log`, HTTPS con certbot | Regla dura 2 del servidor |
| Dominio | `central-juvufu.duckdns.org` (Q-A1, 25/11/2026) | DuckDNS no admite subdominios anidados [INV]. **Q-A1** |
| Despliegue | Copia desde un commit ya subido, con `/opt/centro.bak-<fecha>` y `/data/centro.db.bak-<fecha>` antes | Reglas duras 3 y 5. Se reutiliza el patrón de `subir-panel.sh` de MONEYS |
| Actualizaciones en pantalla | SSE (`/api/vivo`), con `proxy_buffering off` solo en esa ruta; si falla, la página pregunta cada 15 s | Ahorra peticiones en el móvil sin otro servidor |

**Descartado:**

- *Dentro del sitio de n8n* (`juvufu.duckdns.org/mando/`): metería sesión y claves en la
  configuración que aloja producción de MONEYS. Es la razón de P3.
- *Un nodo de n8n como servidor web* (webhooks que sirven HTML): sin sesión real, sin push, y cada
  pantalla sería un flujo de producción más.
- *Node.js o Go*: nada en el servidor lo pide, y duplicaría la forma de desplegar.

**Lo que este diseño no toca:** ningún bloque de nginx existente, ningún puerto ajeno, ni el
contenedor de n8n. Si la entrada de eventos necesitara el puente de Docker (Q-A2), habría una regla
de `iptables` con `-I` (nunca `-A`, por la trampa del `REJECT` [INV, servidor]), con su copia y su
aprobación.

**Antes de construir hay que resolver una cosa del servidor que no es de este proyecto:** el
`python3` colgado desde el 14/10 ocupa una CPU entera y 3,9 GB [INV, servidor]. Con él vivo quedan
6,2 GB libres, que bastan para el Centro de mando (estimado: menos de 300 MB entre los dos
servicios), pero no para la línea de independencia del portátil (Whisper). **Q-A5.**

## A2. Acceso

**Decisión.**

1. **Llave de acceso (WebAuthn) con la huella del Android** como forma normal de entrar. Una
   **contraseña** como respaldo, con su hash en `.env` (patrón de MONEYS) y el mismo freno de 10
   intentos por IP cada 15 minutos.
2. **Sesión de 30 días** en ese aparato: cookie `HttpOnly`, `Secure`, `SameSite=Strict`. La maqueta
   decía 8 horas. **Q-A3.**
3. **Reconfirmación con la huella** de cualquier acción de riesgo, aunque la sesión siga abierta.
   Vale 5 minutos y para una sola acción. Qué acciones la piden lo fija la regla de **§ A20.7**: todo
   cambio de interruptor, todo lo que escribe en datos de Nieto, todo lo que gasta cuota o API de
   pago, los desbloqueos y las rutinas.
4. **Preparado para más usuarios (P5):** tabla `usuarios` con un rol; hoy, una fila. Añadir a
   alguien es crear su fila y registrar su llave, no rehacer el acceso.

**Descartado:** el **PIN de 6 cifras** de la maqueta. Sirve para desbloquear un móvil, que tiene el
chip de seguridad detrás; en una web abierta a internet, un millón de combinaciones no aguantan
contra el freno de intentos si alguien insiste desde muchas IP. **Q-A4.** *Acceso solo por la red
de Oracle o por VPN:* desde la playa no habría VPN.

**Caso de control:** si la reconfirmación funciona, pulsar «Encender todos» con una sesión de hace
una hora **pide la huella**. Si se encendiera sin pedirla, el permiso estaría mal aplicado.

## A3. El registro de procesos

**Qué es.** La lista declarada de todo lo que el Centro de mando vigila o lanza. Vive **en el
repositorio**, en `config/procesos/<proyecto>/<id>.yaml`, se valida con un esquema al arrancar, y
viaja al servidor con cada despliegue. Es la pieza que hace que un elemento nuevo sea «escribir
una ficha».

**Campos** (ejemplo real, `5. FOTOS WEB` [INV § 5]):

```yaml
id: cerveza.fotos-web
proyecto: cerveza
nombre: Subir fotos y sincronizar la web
motor: n8n
n8n:
  workflow_id: L0ngfO6gTBYdwLZU
  accion_puente: cerveza.sync        # cómo lo lanza el puente (§ A6.1)
  interruptor: normal                # normal | siempre | ninguno
  en_todos: true                     # entra en el interruptor de «todos» (§ A6.3)
  orden: 50                          # orden de encendido; se apaga al revés
lanzar:
  parametros: []
  reconfirmar: false
  riesgo: null
confirma:                            # qué evento dice «hecho» y cuánto se espera
  ok: [completado, sin_pendientes]
  parcial: [parcial]
  fallo: [fallido]
  tiempo_max_min: 30                 # provisional: se mide en el hito H0
horario:
  - cron: "0 3,14 * * *"
    zona: Europe/Madrid
margen_min: 20                       # para «Sin señal» (§ A5)
avisos_proximos: []                  # p. ej. [{antes_h: 8}] si Nieto lo quiere
ciclo: null                          # o {guia: moneys-mensual, fase: II}
```

Los motores posibles son `n8n`, `claude-nube`, `claude-portatil` y `servidor`. Cada motor tiene su
adaptador (§ A6 y § A7); el resto del sistema no sabe en qué motor corre un proceso.

**Descartado:** guardar el registro en la base de datos y editarlo desde la app (un error de
configuración no quedaría en git); leerlo de n8n (no sabe nada de Claude ni de los márgenes).

## A4. El almacén de eventos y su entrada

**Qué es.** Una tabla de solo añadir, `eventos`, que es la memoria de lo que ha pasado. De ella
salen la tabla de procesos, el registro, los avisos y la guía.

**Quién escribe:**

| Emisor | Cómo | Credencial |
|---|---|---|
| n8n: `10. CONTROL…` (Cerveza), `ERRORES MONEYS`, el `LANZADOR`, el puente | `POST /api/eventos` desde un nodo HTTP | Token propio del emisor, guardado como **credencial de n8n** (Header Auth), nunca en el nodo |
| Rutinas de Claude en la nube | Ídem, al terminar | Token propio, como secreto del entorno de la rutina |
| Agente del portátil | Ídem | Token propio, en una variable de entorno del portátil |
| El propio Centro (vigilante, lectura de ejecuciones, cola de Notion) | Escritura interna | — |

**Formato:** el contrato que ya usa `10.` (`CERVEZAS CODE\ARQUITECTURA.md` § 13; los nombres exactos se confirman en H0) (`proceso`, `estado` ∈ `iniciado`,
`esperando`, `completado`, `sin_pendientes`, `parcial`, `fallido`; opcionales `origen`, `resumen`,
`procesados`, `duracion_segundos`, `execution_url`), más `proyecto`, `id_evento`, `ocurrido_en` y,
si lo lanzó el Centro, `lanzamiento_id`. Reutilizarlo hace que la bifurcación de `10.` sea pasar el
mismo objeto a un segundo nodo.

**Cómo se evita perder uno:**

1. **Idempotencia:** `id_evento` es único (`<id de ejecución>:<estado>`). Un reenvío no duplica.
2. **Reintentos en origen:** el nodo HTTP lleva reintento (3 veces, 10 s) y «continuar si falla», para
   que **Telegram reciba el aviso aunque el Centro esté caído**.
3. **Red de seguridad independiente:** cada minuto, el Centro lee las ejecuciones nuevas de n8n por
   la API (§ A6.4). Una ejecución terminada sin su evento genera uno mínimo («fallo en FOTOS WEB,
   sin detalle: ver ejecución»). Lo que se pierde es el texto del aviso, nunca el hecho.
4. El portátil guarda en un archivo los resultados que no pudo enviar y los reintenta.

**Mapa a los seis estados de la C** (C-PROC-EST): `iniciado`/`esperando` → **En curso**;
`completado`/`sin_pendientes` → **Confirmado**; `parcial` → **Revisión**; `fallido` → **Error**;
próxima hora del registro → **Programado**; vigilante → **Sin señal**.

**Lo que nunca entra** (P15): ningún contenido de Splitwise. Los eventos de los flujos de MONEYS
se guardan **sin `resumen` ni `procesados`**, solo proceso, estado, periodo y enlace. **Q-M5.**

**Retención:** 90 días; los avisos sin resolver no se borran.

## A5. El vigilante de «Sin señal»

Corre en `centro-tareas` cada minuto. Para cada proceso del registro con horario:

1. Calcula la última hora en que debió empezar, `t`, en la zona de Madrid.
2. Si ahora es más tarde que `t + margen` y **no hay** ni un evento de ese proceso desde `t` ni una
   ejecución de ese flujo en la API de n8n desde `t` → evento `sin_senal` (aviso grave).
3. Si un proceso está «en curso» más allá de su `tiempo_max_min` → `sin_senal` («empezó a las
   03:00 y no ha terminado»).
4. **Si el flujo está despublicado, no es «Sin señal»:** es «Apagado: no correrá». Se ve gris y no
   suena. Así, un apagado de Nieto (P10) no dispara falsas alarmas.
5. Para lo lanzado desde el Centro: si el puente no da acuse en 60 s → error de lanzamiento.

**Caso de control:** con `6. SQL` publicado, si a las 04:20 no hay ni evento ni ejecución, debe
salir «Sin señal». Si apareciera con el flujo despublicado, el punto 4 estaría mal.

## A6. El adaptador de n8n

### A6.1 Lanzar: el puente `CM · PUENTE`

**Hecho de partida (hipótesis hasta H0-d, § A20.13):** según la referencia secundaria, la API pública de n8n **no tiene un endpoint para ejecutar** un flujo
[INV, n8n 2.x]. `11.` lanza con `executeWorkflow` desde un Telegram Trigger, y el `LANZADOR` igual
[INV, comprobaciones 2 y 3].

**Decisión:** un flujo nuevo, `CM · PUENTE`, **siempre publicado**:

```
Webhook POST /webhook/centro-mando  (Header Auth: credencial de n8n)
  → Validar acción contra un catálogo cerrado (como el de 11.)
  → Responder 202 {aceptado, accion, ejecucion_puente}
  → Switch por acción → Execute Workflow (el mismo destino que 11. o el LANZADOR, esperando)
  → al terminar o fallar: POST /api/eventos con lanzamiento_id
```

Catálogo inicial: las acciones de `11.` (`cerveza.sync`, `cerveza.enriquecer`,
`cerveza.importar` con colección, `cerveza.marcas`), `cerveza.sql`, y las del `LANZADOR`
(`moneys.fase2`, `moneys.fase3`, `moneys.fase4`, con mes y año). `cerveza.lote`, `cerveza.9d` y
`cerveza.9b` entran cuando Cerveza les añada una entrada invocable (**Q-C1**).

**Por qué no basta lo que hay (regla 7):** `11.` y el `LANZADOR` solo tienen un Telegram Trigger, y
solo cabe uno por bot. Añadirles un webhook sería tocar dos flujos de producción y mezclar dos formas
de autenticar. El puente reutiliza **los mismos destinos con las mismas entradas**: lo que se lanza
es idéntico a lo que lanza Telegram.

**Concurrencia:** el Centro no deja lanzar un proceso que ya está en curso (la nota de `11.` dice
que no tiene bloqueo [INV § 11]).

### A6.2 Encender y apagar: la API pública

- `POST /api/v1/workflows/{id}/activate` y `/deactivate`, que en 2.30.8 equivaldrían (**hipótesis**, H0-d) a publicar y
  despublicar [INV, n8n 2.x]. Desde el servidor, por `http://127.0.0.1:5678` (sin salir a internet).
- Clave de API creada por Nieto en n8n, con los ámbitos mínimos si la versión los ofrece (leer flujos,
  publicar, leer ejecuciones). La guarda **solo `centro-n8n`**, en su propio `.env` (§ A20.2). **Q-N4.**
- **Riesgo propio de 2.x:** publicar sube el **borrador guardado**. Si un flujo tiene cambios
  guardados sin publicar, encenderlo los pondría en producción. Antes de encender, el adaptador
  compara la versión publicada con la del borrador (campo por confirmar en la API, **hipótesis**).
  Si difieren, avisa («este flujo tiene cambios sin publicar: encenderlo los publicará») y lo excluye
  del encendido en bloque. **Q-N1.**

### A6.3 El interruptor de «todos los flujos»

**Qué cuenta como «todos»:** los procesos del registro con `en_todos: true`. Habrá uno por proyecto
y uno global.

| Grupo | Flujos | En «todos» |
|---|---|---|
| Entradas con disparador propio | Cerveza: 0.4, 1, importador, 4, 5, 6, 8, 9B, 9D, 7, 9A, 9C. MONEYS: LANZADOR, fase I. Transcripciones: la cola | **Sí** |
| Receptores y puente | `10.`, `ERRORES MONEYS`, `CM · PUENTE` | **No**: `interruptor: siempre`. Se ven con candado; si alguno aparece apagado, salta un aviso de salud. **Q-N3** |
| Sub-flujos sin disparador propio | 0.1, 0.2, 0.3, 2, fases II y III | **Depende del hito H0.** Si n8n 2.30.8 ejecuta sub-flujos sin publicar, no entran (no hacen nada solos). Si exige publicarlos, entran **antes** que quien los llama |
| Retirados y duplicados | Las tres exportaciones de `3. A` (mismo id), `3. B EDU` (mismo id que el importador) [INV, duplicados] | **No**. El registro tiene una sola entrada por id; `3. A` ni figura |
| Fase IV | `xieYbInrDIQzPPiQ` | Cuando se conozca su JSON (**Q-M2**) |

**Orden.** Al encender: receptores (comprobar que siguen encendidos) → sub-flujos (si H0 lo exige)
→ entradas, en el orden del ciclo (`orden` del registro: 9D, importador, 1, 4, 5, 6, 8, y luego el
resto). Al apagar, al revés: primero las entradas, para que nada empiece a medias. Una llamada cada
medio segundo.

**Si uno falla a mitad:** sigue con los demás, **sin deshacer** nada (deshacer también sería
cambiar interruptores por su cuenta). Al final enseña el resultado flujo a flujo y el interruptor
queda en **«mixto: 14 de 16»**, con «Reintentar los 2». Nada se vuelve a aplicar solo (P10).

**El estado que se ve es el real:** el interruptor maestro se deduce de lo que dice n8n en cada
lectura, no de lo último que se pulsó. Si alguien publica un flujo desde la interfaz de n8n, el
Centro lo ve como «mixto» y no lo corrige.

**Confirmación:** riesgo («enciende 16 flujos: los programados empezarán a correr a su hora»), la
lista, y la huella.

**Caso de control:** apagar todo y volver a leer la API debe dar 0 publicados en el grupo, y los
receptores en 1. Si un receptor apareciera despublicado, el grupo estaría mal definido.

### A6.4 Leer ejecuciones

Cada minuto, `GET /api/v1/executions` desde el último id visto, **sin datos de los nodos**
(`includeData` desactivado): solo id, flujo, estado, inicio y fin. Así las ejecuciones de MONEYS no
traen nada de Splitwise al servidor (P15). Alimenta la red de seguridad del § A4, el vigilante y las
duraciones medidas que pide «la playa».

## A7. El adaptador de Claude

### A7.1 Dónde corre cada cosa

Hay tres sitios, y el registro dice cuál usa cada proceso (`motor`):

| Motor | Qué es | Cuándo se elige |
|---|---|---|
| `claude-nube` | **Rutina de Claude Code** en la nube, con disparo por API, a cargo de la suscripción (P2) [INV, Claude] | Lo que solo necesita conectores (Drive, Notion, Sheets) y visión |
| `claude-portatil` | **Cola de recogida**: el portátil pregunta cada 10 minutos mientras está encendido, ejecuta `claude -p` con su sesión de la suscripción y devuelve el resultado (P1) | Lo que necesita archivos locales, claves locales, Chrome o la GPU |
| `servidor` | Claude Code en el Oracle | **Todavía no.** Es la línea de estudio del § A7.5 |

**Decisión para cada tarea** (lo que pide § 1 del encargo):

| Tarea | Qué necesita de verdad [INV § Tareas] | Motor | Por qué |
|---|---|---|---|
| Identificar PDT LISTAR (C-CMD-IDENT) | Drive (leer fotos, escribir `_listado.txt`) y visión | **nube** | No toca nada local. Es el paso de «la playa» que hoy obliga a abrir Claude a mano |
| `protocolo-marcas-semanal` (C-CMD-MARCAS) | Prompt local, **clave de cuenta de servicio local** y Python para escribir celdas, Drive, Notion | **portátil**, con cola | La clave no debe viajar a la nube sin decisión de Nieto (**Q-C4**). Si se decide, o si la escritura pasa al conector de Sheets, pasa a nube |
| Armonización, puerta 1 (C-CMD-ARMON1) | Prompt (en el repo de Cerveza), lee el Sheet, escribe en Notion | **nube** | Solo conectores. El prompt va dentro de la rutina; leerlo de un repositorio de GitHub de Cerveza es **hipótesis** (no consta que exista, § A20.13) |
| Armonización, puerta 2 (C-CMD-ARMON2) | Escribe en el maestro con la clave local | **portátil** | Igual que marcas (**Q-C4**) |
| `actualizar-foto-drive` (C-CMD-FOTO) | Drive + **Claude in Chrome** + la imagen en local: «no funciona desde móvil» | **Ninguno: se sustituye por 9C + 9D**, que ya hacen foto + código en el servidor [INV § 9C, 9D] | El requisito es poder hacerlo desde el móvil. 9C guarda la foto en cuarentena y la solicitud; 9D la aplica. La skill se queda para el escritorio (**Q-C7**) |
| Formato de Transcripciones (C-CMD-FORMATO) | Solo Notion; hoy dice leer un archivo local [INV, hipótesis 7] | **nube** | Basta con meter esas instrucciones en el prompt de la rutina |
| `subir-panel-moneys` (C-CMD-PANEL) | SSH al servidor con la clave local | **portátil** | Fuera de los requisitos; la ficha decide si entra |

### A7.2 Lanzar y confirmar

- **Nube:** el Centro llama al endpoint de la rutina con su token (uno por rutina, en `.env`) y le
  pasa en el texto `lanzamiento_id` y los parámetros. La rutina termina con un `POST /api/eventos`.
  Si no llega en `tiempo_max_min`, el vigilante lo marca. **Medido en H2 (01/12/2026, M-31 a M-34):**
  el lanzamiento por la API funciona y devuelve la URL de la sesión (el Centro la guarda con el
  lanzamiento); el conector de Drive funciona; de lanzar a avisar, 29 s. **Condición:** el entorno en
  la nube de cada rutina necesita la red en **Limited** con `central-juvufu.duckdns.org` en
  **Allowed domains**; con la red por defecto, el aviso sale con 403. Sin medir: el conector de Notion
  y el límite de ejecuciones por día.
- **Portátil:** la tarea queda **en cola** y el botón lo dice: «En cola: correrá cuando el portátil
  se encienda (último contacto: hace 3 h)». El agente del portátil es una tarea de Windows, como el
  «Worker Transcriptor» que ya existe [INV § TRANS]: al iniciar sesión y cada 10 minutos.

### A7.3 Cuota (C-CUOTA)

No hay forma oficial de leerla [INV, Claude]. Lo único real: la línea de estado de una sesión de
Claude Code recibe sus porcentajes. El agente del portátil podría mandar «la última lectura
conocida» al terminar cada tarea, con su hora. **Recomendación: quitar el medidor de v1**, o
dejarlo como «última lectura, hace N horas». **Q-A6.**

### A7.4 El canal de consultas con respuesta en pantalla (P15)

Uno solo para todo lo que pide datos y devuelve una respuesta: las futuras skills de Splitwise, y
cualquier otra.

**Contrato que cumplirá cada skill:**

| | |
|---|---|
| Recibe | `consulta_id`, `skill`, `parametros` (los que declare la skill en el registro), `responder_a` (la URL de vuelta) y un token de un solo uso |
| Devuelve | `POST responder_a` con `{estado: ok \| error, formato: markdown, cuerpo, generado_en}` |
| Tiempo máximo | **120 s** desde que arranca; el Centro corta a los 180 s (provisional: el arranque de una rutina no está medido, hito H2) |
| No hace | Escribir la respuesta en ningún sitio que no sea esa llamada |

**Recorrido:** la pantalla pide → el servidor crea `consulta_id` y dispara la skill → la pantalla
queda escuchando (SSE) con «Preguntando a Splitwise… 0:42» y un botón de cancelar → la respuesta
llega al servidor, que la **pasa a la pantalla desde la memoria**, sin escribirla en la base, en los
logs ni en caché. Si la pantalla ya no está, la guarda en memoria 10 minutos y luego la tira
(«respuesta caducada: vuelve a preguntar»). En el registro solo queda: consulta, skill, hora,
duración y si terminó bien.

**Dónde corre Claude con acceso a Splitwise:** en una rutina en la nube, con la clave de la API de
Splitwise de Nieto como secreto del entorno de la rutina (la API de Splitwise es para uso personal,
con límites sin publicar [INV]). Ningún paso usa la API de pago de Anthropic. **Q-M6.**

**Caso de control:** tras una consulta, `grep` de un importe de la respuesta en `/data`, en los logs
de nginx y de gunicorn y en `journalctl` debe dar cero resultados. Si apareciera en alguno, el canal
incumple P15.

### A7.5 Línea de independencia del portátil (P1, no bloqueante, al final)

Para cada pieza que hoy depende del portátil, se mide antes de decidir:

| Pieza | Qué necesita | Primer paso (medir) | Criterio de decisión |
|---|---|---|---|
| Whisper (`worker.py`) | GPU hoy | Transcribir en el Oracle (ARM, 2 OCPU, sin GPU) un audio de 10 min con `faster-whisper` `small` y `medium` en `int8` | Si `medium` tarda ≤ 2× la duración del audio con el resto de apps en marcha → viable para la cola diaria. Si no → se queda en el portátil |
| Claude Code en el servidor | Linux ARM64 y sesión sin nadie delante | Instalarlo en una carpeta propia; autenticar con `claude setup-token` hecho en el portátil y pasado como `CLAUDE_CODE_OAUTH_TOKEN` | 10 ejecuciones seguidas de `claude -p` sin colgarse, cada una en < 60 s (hay informes de cuelgues en ARM64 [INV]). Si falla → se queda la cola del portátil |
| Tareas con clave local (marcas, puerta 2) | Clave de cuenta de servicio y Python | Ninguno: es una decisión (**Q-C4**) | — |

En esta tarea no se instala ni se ejecuta nada (§ 3 del encargo).

## A8. Rutinas

**Qué es.** Una cadena de pasos declarada en `config/rutinas/<id>.yaml`, que ejecuta
`centro-tareas` como una máquina de estados guardada en la base (sobrevive a un reinicio).

```yaml
id: cerveza.publicar-coleccion
nombre: Publicar las fotos de una colección
parametros: [{nombre: coleccion, opciones: [EDU, NACHO TALONA, JORGE, A.NIETO]}]
reconfirmar: true
pasos:
  - proceso: cerveza.importar
    con: {coleccion: "{coleccion}"}
    repetir_hasta: sin_pendientes        # el importador mueve como mucho 17 o 20 por vez
    max_repeticiones: 5
  - proceso: cerveza.identificar-pdt     # rutina de Claude en la nube
  - proceso: cerveza.rama-lote           # necesita Q-C1
  - proceso: cerveza.enriquecer
    repetir_hasta: sin_pendientes        # lote de 10: hipótesis, se lee en H0
    max_repeticiones: 8
  - proceso: cerveza.fotos-web           # llama a 6 al terminar
si_falla: parar                          # y avisar; «Reintentar desde este paso»
```

**Reglas:** cada paso espera el evento de confirmación de su proceso; una rutina **nunca toca un
interruptor** (P10). Si un paso necesita un flujo que está apagado, se para y lo dice («el paso 3
necesita RAMA LOTE encendido»), con el interruptor al lado para que Nieto decida.

## A9. Avisos: la pestaña, los tipos y lo que suena

**Estados de cada aviso:** `nuevo` → `visto` (al abrirlo) → `resuelto`. Un error se resuelve **solo**
cuando la siguiente ejecución del mismo proceso termina bien, y se ve como «resuelto solo a las
14:05». Una revisión solo se resuelve a mano (§ A11). Se puede marcar «resuelto» a mano cualquier
aviso, y queda en el registro.

**Tipos:**

| Tipo | Origen | Suena por defecto |
|---|---|---|
| Error de n8n | Bifurcación en `10.` y en `ERRORES MONEYS`; red de seguridad de § A4 | **Sí** |
| Ejecución de n8n (inicio, fin, sin pendientes, parcial) | Ídem | No (se guarda); `parcial` sí |
| Tarea o skill de Claude terminada / fallida | § A7 | Fallida **sí**; terminada no |
| Próxima ejecución («en 8 h, SINCRONIZACIÓN WEB») | Horarios del registro | No; solo las que Nieto fije |
| Sin señal | § A5 | **Sí** |
| Salud de un motor (n8n, `pdf-endpoint`, web, panel, servidor saturado) | § A12 | **Sí** |
| Acuse y resultado de lo lanzado desde el Centro | § A6, § A7 | No (Nieto está mirando); el fallo sí |
| Revisión pendiente (P16) | § A11 | **Sí**, una vez |
| Transcripción terminada / fallida / atascada | § A14 | Terminada no; fallida y atascada sí |
| Código nuevo en protocolo de errores (Cerveza) | C-CER-PROT | No; agrupado en el recuento de la pestaña |
| Dato a revisar (posible duplicado, grupo sin consolidar) | Guía de ciclos, § A19.7 | No |

**Reglas de relevancia** (C-AV-REGLAS): por defecto en `config/avisos.yaml`; Nieto las cambia desde
Ajustes y sus cambios se guardan en la base, encima de las de por defecto. Cada regla casa por tipo,
proyecto y gravedad, y decide `sonar`, `silencio` (aparece sin sonar) o `solo registro`. Hay
**horas de silencio** (propuesta: 23:00–08:00) en las que solo suena lo grave. Los avisos repetidos
del mismo proceso y tipo en 30 minutos se **agrupan** en uno («3 errores de FOTOS WEB»).

**Push:** Web Push con claves VAPID (en `.env`), una suscripción por aparato, urgencia alta para lo
que suena y caducidad de 24 h. La prueba de que llegan con la pantalla apagada y la app cerrada es
un hito (§ A13).

## A10. Telegram: convivir sin duplicar ni perder

1. **Telegram sigue recibiendo exactamente lo mismo.** Nada se le quita.
2. **Los avisos se bifurcan en origen**, porque leer Telegram no es viable [INV, Telegram]:
   - En `10.`, un nodo HTTP en paralelo al de Telegram, a la salida de `EVENTO - Preparar aviso` y de
     `ERROR - Preparar aviso`. Con eso entran **todos** los avisos de Cerveza.
   - En `ERRORES MONEYS`, un nodo HTTP en paralelo al de Telegram.
   - En el `LANZADOR`, uno tras cada aviso de éxito, para lo que se lance **desde Telegram**. Lo que
     se lanza desde el Centro ya vuelve por el puente.
   - Transcripciones no avisa hoy: se vigila la cola (§ A14).
3. **Silenciar Telegram** es silenciar esos chats en la propia app de Telegram: reversible, y sin
   perder nada, porque todo llega también al Centro. No hace falta tocar ningún flujo para eso.
4. **Sin duplicados en el Centro:** idempotencia por `id_evento` (§ A4). **Sin pérdida:** reintento
   en origen y la lectura de ejecuciones.

Estos cambios son de los proyectos Cerveza y MONEYS: se proponen allí con su copia y su
aprobación (§ A17).

## A11. El motor de la guía de ciclos y las revisiones

### A11.1 Las fases son configuración

`config/ciclos/moneys-mensual.yaml` (ejemplo con las fases I a III; Nieto las definirá):

```yaml
ciclo: moneys-mensual
unidad: mes
fases:
  - id: I-TR
    nombre: Fase I · Trade Republic
    proceso: moneys.fase1
    hecho_si: {detector: n8n.ejecucion_ok, flujo: Nr7Chj5RIUqzwBvV, despues_de: fin_de_mes}
    revisar: ["Gastos de Trade Republic del mes en «Mismamente Yo Mismo»", "<enlace al grupo>"]
    bloquea:
      - {regla: ya_hecha, riesgo: "La fase I crea solo las compras nuevas (desde el 27/11, `Fase I_Procesados`); lo apuntado a mano solo lo avisa"}
  - id: I-REV
    nombre: Fase I · Revolut (llega solo a Splitwise)
    proceso: null                      # no se lanza: se deduce
    hecho_si: {detector: splitwise.hay_gastos, grupo: "REVOLUT - MONEYS"}
  - id: II
    nombre: Fase II · Consolidación
    proceso: moneys.fase2
    requiere: [{fase: I-TR, revisada: true}, {fase: I-REV, revisada: true}]
    hecho_si: {detector: splitwise.hay_consolidados, grupo: "Mismamente Yo Mismo", prefijo: "["}
  - id: III
    nombre: Fase III · Exportación al Sheet
    proceso: moneys.fase3
    requiere: [{fase: II, revisada: true}]
    hecho_si: {detector: sheet.filas_del_mes, hoja: MONEYS, columna: MES, minimo_relativo: 0.9}
    bloquea:
      - {regla: ya_hecha, riesgo: "La fase III no comprueba duplicados en el Sheet"}
reglas:
  - {regla: mes_anterior_cerrado}      # «no empezar diciembre hasta cerrar noviembre» es una regla más
```

**Qué se puede cambiar sin reprogramar:** añadir, quitar o reordenar fases; cambiar requisitos,
bloqueos, riesgos, textos y enlaces; elegir otro detector de los que ya existen. **Lo que sí es
código:** un **tipo de detector** nuevo (p. ej. «hay un CSV en esta carpeta de Drive»). Los
detectores son piezas pequeñas con nombre, y la configuración los combina. Así se demuestra:
añadir la fase IV es un bloque de 6 líneas con `requiere: [{fase: III, revisada: true}]`.

### A11.2 De dónde sale el estado

Por **mes** y por **fase**, en la tabla `ciclo_estado`, con tres columnas que pueden discrepar:
`deducido` (los detectores), `por_aviso` (un evento como «Consolidación de octubre completada») y
`confirmado` (lo que diga Nieto). **Gana lo que diga Nieto; si no ha dicho nada, el aviso más
reciente; si no hay aviso, la deducción.** Cuando discrepan, se ve: «Los datos dicen que no; el
aviso de las 10:12 dijo que sí; tú no lo has confirmado».

Se recalcula cada 30 minutos, al llegar un evento de una fase y al abrir la guía. Los detectores de
Splitwise **solo guardan sí o no y la fecha**, nunca importes ni descripciones (P15).

### A11.3 El bloqueo se comprueba justo antes de lanzar

Al pulsar, el servidor **vuelve a deducir** ese mes y evalúa las reglas. Si algo cambió desde que se
pintó el botón, responde «bloqueado» con el motivo y no lanza. Es la misma comprobación en los dos
momentos; el botón gris es solo una ayuda.

### A11.4 Desbloqueo confirmado (P14)

«Saltar el bloqueo» enseña el `riesgo` de la regla, pide la huella y deja un evento `desbloqueo`
(quién, cuándo, qué regla). Da un permiso de **un solo uso** que caduca en 10 minutos.

### A11.5 Revisiones (P16)

- **Qué abre una:** una ejecución de una fase que termina bien («Revisión fase II · octubre»), una
  que falla («Revisión del fallo de la fase II · octubre»), y la llegada de Revolut, en cuanto la
  deducción la detecta.
- **Qué ve Nieto:** qué hizo la fase (el evento, el enlace a la ejecución) y dónde mirarlo (los
  `revisar` de la configuración).
- **Cómo se cierra:** «Dar por buena» (la fase queda revisada y la siguiente se desbloquea) o
  «Rechazar», con una nota: la fase vuelve a pendiente, la siguiente sigue bloqueada, y la guía dice
  qué hacer («rehacer la fase II de octubre»).
- **Dónde se guarda:** tabla `revisiones` del Centro.
- **En la pestaña de avisos:** como aviso de tipo revisión, que no se resuelve solo.

### A11.6 ¿Sirve para otros proyectos?

Sí: una revisión es «una ejecución que Nieto tiene que mirar». En Cerveza encaja con RAMA LOTE (lo
dado de alta) y con los `pendiente_revision`, que ya se siguen en C-CER-PROT. **No se activa en v1
sin que Nieto lo pida (Q-C5).**

### A11.7 Estudio aparte: la misma comprobación en n8n (P12)

Un primer nodo HTTP en las fases II y III que pregunte al Centro `GET /api/ciclo/permiso?fase=II&mes=10`
y pare si la respuesta es «bloqueado». Cubriría los lanzamientos desde Telegram. **Solo estudiado**:
toca flujos de producción y queda para cuando Nieto lo decida.

### A11.8 Caso de control: octubre, con los datos reales del 20/11/2026

| Fase | Deducción con los datos de hoy [INV § MONEYS octubre] | Estado |
|---|---|---|
| I-TR | **Sin deducir**: ningún detector definido distingue hoy un gasto de la fase I (§ A20.13). El aviso de posible duplicado (≈35 parejas) sale del bloque `vigilar` | Revisada por la regla de arranque (la II se hizo después) |
| I-REV | Hay movimientos de octubre en «REVOLUT - MONEYS» | Hecha (antes del Centro) |
| II | Hay una tanda de gastos `[Grupo] …` de octubre | Hecha (antes del Centro), **sin revisión** |
| III | 1 fila de OCTUBRE en el Sheet frente a ≈110 gastos en el destino: no llega al 90 % | No hecha |

**El arranque necesita una regla** (**Q-M9**): las fases hechas antes de que existiera el Centro no
tienen revisión. Propuesta: en la primera lectura, **la última fase hecha de cada mes abierto abre su
revisión**, y las anteriores se dan por revisadas (si Nieto lanzó la II, es que dio por buena la I).

Con esa regla, la guía dice hoy: **«Octubre: consolidación pendiente de revisión. Próximo paso:
fase III de octubre (se desbloquea al cerrar la revisión)»**, y para noviembre: «Bloqueado hasta
cerrar octubre». Además, dos avisos: el posible duplicado de la fase I (**Q-M3**) y los 20
movimientos de «REVOLUT - MONEYS» sin consolidar (**Q-M4**). **Es lo que pide el caso de
`REQUISITOS_NIETO.md`.** Si sin la regla de arranque saliera «fase I pendiente de revisión», el
diseño fallaría el caso: por eso la regla es parte del diseño, no un parche.

## A12. Salud de los motores (la barra del pie) y estados de pantalla

Cada minuto, desde `centro-tareas`:

| Motor | Sonda | Medido el 20/11 (`comprobar_servidor.sh`, salvo n8n: `curl`) |
|---|---|---|
| n8n | `GET 127.0.0.1:5678/healthz` | 200 |
| Web de la colección | `GET 127.0.0.1:8000/salud` | 200 |
| Panel MONEYS | `GET 127.0.0.1:8010/salud` | 200 |
| Conversor a PDF | `systemctl is-active pdf-endpoint` y conexión a `172.18.0.1:3000` | activo |
| Servidor | carga, memoria, disco; **un proceso > 90 % de CPU durante más de 1 h** | hoy saltaría (el `python3` colgado) |
| Claude en la nube | resultado de la última rutina | — |
| Portátil | último contacto del agente | — |

El pie dice: «n8n en línea · portátil: hace 3 h · última lectura 09:42». Si n8n no responde, la
pantalla de error de la C («Lo de abajo es la última lectura buena, y puede estar vieja») es real:
se pinta con lo último guardado y su hora.

## A13. La app instalable en el móvil

- **Manifiesto** con nombre, iconos, `display: standalone` y `share_target` (§ A14).
- **Service worker:** caparazón de la app sin conexión, recepción de push y apertura del aviso
  tocado.
- **Android + Chrome (P11).** Lo que hay que comprobar al construir, como hitos: (1) que se instala
  desde el menú de Chrome; (2) que un aviso llega con la pantalla apagada y la app cerrada, y que
  suena; (3) que sigue llegando tras 24 h sin abrirla; (4) que «Compartir» desde YouTube y desde X
  la ofrece y llega el link. Si (2) falla, se mira el ahorro de batería de Android para Chrome.
- **Caso de control de (2):** mandar un aviso de prueba con el móvil bloqueado. Si llega solo al
  desbloquear, la urgencia o el ahorro de batería están mal.

## A14. Transcripciones

**Avisos de terminadas y fallidas: el servidor vigila la cola de Notion.** Cada 5 minutos, con una
integración de Notion **solo de lectura** y limitada a la «Cola de tareas» (token en `.env`), el
Centro compara el `Estado` de cada fila con el de la lectura anterior:

- `Hecho` → «Transcripción lista: título → Lecturas pendientes» (no suena).
- `Fallido` o `Rechazado` → aviso que suena, con el motivo.
- `En proceso` más de 6 horas → «atascada» (suena). **Esto solo lo puede ver el servidor**: el
  `worker.py` las cierra únicamente cuando arranca [INV § TRANS], y el portátil suele estar apagado.
- `Pendiente de formato` más de 24 horas → «falta el formato» (no suena).

**Descartado: que avisen los procesos del portátil.** Cubriría `worker.py`, pero no la tarea de
formato (que corre en la nube), y **no puede ver una fila atascada si el portátil está apagado**, que
es justo cuando se atasca. Vigilar la cola cubre las dos etapas y las atascadas con una sola pieza.

**Acceso directo a la cola (C-TRA-COLA):** abre la vista de `Pendiente` en Notion (su URL la da
Nieto, **Q-T2**), con cuántas hay y la más antigua, sacadas de la misma lectura.

**Pestaña de envío (C-TRA-ENVIO):** el formulario de `/entrada/` como pestaña. El navegador envía
al Centro, y **el servidor** reenvía al mismo webhook `/webhook/cola-transcripcion` (así no hay
problema de dominios cruzados y queda en el registro). Responde lo que diga n8n (aceptado o
rechazado). La URL antigua sigue funcionando hasta que Nieto decida (**Q-T3**).

**Desde «Compartir» de Android:** `share_target` en el manifiesto, por POST con
`multipart/form-data`, con `title`, `text`, `url` y archivos de imagen. En Android `url` llega vacío
y el link suele venir en `text` [INV]: el servidor busca el primer enlace en los tres campos. Si llega
un link, abre «Enviar» con él puesto (un toque para mandarlo). Si llega una **foto**, abre «Cambiar la
foto de una pieza» con la foto y solo pide el código (C-CMD-FOTO → 9C).

## A15. «La playa» contra esta arquitectura

Lo que hay que demostrar, paso a paso. **Las duraciones no están medidas**: las da el historial de
ejecuciones de n8n (§ A6.4) en el hito H0, y hasta entonces son estimaciones justificadas.

| Paso | Sistema | Duración (base de la estimación) | Qué ve Nieto | Si falla |
|---|---|---|---|---|
| 1. Importar la colección | Importador común vía puente | Mover 40 archivos en Drive: minutos. **Límite de 17 (EDU) o 20 por ejecución** [INV § 3] → 3 ejecuciones | «Importando EDU: 17 de 40 → 34 → 40» | La rutina se para: «Reintentar desde aquí» |
| 2. Identificar PDT LISTAR | Rutina de Claude en la nube | Visión de 40 fotos: **sin medir** (hito H2) | «Identificando 40 fotos…» | Ídem |
| 3. Dar de alta | RAMA LOTE | **Hoy no se puede lanzar**: solo tiene un Drive Trigger que sondea **cada 60 min** [INV § 1] | — | — |
| 4. Enriquecer | BARRIDO, vía puente | **lote de 10 (hipótesis**, § A20.13) → 4 tandas; cada pieza lleva 2 llamadas a la IA y un PDF: **sin medir** | «Enriqueciendo: 20 de 40» | Las que fallan quedan en `pendiente_revision` y aparecen en C-CER-PROT |
| 5. Subir y sincronizar | FOTOS WEB → SQL | Minutos (dos llamadas a la web por pieza) | «Publicadas 37 de 40» | Ídem |

**Lo que este análisis contradice de lo que se creía:**

1. **«Cinco minutos» no es alcanzable** con los flujos como están. Hay tres frenos en los propios
   flujos: el sondeo de 60 minutos de RAMA LOTE, el lote del enriquecimiento (10, según un diseño antiguo: hipótesis) y el límite de 17
   o 20 del importador. Con los cambios de Cerveza de **Q-C1** y **Q-C2**, la cadena entera depende de
   lo que tarde la IA en 40 piezas: la estimación honesta es **de 30 a 90 minutos**, que se cambia
   por la cifra medida en H0. «Esta tarde» sí es alcanzable; «cinco minutos», no.
2. **Las piezas con identificación dudosa no llegan a la web:** RAMA LOTE las deja en
   `pdt_identificación` y nadie las saca de ahí solas [INV § 1]. El hermano verá las que se
   identificaron bien; las otras aparecen en la pestaña de protocolo.
3. **Puede no hacer falta ningún interruptor.** Si el hito H0 confirma que un flujo publicado (el
   puente) puede ejecutar sub-flujos sin publicar, la rutina funciona con todo apagado. Si no, hace
   falta encender antes los flujos del paso, y la rutina lo pide en vez de hacerlo sola (P10).
4. **Sí puede ser un solo toque:** abrir la app (huella) → «Publicar las fotos de una colección:
   EDU» → confirmar con la huella. La rutina hace el resto y avisa al final.
5. **El enriquecimiento ya gasta la API de pago de Anthropic** (`0.2` llama a `api.anthropic.com` con
   su credencial [INV § 0.2]). No es un camino nuevo del Centro de mando, pero «la playa» lo usa.
   **Q-C6.**

## A16. Dónde vive cada secreto (nunca su valor)

| Secreto | Dónde vive | Quién lo crea |
|---|---|---|
| Hash de la contraseña, clave de sesión, claves VAPID | `/opt/centro/.env` | El servidor, con un script como `poner-contrasena.sh` de MONEYS |
| Llaves de acceso (WebAuthn) | Tabla `llaves` de `/data/centro.db` (solo la parte pública) | El móvil de Nieto |
| Clave de la API de n8n | `.env` propio de `centro-n8n`, con su usuario (§ A20.2) | Nieto, en la interfaz de n8n |
| Token del puente (Centro → n8n) | `.env` del Centro y credencial Header Auth de n8n | El Centro lo genera; Nieto lo pega en la credencial |
| Tokens de emisor de eventos (n8n, rutinas, portátil) | `.env` del Centro (su hash); credencial de n8n / secreto de la rutina / variable de entorno del portátil | Ídem |
| Tokens de las rutinas de Claude | `/etc/centro/rutinas.env` (root, 600), con su URL y el hash de su token de emisor | Se ven una sola vez al crear la rutina en claude.ai: Nieto |
| Clave de la API de Splitwise (consultas) | **Solo** como secreto de la rutina de consultas. La deducción de la guía va por n8n, sin clave en el Centro (§ A20.11, Q-M12 a) | Nieto (**Q-M6**) |
| Lectura de los Sheets (MONEYS y CERVEZAS) | `/opt/centro/credenciales/`, `chmod 600` | **Q-M7**: cuenta de servicio lectora nueva |
| Integración de Notion de solo lectura | `/opt/centro/.env` | Nieto (**Q-T2**) |
| Acceso a las cifras de MONEYS | Lo que decida MONEYS (**Q-M8**) | MONEYS |

Ninguno entra en el repositorio: `.gitignore` con `.env`, `credenciales/`, `*.key`, `*.pem` (ya
está en este repo) y una comprobación con `git check-ignore` en el despliegue.

## A17. Lo que el plan pide a otros proyectos (sin hacerlo él)

Cada punto es trabajo **de ese proyecto**, con su copia y su aprobación. El Centro funciona sin ellos,
pero con menos.

| Proyecto | Cambio | Para qué | Si no se hace |
|---|---|---|---|
| Cerveza | `executeWorkflowTrigger` en 1 RAMA LOTE, 9D y 9B (**Q-C1**) | Lanzarlos desde el Centro y desde la rutina | «La playa» espera el sondeo de 60 min |
| Cerveza | Nodo HTTP de bifurcación en `10.` | Avisos de Cerveza en el Centro | Solo la red de seguridad (sin detalle) |
| Cerveza | `errorWorkflow = 10` en 1, 7 y 11 [INV] | Que sus fallos avisen | Los fallos de 1, 7 y 11 solo se ven por la lectura de ejecuciones |
| MONEYS | Bifurcación en `ERRORES MONEYS` y en el `LANZADOR` | Avisos de MONEYS | Ídem |
| MONEYS | Acceso de máquina a las cifras del panel (**Q-M8**) | C-CAB-MON | Cabecera sin cifras |
| MONEYS | JSON de la fase IV (**Q-M2**) | Inventario completo | Fase IV fuera de v1 |
| Servidor | Dominio de DuckDNS (**Q-A1**); el `python3` colgado (**Q-A5**) | Desplegar | No se despliega |
| Claude | Crear las rutinas en claude.ai y entregar sus tokens | Motor `claude-nube` | Esas tareas van a la cola del portátil |
| Cerveza | Que RAMA LOTE avise a `10.` al terminar, con `procesados` (añadido en la fase 3) | «Último lote» con recuento (C-CAB-CER) y la rutina de la playa con cifras | Solo la fecha, por la lectura de ejecuciones |
| Transcripciones | Reactivar la tarea de formato como rutina (Q-T6) | Que las transcripciones lleguen a `Hecho` | Todo se queda en `Pendiente de formato` |
| Centro (en n8n) | Los dos flujos nuevos del Centro: `CM · PUENTE` y `CM · VIGÍA` (§ A19.6) | Lanzar y vigilar al Centro | — (son del Centro; viven en n8n porque es quien ejecuta) |

## A18. Comprobaciones que van primero (las detalla `03_HOJA_DE_RUTA.md`)

Tres hipótesis deciden piezas de esta arquitectura. Se comprueban **al construir, antes de nada**, y
con flujos de prueba nuevos, nunca ejecutando uno de producción.

| Hito | Qué se comprueba | Qué cambia según el resultado |
|---|---|---|
| H0 · n8n | (a) Si un flujo publicado ejecuta con Execute Workflow un sub-flujo **sin publicar** (con dos flujos de prueba). (b) Qué campos da la API para «versión publicada» frente a «borrador». (c) Duraciones reales de 3, 4, 5 y 6 en el historial de ejecuciones (lectura). (d) Que `activate` y `deactivate` publican y despublican en 2.30.8 | (a) decide si «todos» incluye sub-flujos y si «la playa» necesita interruptores. (b) decide el aviso de borradores (§ A6.2). (c) da los tiempos de § A15 |
| H1 · red | Que el contenedor de n8n llega a `https://central-juvufu.duckdns.org` (salida a la IP pública propia) | **Hecho el 21/11/2026 (M-05): llega** (200 a otro dominio propio). La entrada de eventos va por el dominio público |
| H2 · rutinas | Una rutina de prueba con los conectores de Drive y Notion, disparada por API, que avisa al Centro al terminar: si funciona, cuánto tarda en arrancar y cuántas ejecuciones por día admite el plan | Si no hay conector de Drive en las rutinas, la identificación de PDT LISTAR va a la cola del portátil |

## A19. Piezas añadidas durante las fichas (fase 3)

Los redactores de fichas encontraron huecos en las piezas comunes. Se deciden aquí, una vez, y las
fichas las usan por esta sección.

### A19.1 Acceso: alta de llaves, permiso de un solo uso y «Compartir» (amplía § A2)
- **Alta y recuperación de llaves.** La primera llave se registra solo con la contraseña y desde el
  propio aparato. Ajustes enseña la lista de aparatos con su fecha, y cada uno se puede revocar. Si se
  pierde el móvil: entrar con la contraseña desde otro aparato y revocar.
- **El permiso de reconfirmación va atado a la acción y a sus parámetros** (tabla
  `permisos_reauth`): «encender todos los flujos de Cerveza» no sirve para «apagar todos».
  Un solo uso, 5 minutos.
- **El dominio se fija antes de registrar la primera llave.** Las llaves de acceso y las
  suscripciones de push van atadas al dominio: cambiarlo después obliga a registrar las llaves otra
  vez y reactivar los avisos (Q-A1).
- **«Compartir» llega sin la cookie.** El `POST` de `share_target` viene de fuera de la app y la cookie
  `SameSite=Strict` no viaja con él (hipótesis fuerte; prueba 6 de C-ARM-PWA). Por eso `/compartir`
  **no exige sesión**: guarda lo compartido en un **almacén temporal** (en disco del Centro, 10 minutos,
  se borra al usarse) con un token de un solo uso, y redirige a la app. Si no hay sesión, pasa por
  Acceso y después recupera lo compartido. Lo que se guarda ahí es un link o una foto de Cerveza, nunca
  nada de Splitwise.

### A19.2 Contrato de lectura (amplía § A12)
Toda respuesta de la API que enseña estado lleva `{datos, leido_en, fuente_estado}`, con
`fuente_estado` ∈ `fresco` | `viejo` (más de 3 minutos) | `sin_respuesta`. Las pantallas pintan lo
viejo con su hora, como la pantalla de error de la C.

### A19.3 Caché de la app y P15 (amplía § A13 y § A7.4)
- El service worker guarda la **última lectura de estado** para abrir sin conexión. **Nunca** guarda
  nada de `/api/consultas`.
- El push de una consulta terminada **no lleva el contenido**: solo «tu consulta está lista».
- nginx no escribe en disco el cuerpo de las respuestas de consultas: `client_body_buffer_size`
  suficiente y `proxy_request_buffering off` en esa ruta. Caso de control: el `grep` de § A7.4
  incluye `/var/lib/nginx`.
- El historial de una rutina de Claude en claude.ai **sí** guarda la consulta y su respuesta. Eso no
  está en el servidor (P15 habla del servidor), pero es una copia de datos de Splitwise: **Q-M10**.

### A19.4 Eventos que faltaban (amplía § A4)
- **Evento mínimo de éxito, no solo de fallo.** La lectura de ejecuciones crea también un evento
  `completado` (sin detalle) para los flujos que no avisan al terminar: la fase I de MONEYS y RAMA
  LOTE [INV]. Sin eso nunca llegarían a «Confirmado».
- **Eventos de lo que hace Nieto:** `interruptor`, `lanzamiento`, `desbloqueo`, `revision_cerrada`,
  `resuelto_a_mano`, `consulta` (solo metadatos) y `ajuste` (cambio de reglas de avisos). Y eventos de
  **salud** (`motor_caido`, `motor_vuelve`). Todos van al registro.
- **`ERRORES MONEYS` manda al Centro proceso, estado, hora e id de ejecución, sin el texto del
  error**, que puede llevar datos de Splitwise. Telegram lo sigue recibiendo entero.

### A19.5 Precedencia de estados y el séptimo estado (amplía § A4)
- **«Apagado»** es un estado más (§ A5, punto 4): gris, y su contador se oculta si vale 0.
- Un proceso enseña un solo estado, por este orden: **Apagado > Sin señal > En curso > Error >
  Revisión > Confirmado > Programado**. «Confirmado» dura 24 horas desde el último éxito; después el
  proceso vuelve a «Programado» o a reposo.
- «Revisión» quiere decir «algo que Nieto tiene que mirar»: un `parcial` o una revisión de P16 abierta.

### A19.6 Quién vigila al vigilante
- `centro-tareas` escribe un **latido** cada minuto. `centro-web` lo comprueba: con más de 3 minutos
  sin latido, el pie se pone rojo («el vigilante no responde»). Las dos unidades de systemd con
  `Restart=always`.
- **Vigía externo:** un flujo nuevo de n8n, `CM · VIGÍA`, siempre publicado, consulta `/salud` del
  Centro cada 5 minutos. Si falla dos veces seguidas, avisa por Telegram a un chat **que Nieto no
  silencia** (solo para esto). Así, con Telegram silenciado y el Centro caído, algo sigue sonando.

### A19.7 Guía de ciclos: «cualquiera de» y avisos de datos (amplía § A11.1)
- `hecho_si` acepta una lista `cualquiera_de: [...]`. Por ejemplo, la fase I: ejecución de n8n
  correcta **o** gastos de Trade Republic del mes en el destino, porque n8n puede haber borrado ya las
  ejecuciones antiguas (hipótesis: falta en el inventario cuántos días las guarda).
- Un bloque `vigilar:` por fase, con detectores que no deciden la fase pero avisan:
  `splitwise.posibles_duplicados` (Q-M3) y `splitwise.grupo_sin_consolidar` (Q-M4). Generan un aviso
  de tipo **«dato a revisar»** (§ A9), que no suena.

### A19.8 Reenviar a un formulario de n8n (amplía § A6.1)
`C-CMD-FOTO` manda la foto y el código a 9C, que es un formulario de n8n (`formTrigger`), no una
acción del puente. Dos caminos: (a) el servidor del Centro envía un `POST multipart` a la URL de
producción del formulario, como haría el navegador (**medido el 26/11, M-27: funciona**, llegan el
código y el archivo con los nombres de campo del formulario); (b) una acción
`cerveza.cambiar_foto` en el puente, que recibe el archivo y llama a 9C (necesita que 9C tenga una
entrada invocable, como Q-C1). Se prueba (a) primero.

### A19.9 El protocolo del agente del portátil (amplía § A7.2)
- El servidor **nunca manda un prompt**: manda el id del proceso y sus parámetros. El portátil tiene
  una **lista local** de lo que acepta ejecutar (id → carpeta, prompt, permisos). Una tarea que no está
  en la lista se rechaza. Así, quien entrara en el Centro no podría ejecutar lo que quisiera en el
  portátil.
- Recorrido: `GET /api/portatil/tareas` (reclama una tarea con un plazo de 30 minutos) → latido mientras
  corre → `POST` del resultado. Si vence el plazo sin latido, la tarea vuelve a la cola una vez y luego
  queda en error.
- Una tarea en cola caduca a las 24 horas, y el botón lo dice.

### A19.10 Datos que faltan en el inventario (se leen al construir, en el hito H0)
Recogidos de las fichas: nombres de usuario de los bots (enlaces `tg://`); campos de `entrada.html` y
del webhook de la cola; columnas del Sheet maestro; propiedades de Notion (motivo del fallo, enlace a
«Lecturas pendientes»); qué conserva `EVENTO - Preparar aviso`; `/api/stats` de la web de la colección;
cómo distinguir en Splitwise un gasto creado por la fase I; días de retención de ejecuciones de n8n;
formato de la URL de ejecución en 2.x; campos del formulario de 9C; si 9D conserva el archivo y la URL
de Drive; cómo marca RAMA LOTE un `_listado.txt` ya leído; si la carpeta de trabajo de Cerveza está en
GitHub (y por qué la puerta 1 usa otra carpeta, `Desktop\CLAUDE CODE\CERVEZAS CODE`); qué es hoy el
disparador remoto de la tarea `transcripciones`. Y la duda más seria: **si el webhook de la cola y el
`worker.py` usan la misma base de Notion** (**Q-T4**).

### A19.11 Rutinas: lo que faltaba (amplía § A8)
- **Comprobación previa de toda la rutina** antes de dar el primer paso: que cada proceso tenga entrada
  invocable, qué flujos están apagados y si alguno de sus procesos ya está en curso. Si algo falla, la
  rutina no arranca y dice por qué.
- **Un paso cuyo proceso ya está en curso espera** a que termine (con su `tiempo_max_min`); si esa
  ejecución acaba bien, cuenta como el paso, y si no, la rutina lanza la suya (§ A20.14).
- **El fin de una rutina suena, aunque salga bien**: es lo que Nieto espera en la playa (excepción al
  tipo «acuse» de § A9).
- **Carrera con RAMA LOTE:** si está encendido, su Drive Trigger puede saltar entre «importar» e
  «identificar» y leer un `_listado.txt` viejo. La rutina lo comprueba en la comprobación previa: si
  RAMA LOTE está encendido, avisa y propone apagarlo (lo apaga Nieto, P10), o se resuelve en Cerveza al
  hacer Q-C1 (quitar el sondeo y dejar solo la entrada invocable).

### A19.12 Acción `moneys.csv` del puente (amplía § A6.1)
Sustituye a «mandar el CSV por Telegram»: el Centro recibe el CSV de Trade Republic y el puente lo sube
a la carpeta de Drive de la fase I. El CSV **no se guarda** en el servidor del Centro (P15: es dato
bancario): pasa en memoria y se descarta.

### A19.13 Correcciones a secciones anteriores
- § A6.3: 7, 9A y 9C quedan **fuera** de «todos» (recomendación de Q-N2); **11 entra**, como el
  LANZADOR (es una entrada con disparador propio).
- § A6.1: `moneys.fase4` no entra en el catálogo de v1 hasta Q-M2.
- § A15: «17 de 40» no se puede dar hoy: ningún flujo cuenta las fotos del origen. La rutina enseña el
  paso en el que va y, al terminar cada paso, los `procesados` que mande `10.` si Cerveza hace la
  bifurcación.
- § A14: que `url` llegue vacío en Android y el link venga en `text` lo comprobó Nieto en la
  documentación el 20/11/2026 (encargo, § 4 bis), no el inventario; la prueba real es el hito de
  § A13.
- § A18, H0 añade: (c) también la duración de 1 RAMA LOTE; (e) si el servidor puede enviar un
  formulario de n8n por POST (§ A19.8); (f) si el `errorWorkflow` de las fases de MONEYS salta cuando
  las lanza el puente. Y una consecuencia: lanzadas desde el Centro, Telegram ya no recibe el
  «Recibido» ni el «completada» del LANZADOR (los emite el LANZADOR, no las fases).

## A20. Correcciones tras la validación (fase 4)

Dos validadores independientes revisaron el plan (`05_VALIDACION.md`). Lo que cambia la arquitectura
se decide aquí; manda sobre lo anterior cuando choquen. Cada punto cita su hallazgo.

### A20.1 Un usuario propio y sin privilegios (S-01)
El Centro **no corre como `ubuntu`** (que probablemente tiene `sudo` sin contraseña y acceso a Docker:
hipótesis que se comprueba con `id ubuntu` y `sudo -n true`). Corre con un usuario de sistema
`centro`, sin shell, sin `sudo` y fuera del grupo `docker`, dueño de `/opt/centro/.env`,
`credenciales/` y `/data/centro.db*`. Las unidades llevan `User=centro`, `NoNewPrivileges=yes`,
`ProtectSystem=strict`, `ReadWritePaths=` solo con sus rutas, `PrivateTmp=yes` y `ProtectHome=yes`.
*Caso de control:* `sudo -u centro cat /opt/moneys/servicio/.env` da *Permission denied*.

### A20.2 La clave de n8n vive aparte, detrás de una lista cerrada (S-02)
Es probable que en la edición comunitaria la clave de la API **no tenga ámbitos** y equivalga a ser
administrador de n8n: con ella se crea un flujo con código y se usan todas las credenciales (Splitwise,
Sheets, Gmail…). **Hipótesis: H0-g** (¿ofrece ámbitos la pantalla de crear clave de 2.30.8?).
Decisión: la clave no la lee `centro-web`. La guarda una tercera unidad mínima, `centro-n8n`, con
**su propio usuario**, que escucha en un socket local y solo hace esto: leer los flujos del registro,
publicar o despublicar esos ids (nunca los que tienen candado) y leer ejecuciones sin `includeData`.
Q-N4 lo avisa.

### A20.3 El puerto 5678 se cierra antes de crear la clave y el puente (S-03)
Deja de ser una pregunta suelta (Q-A7) y pasa a ser **requisito previo de H0**. Ojo con la segunda
trampa: Docker publica el puerto por DNAT y `FORWARD`, así que **borrar la regla de `INPUT` no lo
cerraría** (hipótesis fuerte; se ve con `iptables -t nat -S DOCKER`). Opción recomendada: una regla
`DROP` del 5678 en la cadena `DOCKER-USER` para la interfaz pública, con copia de `iptables-save`,
persistencia y la aprobación expresa de Nieto. La otra, publicar el puerto solo en `127.0.0.1`,
recrea el contenedor de n8n (regla dura 1): descartada salvo ventana de mantenimiento. El Centro sigue
entrando por `127.0.0.1:5678`. *Caso de control:* `curl -m 5 http://<IP pública>:5678/healthz` desde
fuera se queda sin respuesta.

### A20.4 El puente solo obedece lanzamientos que el Centro emitió (S-05)
El webhook del puente es público (`juvufu.duckdns.org/webhook/…`, por el `location /` de n8n), y una
lista de IP no sirve: lo que entra por nginx llega al contenedor desde la misma pasarela que el Centro.
Decisión: además del token (32 bytes o más, en credencial de n8n), **el primer nodo del puente pregunta
al Centro** `GET /api/lanzamientos/<id>/verificar` (de un solo uso), por **el mismo camino que la
entrada de eventos** (el dominio público si H1 sale bien; si no, `172.18.0.1:8020`, Q-A2): desde dentro
del contenedor, `127.0.0.1` es el propio contenedor, no el servidor. La ruta lleva el token del puente y
`limit_req` (§ A20.8): el Centro solo
responde «válido» para un lanzamiento que él creó, con la huella y el bloqueo ya comprobados, y para
esa acción y esos parámetros. Sin eso, el puente para. El puente valida además los parámetros contra su
catálogo (mes y año en rango, colección de la lista). *Caso de control:* un `POST` desde fuera con el
token correcto y un `lanzamiento_id` inventado no ejecuta ningún destino.

### A20.5 Eventos: cada token, su emisor y sus procesos (S-06)
Cada token de emisor se ata a la lista de procesos que puede declarar (n8n, solo los de `motor: n8n`;
cada rutina, solo el suyo). La clave única pasa a ser `(emisor, id_evento)`. **Un evento solo mueve la
guía de MONEYS si la lectura de ejecuciones confirma esa ejecución, de ese flujo y con ese estado.**
nginx: cuerpo de 16 KB como máximo y `limit_req` en `/api/eventos`.

### A20.6 Llaves y contraseña (S-07)
Con una llave ya registrada, **registrar otra exige la huella de una que exista**, o un código
mandado al chat del vigía y una espera de 24 horas. Cada entrada con contraseña y cada llave nueva
avisan por push y por el chat del vigía. **El Centro no tiene el token de ese bot** (vive en n8n,
§ A20.12): manda esos avisos con una acción del puente, `centro.aviso_vigia`, que solo acepta textos de
una lista cerrada. Si n8n está caído, el aviso va solo por push y queda en el registro. Tope global: 50 fallos al día bloquean la contraseña hasta
reactivarla por SSH. La contraseña es generada, de 20 caracteres o más.

### A20.7 Qué pide la huella (S-08, F-09)
Regla que el **validador del registro** hace cumplir al arrancar: piden huella (`reconfirmar: true`)
**todo cambio de interruptor**, todo proceso con `escribe:` no vacío (Sheet maestro, Drive, Notion, la
web, Splitwise, el Sheet de MONEYS) y todo lo que gasta API de pago o cuota de Claude. Eso incluye
enriquecer, importar, marcas, 9D, sincronizar y las fases de MONEYS. Si Nieto quiere menos huellas en
Cerveza, lo decide en **Q-A8**, no una ficha.

### A20.8 Límites en las rutas sin sesión (S-09) y el CSV (S-04)
- nginx del Centro: `limit_req` en `/compartir`, `/api/acceso/`, `/api/eventos`, `/api/lanzamientos/` y `/salud`;
  `limit_conn` en `/api/vivo`; `client_max_body_size 10m` en `/compartir`.
- App: imágenes validadas por su contenido; textos de 2 KB como máximo; el almacén de § A19.1 con tope
  de 50 MB o 20 entradas, fuera de carpetas servidas, nombres aleatorios y tokens de 128 bits;
  conexiones SSE con tiempo máximo. «Compartir» admite solo `image/*` y texto.
- **El CSV de Trade Republic entra solo por `POST /api/moneys/csv`**, nunca por «Compartir»:
  `client_max_body_size 2m`, `client_body_buffer_size 2m` y `proxy_request_buffering off` en esa ruta,
  y en Flask `MAX_CONTENT_LENGTH` con lectura a memoria, sin volcar a archivo temporal. El caso de
  control de § A7.4 se amplía a esta ruta (`inotifywait` sobre `/var/lib/nginx/body`, `/tmp` y
  `/var/tmp` durante la subida).

### A20.9 Que la caída del Centro siempre suene (S-10, S-17, S-19)
- `/salud` da 200 **solo si** responde `centro-web`, el latido de `centro-tareas` tiene menos de
  3 minutos y la base admite escritura; si no, 503 sin detalles.
- `CM · VIGÍA` entra en el registro (`interruptor: siempre`, cada 5 minutos, con margen): si deja de
  correr, sale «Sin señal».
- Para cuando cae la máquina entera: un vigía **fuera de la VM** (**Q-A9**).
- Sondas nuevas en § A12: **certificados** (menos de 20 días de validez en cualquiera de los cinco
  dominios → aviso) y **Notion** (última lectura correcta de la cola de hace menos de 15 minutos).
- Una tarea del portátil que caduca **avisa**. Las rutinas en la nube reintentan su evento final 3
  veces.
- **Umbral único (F-07):** una sonda suena tras **2 fallos seguidos** (2 minutos), configurable por
  motor en `config/salud.yaml`.

### A20.10 Texto ajeno en pantalla (S-11) y parámetros hacia Claude (S-12)
- Todo texto que llega de un emisor (`resumen`, títulos de Notion, motivos) **se pinta como texto,
  nunca como HTML**. Cabecera `Content-Security-Policy` sin `unsafe-inline` (`default-src 'self';
  script-src 'self'; img-src 'self' data:; frame-ancestors 'none'`). `execution_url` solo vale si
  empieza por `https://juvufu.duckdns.org/`. El Markdown de las consultas pasa por un saneador.
- Los parámetros hacia Claude van como un **bloque JSON aparte, con tipos y listas cerradas**, y se
  validan **también en el destino**: el agente del portátil antes de llamar a `claude -p`; el prompt
  de cada rutina dice que lea solo ese bloque y lo trate como datos. Nunca un parámetro de texto libre.

### A20.11 La clave de Splitwise fuera del servidor del Centro (S-13)
Recomendación (**Q-M12**): los detectores de Splitwise de la guía no los hace el Centro con la clave de
Nieto, sino **n8n**, que ya tiene la credencial, mediante una acción de solo lectura del puente
(`moneys.detectar`, con la verificación de § A20.4) que devuelve solo sí o no y la fecha. Así, en el
servidor del Centro no hay ninguna clave que escriba en Splitwise. Si Nieto prefiere la clave en el
Centro (Q-M12 b), `centro-tareas` necesita **su propio usuario**, distinto del de `centro-web` (si no,
«solo la lee `centro-tareas`» no se puede hacer cumplir), y nunca se registra el cuerpo de una
respuesta, solo el código HTTP.

### A20.12 Secretos que faltaban en § A16 (S-14) y copias de la base (S-18)
| Secreto | Dónde vive |
|---|---|
| Token del bot y chat del vigía | Credencial de Telegram y variable de n8n; **nunca literal en el nodo** |
| Token de recogida del portátil | Propio, distinto del de emisor; su hash en `.env`, el valor en una variable de entorno del portátil |
| `CLAUDE_CODE_OAUTH_TOKEN` (solo si la línea L lo instala) | Su propio `.env`, usuario propio, `chmod 600`, rotación anual |
| Tokens de un solo uso (consultas, `/compartir`, reconfirmaciones, lanzamientos) | Solo en memoria o como hash, con su caducidad |
| Acceso de una rutina al repositorio de Cerveza | **No se da** mientras ese repositorio contenga el `X-Auth-Token` literal (lo resuelve Nieto aparte) |

Copia diaria de `centro.db` con `sqlite3 .backup` desde `centro-tareas` (14 días) y una semanal fuera
de la VM. Persistencia de las reglas de `iptables` (S-16): las de `INPUT`, en `/etc/iptables/rules.v4`,
sin las cadenas de Docker; la de `DOCKER-USER` (§ A20.3) **no cabe ahí**, porque Docker crea esa cadena
al arrancar: se aplica con una unidad de systemd de una sola ejecución, `After=docker.service`, que
inserta la regla si no está. *Caso de control:* tras un reinicio de prueba (con su ventana),
`iptables -S DOCKER-USER` enseña el `DROP`. Certificado con `certbot certonly --webroot` y copia previa de `/etc/nginx` (S-17).

### A20.13 Lo que se presentaba como hecho y es hipótesis (F-01, F-02, F-13, F-14, F-15)
- El **lote de 10** del BARRIDO sale de un diseño antiguo (`00. BASURA`), no del inventario. Se lee en
  H0 (c).
- «La API **no ejecuta** flujos» y «`activate` **publica**» son de una referencia secundaria: se
  confirman en H0-d leyendo `/api/v1/docs` de la instancia.
- Los nombres de campo del contrato de `10.` (`execution_url`, `duracion_segundos`, `origen`…) salen de
  `CERVEZAS CODE\ARQUITECTURA.md` § 13, no de los nodos; se confirman en H0.
- `/api/stats` de la web de la colección sale de `ARQUITECTURA.md` § 10 de Cerveza; no se ha llamado.
- Que el prompt de la puerta 1 viva en un repositorio de GitHub no consta: va dentro de la rutina.
- La fase I de octubre no la deduce ningún detector definido. Queda «sin deducir» y revisada por la
  regla de arranque; la frase de la guía no cambia (C-MON-GUIA lo demuestra en su caso de control).

### A20.14 Reglas que dos fichas contaban distinto (F-06, F-10, F-16, F-17)
- **Paso de rutina con su proceso ya en curso:** espera a que termine. Si esa ejecución acaba en un
  estado de `confirma.ok`, **cuenta como el paso**; si no, la rutina lanza la suya.
- **Una sola ruta para lanzar:** `POST /api/procesos/<id>/lanzar`, con `{parametros}`. En ella se
  comprueban la huella, la concurrencia y el bloqueo de la guía (§ A11.3).
- **Sub-flujos dentro de «todos»** (H0-a lo exige, M-24): se encienden antes que quien los llama y
  se **apagan después** de las entradas. Lo mismo vale para un flujo de error: tiene que estar
  publicado para poder elegirse como `errorWorkflow` (M-25).
- **RAMA LOTE sale de «todos»** en cuanto tenga su entrada invocable (Q-C1). Hasta entonces, la
  confirmación de «Encender todos» avisa de la carrera con `_listado.txt` (§ A19.11).

### A20.15 Lo que el canal y los avisos no cubren, dicho (F-04, F-05)
- **`actualizar-foto-drive` no usa el canal de consultas:** va por 9C (§ A7.1, Q-C7). El contrato v1
  solo acepta parámetros de texto; un tipo `archivo` queda reservado para una consulta futura que lo
  necesite.
- **Los avisos de Claude solo cubren lo que lanza el Centro** (rutinas y cola del portátil). Lo que
  Nieto lanza a mano desde el chat o desde Claude Code no se ve. Para cubrirlo, cada prompt de tarea
  terminaría con su `POST` de evento (**Q-C9**).

## A21. Ajustes que trajo la interfaz v2 (23/11/2026)

La maqueta v2 (`INTERFAZ_V2.md`, https://claude.ai/artifact/JMzN8AiEhchGRTiBmCZg7Y) encontró tres
cosas al dibujar el plan. Se deciden aquí, pendientes de que Nieto revise la maqueta:

- **«Todos» son 13 flujos, no 16:** con § A19.13 (fuera 7, 9A y 9C; dentro 11), quedan 10 de
  Cerveza, 2 de MONEYS y 1 de Transcripciones. El 16 de § A6.3 era un ejemplo; manda la lista del
  registro.
- **No hay vistas «Preguntar» ni «Ajustes»:** el canal de consultas (C-CON-CANAL) vive en **Mandos**,
  y las reglas de avisos y la gestión del móvil (C-AV-REGLAS, C-ARM-PWA) en **Preferencias**.
- **La rutina de «la playa» enseña la suma de los `procesados` de cada tanda** («34 movidas»), no un
  total del origen, que no existe (§ A19.13).

Además, la maqueta baja la navegación al pie en el móvil (Procesos · Mandos · Avisos · Enviar · Más) y
deja el selector de la C en escritorio. Es una decisión de diseño de la maqueta, no del plan: vale si
Nieto la da por buena al revisarla.

## A22. Huella solo en el Android (decisión de Nieto, 25/11/2026)

Nieto considera Windows Hello una capa de complejidad innecesaria en el ordenador. Queda así, y manda
sobre § A2, § A19.1 y § A20.6:

- **En el ordenador:** no se registra ninguna llave de acceso. Se entra con la contraseña, y las
  acciones de riesgo de § A20.7 se reconfirman **escribiendo otra vez la contraseña**. El permiso sigue
  siendo de un solo uso, atado a la acción y a sus parámetros, y caduca en 5 minutos.
- **En el Android:** sigue la llave de acceso con la huella, para entrar y para reconfirmar.
- **Contrapesos** (la validación avisó, en S-07, de que la contraseña sola daría todas las
  reconfirmaciones): cada reconfirmación con contraseña cuenta en el mismo freno de intentos que la
  entrada y deja un evento en el registro, y tres fallos seguidos cierran la sesión. Se mantienen la
  contraseña generada de 20 caracteres o más, el tope de 50 fallos al día y los avisos de cada entrada
  con contraseña de § A20.6.
- **Riesgo que se acepta:** quien tenga la contraseña puede hacer, desde un ordenador, todo lo que hace
  la huella. La protección es la propia contraseña, sus frenos y sus avisos.

## A23. Lo que cambian las respuestas de Nieto (25/11/2026)

Las 39 respuestas están en `PREGUNTAS.md`, en «Respuestas de Nieto». Esto es lo que mueven en el plan,
y manda sobre lo anterior:

1. **Dominio:** `central-juvufu.duckdns.org` (Q-A1), en vez de `mando-juvufu`.
2. **El 5678 sigue abierto por ahora** (Q-A7 c). § A20.3 queda **en suspenso**: deja de ser requisito
   previo de H0, porque H0 llama a n8n por `127.0.0.1` y no necesita el puerto cerrado. El riesgo se
   acepta: con el puerto abierto, una clave filtrada se podría usar desde internet. **Se vuelve a
   preguntar antes de publicar el puente** (hito 3, mandos de n8n), que es cuando el Centro empieza a usar la clave a
   diario. La orden de cierre sigue verificada (M-21) para cuando Nieto la quiera.
3. **La clave de n8n tiene ámbitos** (Q-N4, superada): la clave que ya existe, creada desde MONEYS, «no
   tiene todos los permisos». Eso indica que esta instancia sí ofrece ámbitos, al contrario de lo que
   suponía § A20.2. Se confirma con `h0.sh lecturas`. **Recomendación: una clave propia del Centro**
   (`centro-de-mando`), no la de MONEYS, para poder revocar una sin romper la otra (regla dura 2). Sus
   ámbitos, los mínimos:
   - **para H0:** listar y leer flujos, publicar y despublicar, listar y leer ejecuciones;
   - **solo para la prueba `ambitos`:** crear y borrar flujos. Con ámbitos, esa prueba ya no hace
     falta, y se puede saltar;
   - **para el Centro, más adelante:** detener ejecuciones (M-19) y leer tablas de datos (M-20), si
     la lista los ofrece.

   **Hecho el 26/11/2026: el Centro tiene su propia clave, «CENTRO DE MANDO»**, con ámbitos *Custom*:
   `workflow:list`, `workflow:read`, `workflow:activate`, `workflow:deactivate`, `execution:list` y
   `execution:read` (M-23). Lo que se creó «ayer» en MONEYS era un **token MCP de instancia**, otra
   cosa distinta de una clave de la API; la idea de compartir clave venía de confundir los dos y queda
   descartada. La clave antigua «PROYECTO CERVEZAS» (todos los ámbitos) caducó el 13/11/2026; Cerveza
   está parado a propósito y no se toca desde aquí.

   El proceso `centro-n8n` y su lista cerrada (§ A20.2) se mantienen igual: los ámbitos son una
   segunda barrera, no sustituyen a la primera.
4. **El Centro empieza el 1 de noviembre de 2026** (nota de Q-M3). La guía de MONEYS no deduce ni
   enseña nada de octubre ni de antes. El caso de octubre de los requisitos se queda como la **forma**
   del caso de control de C-MON-GUIA y C-REV, aplicada al primer mes que vea el Centro: por ejemplo,
   «Noviembre: consolidación pendiente de revisión. Próximo paso: fase III de noviembre». Q-M3 (los
   duplicados de octubre) pasa al proyecto MONEYS.
5. **Fase I:** MONEYS quita el sondeo de Drive, y la fase I se lanzará siempre, con el CSV adjunto
   (nota de Q-M1). C-LAN-MON lanza con el adjunto y no espera a ningún sondeo. Hasta que MONEYS lo
   cambie, el botón enseña el estado real. **Fase IV:** no existe (Q-M2); sale del inventario y de la
   guía.
6. **«Último cierre»** = el último mes con su casilla de la **fila 4 de la hoja PRESUPUESTO** del Sheet
   maestro a `TRUE` (nota de Q-M11). Es lo mismo que usa el panel. Llega por el token de solo lectura de
   `/api/moneys` (Q-M8 a), trabajo de MONEYS; no hace falta una celda nueva. «Sin conciliar» sigue
   fuera de la v1.
7. **Sheets con las cuentas de servicio existentes** (Q-M7 b): no hay cuenta de solo lectura. Riesgo
   aceptado: el Centro tiene permiso de escritura en los Sheets, aunque su código solo lea. El código
   de lectura no usa ninguna llamada de escritura de la API de Sheets, y la clave la lee solo el
   proceso de fondo.
8. **Sin vigía externo** (Q-A9 b): se acepta que, si cae la VM entera con Telegram silenciado, no suene
   nada.
9. **Cerveza:** el límite del importador sube a 50 (Q-C2, trabajo de Cerveza). La clave de la cuenta de
   servicio puede ser secreto de una rutina (Q-C4 a), así que `protocolo-marcas` y la puerta 2 de
   armonización pueden correr en la nube. **Transcripciones:** la tarea de formato pasa a una rutina en
   la nube **diaria** (Q-T6).
10. **Tarea nueva, salud del servidor** (nota de Q-A5): una skill-tarea que compruebe de vez en cuando
    la salud del servidor y de sus procesos (CPU y memoria, procesos colgados como el `python3`,
    servicios, certificados, disco), y que el Centro la tenga como proceso propio, con su aviso. Parte
    de `comprobar_servidor.sh` (reutilizar antes de inventar), es solo de lectura y no reinicia ni
    mata nada por su cuenta (P10). Entra en la hoja de ruta con el hito 2 (avisos), porque su valor es
    que suene.

    **Lo que enseñó el `python3` colgado (M-22, 26/11/2026)**, y es el primer caso de control de la
    skill:
    - **Qué era:** un diagnóstico que lanzó un agente el 14/10 para consultar `coleccion.db` en solo
      lectura (piezas sin foto del lote `CP-00513`…`CP-00562`). En vez de usar la ruta conocida,
      buscó la base con `glob("/**/coleccion.db", recursive=True)` desde la raíz. Lo más probable
      (hipótesis, no reproducida) es que se metiera en `/proc`, cuyos enlaces vuelven a la raíz, y no
      terminara nunca. Estuvo 42 días al 99,8 % de una CPU y llegó a 4,4 GB, sin hacer daño a los datos.
    - **Cómo lo detecta la skill:** un proceso que **no pertenece a ningún servicio** de systemd ni a
      Docker, con **más de 6 horas** de vida y más del 80 % de una CPU de media, o con más de 1 GB de
      memoria, es «posible proceso colgado». El aviso lleva el pid, el usuario, la antigüedad, la CPU,
      la memoria y la orden completa del proceso y de su padre, que es lo que permitió saber qué era.
      Además vigila la memoria disponible (aviso por debajo de 2 GB) y la carga sostenida.
    - **Qué hace:** solo avisar. Parar un proceso lo decide Nieto (P10), con la ficha del `ps`
      guardada antes, como se hizo el 26/11.
    - **Regla para los agentes en el servidor** (se añade al `LEEME.md` del servidor, como trabajo
      de ese proyecto): toda orden de diagnóstico lleva `timeout` (por ejemplo `timeout 300 python3
      …`), y una base se abre por su ruta conocida, nunca buscándola por todo el disco.
11. **La fase IV de MONEYS se queda fuera** (Nieto, 26/11/2026). Existe y está publicada
    («4. MONEYS - FASE IV_Report», con cambios guardados sin publicar), pero el Centro no la muestra,
    no la lanza y la guía no la deduce. Añadirla después sigue siendo el bloque de 6 líneas de § A11.
12. **Resultados de H0 (26/11/2026, M-23 a M-30):** la API distingue la versión guardada
    (`versionId`) de la publicada (`activeVersionId`), así que el Centro puede avisar de «cambios sin
    publicar» y debe encender pasando el `versionId` publicado (R-04); n8n **exige publicar los
    sub-flujos y el flujo de error antes** que quien los usa; el `errorWorkflow` de un sub-flujo
    **salta** cuando falla dentro de una llamada; el POST al formulario funciona (§ A19.8 a). Sin medir:
    las duraciones (H0-c), porque no hay ejecuciones recientes; se miden en la primera semana de uso.

## A24. MONEYS, cerrado como proyecto (traslado del 01/12/2026)

Fuente: la página de Notion «MONEYS- RESUMEN PARA CENTRO DE MANDO» (Agenda de Proyectos), verificada
por MONEYS al cerrar el 01/12/2026. Manda sobre el inventario del 20/11 en lo que toca a MONEYS; lo que
no se ha comprobado aquí contra n8n se marca como hipótesis. **El Centro no cambia nada de MONEYS:** lo
que necesite se pide como tarea de MONEYS (su `PLAN_MONEYS.md` manda).

1. **El LANZADOR es ahora el Lanzador v2** (`6t8kjfoPJ44p9Fmh`, trigger de Telegram). Fases con los
   mismos ids: I `Nr7Chj5RIUqzwBvV` (archivo + periodo), II `A99pEc08Gdw2Hw0h`, III `MbU7OlFoNgqi6uIH`
   (`targetMonth`, `targetYear`), y una nueva, **ACTUALIZAR** `5iTlYzYHWyadO7Z1` (II y después III).
   `ERRORES MONEYS` `x0jrrlNRP4iHbLYh` es el error workflow de todas. Órdenes: el CSV (fase I),
   `/actualiza [mes]`, `/consolida [mes]`, `/exporta [mes]`, `/estado`, `/ayuda`. La fase IV ya no
   está entre ellas (§ A23.11). Se corrige § A6, § A11 y la ficha C-LAN-MON al construir.
2. **El Lanzador v2 tiene reglas que el Centro no puede saltarse:** una tabla `Lanzador_Ordenes`
   (`33Tjh5iAD8UkLblu`) con una fila por orden, donde **una orden en curso de menos de 30 minutos
   bloquea las demás**, y la constante `ULTIMO_CERRADO` (hoy 2026/11), con la que **rechaza los meses
   cerrados**. Si el puente llamara a las fases directamente, se saltaría las dos. Por la regla 7 («un
   botón llama a la misma entrada que Telegram»), **el Centro lanza MONEYS a través del Lanzador v2**.
   Para eso el Lanzador necesita una segunda entrada invocable (`executeWorkflowTrigger`) que reciba lo
   mismo que una orden de Telegram (`orden`, `mes`, `archivo` si es la fase I), y que conteste por el
   mismo camino. **Es una tarea de MONEYS** (se pide, no se construye desde aquí; P4 y regla 2), y
   bloquea el hito de lanzar MONEYS, no los anteriores. Hasta entonces, MONEYS se vigila y no se lanza.
3. **La fase I se lanza con el CSV, ya no con «dejarlo en Drive y esperar el sondeo»:** el Lanzador v2
   pasa el archivo y el periodo a la fase I. C-LAN-MON F1 pasa a ser «subir el CSV en el Centro → la
   entrada del punto 2 con `archivo`». La fase I avisa en su resumen de **posibles duplicados** (mismo
   importe ±1 día) sin saltarse nada: la «Revisión fase I» los enseña, y el aviso de C-MON-GUIA sobre
   duplicados de Trade Republic sale de ahí, sin deducirlo el Centro.
4. **El contrato de cada fase es `{estado, procesados, resumen}`**, con `estado` ∈ `completado`,
   `sin_pendientes` o `parcial`, y cualquier otra cosa, o nada, es fallo. Coincide con los estados de
   § A4, y es el semáforo de MONEYS. Recordatorio (P15): `resumen` puede llevar conceptos de
   Splitwise, y no se guarda en el servidor; el Centro guarda `estado` y `procesados`.
5. **Meses cerrados: dos marcas que pone Nieto a mano en cada cierre**, la casilla de la fila 4 de
   PRESUPUESTO y `ULTIMO_CERRADO`. Desde el 01/12/2026, **PRESUPUESTO tiene un bloque por año**:
   2026 en D…S, 2027 en T…AI, así que § A23.6 lee la casilla del bloque de su año (diciembre de 2026
   es O4). Hoy, el último cerrado es noviembre de 2026. Si las dos marcas no coinciden, el Centro lo
   avisa como «cierre a medias», y no decide cuál vale. La guía (C-MON-GUIA) no ofrece nunca un mes
   cerrado.
6. **Palanca de moneda:** un gasto en otra moneda distinta de EUR no se copia (II) ni se exporta
   (III), y el resumen lo dice («N en otra moneda, fuera»). La «Revisión fase II/III» lo enseña como
   pendiente de Nieto, no como error.
7. **Salud del panel de MONEYS:** `GET https://moneys-juvufu.duckdns.org/salud` responde
   `{"ok":true}` sin sesión; es lo que vigila el Centro. `/api/moneys` pide sesión y el Centro no lo
   usa. **Aviso para enero de 2027:** con la primera fila de 2027, el panel no cuadra hasta la Fase E
   de MONEYS (E3), y `/api/moneys` da 503. Si el Centro lo llega a ver, lo explica como «esperado
   hasta la Fase E», no como una caída.
8. **Estado de los procesos:** el panel no tiene un endpoint de estado. Vive en Telegram y en las
   tablas de n8n (`Lanzador_Ordenes`, `Fase I/II/III_Procesados`). El Centro puede leerlas por la API
   de tablas de datos (M-20), en solo lectura. **Hipótesis:** la clave «CENTRO DE MANDO» no tiene
   todavía el ámbito de tablas de datos; se añade solo el de lectura cuando se construya esa pieza, y
   se mide.
9. **Reglas de MONEYS que el Centro hereda** (además de las del CLAUDE.md): ninguna ejecución de n8n
   sin una orden de Nieto en cada caso (un botón con su confirmación cuenta como orden; ninguna rutina
   lanza MONEYS sola, P10); el Sheet es de solo lectura; el grupo MYM de Splitwise solo se escribe
   con una orden expresa; ningún mes cerrado se lanza nunca; ningún secreto de MONEYS sale de donde
   está.
10. **Lo que deja MONEYS al Centro:** MONEYS descartó tener su propia skill para lanzar órdenes (su
    punto 5.2), porque «lanzar órdenes es trabajo del centro de mando». No hay tareas programadas en
    MONEYS: todo se lanza a mano. Lo único que le queda abierto es la Fase E (años consecutivos), para
    enero de 2027.


## A25. Alcance ampliado: los dos recorridos de MONEYS y el camino a los mandos (02/12/2026)

Lo pidió Nieto el 02/12/2026: **igual que «la playa» en Cerveza, quiere dos recorridos de un toque para
MONEYS**. El hito 3 se parte en dos (3a interruptores, 3b lanzar), para poder ver funcionar los
interruptores sin esperar al puente.

1. **Los dos recorridos.**
   - **«Actualizar el mes»**: la orden `/actualiza [mes]` del Lanzador v2, que ejecuta ACTUALIZAR
     (`5iTlYzYHWyadO7Z1`: fase II y después fase III).
   - **«Subir el CSV de Trade Republic»**: la fase I, con el archivo y el periodo.

   Los dos van en la pestaña MONEYS, arriba del todo, como la rutina de la playa en Cerveza → Mandos.
   Las fases II y III sueltas siguen en el plan (C-LAN-MON), pero detrás de estos dos.
2. **Entran por el Lanzador v2, nunca directos** (§ A24.2): con el mismo bloqueo de 30 minutos, el mismo
   `ULTIMO_CERRADO` y los mismos mensajes en Telegram. Los dos dependen de **la entrada invocable del
   Lanzador**, que es tarea de MONEYS.

   **Contrato que se le pide**:
   - entrada: `{orden: "actualiza" | "csv", mes, anio, lanzamiento_id, archivo}`, con el archivo en
     binario y solo para `csv`;
   - salida: el contrato de las fases, `{estado, procesados, resumen}` (§ A24.4);
   - un rechazo del Lanzador (mes cerrado, orden en curso) sale como `estado: "rechazado"` y su motivo,
     y no se lanza nada.
3. **«Actualizar el mes», toque a toque.**
   - **El mes.** El Centro propone el primer mes abierto (el siguiente a `ULTIMO_CERRADO` y a la
     casilla de PRESUPUESTO, § A24.5), y Nieto solo puede cambiarlo por otro mes abierto.
   - **La huella** (en el ordenador, la contraseña).
   - **Los pasos se ven**: Lanzador → fase II → fase III → «Listo: N consolidados · M exportados».
   - **Qué se guarda.** Las cifras son los `procesados` de cada fase. El `resumen` se enseña al llegar
     y **no se guarda** en el servidor (P15).
   - **Hipótesis:** las ejecuciones de II y III aparecen por separado en la lectura de ejecuciones, con
     su id. Si no, la pantalla enseña un solo paso, «Actualizando».
4. **«Subir el CSV», toque a toque.**
   - **El archivo.** Se elige con el selector de archivos, no con «Compartir» (§ A20.8). Solo se
     acepta `.csv`, de 2 MB como máximo. **Hipótesis:** hay que medir un CSV real.
   - **El periodo** lo declara Nieto, con el mes abierto propuesto. Después, la huella.
   - **El CSV no toca el disco del servidor.** El Centro se lo pasa al puente en la misma petición,
     sin escribirlo en disco, en la base ni en los logs. Es la regla de C-LAN-MON, con dos detalles que
     hay que construir:
     - Flask guarda en un temporal de disco las subidas de más de 500 KB: hace falta un
       `stream_factory` en memoria.
     - nginx escribe en disco los cuerpos que no caben en su búfer: hace falta un
       `client_body_buffer_size` de 2 MB en el bloque del Centro.
   - **Al terminar** se enseñan los posibles duplicados que da el resumen (§ A24.3), sin guardarlos.
5. **Revisiones (P16).** ACTUALIZAR encadena II y III en una sola orden, y P16 pide cerrar la revisión
   de una fase antes de la siguiente. **Q-M13, contestada el 09/12/2026 con la recomendación (a):**
   una sola «Revisión actualizar · mes», que hay que cerrar antes del siguiente ACTUALIZAR o de la fase
   I del mes siguiente.
6. **Caso de control** (sin tocar datos): pedir ACTUALIZAR de **noviembre de 2026**, que ya está
   cerrado. El Lanzador tiene que rechazarlo, el Centro tiene que decir «mes cerrado», y no puede
   aparecer ninguna ejecución de la fase II. **Desde el 10/12/2026 el control es octubre**: Nieto ha
   reabierto noviembre (§ A26.9).
7. **Qué falta para encender y apagar (hito 3a).** El código ya está hecho y probado (C-SW-FLUJO,
   C-SW-TODOS, con reconfirmación), y la clave ya publica y despublica (M-23).
   - Falta un modo intermedio en lugar de `CENTRO_SOLO_LECTURA=1`, que deje pasar los interruptores y
     siga rechazando lanzar y enviar.
   - Falta que `CM · PRUEBA` tenga interruptor, para que sea el primer flujo que se enciende y se
     apaga (regla 6).
   - Falta desplegarlo, con la aprobación de Nieto.
   - Después, la llave en el Android, para la huella.
8. **Qué falta para lanzar (hito 3b).**
   - **`CM · PUENTE`** (§ A6.1). Claude da el JSON y Nieto lo importa. Lleva una credencial de Header
     Auth, que crea Nieto, y su token, que va en `/etc/centro`.
   - **Antes de publicar el puente, la pregunta del 5678** (§ A23.2).
   - **Las entradas invocables**: la del Lanzador v2 (MONEYS, punto 2) y Q-C1 de Cerveza (RAMA LOTE,
     9D, 9B: la playa).
   - **Comprobar** que `6. SQL` tiene un `executeWorkflowTrigger`, como suponía el catálogo de § A6.1.

## A26. La guía de MONEYS y Protocolo, tal como se han construido (10/12/2026)

Manda sobre § A11 y sobre las fichas C-MON-GUIA, C-MON-BLOQ-DESBLOQ y C-CER-PROT donde difieran.

1. **El ciclo tiene dos fases, no cuatro** (`config/ciclos/moneys-mensual.yaml`): el **CSV** (fase I) y
   **ACTUALIZAR** (II y después III), porque así se lanza (§ A25, Q-M13 a). Las fases II y III sueltas no se
   lanzan desde el Centro.
2. **El CSV lleva su mes.** El fichero no dice de qué mes es: lo elige Nieto entre los meses abiertos, y solo
   lo sabe el Centro (`ciclo_lanzamientos`; no viaja al puente). Sin mes, el Centro no lo sube.
3. **La fase I también abre revisión** («Revisión fase I · mes»), como pide P16. Q-M13 solo hablaba de
   ACTUALIZAR. Mientras haya una abierta, ni CSV ni ACTUALIZAR.
4. **Los bloqueos:** revisión abierta, mes ya importado y mes anterior sin terminar. Se evalúan en
   `crear_lanzamiento`, da igual la pantalla. Todos se saltan con su riesgo, la huella, un solo uso y 10
   minutos (P14). Si el puente no acepta la orden, el permiso no se gasta.
5. **No bloquea** ACTUALIZAR sin CSV: con el mes en marcha se usa así por Telegram. Al acabar el mes, o si
   entra un CSV después, la guía pide repetirlo.
6. **Cerrar un mes** se apunta en la guía, en orden, y solo con todo revisado. Las dos marcas de MONEYS
   (PRESUPUESTO y `ULTIMO_CERRADO`) las sigue poniendo Nieto. Los meses cerrados antes de la guía los rechaza
   el Lanzador, para que siga valiendo el caso de control de § A25.6; los cerrados en la guía, el Centro.
7. **Lo que no hace:** mirar Splitwise ni el Sheet (fuera del alcance, § A27). Lo lanzado por
   Telegram se enseña sin mes, y Nieto dice «Está hecha». La pantalla lo avisa.
8. **Protocolo** lee seis columnas del Sheet de Cerveza cada 10 minutos, con la cuenta de servicio que ya
   existía (Q-M7 b). La clave solo la recibe `centro-tareas` (systemd `LoadCredential`), y el permiso que se
   pide a Google es de solo lectura.
9. **Noviembre de 2026, reabierto por Nieto (10/12/2026)**: había gastos sin registrar. `ULTIMO_CERRADO` baja a
   2026/10 en el Lanzador v2 (versión `3ae11cae`; la copia anterior, en `n8n/copias/2026-12-10/`) y
   `ultimo_cerrado`, en la guía. Las fases II y III descartan por `expense_id` lo ya pasado. Mientras esté
   abierto, `/actualiza` sin mes hace noviembre y diciembre. Al volver a cerrarlo: la casilla de PRESUPUESTO,
   `ULTIMO_CERRADO` otra vez a 11 y «Cerrar el mes» en la guía.
   **Vuelto a cerrar el mismo día**, después de un ACTUALIZAR de noviembre (ejec. 3661: 5 gastos copiados y 6
   filas): casilla N4 marcada por Nieto y `ULTIMO_CERRADO` en 2026/11 (versión `3661f16a`, igual a la de antes
   de reabrir). Probado: noviembre se rechaza (3757) y diciembre se acepta. Falta «Cerrar el mes» en la guía,
   que lo pulsa Nieto; `ultimo_cerrado` del archivo se queda en octubre, porque la guía suma lo que se cierra
   en ella.

## A27. Cambios de alcance y de orden (Nieto, 10/12/2026)

1. **La guía de MONEYS no mira Splitwise ni el Sheet.** Sale del alcance: no se construye `moneys.detectar`
   ni ningún detector. La guía sabe lo que se lanza desde el Centro y lo que diga Nieto («Está hecha»).
   Quedan sin efecto las deducciones de § A11, § A20.11 y Q-M12.
2. **«La playa» es un nombre entre Nieto y Claude**: vale en el chat y en los documentos, nunca en el
   producto (pantallas, avisos, Telegram), donde es «Publicar las fotos de una colección». Se prueba de
   verdad antes de la nueva interfaz.
3. **Los avisos en el móvil y «Compartir» son un solo trabajo**, y van al final. Transcripciones también:
   Nieto repasa antes ese proyecto.
4. **Nueva interfaz**: un tramo propio, entre lo que queda ahora y todo lo del final. Mientras tanto no se
   añaden pantallas a la actual.

5. **RAMA LOTE ya no sondea Drive**: corre cada día a las **08:00**, entre el importador (06:00) y el
   enriquecimiento (13:00), y cuando lo lanza el Centro. Sin fotos ni `_listado.txt` termina sin hacer nada;
   con fotos y sin listado, falla y avisa. La hora deja sitio a la identificación (hasta 90 min).
6. **La identificación corre a las 06:30** y la lanza el Centro (`app/centro/programador.py`), no claude.ai:
   así lleva su `lanzamiento_id`, se vigila y se enciende o apaga desde Mandos. El interruptor nace apagado y
   solo lo cambia Nieto (P10); apagado, se puede lanzar a mano. Solo vale para la rutina que lo declara
   (`claude.horario_centro`): Transcripciones no. Si la rutina no avisa en 90 min, «Sin señal».
7. **RAMA LOTE completa** (`config/rutinas/cerveza.rama-lote-completa.yaml`): identificar → alta → enriquecer
   → web, con las fotos que ya están en PDT LISTAR. No corre a la vez que publicar una colección: comparten
   pasos y cada una daría por suyos los de la otra.
8. **Mover este proyecto a la nueva versión de Claude para proyectos**: un tramo propio, entre la nueva
   interfaz y lo del final. Afecta a cómo se trabaja, no a la aplicación ni al servidor.

El orden completo, en `03_HOJA_DE_RUTA.md`, «Orden vigente».

## A28. MONEYS con tres fases y tres revisiones (11/12/2026)

Nieto lo aprobó al ver la interfaz nueva (`INTERFAZ_V3.md` § 6, C-1; P-1 y P-2). Manda sobre § A25.5, § A26.1 y
§ A26.3: Q-M13 pasa de (a) a (b), más las dos fases sueltas.

1. **El ciclo son tres fases**, cada una con su revisión: CSV (I), **Consolidar** (II) y **Exportar** (III). La ruta
   tiene siete pasos, contando el cierre.
2. **ACTUALIZAR sigue siendo una orden** que hace la II y la III seguidas. Va en `juntas`
   (`config/ciclos/moneys-mensual.yaml`): su final cuenta para las dos fases y abre **las dos revisiones a la vez**.
3. **Consolidar y Exportar, sueltos**: acciones `moneys.consolida` y `moneys.exporta` del puente → entrada «Orden del
   Centro» del Lanzador v2 → las mismas órdenes que `/consolida` y `/exporta` por Telegram, con sus comprobaciones.
4. **Bloqueos.** Cualquier revisión abierta bloquea todo el ciclo (P16). Regla nueva, `falta_antes`: exportar pide
   tener el mes consolidado; se salta como las demás. Las fases van de una en una: con otra en marcha, no se lanza.
5. **Qué obliga a repetir**: un CSV posterior, consolidar; consolidar otra vez, o rechazar su revisión, exportar.
6. **Lo que corre dentro de ACTUALIZAR.** n8n apunta la II y la III también como ejecuciones propias (medido: 3662,
   3663 y 3664). `n8n.dentro_de` lo declara y `revisiones.padre_de` lo reconoce por las horas: si salió bien no abre
   otra revisión ni sale otra vez en Hoy; si falló, ACTUALIZAR solo dice «parcial», así que su revisión pasa a ser
   «Revisión del fallo de la fase II · mes». Esto último tarda los dos minutos de la red de seguridad.
7. **La base**: `revisiones` admite ahora dos por evento (único por evento y proceso). Se rehace sola al arrancar,
   con todas sus filas. Las de antes, de ACTUALIZAR entero, siguen valiendo para sus dos fases.

## A29. El protocolo manda sobre el interruptor (Nieto, 11/12/2026)

«Si necesitan algo que está apagado para ejecutarse, que lo encienda. Sin excepciones.» Al acabar, «volver a
apagarlo». Es P17, la única excepción a P10. Manda sobre § A8, § A19.11, C-RUT y C-RUT-PLAYA donde decían que la
rutina se para y pide encender.

1. **A quién alcanza**: a los protocolos de `config/rutinas/`. Lanzar un flujo suelto apagado sigue pidiendo
   encenderlo, y la identificación apagada ya se podía lanzar.
2. **Cuándo enciende**: justo antes de lanzar cada paso (y cada tanda), el flujo del paso y los que él llama
   (`necesita`). Leído en n8n el 11/12: RAMA LOTE llama a 0.1; el barrido, a 0.2 y 0.3; Fotos web, a 6. SQL; y los
   cuatro, al 10.
3. **Sin excepciones** incluye un flujo con cambios sin publicar (se publica lo guardado en n8n) y uno con candado.
   La comprobación previa lo dice antes de la confirmación; ya no bloquea.
4. **Cuándo lo apaga**: en cuanto no lo necesita ningún paso que quede ni nada que siga corriendo. También si el
   protocolo se para o se cancela; al reintentar, lo vuelve a encender. Lo de candado se queda encendido.
5. **Memoria**: `rutinas_encendidos`, escrita antes de encender, para que un reinicio no deje nada olvidado. Si n8n
   no deja apagarlo, se reintenta en cada vuelta, y a la quinta sale un aviso.
6. **Si Nieto toca ese interruptor a mitad** desde el Centro, se queda como él lo deje. Si lo apaga y otro paso lo
   necesita, el protocolo lo vuelve a encender.
7. `centro-n8n` solo enciende algo con candado si la orden dice `protocolo`; apagarlo, nunca. Lo ajeno al registro,
   tampoco.
