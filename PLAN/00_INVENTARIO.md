# 00 · Inventario (fase 0) — Centro de mando de Nieto

Fecha: 20/11/2026. Solo lectura; ningún sistema modificado. Sin secretos: donde un nodo lleva un valor literal sensible se indica nodo y tipo, nunca el valor.

## Fuentes leídas

| Clave | Fuente |
|---|---|
| CERV | `C:\Users\aleja\Claude\Projects\CENTRO DE MANDO\JSON N8N CERVEZAS (COPIA 20 nov )\*.json` (22 archivos, 19 ids distintos) |
| MON | `...\CENTRO DE MANDO\JSON N8N MONEYS\*.json` (5 archivos) |
| TRANS | `C:\Users\aleja\Desktop\CLAUDE CODE\` (`cola-transcripcion-entrada.json`, `Cola Transcripción - Entrada (Webhook a Notion).json`, `workflow_v2.json`, `COWORK_TAREA*.md`, `CLAUDE.md`, `README.md`, `worker.py`, `run_worker.bat`, `worker_log.txt`) + Programador de tareas de Windows (solo lectura) |
| SCHED-CC | `C:\Users\aleja\.claude\scheduled-tasks\*\SKILL.md` + `list_scheduled_tasks` + `...\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\claude-code-sessions\...\scheduled-tasks.json` |
| SCHED-CW | `...\Claude-Data\...\local-agent-mode-sessions\...\scheduled-tasks.json` y `C:\Users\aleja\Claude\Scheduled\*\SKILL.md` (tareas de Cowork) |
| SKILLS | `C:\Users\aleja\.claude\skills\*\SKILL.md` y plugin de la app `...\Claude-Data\...\skills-plugin\...\skills\` |
| PROMPT-LOTE | `C:\Users\aleja\Claude\Projects\CERVEZA\CERVEZAS CODE\5. PROMPTS\tarea_listado_pdt_lote.md` y `CLAUDE.md` de esa carpeta |

No abiertos: `.credentials.json`, `token n8n.txt`, carpeta `clave\`, `00. BASURA\`, `_to_delete\`.

## Hallazgos transversales

- Campos raíz de TODOS los JSON de n8n (CERV y MON): `name, nodes, pinData, connections, active, settings, versionId, meta, nodeGroups, id, tags`. **No existen** `activeVersionId`, `isArchived` ni `publishedVersionId`. `meta` solo trae `instanceId` (misma instancia en todos) y a veces `templateCredsSetupCompleted`. `settings` trae `executionOrder, binaryMode, availableInMCP, timeSavedMode, errorWorkflow, callerPolicy` (según workflow). Por tanto, en estas exportaciones el estado es solo `active` (true/false); no hay un campo «publicado» separado. Los stickies de 11 y 10 hablan de «publicar/activar» en lenguaje de la UI.
- `pinData`: vacío (`{}`) en los 5 de MON y en 11. (No he comprobado el resto.)
- Instancia n8n: `https://juvufu.duckdns.org` (base citada en código de 10 `EVENTO/ERROR - Preparar aviso`). Servicios internos por la pasarela docker `172.18.0.1` (puertos 3000 y 8000).
- **IDs duplicados entre exportaciones** (mismo workflow, varias versiones):
  - `PJadTpyKiLcqeeNa` = 3 archivos `3. A - RAMA IMPORTACIÓN COLECCIÓN PADRE...` (`...- CRISTALERÍA.json` con `active:false`; `...PADRE.-CARPETAS json.json` y `...PADRE.json`, ambos `active:true`, versionId distintos).
  - `OzAw7HA2ytBfOq2d` = `3. B - IMPORTACIÓN COLECCIÓN EDU.json` (solo EDU) y `3. IMPORTADOR DE COLECCIONES.json` (4 colecciones, con errorWorkflow y avisos). El importador es claramente la versión más nueva; cuál está viva en la instancia: no comprobable desde archivos. 11 llama a `OzAw7HA2ytBfOq2d`.
  - `0.4 Núcleo Procesar Correo.json` tiene `name` «04. Núcleo Procesar Correo» (el nombre interno no coincide con el archivo). `0.1` y `3.A` se citan en nodos con nombres antiguos (`Cerveza - Núcleo Asignar Código`).
- **Secretos literales** (solo nodo y tipo):
  - CERV `0.3 Núcleo Generar Ficha` → nodo `HTTP Request - Convertir Ficha a PDF`: cabecera `X-Auth-Token` con token literal.
  - Chat ID de Telegram de Nieto literal en código/condiciones: CERV `11` nodo `ACCESO - Validar Remitente y Preparar Orden`; `10` nodos `EVENTO - Preparar aviso` y `ERROR - Preparar aviso`; `5. FOTOS WEB` nodo `Code - Validar orden y remitente`; `7` nodo `02. Code - Preparar entrada y comprobar acceso`; MON `0` nodos `If`, `No encontrado.`, `Consolidación Exitosa`, `Exportación Exitosa`, `Reporte Exitoso.`, `Importación Exitosa`; MON `ERRORES MONEYS` nodo `Send a text message`. (Es el mismo chat privado en todos.)
  - IDs de Splitwise (grupo destino y 2 usuarios) literales en MON `1` nodo `HTTP Request`, MON `2` nodos `HTTP Request2` y `Code in JavaScript2`/`Filtrar_Grupos` (lista de 7 ids de grupo), MON `3` nodos `Gastos_Validados` y `Code in JavaScript`. No son tokens; sí datos personales.
  - Todo lo demás va por credenciales de n8n (no literal): `Google Service - Cervezas`, `Google Drive account`, `TELEGRAM CERVEZAS`, `Telegram - Cerveza Consultas`, `NOTION CERVEZAS`, `Anthropic account`, `Gmail Cervezas Nieto`, `X-Sync-Token — Coleccion Web` / `WEB COLECCION SYNC TOKEN` (cabecera), `Google Service - Moneys`, `TELEGRAM MONEYS`, `Bearer Auth account` (Splitwise).
- **Mapa de errorWorkflow** (settings.errorWorkflow):
  - → `RieCcY6Pwvxn4OCk` (10. CONTROL Y NOTIFICACIONES CERVEZA): 0.4, 2, 3 (IMPORTADOR), 4, 5, 6, 8, 9B, 9A, 9C, 9D.
  - → `x0jrrlNRP4iHbLYh` (ERRORES MONEYS): 0. LANZADOR, 1. FASE I, 2. FASE II, 3. FASE III.
  - Sin errorWorkflow: 0.1, 0.2, 0.3 (sub-workflows; el error sube al llamante), **1. RAMA LOTE, 3.A (los 3), 3.B EDU (versión antigua), 7. CONSULTAS, 11. CENTRO DE MANDO**, 10 y ERRORES MONEYS (los propios).

## Tabla resumen por proyecto

### Cerveza (CERV)

| Nº | Workflow | id | active | Disparador(es) | errorWF |
|---|---|---|---|---|---|
| 0.1 | Núcleo Asignar Código | AMnjNZiENu7wJVH2 | true | executeWorkflowTrigger | — |
| 0.2 | Núcleo Enriquecer | rq98rWeBFEVGI74N | true | executeWorkflowTrigger | — |
| 0.3 | Núcleo Generar Ficha | 2rWTUxFbhQ5ElxaM | true | executeWorkflowTrigger | — |
| 0.4 | Núcleo Procesar Correo | G2CijqdGamLC2Hhz | true | gmailTrigger (sondeo cada 1 min) | 10 |
| 1 | RAMA LOTE | qLh2HjUqGozf39Oq | true | googleDriveTrigger carpeta PDT LISTAR, cada 60 min | — |
| 2 | RAMA UNIDAD | zfgHFO1sK1Savdvq | true | executeWorkflowTrigger (desde 0.4) | 10 |
| 3.A | RAMA IMPORTACIÓN PADRE (3 versiones) | PJadTpyKiLcqeeNa | false / true / true | scheduleTrigger 13:00 (+ regla vacía `{}`) | — |
| 3 | IMPORTADOR DE COLECCIONES (= 3.B EDU) | OzAw7HA2ytBfOq2d | true | 4 scheduleTrigger 06:00 (EDU, NACHO TALONA, JORGE, A.NIETO) + executeWorkflowTrigger | 10 (solo versión importador) |
| 4 | BARRIDO DE ENRIQUECIMIENTO | Rr874Wzu2UA2v67U | true | schedule 02:00 y 13:00 + executeWorkflowTrigger | 10 |
| 5 | FOTOS WEB | L0ngfO6gTBYdwLZU | true | schedule 03:00 y 14:00; manualTrigger; executeWorkflowTrigger; telegramTrigger DESACTIVADO | 10 |
| 6 | SQL (Sheet -> web) | Q0eDeja1cyYI1TJO | true | schedule 04:00 y 15:00; executeWorkflowTrigger; manualTrigger | 10 |
| 7 | CONSULTAS COLECCIÓN | PW4jq94z6tDhdVr1 | true | telegramTrigger (bot Consultas) + webhook POST (path aleatorio, auth headerAuth) | — |
| 8 | MARCAS Y ARTÍCULOS | aPhtRSZh4gFpfoSa | true | schedule semanal `triggerAtDay [5]` 12:00 + executeWorkflowTrigger | 10 |
| 9B | SOLICITAR FORMULARIO | l2pzmdtg8WE4RtIP | true | schedule `[{}]` (regla vacía) + manual | 10 |
| 9A | FORMULARIO DISEÑADO | 7UwJuPs1G0anptxl | true | formTrigger «Actualizar datos de la colección» | 10 |
| 9C | CAMBIAR FOTO (formulario) | NDliIMeWlmsz1ndj | true | formTrigger «Cambiar la foto de una pieza» | 10 |
| 9D | APLICAR FOTO NUEVA | JKrTgteWNroNvfDM | true | schedule cada 12 h + manual | 10 |
| 10 | CONTROL Y NOTIFICACIONES | RieCcY6Pwvxn4OCk | true | errorTrigger + executeWorkflowTrigger | — |
| 11 | CENTRO DE MANDO - CERVEZAS | TM2TzHcGI68GuWHn | true | telegramTrigger (bot TELEGRAM CERVEZAS) | **ninguno** |

### MONEYS (MON)

| Nº | Workflow | id | active | Disparador(es) | errorWF |
|---|---|---|---|---|---|
| 0 | LANZADOR MONEYS | ZauW70JlBolUqnsc | true | telegramTrigger (bot TELEGRAM MONEYS) | ERRORES |
| 1 | FASE I Imputs | Nr7Chj5RIUqzwBvV | true | googleDriveTrigger (carpeta TRADE REPUBLIC, `fileCreated`, sondeo `everyWeek`) | ERRORES |
| 2 | FASE II Consolidación Splitwise | A99pEc08Gdw2Hw0h | true | executeWorkflowTrigger (targetMonth, targetYear) | ERRORES |
| 3 | FASE III Export Sheets | MbU7OlFoNgqi6uIH | true | executeWorkflowTrigger (targetMonth, targetYear) | ERRORES |
| — | ERRORES MONEYS | x0jrrlNRP4iHbLYh | true | errorTrigger | — |
| IV | FASE IV Report | xieYbInrDIQzPPiQ | **NO EXPORTADO** | desconocido | desconocido |

### Transcripciones (TRANS)

| Workflow | id | active | Disparador | Nota |
|---|---|---|---|---|
| Cola Transcripción - Entrada (Webhook a Notion) | 862yEdXdOdWJGnui | true (archivo `Cola Transcripción - Entrada (Webhook a Notion).json`) | webhook POST path `cola-transcripcion` | export de la instancia, 8 nodos |

## Workflows de Cerveza (una sección cada uno)

### 0.1 Núcleo Asignar Código — AMnjNZiENu7wJVH2
Sub-workflow. Nodos: `Trigger - Recibir ítems` → `Google Sheets - Leer columna CODE ITEM` → `Code - Asignar código` (evita duplicados y calcula prefijo por ítem). Llamado por 1 (`Execute Workflow - Núcleo Asignar Código`), 2 (ídem) y 3.A. Toca Sheet maestro (lectura). Sin avisos ni errorWF.

### 0.2 Núcleo Enriquecer — rq98rWeBFEVGI74N
Sub-workflow. Dos `httpRequest` POST a `https://api.anthropic.com/v1/messages` (`IA de Enriquecimiento`, `IA de Enriquecimiento - Extraer JSON`), credencial Anthropic. Llamado por 2, 4 y 9D. Sin avisos.

### 0.3 Núcleo Generar Ficha — 2rWTUxFbhQ5ElxaM
Sub-workflow: `Comprimir Foto` → `Code - Generar Ficha de Colección` → `Google Drive - Subir Ficha de Colección` (HTML) → `HTTP Request - Convertir Ficha a PDF` (POST `http://172.18.0.1:3000/pdf`, cabecera `X-Auth-Token` literal, respuesta archivo). Llamado por 2, 4, 9D. Su sticky dice «SIN PROBAR en n8n real todavía» (nota antigua).

### 0.4 Núcleo Procesar Correo — G2CijqdGamLC2Hhz
`Gmail Trigger - Nuevo correo con foto` (cada 1 min) → `Execute Workflow - Procesar correo` (→ 2 `zfgHFO1sK1Savdvq`). errorWF = 10. Credencial `Gmail Cervezas Nieto`.

### 1. RAMA LOTE — qLh2HjUqGozf39Oq
Trigger `Google Drive Trigger` en carpeta PDT LISTAR (cada 60 min). Lee `_listado.txt` y `_log.csv` (los genera la tarea de Claude, ver sección 6), cruza, llama a 0.1, hace `Google Sheets - Append` (fila con `ESTADO` = `pdt_identificación` si hay revisión, si no `borrador`), `Google Drive - Renombrar archivo`, `Google Drive - Mover a ITEMS LISTADOS` y actualiza `_log.csv`. **Sin errorWF y sin avisos a 10.** 11 tiene su llamada `EJECUTAR - Rama Lote` en `disabled:true`, pero el trigger propio de Drive sigue activo (active:true).

### 2. RAMA UNIDAD — zfgHFO1sK1Savdvq
49 nodos. Entrada: correo (0.4). `Gmail - Obtener mensaje completo`, pista desde asunto o `Wait - Esperar formulario1` (formulario, límite 45 min; `Gmail - Solicitar más info`), `Message a model1` (nodo Anthropic: identificación), 0.1 código, `Google Drive - Subir foto a ITEMS LISTADOS`, `Google Sheets - Append` (ESTADO `borrador` o `pendiente_revision` si hubo timeout de formulario), 0.2 enriquecer, `HTTP Request - Guardar en Biblioteca Cerveza` (POST `https://api.notion.com/v1/pages`), 0.3 ficha, `Google Drive - Subir Ficha PDF`, `Google Sheets - Update Row (enriquecimiento + ficha)` (ESTADO `completo`), `Gmail - Responder con la Ficha`. Avisos a 10 (executeWorkflow `AVISO - Enviar inicio/espera/reanudación/resultado`). errorWF = 10.

### 3.A RAMA IMPORTACIÓN COLECCIÓN PADRE — PJadTpyKiLcqeeNa (3 versiones)
`Schedule Trigger` (13:00 + regla vacía `{}`) → `EXPORTACIÓN MAESTRA - EXTRAER FILAS` (Sheet) → `FILTRAR - PDT DE EXPORTAR` (`ESTADO` = `pdt_exportar`) → `AÑADIR FILA - EXPORTACION > SHEET MAESTRO` + 0.1 + `RENOMBRAR FOTO` + `MOVER A ITEM LISTADOS.` + `OBTENER NUEVA URL` + `CONSTRUIR FILA MAESTRO CERVEZAS` (`ESTADO` = `provisional`) → `ACTUALIZAR FILA ORIGEN - MARCAR EXPORTADO` (`ESTADO` = `exportado`). Es copia desde un Sheet de exportación al maestro, NO mueve fotos de la carpeta del padre a PDT LISTAR. Sticky de 11 dice que `/importar_padre` ya no usa este 3A sino el importador común. Sin errorWF ni avisos. Una de las tres versiones está `active:false`.

### 3. IMPORTADOR DE COLECCIONES (3.B EDU) — OzAw7HA2ytBfOq2d
Versión importador (25 nodos): 4 `scheduleTrigger` a las 06:00 (HORARIO - EDU / NACHO TALONA / JORGE / A.NIETO) + `ENTRADA MANDO A DISTANCIA`. `CONFIGURACIÓN - Resolver colección` (catálogo cerrado de 4 colecciones con carpeta origen, prefijo `EDU__`, `NACHO TALONA__`, `JORGE__`, `A.NIETO__` y límite 17/20/20/20 archivos) → `Google Drive - Listar carpeta de origen` → `Limitar al tamaño de lote` → `LOTE - Validar nombres y preparar prefijo` → `AÑADIR ORIGEN AL NOMBRE` (renombra con prefijo) → `Google Drive - Mover a PDT LISTAR`. Avisos a 10 (inicio, sin pendientes, resultado). errorWF = 10. Acepta `accion` del mando (`importar_edu`, `importar_padre`, `importar_jorge`, `importar_nieto`). Versión antigua `3. B EDU` (13 nodos, solo EDU, sin errorWF, límite por nodo `Limitar al tamaño de lote`).

### 4. BARRIDO DE ENRIQUECIMIENTO — Rr874Wzu2UA2v67U
Schedule 02:00 y 13:00 y `MANDO - RECIBIR EJECUCIÓN`. `Leer Sheet` → `Filtrar borrador` (`ESTADO` = `borrador`) → lote → 0.2 → 0.3 → `Google Drive - Subir Ficha PDF` → `Actualizar fila en el Sheet` (éxito: `completo`; error: `pendiente_revision`) y `HTTP Request - Guardar en Biblioteca Cerveza` (Notion). Avisos a 10 (inicio, sin pendientes, resultado). errorWF = 10.

### 5. FOTOS WEB — L0ngfO6gTBYdwLZU
Schedule 03:00 y 14:00, manual, `MANDO - Recibir Ejecución`. `Google Sheets - Leer CERVEZAS completo` → `Filter - Solo ESTADO completo` (acepta `completo`, `pdt_regeneración`, `provisional`) → descarga de Drive foto/ficha PDF/ficha HTML → 3 `HTTP Request - Subir ...` a `http://172.18.0.1:8000/internal/subir-archivo` (credencial `X-Sync-Token — Coleccion Web`) → `Code - Evaluar todo o nada` → éxito: Sheet `ESTADO` = `pdt_publicar` y llama a **6** (`Call '6. SQL (Sheet -> web)'`); fallo: `ESTADO` = `pendiente_revision`. Avisos a 10. errorWF = 10. El Telegram Trigger interno está `disabled`.

### 6. SQL (Sheet -> web) — Q0eDeja1cyYI1TJO
Schedule 04:00 y 15:00, executeWorkflowTrigger, manual. `Leer CERVEZAS completo` → `Filter - Solo ESTADO completo (filtro duro)` (OR de `pdt_publicar`, `publicado`, `pdt_regeneración`, `provisional`) → `HTTP - POST /internal/sync` (`http://172.18.0.1:8000/internal/sync`, credencial token de cabecera) → `Google Sheets - Marcar como publicado` (`ESTADO` = `publicado`, excluyendo `descartados`). Si `origen`=`telegram`, `Telegram - Responder`. Avisos a 10 (resultado, sin pendientes, fallo). errorWF = 10. Limitación conocida en el código: solo 50 descartes devueltos.

### 7. CONSULTAS COLECCIÓN — PW4jq94z6tDhdVr1
Dos entradas: bot Telegram «Cerveza Consultas» (acceso por chat ID literal) y webhook `CONSULTA WEB` (POST, headerAuth, `responseNode`). Lee Sheet maestro, `08. Anthropic - Interpretar pregunta`, filtra/cuenta en código, responde por Telegram o `RESPONDER WEEBHOOK`. Sin errorWF, no usa 10.

### 8. MARCAS Y ARTÍCULOS — aPhtRSZh4gFpfoSa
Schedule semanal (día 5, 12:00) y `MANDO - Recibir ejecución`. `LEER BIBLIOTECA NOTION` → `FILTRAR APROBADOS NO PUBLICADOS` → `ORGANIZAR CON IA` → `PUBLICAR EN LA WEB` (`http://172.18.0.1:8000/internal/biblioteca`, credencial `WEB COLECCION SYNC TOKEN`) → `MARCAR PUBLICADO NOTION`. Avisos a 10. errorWF = 10. 11 `/marcas` publica hasta 2.

### 9B SOLICITAR FORMULARIO — l2pzmdtg8WE4RtIP
`DISPARO PERIÓDICO` (regla vacía `{}`; frecuencia efectiva = valor por defecto del nodo, no verificado) + manual. Lee tabla n8n (data table) de solicitudes sin resolver, `BUSCAR PIEZA POR CODE ITEM` (Sheet), `ACTUALIZAR PIEZA` (update parcial), verifica y marca aplicada/error. Puede dejar `pendiente_revision` (en `VALIDAR CAMBIOS`). errorWF = 10.

### 9A FORMULARIO DISEÑADO — 7UwJuPs1G0anptxl
`FORMULARIO DE EDICIÓN` (formTrigger) → `PREPARAR SOLICITUD` → `GUARDAR SOLICITUD` (data table). Solo encola; lo aplica 9B. errorWF = 10.

### 9C CAMBIAR FOTO — NDliIMeWlmsz1ndj
`FORMULARIO CAMBIAR FOTO` → valida → busca pieza en Sheet → `SUBIR FOTO A CUARENTENA` (Drive) → guarda solicitud (data table). errorWF = 10.

### 9D APLICAR FOTO NUEVA — JKrTgteWNroNvfDM
Cada 12 h + manual. Lee solicitudes, `DESCARGAR FOTO NUEVA`, `NORMALIZAR FOTO A JPEG`, `SUSTITUIR FOTO EN DRIVE`, `ESTADO A BORRADOR` (Sheet, `borrador`), 0.2, 0.3, `SUBIR FICHA PDF`, `ACTUALIZAR SHEET (REGENERACIÓN)` con `ESTADO` = `pdt_regeneración`. errorWF = 10.

### 10 CONTROL Y NOTIFICACIONES CERVEZA — RieCcY6Pwvxn4OCk
Dos entradas: `ERROR - Recibir Fallo` (errorTrigger) → `ERROR - Preparar aviso` y `EVENTO - Recibir Notificación` (executeWorkflowTrigger) → `EVENTO - Preparar aviso`; ambos → `TELEGRAM - Enviar Notificación` (credencial TELEGRAM CERVEZAS, al chat privado de Nieto). Estados de evento: `iniciado, esperando, completado, sin_pendientes, parcial, fallido` (cabecera «▶️/⏳/✅/ℹ️/⚠️/❌ · CERVEZA», proceso, hora Madrid, resumen, procesados, duración, enlace a ejecución). El código enmascara tokens. Sin antiinundación (sticky). Los avisos de inicio/cierre solo salen si el proceso llamante lo invoca.

### 11 CENTRO DE MANDO - CERVEZAS — TM2TzHcGI68GuWHn
Ver comprobaciones. Trigger Telegram → `ACCESO - Validar Remitente y Preparar Orden` (solo mensaje de texto del chat privado de Nieto, comparando chat y remitente con un ID literal) → `MANDO - Elegir Acción` (Switch) → `executeWorkflow` con `waitForSubWorkflow:true`. Respuesta: `TELEGRAM - Responder al mando` solo para `/ayuda` y órdenes desconocidas; el resto de avisos los emiten los procesos llamados (vía 10). Sticky: «no se ha añadido bloqueo de concurrencia ni deduplicación».

## Workflows de MONEYS

### 0. LANZADOR MONEYS — ZauW70JlBolUqnsc
`Telegram Trigger` (message) → `If` (chat ID literal = Nieto; si no, `No Operation`) → `¿CSV TRADE REPUBLIC?` (¿el mensaje trae `document`?):
- Sí → `ENVÍO CSV` (Telegram descarga archivo) → `CSV A DRIVE_ARRANCA FASEI` (sube a carpeta TRADE REPUBLIC de Drive) → `Importación Exitosa` («✅ CSV subido a Drive. Fase I se disparará automáticamente en un momento.»).
- No → `Parsear_Mensaje` (code: busca mes en español y año 202x; por defecto mes y año actuales; palabras clave) → `Switch`: `Fase II - Consolidación` (consolida/consolidar/consolidación/consolidacion) → `Feedback_Fase II` («⏳ Recibido. Ejecutando Fase II…») → executeWorkflow `A99pEc08Gdw2Hw0h` → `Consolidación Exitosa` («✅ Consolidación de {periodo} completada.»); `Fase III - Exportación` (exportar / enviar a excel) → `Feedbakck_Fase III` → executeWorkflow `MbU7OlFoNgqi6uIH` → `Exportación Exitosa`; `Fase IV - Reporte` (reporte / informe) → `Feedback_Fase IV` → executeWorkflow `xieYbInrDIQzPPiQ` (**no exportado**) → `Reporte Exitoso.` («✅ Reporte de {periodo} enviado. Revisa Tu Email.»); fallback → `No encontrado.` («🤔 No he entendido… "consolida", "exportar" o "reporte"»).
Los executeWorkflow pasan `targetMonth`/`targetYear` por `workflowInputs`. Los comandos no empiezan por `/`: es texto libre con palabras clave. errorWF = ERRORES.

### 1. FASE I Imputs — Nr7Chj5RIUqzwBvV
`Google Drive Trigger` (carpeta TRADE REPUBLIC, evento fileCreated, `pollTimes: everyWeek`, autenticación serviceAccount; el sticky dice lunes 14:00) → `Search files and folders` (query: CSV en esa carpeta) → `Sort` (modifiedTime desc) → `Limit` (por defecto 1: el más reciente) → `Download file` → `Extract from File` → `Filter` (`type` = `CARD_TRANSACTION`) → `Merge` con `Get row(s) in sheet` (Sheet «MAPEADO MONEYS-SPLITWISE») → `If` (¿tiene CATEGORÍA SPLITWISE?) → si no: `Message a model` (Anthropic `claude-haiku-4-5-20251001`, devuelve categoría) → `Edit Fields` → merges → `HTTP Request` POST `https://secure.splitwise.com/api/v3.0/create_expense` (un gasto por transacción, en el grupo «Mismamente Yo Mismo»; credencial `Bearer Auth account`). **No filtra por mes** (procesa todo el CSV más reciente) y **no tiene comprobación anti-duplicado** (ningún nodo consulta Splitwise ni tabla de procesados; solo coge el CSV más reciente). Sin aviso Telegram al terminar.

### 2. FASE II Consolidación — A99pEc08Gdw2Hw0h
Entrada (`targetMonth`, `targetYear`) → `Edit Fields` (fecha_inicio = día anterior al 1, fecha_fin = 1 del mes siguiente) → `IMPORTACIÓN SPLITWISE` (`get_groups`) → `Filtrar_Grupos` (7 ids de grupo permitidos, por id literal) → `Loop Over Items` → `HTTP Request1` (`get_expenses` por grupo, límite 100) → descarta pagos, borrados y gastos donde Alejandro no debe → `If row does not exist` (data table `Fase II_Procesados`, por `expense_id`) → `HTTP Request2` crea un gasto `[Grupo] descripción` en «Mismamente Yo Mismo» con solo la parte de Alejandro (`create_expense`) → `CREAR GASTOS - SPLITWISE` (registra en la data table) → `Wait` 3 s. Anti-duplicado: data table por `expense_id`.

### 3. FASE III Export Sheets — MbU7OlFoNgqi6uIH
Entrada (mes/año) → `IMPORTACIÓN SPLITWISE` (`get_expenses` del mes, límite 0) → `Gastos_Validados` (no borrados, solo el grupo «Mismamente Yo Mismo») → `Code in JavaScript` (parte del usuario «moneys») → `Filter` (owed_share > 0) → `Conciliación Subcategorías` (merge con Sheet «MAPEADO MONEYS-SPLITWISE») → `TABLA MONEYS` (IMPORTE negativo, CONCEPTO, CATEGORIA, SUBCATEGORIA, FECHA dd/MM/yyyy) → `EXPORTAR A MONEYS` (`googleSheets` append al Sheet «MONEYS 2026», pestaña `MONEYS`, cabecera en fila 8). **Sin comprobación de duplicados** al anexar (no lee el Sheet destino; `Remove Duplicates` actúa sobre el mapeo por `CATEGORÍA SPLITWISE`). Sin avisos propios.

### ERRORES MONEYS — x0jrrlNRP4iHbLYh
`Error Trigger` → `Send a text message` (credencial TELEGRAM MONEYS): «❌ Error en MONEYS / Workflow: {nombre} / Error: {mensaje}».

## Transcripciones (TRANS)

- **Workflow n8n** `862yEdXdOdWJGnui`: `Recibir formulario` (webhook POST `cola-transcripcion`, `responseNode`) → `Clasificar origen` (code: YouTube / X / Archivo local / Otro link / rechazado) → `¿Entrada reconocida?` → `Crear fila - Pendiente` o `Crear fila - Rechazada` (Notion, base «Cola de tareas», credencial `notionApi`) → `Responder OK` / `Responder Rechazado`. No lleva errorWorkflow. Sticky: «Workflow AISLADO», procesamiento real en el worker local.
- **Tres archivos, tres versiones**: (a) `Cola Transcripción - Entrada (Webhook a Notion).json` (27/07, id 862yEdXdOdWJGnui, active:true, export real de la instancia); (b) `cola-transcripcion-entrada.json` (27/07 17:36, sin id, `active:false`, `instanceId` «manual-import», apunta a OTRA base de Notion — la que en `worker.py` es `QUEUE_DATA_SOURCE_ID` —, `typeVersion` y mapeo `textValue`) = fuente original importada a mano; (c) `workflow_v2.json` (01/08, mismo id y versionId que (a)) = igual que (a) más campo «Forzar Whisper» (`forzar_whisper` → checkbox en Notion) en `Clasificar origen` y `Crear fila - Pendiente`. **Si (a) está en la instancia, la v2 aún no está desplegada** (no verificable por archivos).
- **worker.py** (local, Windows): lee la cola de Notion directamente (no de n8n) con `NOTION_TOKEN` (variable de entorno). Estados: `Pendiente` → `En proceso` → `Pendiente de formato` (éxito) / `Fallido` / `Rechazado`; cierra a `Fallido` las `En proceso` de >6 h (`STALE_HOURS=6`); `MAX_ROWS_PER_RUN=20`; una a una (GPU única); usa `.venv`, ffmpeg/whisper etc. Se ejecuta con `run_worker.bat` (log en `worker_log.txt`).
- **Programación del worker**: tarea de Windows «Worker Transcriptor» (estado Ready), disparador diario 08:00, siguiente ejecución 21/11/2026 08:00, última 20/11/2026 11:09; acción `run_worker.bat`. El primer renglón del log registra un «Acceso denegado» (resto: «Cola vacía» o filas procesadas). Último log: 19/11 08:00.
- **Tarea de formato (Cowork)** `transcripciones` (`C:\Users\aleja\Claude\Scheduled\transcripciones\SKILL.md`): cron `0 9 * * *`, **`enabled:false`**, última ejecución 23/09/2026, marcada `migratedToRemote` (con trigger remoto). Hace: lee COWORK_TAREA_FORMATO.md, coge filas `Pendiente de formato`, crea página en «Lecturas pendientes» (Notion), enlaza en `Resultado` y marca `Hecho`. Solo conectores de Notion (permisos aprobados `notion-*`). No toca disco… pero su paso 1 manda leer un archivo local (ver hipótesis).

## Tareas programadas y skills

### Tareas programadas de Claude Code (`~\.claude\scheduled-tasks`) — todas `enabled:false`

| Tarea | Cron (hora local) | Qué hace | Necesita | Termina / avisa |
|---|---|---|---|---|
| `protocolo-marcas-semanal` | `0 10 * * 2` (martes 10:11 con jitter); última ejecución 17/11/2026 | Pasada «PROGRAMADA» del PROTOCOLO DE MARCAS: normaliza MARCA en Sheet maestro, concilia Biblioteca (Notion), propone candidatos. Aplica solo niveles A/B y lo `Aceptado` | **Archivos locales** (prompt en `CERVEZAS CODE\5. PROMPTS\prompt_protocolo_marcas_v1.md`, clave de cuenta de servicio local, JWT con Python) + conectores Drive (`copy_file` copia de seguridad) y Notion. cwd `...\CERVEZA\CERVEZAS CODE` | Fila resumen en el LOG DE MARCAS (Notion) y respuesta final. No usa Telegram. No escribe en ventanas n8n (02, 03, 04, 13, 14, 15 h) |
| `armonizacion-puerta-1-semanal` | `0 11 * * 2` | Puerta 1 de ARMONIZACIÓN (FORMA/TAMAÑO): lee columna del maestro y escribe propuestas en el LOG DE ARMONIZACIÓN (Notion). No escribe en el Sheet | Prompt local `prompt_protocolo_armonizacion_v1.md` + lectura de Sheet (conector) + Notion. cwd `...\Desktop\CLAUDE CODE\CERVEZAS CODE` | Resumen como respuesta; sin Telegram. Su nombre dice «miércoles», el cron es martes |
| `armonizacion-puerta-2-semanal` | `0 17 * * 6` (sábado) | Puerta 2: **única que escribe en el maestro**, aplica lo `Aceptado` del LOG y lo cierra como `Aplicado`; copia de seguridad previa | Prompt local, clave de cuenta de servicio local, Drive `copy_file`, Notion. Ventanas n8n citadas: 01, 02, 03, 04, 12, 13, 14, 15 h «(importaciones del padre 01 y 12)» | Resumen en respuesta; sin Telegram |

Estas 3 corren como **sesión de Claude Code/Cowork en el portátil** (con la app abierta), `permissionMode: auto`, no en n8n. `lastRunAt` solo existe para marcas.

### Tareas de Cowork (`...\local-agent-mode-sessions\...\scheduled-tasks.json`) — `enabled:false`
- `transcripciones` (descrita arriba).
- `literatura-diaria` (`0 10 * * *`, última 20/08/2026; Notion + Gmail; fuera del alcance del Centro de mando, se lista por completitud).
- **No hay ninguna tarea `identificar-lote-cerveza` en estos ficheros**, aunque `CLAUDE.md` de CERVEZAS CODE (líneas 56 y 152) la describe como «tarea de Cowork `identificar-lote-cerveza` (12/08/2026), modo ad-hoc: existe, tiene el prompt fijado, no corre sola». Su prompt está en `5. PROMPTS\tarea_listado_pdt_lote.md`.

### «Identificación de PDT LISTAR»
Prompt `tarea_listado_pdt_lote.md`: invoca la skill `inventario-visual-drive` sobre la carpeta PDT LISTAR de Drive, clasifica por forma física en 4 tipos (Copa, Chapa, Etiqueta, Posavasos), marca «SIN IDENTIFICAR» ante la duda, agrupa fotos duplicadas por ángulo y guarda **`_listado.txt` en la propia carpeta** (reemplaza el anterior). No toca Sheet, n8n ni mueve archivos. Necesita: conector Google Drive (lectura/escritura de archivos) y **visión** (no GPU local, no archivos locales). La lanza Nieto a mano (ad-hoc). Después RAMA LOTE (1) detecta el cambio en la carpeta y lee `_listado.txt`/`_log.csv`. Termina informando cuántos ítems, cuántos sin identificar y cuántos grupos duplicados. Aviso Telegram: ninguno (1 no avisa).

### Skills (`~\.claude\skills`)
- `servidor-oracle` (SKILL.md, Oracle 130.61.37.251; guarda acceso por SSH, clave en carpeta aparte; no leída en detalle). `subir-panel-moneys` (publica HTML del panel MONEYS en el servidor con copia y vuelta atrás). `cerveza-design` (sistema de diseño). Necesitan archivos locales/SSH; no son tareas programadas.
- **`actualizar-foto-drive`**: ruta `C:\Users\aleja\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\local-agent-mode-sessions\skills-plugin\d9580547-517f-44d5-b672-f732315fe8a2\1ede81a1-37de-4dbf-93ad-f8a3b06f63c9\skills\actualizar-foto-drive\SKILL.md` (fecha 15/09/2026). Recibe: «actualiza la foto de ET-XXXXX con esta» + imagen adjunta. Hace: lee la hoja CERVEZAS (conector Drive) para pasar CODE ITEM → fileId desde `IMAGEN URL`, abre la carpeta ITEMS LISTADOS en Drive con **Claude in Chrome**, sube una **nueva versión** del archivo (Gestionar versiones, input de archivo interceptado por JS) manteniendo URL. No edita el Sheet. Necesita el **ordenador encendido con Chrome** y la imagen local; no funciona desde móvil (el propio SKILL lo dice). Es una alternativa manual a 9C+9D.
- También en el plugin: `servidor-cerveza`, `web-cerveza`, `inventario-visual-drive`, `n8n-workflow-builder`, `transcribir-clases`, etc.

## Respuestas a las comprobaciones

1. **¿`ERRORES MONEYS` es un errorTrigger que avisa a Telegram (equivalente a 10)?** Sí. `ERRORES MONEYS.json`: nodo `Error Trigger` (errorTrigger) → `Send a text message` (Telegram, credencial TELEGRAM MONEYS) con «❌ Error en MONEYS / Workflow / Error». **Solo errores**: no recibe eventos de inicio/fin (10 sí, vía executeWorkflowTrigger). Lo usan como errorWorkflow: `0. LANZADOR`, `1. FASE I`, `2. FASE II`, `3. FASE III` (settings.errorWorkflow = `x0jrrlNRP4iHbLYh`). Lo equivalente en Cerveza (10) lo usan 2, 3 (importador), 4, 5, 6, 8, 9A, 9B, 9C, 9D, 0.4.
2. **¿`LANZADOR MONEYS` es un lanzador por Telegram (equivalente a 11)?** Sí en forma: `Telegram Trigger` + `Switch` + 3 `executeWorkflow` (`Lanzar Consolidación…_FASE II`, `Lanzar Exportación…_Fase III`, `Lanzar Reporte…_Fase IV`). Diferencias: comandos por **palabra clave libre** y mes («consolida marzo 2026»), no `/comandos`; Fase I se arranca subiendo un CSV por Telegram (`ENVÍO CSV` → `CSV A DRIVE_ARRANCA FASEI`); avisos «Recibido/ejecutando» y «completada» los emite el propio lanzador (no los procesos); sin `waitForSubWorkflow` explícito (`options: {}`); sí tiene errorWF.
3. **¿11 llama por executeWorkflow o por webhook?** Por **executeWorkflow** (nodos `EJECUTAR - Sync Fotos y Web`→5 `L0ngfO6gTBYdwLZU`, `EJECUTAR - Importar colección`→`OzAw7HA2ytBfOq2d`, `EJECUTAR - Rama Lote`→`qLh2HjUqGozf39Oq` (disabled), `EJECUTAR - Enriquecimiento`→`Rr874Wzu2UA2v67U`, `EJECUTAR - Marcas y Artículos`→`aPhtRSZh4gFpfoSa`), todos con `waitForSubWorkflow:true`. No hay HTTP ni webhook en 11. Comportamiento conocido de n8n (no probado aquí): un executeWorkflow ejecuta el sub-workflow aunque su `active` sea false, siempre que tenga un `executeWorkflowTrigger`; todos los destinos lo tienen (5, 3, 4, 8 sí; 1 RAMA LOTE **no** tiene executeWorkflowTrigger, solo Drive Trigger: por eso la llamada está desactivada y no es llamable).
4. **`0.3` → `HTTP Request - Convertir Ficha a PDF`**: confirmado. POST `http://172.18.0.1:3000/pdf`, `sendHeaders:true` con cabecera `X-Auth-Token` con **token literal** en el nodo (no credencial), cuerpo JSON `{html, filename}`, `responseFormat: file`. (`0.3 Núcleo Generar Ficha.json`.)
5. **¿Referencia a fase IV de MONEYS?** Sí: `0. LANZADOR MONEYS.json`, nodo `Lanzar Reporte MONEYS_Fase IV`, executeWorkflow a `xieYbInrDIQzPPiQ` (cachedResultName «MONEYS - FASE IV_Report»). No está exportado. Es el **único** id referenciado que falta; el resto de ids referenciados en CERV y MON sí están exportados (0.1, 0.2, 0.3, 2, 5, 6, 3, 4, 8, 10, 1, FASE II, FASE III).
6. **¿Quién mueve las fotos del hermano a PDT LISTAR?** `3. IMPORTADOR DE COLECCIONES` (id `OzAw7HA2ytBfOq2d`), nodo `Google Drive - Mover a PDT LISTAR`, tras renombrar con prefijo (`AÑADIR ORIGEN AL NOMBRE`). Colección EDU = `HORARIO - EDU`/`COLECCIÓN - EDU`, **06:00 diario**; también NACHO TALONA (padre), JORGE y A.NIETO a 06:00. Límite 17 (EDU) y 20 (resto) archivos por ejecución. La versión previa `3. B EDU` (mismo id) solo hacía EDU. 3.A NO hace esto (copia filas `pdt_exportar` del Sheet de exportación al maestro, 13:00).
   **Sincroniza la web**: `5. FOTOS WEB` (03:00 y 14:00) sube foto/PDF/HTML a `172.18.0.1:8000/internal/subir-archivo`, marca `pdt_publicar` y llama a `6. SQL (Sheet -> web)`, que además tiene su propio schedule 04:00 y 15:00 y hace `POST /internal/sync` y marca `publicado`.
7. **ESTADO del Sheet maestro, valores literales escritos/filtrados**:
   - Escritos: `borrador` (1 RAMA LOTE, 2 RAMA UNIDAD, 9D `ESTADO A BORRADOR`), `pdt_identificación` (1, si hay marca de revisión), `pendiente_revision` (2 por timeout de formulario; 4 si falla enriquecimiento; 5 si falla subida; 9A/9B), `completo` (2, 4), `pdt_publicar` (5), `publicado` (6), `pdt_regeneración` (9D), `provisional` y `exportado` (3.A).
   - Filtrados: 4 `borrador`; 3.A `pdt_exportar`; 5 `completo` OR `pdt_regeneración` OR `provisional`; 6 `pdt_publicar` OR `publicado` OR `pdt_regeneración` OR `provisional`. Nadie filtra por `pdt_identificación`, `pendiente_revision` ni `pdt_exportar` salvo 3.A. No aparece `pendiente_revisión` con tilde ni `en_proceso`.
   - Otros (no ESTADO): `ESTADO STOCK` es otra columna.
8. **MONEYS fase I**: no detecta duplicados; coge el CSV más reciente de la carpeta TRADE REPUBLIC (`Sort` modifiedTime desc + `Limit`) y crea un gasto Splitwise por cada línea `CARD_TRANSACTION`. Disparo: Drive Trigger `fileCreated` con sondeo `everyWeek` (sticky: lunes 14:00) — o CSV enviado al bot (Lanzador lo sube a esa carpeta). Mes: ninguno explícito (todo el CSV). Fase II: crea en el grupo «Mismamente Yo Mismo» un gasto por cada gasto de otros 7 grupos con la parte de Alejandro (`[Grupo] descripción`), una vez por `expense_id` (data table `Fase II_Procesados`). Fase III: lee ese grupo del mes y **anexa filas** (append) a la hoja `MONEYS` del Sheet «MONEYS 2026». Avisos al terminar: los envía el lanzador (✅ Consolidación/Exportación/Reporte ... completada; ✅ CSV subido a Drive); Fase I no avisa al terminar.

## Hipótesis no comprobadas (y contradicciones con lo que se creía)

1. n8n ejecuta sub-workflows `executeWorkflow` aunque estén `active:false` (conocimiento general; destinos tienen executeWorkflowTrigger salvo 1 RAMA LOTE). No probado en esta instancia.
2. Qué versión de 3.A y de 3.B/Importador está realmente en la instancia (ids duplicados); lo mismo con la v2 de la cola de transcripción.
3. El `active` de 11 en true y las llamadas a 5/3/4/8 funcionan: no hay constancia de ejecuciones (no he visto el historial de n8n).
4. `scheduleTrigger` con regla `{}` (3.A segunda regla, 9B): frecuencia por defecto desconocida.
5. Lo que dice el sticky de 11 sobre «remite sus propios errores al 10»: en el JSON no hay `errorWorkflow` ni nodo que lo haga. Contradicción.
6. El texto «Fase I se disparará automáticamente en un momento» del Lanzador no encaja con `pollTimes: everyWeek` (sondeo semanal): un CSV subido por Telegram no arranca Fase I al instante, según el JSON.
7. La tarea Cowork `transcripciones` (remota, `migratedToRemote`) dice leer `COWORK_TAREA_FORMATO.md` de `C:\Users\aleja\Desktop\CLAUDE CODE`; un trigger remoto no tiene ese disco. Además procesa «una fila por despertar» mientras `COWORK_TAREA_FORMATO.md` dice hasta 20. Desalineación probable.
8. `armonizacion-puerta-2` cita «importaciones del padre 01 y 12 h»; el export actual tiene importador 06:00 y 3.A 13:00. Texto desfasado o instancia distinta.
9. Cron `armonizacion-puerta-1` = martes pese a «miércoles» en el nombre (dato del scheduler, no del prompt).
10. «Todas las tareas de Claude están apagadas» (`enabled:false` en las 3 de Code y 2 de Cowork): la ejecución real de `protocolo-marcas` el 17/11 sugiere que se lanzó a mano.

## Lo que falta

- **JSON de MONEYS Fase IV Report** (`xieYbInrDIQzPPiQ`, aparece en el Lanzador; «Revisa Tu Email»: probablemente Gmail).
- Estado vivo de la instancia n8n (historial de ejecuciones, qué versión es la activa, si `11` realmente está activo con webhook).
- Definición de la tarea Cowork `identificar-lote-cerveza` (solo existe el prompt en `5. PROMPTS`; no hay entrada en los `scheduled-tasks.json`).
- Prompts `prompt_protocolo_marcas_v1.md` y `prompt_protocolo_armonizacion_v1.md` (no leídos; solo sus SKILL de disparo).
- Contenido de las bases de Notion (Cola de tareas, Lecturas pendientes, LOG DE MARCAS/ARMONIZACIÓN, Biblioteca) y del Sheet maestro (columnas reales de ESTADO).
- Si el bot de Cerveza (`TELEGRAM CERVEZAS`) es el mismo que usa 10 y 11 en producción (sticky de 11: «no publicar otra copia con el mismo bot»).
- Por qué 1 RAMA LOTE y 7 no tienen errorWF, y por qué 11 no lo tiene.

---

## Medido por el planificador el 20/11/2026 (fuentes vivas, solo lectura)

Esta sección la añadió el planificador después del recorrido de los JSON. Cada línea cita la orden o
la fuente. Ningún valor secreto: solo nombres de variables.

### Servidor (`comprobar_servidor.sh` a las 15:45 UTC y órdenes de consulta por `conectar.sh`)

| Hecho | Fuente | Caso de control |
|---|---|---|
| Servicios `nginx`, `docker`, `coleccion`, `moneys` activos y habilitados; contenedor `n8n_n8n_1` arriba 4 meses | `comprobar_servidor.sh` | `activo=inactive` o el contenedor ausente |
| Sitios de nginx: `coleccion`, `default`, `moneys`, `n8n`; `nginx -t` en verde | ídem | otro sitio o error de sintaxis |
| Certificados: colección hasta 04/01/2027, `juvufu` hasta **16/02/2027** (la auditoría del 08/11 decía 17/12/2026: se renovó solo), MONEYS hasta 09/02/2027; `certbot.timer` programado | `comprobar_servidor.sh`, `systemctl list-timers` | una fecha igual a la del 08/11 = la renovación no habría corrido |
| Puertos: 22, 80, 443, **5678 en 0.0.0.0 y [::]** (docker-proxy), 111 (rpcbind), `172.18.0.1:3000` (node), `127.0.0.1:8000` y `172.18.0.1:8000` (colección), `127.0.0.1:8010` (MONEYS) | `ss -tlnp` | — |
| `iptables`: política `ACCEPT`, `REJECT` final; reglas para 5678, 443, 80, 22, y 3000/8000 solo desde `172.18.0.0/16` | `iptables -S INPUT` | — |
| **El `node` de `172.18.0.1:3000` es `pdf-endpoint.service`** («HTML a PDF para RAMA UNIDAD (Proyecto Cerveza)»), `/home/ubuntu/pdf-endpoint/server.js`, `EnvironmentFile=/home/ubuntu/pdf-endpoint/.env`, `Restart=on-failure`, vivo desde el 21/08/2026. La hipótesis de la auditoría queda **confirmada** | `ps -p 394210`, `/proc/394210/cgroup`, `systemctl cat pdf-endpoint` | otro programa, o un proceso sin unidad de systemd |
| **La carga 1,00 sostenida tiene causa:** un `python3 -` (pid 1047593) al **99,8 % de CPU y 3,9 GB de RAM (32 %)** desde el **14/10/2026** (37 días). Su padre es un `bash -c` que borra `/tmp/n8ncopy` y lanza por la entrada estándar un script que busca `coleccion.db` con `glob("/**/…", recursive=True)`. Casi seguro, una sesión de diagnóstico de un agente que quedó colgada | `ps aux --sort=-%cpu`, `ps -o args` del padre | un proceso de una app conocida |
| Memoria: 11 GiB, 5,2 en uso, 6,2 disponibles, sin swap. Disco: 14 GB usados de 45 (31 %), `/` y `/data` en la misma partición | `free -h`, `df -h` | — |
| Sondas: `127.0.0.1:8000/salud` (colección) → **200** y `127.0.0.1:8010/salud` (panel MONEYS) → **200** | `comprobar_servidor.sh`, «SONDAS PUBLICAS» | otro código o «sin-respuesta» |
| **n8n es la versión 2.30.8** (imagen `n8nio/n8n` creada el 20/07/2026) | `docker exec n8n_n8n_1 n8n --version`, `docker inspect` | una 1.x: entonces se hablaría de «activar», no de «publicar» |
| Variables del contenedor (solo nombres): `N8N_HOST`, `N8N_PORT`, `N8N_PROTOCOL`, `WEBHOOK_URL`, `N8N_BASIC_AUTH_ACTIVE/USER/PASSWORD`, `GENERIC_TIMEZONE`, `N8N_RUNNERS_ENABLED`… **No hay `N8N_PUBLIC_API_DISABLED`** | `docker inspect` | — |
| **La API pública de n8n está viva**: `GET /api/v1/workflows` sin clave → **401** (existe y pide clave). `/healthz` → 200; `/healthz/readiness` → 200 | `curl` desde el servidor | 404 = API desactivada |
| `GET https://juvufu.duckdns.org/webhook/cola-transcripcion` → 404. **No concluyente**: el webhook es POST, y un GET da 404 tanto si está publicado como si no. No se hizo POST (sería ejecutar) | `curl` | — |
| nginx de n8n: `location /` → `localhost:5678`; `location /entrada/` → `alias /var/www/entrada/` (`entrada.html` y una copia del 01/08) | `grep` de `sites-enabled/n8n` | — |
| Copias de nginx existentes: `n8n.bak-20260727-175534`, `n8n.bak-20261014-1840`, `coleccion.bak-*` | `ls sites-available` | — |
| No hay `crontab` de usuario; `/etc/cron.d` solo tiene `certbot` y `e2scrub_all` | `crontab -l`, `ls /etc/cron.d` | — |

### n8n 2.x: publicar, no activar (documentación oficial)

- «The publish system replaces the previous active/inactive toggle»: guardar solo cambia el borrador,
  y publicar cambia la versión viva. Un flujo sin publicar «isn't enabled for automatic schedule,
  production webhook, or connected-app triggers» —
  [support.n8n.io](https://support.n8n.io/article/understanding-workflow-publishing-in-n-8-n-2-0).
- Los interruptores «Activate/Deactivate» pasan a ser «Publish/Unpublish»; la CLI tiene
  `publish:workflow` (con `versionId` opcional) y `unpublish:workflow` —
  [docs.n8n.io, cambios de 2.0](https://docs.n8n.io/2-0-breaking-changes).
- Los flujos con Error Trigger «don't need to be published» (oficial); un hilo del foro dice lo
  contrario en 2.43.7. **Hipótesis a probar.**
- **Sub-flujos llamados con Execute Workflow:** la documentación oficial **no dice** si hace falta
  publicarlos ni qué versión corre, y el foro se contradice. **Hipótesis a probar** (hito H0 de la
  hoja de ruta): decide si «la playa» necesita tocar interruptores.
- En la API pública: `POST /api/v1/workflows/{id}/activate` y `/deactivate`, `GET /api/v1/executions`
  (filtros `workflowId` y `status`; `limit` hasta 250), cabecera `X-N8N-API-KEY`, ámbito
  `workflow:activate`. **No hay endpoint para ejecutar un flujo.** Fuente secundaria (espejo de la
  referencia): [mintlify n8n API](https://www.mintlify.com/n8n-io/n8n/api/workflows). **Hipótesis**
  hasta leerlo en la instancia (`/api/v1/docs`).
- Consecuencia: el `active: true` de las exportaciones significa, en 2.30.8, «tenía versión publicada
  al exportar». Nieto los describe «sin publicar»: o los despublicó después, o «sin publicar» se
  refiere a borradores con cambios. **Se aclara con la API, en lectura, al construir**; no con estos
  JSON.

### Sheet maestro de Cerveza (lectura con el conector de Sheets, 20/11/2026)

- Hoja `CERVEZAS`, `ESTADO` en la columna **Q**, 2.357 filas de datos.
- Valores presentes hoy: `publicado` (la inmensa mayoría), `pdt_identificación` (≈25 filas),
  `pendiente_revision` (≈8) y **`pdt_revisión` (1 fila), un valor que ningún workflow escribe ni
  filtra**. **No hay ninguna fila en `pdt_regeneración`**, ni en `borrador`, `completo` o
  `pdt_publicar`. Recuento aproximado, a ojo sobre la lectura; el exacto lo dará la pestaña.
- `pdt_regeneración` es un paso normal del ciclo (lo escribe 9D y lo recogen 5 y 6), **no** un estado
  de error: no entra en la pestaña de protocolo (ver `01_CATALOGO.md`, C-CER-PROT).

### MONEYS: datos reales de octubre (Splitwise y Sheet, solo lectura, 20/11/2026)

Solo recuentos y patrones: aquí no se copia ningún importe ni ninguna descripción.

- Splitwise tiene 21 grupos, entre ellos «Mismamente Yo Mismo» (el grupo destino) y «REVOLUT -
  MONEYS» (el grupo de Revolut). Los demás no se nombran aquí: llevan nombres de terceros.
- «Mismamente Yo Mismo», octubre: ≈110 gastos. Hay **una tanda de consolidación de la fase II**
  (descripciones `[Grupo] …` con ids consecutivos, de cinco grupos de origen): la fase II de octubre
  **se ejecutó**.
- En el mismo grupo hay **dos tandas de gastos con la misma fecha y el mismo importe** (≈35 parejas,
  en dos rangos de ids distintos), una con descripciones retocadas a mano y otra en bruto. Es el patrón del
  riesgo de la fase I que documenta MONEYS («duplica gastos si el archivo se vuelve a dejar»):
  **posible importación duplicada de Trade Republic en octubre. Hipótesis**, no conclusión
  (`PREGUNTAS.md`, Q-M3).
- «REVOLUT - MONEYS», octubre: 20 movimientos (sobre todo transferencias y cambios de divisa) que
  **no** están consolidados. Puede ser a propósito: los 7 grupos que filtra la fase II son ids
  literales (`PREGUNTAS.md`, Q-M4).
- Sheet «MONEYS 2026», hoja `MONEYS`, columna `MES` (H): filas de ENERO a SEPTIEMBRE y **una sola
  fila de OCTUBRE**, la última. `FILTROS!A1` = `SEPTIEMBRE`. La fase III de octubre **no** se ha
  ejecutado: una fila suelta no es una exportación de unos 110 gastos. Caso de control de la guía.
- `ARQUITECTURA.md` de MONEYS dice que la cuenta de servicio es **lectora**; `CLAVES-Y-SECRETOS.md`
  (11/11/2026) dice que es **editora** y que la usan n8n y el panel. Manda el segundo, más reciente y
  comprobado en los permisos del Sheet.
- `/api/moneys` del panel respondía **503 «contrato incompleto»** según `ARQUITECTURA.md` § 4
  (`MAPEO_COMPLETO = False`). No comprobado hoy: exige la sesión del panel.

### Claude, Splitwise y Telegram (documentación)

- **Rutinas de Claude Code en la nube**: se disparan por horario, por **llamada a la API** (un
  endpoint y un token por rutina) o por GitHub; corren en la infraestructura de Anthropic con los
  conectores que se elijan, en los planes Pro y Max —
  [code.claude.com/docs/en/routines](https://code.claude.com/docs/en/routines). **Sin confirmar** que
  los conectores de Google Drive o de Notion estén disponibles en una rutina, ni los límites de
  ejecuciones por día. **Hipótesis.**
- **Claude Code sin nadie delante**: `claude setup-token` genera un token OAuth de un año para la
  suscripción, que se pasa en `CLAUDE_CODE_OAUTH_TOKEN` —
  [code.claude.com/docs/en/authentication](https://code.claude.com/docs/en/authentication). En
  **Linux ARM64** hay informes de fallos (la URL de OAuth sale rota, `claude -p` se cuelga), por
  ejemplo [anthropics/claude-code#27405](https://github.com/anthropics/claude-code/issues/27405).
  **Hipótesis a medir** en la línea de independencia del portátil.
- **Cuota de la suscripción**: no hay API oficial. La línea de estado de Claude Code recibe
  `rate_limits` (ventanas de 5 horas y de 7 días) solo dentro de una sesión activa, según informes de
  la comunidad; no he encontrado documentación oficial. **Hipótesis.**
- **API de Splitwise** («Self-Serve API»): para uso personal y no comercial, con límites
  «conservative» y **no publicados** — [dev.splitwise.com](https://dev.splitwise.com/).
- **Telegram**: un bot no ve por la Bot API los mensajes de otros bots
  ([core.telegram.org/bots/faq](https://core.telegram.org/bots/faq)), y los suyos propios no le llegan
  como actualizaciones. En n8n, además, solo cabe un Telegram Trigger por bot (lección de Cerveza,
  `ARQUITECTURA.md` § 13). **Leer Telegram para saber lo que avisó n8n no es viable**: los avisos se
  bifurcan en origen.
- **Web Push en Android**: necesita HTTPS, service worker y permiso del usuario; con claves VAPID
  funciona en todos los navegadores con push —
  [developer.chrome.com](https://developer.chrome.com/blog/web-push-interop-wins). La entrega con la
  pantalla apagada y la app cerrada es lo que promete el modelo de service worker, **no probado
  aquí**: es un hito.
