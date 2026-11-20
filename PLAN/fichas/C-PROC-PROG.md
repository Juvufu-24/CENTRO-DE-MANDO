# C-PROC-PROG — Progreso de un proceso en curso y «Detener»

**Cubre:** C-PROC-PROG (barra «38 %») y C-PROC-STOP («Detener»). **Los dos son ❌ «sin origen real»
tal como los dibuja la maqueta.** Esta ficha dice qué se construye en su lugar.

**Qué ve y qué hace Nieto.** Con un proceso en curso ve desde cuándo corre y cuánto suele tardar, y
solo donde de verdad se pueda, puede pararlo.

**Estados que muestra.**
- *Progreso:* «En curso desde 03:00 · lleva 12 min · suele tardar unos 20» → al terminar, «N procesados» (si el evento lo trae) → si pasa de su tiempo máximo, Sin señal. **Sin porcentaje inventado.**
- *Rutinas (C-RUT):* barra de **pasos** real: «paso 2 de 5 · Identificar PDT LISTAR» (§ A8).
- *Detener:* oculto · «Detener» · confirmando · «parando…» · parada confirmada, o «no se pudo parar».

**De dónde sale el dato.** El «38 %» de la maqueta no tiene fuente. `10.` manda `procesados` al
**terminar** (`completado`/`parcial`), no un avance en vivo [INV § 10]; el importador sabe cuántos
archivos mueve por tanda (17 o 20) pero no consta que lo diga antes de acabar [INV § 3]. Lo que sí hay:
la hora de inicio (evento `iniciado`, o `startedAt` de la ejecución en n8n, § A6.4), el
`tiempo_max_min` del registro (§ A3) y la duración típica medida de las ejecuciones pasadas (§ A6.4,
hito H0 punto c). Los pasos de una rutina salen del estado guardado en la base (§ A8).
*Falta en el inventario:* si el aviso `iniciado` del importador o de 4 trae el total de archivos o
de filas. Sin ese total, «17 de 40» de § A15 solo es posible para los **procesados ya hechos**
(17, 34…), no «de 40».

**Qué pasa al tocarlo, paso a paso.**
1. *Progreso:* no se toca; la fila calcula «lleva N min» en el navegador a partir de la hora de inicio, sin pedir nada al servidor cada segundo.
2. *Detener (solo n8n, solo si H0 lo confirma):* `POST /api/procesos/<id>/detener` → huella → el servidor pide a n8n parar **esa ejecución** (id conocido por § A6.4) → vuelve a leer la ejecución → si consta `canceled`, la fila pasa a Error con «parada por Nieto»; si no, «no se pudo parar».
3. Si la ejecución la había lanzado una rutina, la rutina se para en ese paso («parada por Nieto»), sin seguir con el siguiente.
4. **Cola del portátil:** «Cancelar» solo mientras la tarea sigue **en cola**, es decir, antes de que el portátil la recoja. Es real, porque la cola es del Centro.

**Piezas que necesita.** Registro (§ A3), eventos (§ A4), lectura de ejecuciones (§ A6.4), vigilante
(§ A5 punto 3), rutinas (§ A8), reconfirmación (§ A2). **Propia:** el cálculo de «suele tardar»
(mediana de las últimas ejecuciones buenas del mismo proceso; sin historial, no se muestra).

**Lo que existe hoy y se reutiliza.** `procesados` y `duracion_segundos` del contrato de eventos [INV
§ 10]; el historial de ejecuciones de n8n. **No existe:** progreso en vivo, ni una forma confirmada de
parar una ejecución de n8n por la API pública (**hipótesis**: se lee en `/api/v1/docs` de la
instancia, H0), ni de parar una rutina de Claude en la nube o un `claude -p` del portátil [catálogo § 2].

**Lo que hay que construir.**
- «Desde / lleva / suele tardar». *Hecho cuando:* un flujo de prueba de 90 s muestra «lleva N min» correcto y, al terminar, la duración real.
- Barra de pasos de la rutina. *Hecho cuando:* una rutina de prueba de 3 pasos muestra 1 de 3, 2 de 3, 3 de 3.
- **Barra con porcentaje: no se construye** salvo para un proceso que emita `iniciado` con un total y avances. Hoy ninguno consta.
- «Detener» de n8n, **solo tras probarlo**. *Hecho cuando:* H0 para un flujo de prueba largo y la lectura posterior lo da por cancelado. Si el endpoint no existe, se **omite del v1** y el botón no se dibuja.
- «Cancelar de la cola». *Hecho cuando:* una tarea en cola se cancela y el portátil, al conectar, no la recibe.

**Seguridad y riesgo.** Detener **puede dejar trabajo a medias**: la fase III hace `append` sin
comprobar duplicados [INV § MON 3], el importador puede haber movido parte de los archivos [INV § 3]
y el enriquecimiento deja filas en `borrador`. Por eso «Detener» pide la huella, enseña ese riesgo y
deja el evento en el registro (quién, cuándo, proceso). **Alternativa honesta que sí existe hoy:**
apagar el flujo (C-SW-FLUJO) frena los disparos **futuros**, no la ejecución en curso: la interfaz
no debe sugerir lo contrario. En Claude (nube y portátil) no hay parada confirmada: no se ofrece.

**Cómo se prueba sin tocar producción.** Flujo `CM · PRUEBA LARGA` (espera 5 min) en n8n; rutina de
prueba (H2). **Casos de control:** (a) con el flujo de prueba en curso, tras «Detener» la API de
ejecuciones no lo da `running`. Si lo siguiera dando, el botón mentiría. (b) Una fila sin historial
no enseña «suele tardar». (c) Nunca aparece un «%» en una fila que no lo emite.

**Depende de / bloquea a.** Depende de: C-PROC-LISTA, C-PROC-ACC, C-RUT. Bloquea a: nada.

**Preguntas abiertas.** Q-N1 (publicado frente a borrador, afecta a lo que lee n8n). Sin pregunta
propia en `PREGUNTAS.md`: **propuesta** para Nieto, «¿te vale que el v1 no pare nada y sí enseñe
cuánto lleva?». Recomendación: sí, y «Detener» entra si H0 lo confirma.

**Coste.** Progreso y pasos: 1 día (estimación). «Detener» de n8n: 0,5 día si existe el endpoint, 0
si no. Recurrente: cero.
