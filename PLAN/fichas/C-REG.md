# C-REG — Registro («hoy y ayer»)

**Qué ve y qué hace Nieto.** En la vista «Registro» lee, de más reciente a más antiguo, qué ha pasado hoy y ayer (hora, proceso, proyecto, resultado), y puede tocar una línea para ver su detalle y su log.

**Estados que muestra.** Lista con filas por **ejecución** (el resultado final; el detalle despliega
`iniciado`, `esperando`… de la misma ejecución) · cargando (esqueleto) · **vacío** («nada registrado
hoy») · error de lectura (lo último guardado, con su hora) · «ver más antiguos» (hasta 90 días,
la retención de § A4). Resultado de cada fila: Confirmado · Revisión · Error · Sin señal · En curso,
con los mismos colores que C-PROC-EST. Filtros: pestaña de proyecto, resultado y buscador.

**De dónde sale el dato.** De la tabla `eventos` (§ A4), de solo añadir: eventos de `10.`, de
`ERRORES MONEYS` y del `LANZADOR` (bifurcados, § A10), eventos mínimos de la lectura de ejecuciones
(§ A6.4), `sin_senal` (§ A5), acuses de lanzamiento (§ A6.1), rutinas de Claude y portátil (§ A7.2).
Además, lo que Nieto hace y el servidor registra: desbloqueos (§ A11.4), resoluciones a mano (§ A9) y
consultas del canal de Splitwise, **solo** consulta, skill, hora, duración y éxito (§ A7.4). Hoy no
existe: antes del Centro no hay almacén; lo más cercano son los mensajes de Telegram, que no se pueden
leer [INV, Telegram].

**Qué pasa al tocarlo, paso a paso.**
1. La vista pide `/api/registro?desde=…&proyecto=…`: el servidor lee `eventos`, agrupa por ejecución (`id_evento` = `<id de ejecución>:<estado>`, § A4) y devuelve filas ya en hora de Madrid. «Hoy» y «ayer» se cortan por **medianoche de Madrid**, no UTC.
2. Entrada nueva: el SSE `/api/vivo` empuja la fila arriba; si la página está en «ver más antiguos» no salta.
3. Tocar una fila despliega el detalle (resumen, procesados, duración) y el enlace al log (C-PROC-LOG).
4. No tiene botones de acción: **es historia**. «Resolver» y «Reintentar» viven en avisos y en la lista.

**Piezas que necesita.** Eventos y su entrada (§ A4) · lectura de ejecuciones (§ A6.4, también como
respaldo cuando falta el evento) · vigilante (§ A5) · SSE (§ A1) · retención 90 días (§ A4) · filtros
comunes con C-PROC-LISTA. **Propia:** el agrupado por ejecución y el paginado.

**Lo que existe hoy y se reutiliza.** El contrato de eventos de `10.` (campos `proceso`, `estado`,
`resumen`, `procesados`, `duracion_segundos`, `execution_url`) (`CERVEZAS CODE\ARQUITECTURA.md` § 13; se confirman en H0, § A20.13). Nada más: **el registro empieza
vacío**. Para no abrir con una pantalla en blanco, la primera lectura puede traer las ejecuciones de n8n
de las últimas 48 h como eventos mínimos (**hipótesis**: paginación del historial, se mira en H0).

**Lo que hay que construir.**
- Vista y `/api/registro` con filtros. *Hecho cuando:* un evento a las 00:30 de Madrid del 21/11 (23:30 UTC del 20/11) aparece en «hoy 21/11» y no en «ayer».
- Agrupado por ejecución. *Hecho cuando:* `iniciado` + `completado` de la misma ejecución son **una** fila, y un `completado` sin `iniciado` también sale.
- **Privacidad de MONEYS.** *Hecho cuando:* las filas de MONEYS no llevan `resumen` ni `procesados`; tampoco el detalle ni la API (P15, Q-M5). Y las consultas de Splitwise no guardan ninguna respuesta (§ A7.4).
- Todo texto de un emisor (`resumen`, motivos) se pinta como texto, nunca como HTML (§ A20.10).
- Recorte de `resumen` en la entrada (500 caracteres). `10.` ya enmascara tokens [INV § 10]; el Centro lo vuelve a comprobar para eventos de otros emisores. *Hecho cuando:* un `resumen` con una cadena que parece un token se guarda enmascarado.
- «Registro de lo que hace Nieto»: interruptores, desbloqueos, revisiones cerradas, avisos resueltos a mano. *Hecho cuando:* cada uno deja su línea con hora y resultado.

**Seguridad y riesgo.** Requiere sesión. No guarda contenido de Splitwise (P15). El registro **no es
editable**: ni borrar ni corregir líneas; lo único que se retira es lo que supera los 90 días, salvo
avisos sin resolver (§ A4). Si el almacén falla, la vista dice «sin lectura» y no inventa filas.
Crecimiento: una línea por ejecución, no por sondeo; **hipótesis**, a medir en H0 contando las
ejecuciones diarias de n8n (el `Gmail Trigger` sondea cada minuto [INV § 0.4], pero un sondeo sin
correo no suele crear ejecución; no comprobado).

**Cómo se prueba sin tocar producción.** Base de prueba con eventos sintéticos de los tres proyectos y
un reloj inyectado; envío de un evento repetido con el mismo `id_evento`. **Casos de control:** (a)
el mismo evento mandado dos veces es **una** línea (idempotencia, § A4); si salieran dos, el reintento
de origen duplicaría. (b) Una ejecución terminada en n8n sin evento acaba en el registro como línea
mínima en el minuto siguiente. (c) `grep` de un importe de Splitwise en `/data` y en los logs: cero.

**Depende de / bloquea a.** Depende de: eventos (§ A4), C-PROC-LISTA (filtros), C-AV-N8N (bifurcación
en `10.`). Bloquea a: nada. Convive con C-AV-PEST: el registro es **todo lo ocurrido**; los avisos son
**lo que requiere atención**, con estado.

**Preguntas abiertas.** Q-M5 (cifras de MONEYS) · Q-A2 (cómo llegan los eventos de n8n al Centro).
Los eventos de acciones de Nieto (interruptor, desbloqueo, revisión cerrada, resuelto a mano,
lanzamiento, consulta) están en § A19.4. *Falta en el
inventario:* ejecuciones diarias de n8n.

**Coste.** 1,5 a 2 días (estimación). Recurrente: SQLite pequeña (90 días de líneas de texto); cero.
