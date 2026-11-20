# C-CMD-FORMATO — Transcripciones · Dar formato a lo transcrito

**Cubre:** C-CMD-FORMATO. Recorrido común en `C-CMD.md`.

**Qué ve y qué hace Nieto.** Un botón «Dar formato a lo transcrito» (etiqueta «nube») con «3
esperando formato» al lado; lo toca, confirma, y cada transcripción formateada aparece como
«Transcripción lista» en la pestaña de avisos.

**Estados que muestra.** Los de la nube en `C-CMD.md`. Propios: «Nada que formatear»
(`sin_pendientes`) si no hay filas en `Pendiente de formato`; «A medias» (`parcial`) si formateó
menos de las que había.

**De dónde sale el dato.** Tarea de Cowork `transcripciones`, cron 09:00, **`enabled:false`**, última
ejecución 23/09/2026, marcada `migratedToRemote` (con un disparador remoto). Coge filas `Pendiente
de formato` de la «Cola de tareas», crea su página en «Lecturas pendientes», enlaza en `Resultado` y
marca `Hecho`; solo con conectores de Notion [INV § TRANS]. **Desalineada:** su paso 1 manda leer
`COWORK_TAREA_FORMATO.md` del disco del portátil, que un disparador remoto no tiene, y procesa una
fila por vez mientras ese archivo dice hasta 20 [INV, hipótesis 7]. El recuento «3 esperando» sale
de la vigilancia de la cola (§ A14).

*Motor: nube.* Lo que necesita de verdad: **solo Notion** (leer y escribir). Ni GPU ni archivos:
la GPU es del paso anterior (`worker.py`). Basta con meter el texto de `COWORK_TAREA_FORMATO.md` en
el prompt de la rutina (§ A7.1). **No se convierte en skill:** es una tarea sin conversación.

**Qué pasa al tocarlo, paso a paso.** (1) Huella. (2) Rutina `transcripciones.formato` (§ A7.2).
(3) Procesa hasta N filas (propuesta: 5 por ejecución, para caber en el tiempo máximo; ver
Preguntas). (4) Manda `completado`, `parcial` o `sin_pendientes` con `procesados`. (5) La vigilancia
de la cola ve las filas pasar a `Hecho` y emite «Transcripción lista: título» (§ A14).

**Piezas que necesita.** § A7.1–A7.2, § A4, § A5, § A2, § A3; § A14 para el recuento y los avisos.
Propia: el prompt de la rutina, que unifica la `SKILL.md` de Cowork y `COWORK_TAREA_FORMATO.md`.

**Lo que existe hoy y se reutiliza.** El texto de las dos instrucciones; las bases «Cola de tareas» y
«Lecturas pendientes». El aviso «falta el formato» (> 24 h en `Pendiente de formato`, § A14) lleva
un atajo a este botón.

**Lo que hay que construir.**

- Rutina con conector de Notion (lectura y escritura) y prompt unificado. *Hecho:* con 2 filas en
  `Pendiente de formato`, una ejecución deja 2 páginas nuevas en «Lecturas pendientes», las 2 filas
  en `Hecho` con su enlace en `Resultado`, y `procesados = 2`.
- Declaración en el registro, `tiempo_max_min` provisional 20. *Hecho:* fijado con la duración medida.
- Retirar la tarea de Cowork desalineada (la apaga Nieto o queda apagada, como hoy; Q-T6). *Hecho:* solo
  existe un camino que formatea; nunca dos a la vez sobre la misma fila.

**Seguridad y riesgo.** Reconfirmar por cuota. Escribe solo en Notion. Riesgo: que corran la tarea
vieja y la rutina a la vez y dupliquen páginas: por eso el último punto. La integración de lectura
del Centro (§ A14) **no** sirve para escribir: la escritura la hace el conector de la rutina.

*Caso de control:* Tras un `completado` con `procesados = N`, las filas en `Pendiente de formato`
deben bajar exactamente N y deben llegar N avisos «Transcripción lista» de la vigilancia. Si llegan
menos avisos que `procesados`, o la rutina cuenta mal o marca `Hecho` sin enlace.

**Cómo se prueba sin tocar producción.** Una fila de prueba en la cola (un texto corto ya
«transcrito», puesta a mano en `Pendiente de formato`) y una sola ejecución con N = 1. La página
resultante se borra después a mano.

**Depende de / bloquea a.** Depende de `C-CMD.md`, hito H2 y C-TRA-AVISOS (§ A14). No bloquea a nadie.

**Preguntas abiertas.** Q-T2 (integración de lectura, para el recuento), Q-T6 (tarea apagada). **Falta en el inventario:**
qué es hoy el disparador remoto de la tarea migrada (si ya es una rutina reutilizable o un resto de
la migración). Por decidir, sin `Q-` todavía: (a) cuántas filas por ejecución; (b) si la rutina debe
volver a correr cada día a las 09:00 (como el cron original) o solo con el botón. Se asume **solo
con el botón** en v1, más el atajo del aviso «falta el formato».

**Coste.** Construcción: medio día. Gasto: cuota por ejecución, proporcional al texto formateado.
