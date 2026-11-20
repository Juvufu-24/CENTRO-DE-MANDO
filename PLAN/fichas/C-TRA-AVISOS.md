# C-TRA-AVISOS — Avisos de las transcripciones

**Cubre:** C-TRA-AVISOS (vigilancia de la cola de Notion).

**Qué ve y qué hace Nieto.** En Avisos le sale «Transcripción lista» cuando una acaba, y un aviso que
suena cuando una falla o se atasca; toca y abre la página en Notion.

**Estados que muestra.** Los de § A9, con estos avisos:

| Aviso | Cuándo | Suena | Se resuelve |
|---|---|---|---|
| Lista («título → Lecturas pendientes») | `Estado` pasa a `Hecho` | No | Solo, al abrirse (info) |
| Fallida | `Fallido` o `Rechazado`, con el motivo | **Sí** | A mano, o al reenviar el link y llegar `Hecho` |
| Atascada | `En proceso` más de **6 h** | **Sí** | Sola, si pasa a otro estado |
| Falta el formato | `Pendiente de formato` más de **24 h** | No | Solo, cuando pasa a `Hecho` |
| Salud | Ninguna lectura correcta de la cola en 15 minutos (§ A20.9) | **Sí** (C-AV-N8N, salud) | Sola |

**De dónde sale el dato.** La base «Cola de tareas» de Notion, leída desde el servidor cada 5 min con
una integración **solo de lectura** limitada a esa base (§ A14, [Q-T2](../PREGUNTAS.md)). Hoy **no hay
ningún aviso**: el flujo de n8n no avisa (sin `errorWorkflow`), `worker.py` solo escribe en el log, y el
`worker.py` cierra a `Fallido` las `En proceso` de más de 6 h **solo cuando arranca** (una vez al día a
las 08:00, con el portátil encendido) [INV § TRANS]. El servidor ve lo que el portátil no puede ver
cuando está apagado.
**Falta en el inventario:** el nombre de la propiedad donde se escribe el motivo del fallo (¿`Resultado`
u otra?), y cuál enlaza la página de «Lecturas pendientes».
**Contradicción:** la tarea de formato (Cowork `transcripciones`) está **desactivada** desde el
23/09/2026 [INV § TRANS]. Mientras siga así, toda transcripción acabará en `Pendiente de formato` y el
aviso «Falta el formato» saltará con todas. Es lo que hay que ver, no un fallo del aviso.

**Qué pasa al tocarlo, paso a paso.**
1. Cada 5 min `centro-tareas` pide a Notion las filas con `last_edited_time` posterior a la lectura
   anterior (más el recuento de C-TRA-COLA) y compara con `cola_notion` (página, estado, última
   edición, título).
2. **Primera lectura = línea base:** las filas que ya existen no generan aviso (no hay 100 avisos el
   primer día).
3. Cambio a `Hecho` → aviso «Transcripción lista», con el título y el enlace al resultado.
4. Cambio a `Fallido`/`Rechazado` → aviso grave con el motivo. Si el `Rechazado` viene de un envío que
   Nieto acaba de hacer desde «Enviar» (mismo link en `envios`, menos de 2 min), el aviso nace en
   `silencio`: ya lo vio en pantalla (**hipótesis**, depende de poder casar por link).
5. Por cada fila `En proceso` cuya última edición tiene más de 6 h → aviso «atascada». Si luego el
   `worker.py` la cierra a `Fallido`, **es el mismo aviso** (misma página), que pasa a fallida: no suenan
   dos veces.
6. Por cada `Pendiente de formato` de más de 24 h → «falta el formato», sin sonar.
7. Si Notion devuelve error o `429`, reintenta en el siguiente ciclo; a la tercera seguida, aviso de
   salud. Los avisos no se pierden: la lectura siguiente los recupera por `last_edited_time`.

**Piezas que necesita.** § A14, § A9 (tipos «Transcripción terminada / fallida / atascada»), § A16
(token en `.env`), C-AV-PEST y C-AV-REGLAS. **Propias:** tabla `cola_notion`; plantillas de los cuatro
avisos; umbrales (6 h, 24 h, 5 min) en `config/avisos.yaml`, no en código.

**Lo que existe hoy y se reutiliza.** El esquema de estados de la cola y el umbral de 6 h
(`STALE_HOURS=6` en `worker.py`). La lectura de C-TRA-COLA.

**Lo que hay que construir.**
1. Comparador de estados. *Hecho si:* en una base de prueba, pasar una fila de `Pendiente` a `Hecho`
   da un aviso «lista» en la siguiente lectura y **no** otro después.
2. Atascada. *Hecho si:* una fila `En proceso` con la última edición hace 7 h da el aviso, y una de 5 h
   no. **Caso de control:** si salta a las 5 h, usa otra fecha (creación en vez de edición).
3. Fallida. *Hecho si:* una fila a `Fallido` suena y lleva el motivo.
4. Un solo aviso por página. *Hecho si:* atascada → `Fallido` produce un aviso, no dos.
5. Falta el formato. *Hecho si:* una fila de 25 h sale; una de 23 h no.
6. Línea base y reintentos. *Hecho si:* la primera lectura con 40 filas viejas crea 0 avisos; cortando
   la red 20 min y volviendo, no se pierde ningún cambio.

**Seguridad y riesgo.** La integración lee **títulos de transcripciones**, no transcripciones enteras
si se limita a la base (la página enlazada vive en otra); es de solo lectura. Si el token se filtra,
solo se lee la cola. Riesgo: fecha de edición por una edición manual de Nieto en Notion (la fila
«rejuvenece»): se acepta. Si el Centro cae, el `worker.py` y las filas siguen igual: solo se pierden los
avisos hasta que vuelva y relea.

**Cómo se prueba sin tocar producción.** Una base de Notion de prueba y su integración, con filas
fabricadas en cada estado; los umbrales en `config` se bajan a minutos. Casos de control: `Hecho` de
hace un mes (sin aviso), fila `En proceso` de 5 h y de 7 h. Sobre la cola real, solo lectura.

**Depende de / bloquea a.** Depende de: C-TRA-COLA (la lectura), C-AV-PEST, C-AV-REGLAS,
[Q-T2](../PREGUNTAS.md). Bloquea a: poder fiarse de que una transcripción fallida se vea sin abrir
Notion. Y sugiere activar C-CMD-FORMATO (otra ficha): sin esa tarea, los avisos de formato no se cierran.

**Preguntas abiertas.** [Q-T2](../PREGUNTAS.md) (integración de lectura: sin ella, esta ficha no se
construye). [Q-T1](../PREGUNTAS.md) (no cambia los avisos).

**Coste.** Construcción: 2 jornadas (estimación), más 1 con C-TRA-COLA si se hacen juntas. Recurrente:
ninguno.
