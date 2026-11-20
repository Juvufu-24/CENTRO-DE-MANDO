# C-PROC-ACC — Acciones de fila: «Lanzar ahora», «Reintentar», «Abrir» y «Ver log»

**Cubre:** C-PROC-ACC (las cuatro acciones de cada fila) y C-PROC-LOG («Ver log»). Qué procesos
tienen botón de lanzar, y con qué parámetros, lo fija cada ficha `C-LAN-*`; esta ficha define el
recorrido común.

**Qué ve y qué hace Nieto.** En el detalle de una fila, pulsa «Lanzar ahora» o «Reintentar» para
poner el proceso a correr, «Ver log» para ver la ejecución concreta, o «Abrir» para ir al sitio donde vive.

**Estados que muestra.** Del botón de lanzar: reposo · **confirmando** (riesgo, y la huella si el
registro dice `reconfirmar: true`) · **lanzando…** (hasta el acuse) · **aceptado** (la fila pasa a
En curso) · **en cola** (motor portátil: «correrá cuando el portátil se encienda, último contacto:
hace 3 h», § A7.2) · **error de lanzamiento** (sin acuse en 60 s, § A5 punto 5) · **bloqueado**
(con motivo: «ya está en curso», «fase bloqueada», «necesita RAMA LOTE encendido») · **no
disponible** (el proceso no tiene entrada invocable). «Reintentar» solo aparece si el último
resultado es Error, Revisión o Sin señal. «Ver log» sin enlace aparece gris con el motivo.

**De dónde sale el dato.** Qué acciones tiene cada proceso: el registro (§ A3: `n8n.accion_puente`,
`lanzar`, `motor`). El enlace de log: `execution_url`, que **ya manda `10.`** en Cerveza (`CERVEZAS CODE\ARQUITECTURA.md` § 13; se confirma en H0);
en MONEYS `ERRORES MONEYS` no lo manda [INV, comprobación 1], pero el Centro conoce el id de
cada ejecución por su lectura (§ A6.4) y compone el enlace (formato de la URL de ejecución:
**hipótesis**, se mira en H0).

**Qué pasa al tocarlo, paso a paso.**
1. «Lanzar ahora»: la página pide `POST /api/procesos/<id>/lanzar`. El servidor comprueba, **justo antes de lanzar**: sesión, huella reciente si hace falta (§ A2), que el proceso **no esté ya en curso** (la nota de `11.` dice que no hay bloqueo [INV § 11]) y, en MONEYS, las reglas de la guía (§ A11.3).
2. Según `motor`: **n8n** → webhook del puente `CM · PUENTE` con la acción y su `lanzamiento_id` (§ A6.1); responde 202 y ejecuta el **mismo destino que ya usa Telegram**. **claude-nube** → llamada al endpoint de la rutina (§ A7.2). **claude-portatil** → apunta la tarea en la cola (§ A7.2).
3. El Centro guarda el evento de lanzamiento y arma un reloj de 60 s para el acuse. Si el acuse no llega: «error de lanzamiento», fila en Sin señal si no hubo ninguna actividad.
4. Al terminar, el puente (o la rutina, o el portátil) manda su evento con el `lanzamiento_id`; la fila pasa a Confirmado, Revisión o Error (C-PROC-LISTA).
5. «Reintentar» = el mismo lanzamiento con **los mismos parámetros** que el fallido (mes, colección). En una rutina, «desde este paso» (§ A8).
6. «Ver log» abre `execution_url` en una pestaña nueva. «Abrir» abre el flujo o la rutina de origen (propuesta de esta ficha; la C no lo define).

**Piezas que necesita.** Puente (§ A6.1) · eventos y `lanzamiento_id` (§ A4) · vigilante, punto 5
(§ A5) · adaptador de Claude (§ A7.2) · reconfirmación (§ A2) · bloqueo de la guía (§ A11.3) · avisos
de acuse (C-AV-LANZ, § A9). **Propias:** el despachador por motor y el estado de lanzamiento de la fila.

**Lo que existe hoy y se reutiliza.** Los destinos que ya llama `11.` (5, importador, 4, 8, 6) y el
`LANZADOR` (fases II, III) con sus entradas exactas [INV, comprobaciones 2 y 3]; `execution_url` de
`10.`. **No existe** un endpoint de la API pública de n8n para ejecutar [INV, n8n 2.x]: de ahí el puente.

**Lo que hay que construir.**
- Despachador por motor. *Hecho cuando:* un proceso de cada motor se lanza desde la misma API y lo único que cambia es el adaptador.
- Rechazo si ya hay una ejecución en curso. *Hecho cuando:* dos pulsaciones seguidas dan un lanzamiento y un «ya está en curso».
- Acuse y error de lanzamiento. *Hecho cuando:* con el puente parado, el botón sale de «lanzando…» a los 60 s con el motivo, y no se queda colgado.
- «Reintentar» seguro. En las fases I y III de MONEYS **no se comprueban duplicados** [INV § MON 1 y 3] y un fallo a medias puede haber escrito parte (**hipótesis**, no medido): su botón exige reconfirmar y enseña ese riesgo. *Hecho cuando:* «Reintentar» la fase III pide la huella y muestra el riesgo de `ya_hecha`.
- Enlace de log de MONEYS. *Hecho cuando:* una ejecución fallida de `2.` abre su ejecución en n8n.

**Seguridad y riesgo.** Las acciones con `reconfirmar: true` (todo lo que gasta cuota, escribe en
Splitwise o en el Sheet, rutinas) piden la huella aunque la sesión siga abierta (§ A2). Secretos: token
del puente en `.env` del Centro y credencial de n8n; tokens de rutina en `.env` (§ A16). Nunca en el
navegador. **El botón no toca ningún interruptor** (P10): si el flujo está apagado y H0 dice que el
puente no puede ejecutarlo, avisa y deja el interruptor al lado. «Ver log» lleva a n8n, que pedirá su
propia entrada (hipótesis: hay autenticación básica configurada [INV, servidor, variables]).
Si el puente cae, el lanzamiento falla en voz alta; Telegram sigue funcionando por separado.

**Cómo se prueba sin tocar producción.** Un flujo nuevo `CM · PRUEBA` que espera 20 s y termina (o
falla a propósito) detrás del puente; una rutina de prueba (H2); una tarea de cola de prueba.
**Casos de control:** (a) lanzar `CM · PRUEBA` dos veces seguidas deja una sola ejecución. (b) Con el
puente despublicado, el botón acaba en error de lanzamiento, no en «lanzando…». (c) «Reintentar»
nunca aparece en una fila Confirmada.

**Depende de / bloquea a.** Depende de: C-PROC-LISTA, C-LAN-N8N y sus hermanos (qué se lanza),
C-ARM-REAUTH, C-MON-BLOQ. Bloquea a: C-RUT, C-RUT-PLAYA (una rutina lanza con este despachador),
C-AV-LANZ.

**Preguntas abiertas.** Q-C1 (sin ella, RAMA LOTE, 9D y 9B no tienen «Lanzar») · Q-M1 (la fase I no
arranca «en un momento») · Q-M2 (fase IV sin JSON) · Q-N3 (el puente, siempre encendido) · Q-C4
(qué tareas van al portátil). *Falta en el inventario:* el formato de la URL de una ejecución de n8n 2.x.

**Coste.** Construcción: 3 a 4 días con el puente (estimación; el puente es una pieza común y se
cuenta aparte). Recurrente: cero; las rutinas gastan cuota de la suscripción (P2).
