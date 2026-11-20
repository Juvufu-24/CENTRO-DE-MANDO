# C-TRA-COLA — La cola pendiente (acceso directo a Notion)

**Cubre:** C-TRA-COLA.

**Qué ve y qué hace Nieto.** En Transcripciones, una tarjeta «Cola: 3 pendientes · la más antigua, hace
2 días» y un botón que abre en Notion la vista de lo `Pendiente`.

**Estados que muestra.**

| Estado | Cómo se ve |
|---|---|
| Reposo | «3 pendientes · más antigua hace 2 d», más «1 en proceso» y «2 esperando formato» si los hay |
| Cola vacía | «Cola vacía» (sin la «más antigua») |
| Sin lectura | Solo el botón, con «Sin recuento: falta la integración de Notion» ([Q-T2](../PREGUNTAS.md)) |
| Lectura vieja | El último recuento con su hora («de las 09:42») y tono atenuado (C-ARM-PANT) |
| Error de Notion | Lo último bueno + aviso de salud si no hay una lectura correcta en 15 minutos (§ A20.9; C-AV-N8N, tipo salud) |

**De dónde sale el dato.** De la base «Cola de tareas» de Notion, que escribe el webhook
`/webhook/cola-transcripcion` y lee `worker.py` [INV § TRANS]. Estados reales: `Pendiente`,
`En proceso`, `Pendiente de formato`, `Hecho`, `Fallido`, `Rechazado`. Hoy el recuento **no existe** en
ningún sitio visible; Nieto abre Notion a mano. Los números salen de la **misma lectura de 5 minutos**
que usa C-TRA-AVISOS (§ A14), no de otra. «Más antigua» = el `created_time` de la página `Pendiente`
más vieja (Notion lo da en cada página; **hipótesis** hasta verlo en la base real).
**Falta en el inventario:** la URL de la vista (la da Nieto, [Q-T2](../PREGUNTAS.md)) y el nombre exacto
de la propiedad `Estado`.
**Contradicción a comprobar antes de construir:** el inventario dice que la versión del flujo guardada
a mano (b) apunta a la base que en `worker.py` es `QUEUE_DATA_SOURCE_ID`, y que el flujo vivo (a) apunta
a **otra** [INV § TRANS]. Si es así, el webhook y el worker no hablan de la misma cola y el Centro
tiene que leer la del worker. Se resuelve mirando las dos bases al empezar.

**Qué pasa al tocarlo, paso a paso.**
1. `centro-tareas` (cada 5 min) hace una consulta de lectura a la base: cuenta por `Estado` y toma la
   fecha de la `Pendiente` más vieja. Guarda el resultado en `cola_notion_resumen` con su hora.
2. La pantalla de Transcripciones pide `GET /api/cola` y se actualiza por `/api/vivo` (§ A1).
3. Nieto toca «Abrir la cola»: el navegador abre la URL de la vista. En Android, un enlace de Notion
   suele abrir la app de Notion si está instalada (**hipótesis**, se comprueba en el móvil).
4. Mientras el botón no tenga URL (Q-T2 sin contestar), el botón se oculta; el recuento se ve igual.

**Piezas que necesita.** § A14 (lectura de la cola cada 5 min, integración de solo lectura limitada a
la «Cola de tareas»); § A16 (token de esa integración en `/opt/centro/.env`); C-ARM-PANT; el número «En
cola» de C-CAB-TRA, que sale de esta misma tabla. **Propia:** tabla `cola_notion_resumen`.

**Lo que existe hoy y se reutiliza.** La base «Cola de tareas» y su flujo de estados, tal cual. El
`worker.py` no se toca. **No existe:** la integración de lectura, ni la lectura periódica.

**Lo que hay que construir.**
1. Lectura agregada de la cola. *Hecho si:* con 3 filas `Pendiente`, 1 `En proceso` y 2 `Pendiente de
   formato` en una base de prueba, la tarjeta dice exactamente eso. **Caso de control:** si cuenta
   `Hecho` o `Fallido` como pendientes, el filtro está mal.
2. Tarjeta con sus cinco estados. *Hecho si:* parando la red del servidor de pruebas sale «lectura
   vieja» con la hora y no un cero.
3. Botón «Abrir la cola» con la URL de Nieto. *Hecho si:* abre la vista de `Pendiente` y no la base
   entera.
4. Que el recuento y los avisos (C-TRA-AVISOS) **usen una sola consulta**. *Hecho si:* el registro del
   servidor muestra una consulta cada 5 min, no dos.

**Seguridad y riesgo.** La integración es **de solo lectura y solo de esa base**: si se filtrara, solo
daría los títulos de la cola. No hay acción de riesgo en esta tarjeta; abrir un enlace no cambia nada.
Si Notion cae, el Centro muestra lo último con su hora. El límite de Notion (unas 3 peticiones por
segundo) está lejos de una consulta cada 5 min.

**Cómo se prueba sin tocar producción.** Una base de Notion de prueba con el mismo esquema, una
integración de prueba solo lectora y filas en cada estado. En la real, solo la lectura (no escribe).
Caso de control: una fila `Hecho` de hace un mes no debe cambiar «más antigua».

**Depende de / bloquea a.** Depende de: [Q-T2](../PREGUNTAS.md), C-ARM-PANT, C-ARM-VISTAS (la pestaña
Transcripciones). Bloquea a: C-CAB-TRA («En cola», «Esta semana»; «Minutos» no existe en la cola y es
de otra ficha) y comparte lectura con C-TRA-AVISOS.

**Preguntas abiertas.** [Q-T2](../PREGUNTAS.md) (URL de la vista e integración de lectura: sin ella, solo
botón y sin recuento).

**Coste.** Construcción: 1 jornada (estimación), comparte lectura con C-TRA-AVISOS. Recurrente:
ninguno (la API de Notion no se cobra aparte).
