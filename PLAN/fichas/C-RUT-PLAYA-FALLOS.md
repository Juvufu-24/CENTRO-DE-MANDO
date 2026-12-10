# C-RUT-PLAYA — «Publicar las fotos de una colección» (parte 2 de 2: si falla a mitad)

**Cubre:** C-RUT-PLAYA (fallos y recuperación). El recorrido está en `C-RUT-PLAYA.md`.

**Qué ve y qué hace Nieto.** Si un paso falla, le suena un aviso «La rutina se ha parado en el paso
N: motivo»; abre la app, ve qué quedó hecho y qué no, y toca «Reintentar desde este paso» o lo deja
para luego.

**Estados que muestra.** «Parada en el paso N» (rojo), «Terminada con avisos» (ámbar), y por paso
«sin confirmación» cuando pasó su `tiempo_max_min` sin evento (C-RUT).

**De dónde sale el dato.** El evento `fallido` o `parcial` del paso (§ A4), el vigilante (§ A5) y la
lectura de ejecuciones (§ A6.4), que ve una ejecución terminada aunque su aviso no llegue.

**Qué pasa al tocarlo, paso a paso.** Por paso: qué falla, en qué estado queda todo y cómo se sigue.
Ningún fallo deshace lo hecho: la rutina se para (`si_falla: parar`, § A8) y avisa.

| Paso | Qué puede fallar | En qué queda | Cómo se sigue |
|---|---|---|---|
| P1 Importar | Drive, o el importador en mitad de una tanda | Las fotos movidas ya están en PDT LISTAR con su prefijo; el resto sigue en el origen | Reintentar P1: el importador lista el origen, así que sigue por donde iba [INV § 3]. **Hipótesis:** que renombrar y mover no deje una foto renombrada sin mover |
| P2 Identificar | Arranque de la rutina, conector de Drive, cuota de Claude agotada, tiempo | No hay `_listado.txt` nuevo; las fotos esperan en PDT LISTAR | Reintentar P2 (más tarde, si es cuota). Si H2 deja la identificación en el portátil, P2 queda «en cola» hasta que se encienda: la playa no funcionaría ese día |
| P3 Dar de alta | 1 no tiene `errorWorkflow` ni avisa [INV § 1]: el fallo solo lo ve el puente, al volver Execute Workflow con error | Parte de las piezas con fila en el Sheet y movidas; otras en PDT LISTAR | Reintentar P3. **Hipótesis:** que 1 no repita lo que ya anotó en `_log.csv`. Si falló entre la fila y el `_log.csv`, podría duplicar una fila |
| P4 Enriquecer | La IA o el PDF en una pieza | Esa pieza en `pendiente_revision`, el resto sigue [INV § 4]; el paso termina `parcial` | **La rutina no se para por un `parcial`**: sigue a P5 y lo cuenta al final. Las fallidas van a C-CER-PROT |
| P5 Subir y sincronizar | Una subida a la web («todo o nada» por pieza) o `/internal/sync` | La pieza fallida en `pendiente_revision`; si falla 6, las subidas hechas siguen en `pdt_publicar` | Reintentar P5: 5 vuelve a coger lo `completo` y 6 lo `pdt_publicar` [INV § 5, 6] |

**Fallos que no son de un paso:**
- **El móvil pierde cobertura:** no pasa nada. La rutina corre en el servidor; el aviso llega
  cuando vuelva la red (caduca a las 24 h, § A9).
- **Se reinicia el Centro:** la rutina está guardada en la base y el paso sigue esperando su evento
  (§ A8). Si el evento llegó mientras estaba caído, el reintento en origen lo vuelve a mandar (§ A4).
- **Se reinicia n8n a mitad de un paso:** la ejecución se pierde y no hay evento. Pasado
  `tiempo_max_min`, el paso queda «sin confirmación» y suena. **No se relanza solo:** Nieto mira la
  ejecución y decide.
- **Un flujo del paso ya corría por su horario** (4 a las 13:00, 5 a las 14:00): el paso espera a
  que termine; si acaba en `confirma.ok` cuenta como el paso, si no lanza el suyo (§ A20.14, C-RUT). *Caso de control:* nunca debe haber dos ejecuciones del mismo
  flujo solapadas en el historial.
- **Alguien lanza lo mismo por Telegram** (11 no tiene freno [INV § 11]): el Centro lo ve en la
  lectura de ejecuciones y espera igual; si se cruzan en el mismo segundo, pueden solaparse. Es un
  riesgo que ya existe hoy entre horarios y Telegram.

**RAMA LOTE, tras medirlo (10/12/2026; manda sobre el párrafo siguiente).** Apagado no se puede llamar
(M-43): tiene que estar encendido, y la rutina no empieza si está apagado alguno de sus flujos o `6. SQL`. Leído su
código: solo tramita lo que está en `_listado.txt` y no en `_log.csv`, así que saltar **antes** de identificar no da de
alta nada de más. Queda una carrera: que su activador de cada hora coincida con el paso de alta y se escriban
piezas repetidas (no medido). Se quita desactivando su nodo «Google Drive Trigger»; lo decide Nieto.

**La carrera de RAMA LOTE (el fallo más serio, y silencioso).** Si 1 está **encendido**, su Drive
Trigger mira PDT LISTAR cada 60 min. Puede saltar **entre P1 y P2**, cuando las fotos ya están pero
el `_listado.txt` es el de la vez anterior. *Falta en el inventario:* qué hace 1 con fotos que no
están en el listado (¿las ignora, las da de alta sin identificar, falla?). Por eso:
- Con Q-C1 (a) y H0 (a) favorable, **lo correcto es que 1 esté apagado**: la rutina lo llama sin
  publicarlo y su Drive Trigger no salta. La comprobación previa avisa si está encendido: «RAMA LOTE
  encendido puede adelantarse a la identificación».
- Si H0 (a) es desfavorable (hay que publicarlo para llamarlo), se propone a Cerveza que, al añadir
  el `executeWorkflowTrigger` (Q-C1), **desactive el nodo Drive Trigger** de 1, o que el flujo no
  haga nada si el `_listado.txt` es más viejo que la foto más nueva. Es trabajo de Cerveza (§ A17).
- Con Q-C1 (b), la carrera es inevitable: otra razón para (a).

**Piezas que necesita.** Las de la parte 1, más el vigilante (§ A5) para «sin confirmación».

**Lo que existe hoy y se reutiliza.** Los estados `pendiente_revision` que ya escriben 4 y 5, y la
pestaña de protocolo (C-CER-PROT), que los recoge sin trabajo nuevo.

**Lo que hay que construir.**
- La regla «`parcial` no para la rutina» en la declaración de P4 y P5. *Hecho:* con un flujo de
  prueba que responde `parcial`, la rutina llega al final y el aviso dice cuántas fallaron.
- El aviso de la comprobación previa sobre RAMA LOTE encendido. *Hecho:* con 1 publicado, la
  rutina no arranca sin que Nieto lo vea.

**Seguridad y riesgo.** El único fallo que puede dejar datos mal es P3 a mitad (fila duplicada en el
Sheet, si la hipótesis falla) y la carrera de RAMA LOTE. Los dos se deciden en H0 y con Cerveza.
Reintentar pide la huella otra vez.

**Cómo se prueba sin tocar producción.** La rutina de prueba de C-RUT con el fallo forzado en cada
paso, el reinicio de `centro-tareas` a mitad y un `parcial`. La idempotencia de 1 y del importador
**no se puede probar sin producción**: se lee en sus JSON en el proyecto Cerveza.

**Depende de / bloquea a.** Igual que la parte 1; además, H0 (a) decide la carrera.

**Preguntas abiertas.** Q-C1. *Falta en el inventario:* si 1 se salta lo que ya está en
`_log.csv`; qué hace 1 con fotos fuera del listado; si el importador puede dejar una foto renombrada
sin mover.

**Coste.** Incluido en C-RUT y en la parte 1.
