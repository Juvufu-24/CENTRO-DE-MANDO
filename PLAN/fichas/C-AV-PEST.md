# C-AV-PEST — Avisos (la pestaña troncal)

**Cubre:** C-AV-PEST. Los tipos de aviso están en `C-AV-N8N.md`; lo que suena, en `C-AV-REGLAS.md`.

**Qué ve y qué hace Nieto.** Una lista limpia de lo que ha pasado y pide atención, con el estado de
cada aviso (nuevo, visto, resuelto); la abre, toca un aviso para ver el detalle y lo marca resuelto
cuando lo ha atendido.

**Estados que muestra.**

| Estado | Cómo se ve | Cuándo |
|---|---|---|
| `nuevo` | Punto de color y título en negrita | Acaba de entrar y no se ha abierto |
| `visto` | Sin punto | Al abrir su detalle (no al pasar por la lista) |
| `resuelto` | Atenuado, con la hora y el motivo: «resuelto solo a las 14:05» o «resuelto a mano» | Un error, cuando la siguiente ejecución del mismo proceso termina bien (§ A9); cualquier aviso, a mano |
| Agrupado | «3 errores de FOTOS WEB», con la hora del último | Mismo proceso y tipo en 30 min (§ A9) |
| Lista vacía | «Nada pendiente» (con el filtro «Sin resolver») | C-ARM-PANT |
| Cargando / sin conexión | Esqueleto; o lo último guardado con su hora | C-ARM-PANT, § A12 |

Filtros arriba: **Sin resolver** (por defecto) · Todos · Proyecto · Tipo. El número de la vista
«Avisos» (C-ARM-VISTAS) cuenta los `nuevo`. Orden: sin resolver antes que resueltos; dentro, lo
grave primero y luego lo más reciente. «Sin señal» es el único rojo sólido (colores de la C).

**De dónde sale el dato.** De la tabla `eventos` (§ A4), que alimentan `10.`, `ERRORES MONEYS` y el
`LANZADOR` por la bifurcación de § A10, más la lectura de ejecuciones de n8n cada minuto (§ A6.4) y
los productores propios del Centro (vigilante § A5, salud § A12, cola de Notion § A14). Hoy **no
existe** la pestaña ni la tabla: Telegram es el único sitio donde Nieto ve esto [INV § 10, ERRORES].
Un aviso nace de uno o varios eventos por las reglas de C-AV-REGLAS.

**Qué pasa al tocarlo, paso a paso.**
1. Nieto abre «Avisos»; la pantalla pide `GET /api/avisos?estado=sin_resolver` y se queda escuchando
   `/api/vivo` (§ A1) para que lleguen avisos nuevos sin recargar.
2. Toca un aviso: se abre el detalle (qué proceso, hora de Madrid, resumen, duración, motivo).
   El servidor lo pasa a `visto` y baja el número de la vista.
3. Botones del detalle: **Abrir ejecución** (el `execution_url` del evento; **C-PROC-LOG**), **Ir al
   proceso** (su fila en Procesos) y **Marcar resuelto**.
4. «Marcar resuelto» escribe `resuelto_por = nieto` y un evento en el registro (§ A9). No necesita
   huella: no cambia nada fuera del Centro. Se puede «Reabrir».
5. Un push tocado abre `#/avisos/<id>` (§ A13); si la app está cerrada, la abre en ese detalle.
6. De vuelta: la resolución automática la hace `centro-tareas` al llegar un evento `completado` o
   `sin_pendientes` del mismo proceso posterior al error.

**Piezas que necesita.**
- Entrada y almacén de eventos: § A4 (idempotencia por `id_evento`, retención de 90 días; los avisos
  sin resolver no se borran). Estados y tipos: § A9. Reglas: C-AV-REGLAS.
- Actualización en pantalla: § A1 (SSE, sondeo de 15 s). Push y apertura del aviso: § A13.
- Estados de pantalla: C-ARM-PANT. Sesión: § A2.
- **Propia:** tabla `avisos` (`id`, `tipo`, `proyecto`, `proceso`, `gravedad`, `estado`, `creado_en`,
  `visto_en`, `resuelto_en`, `resuelto_por`, `n_eventos`, `ultimo_evento_id`) y su agrupación.

**Lo que existe hoy y se reutiliza.** El contrato de evento de `10.` (`proceso`, `estado`,
`resumen`, `procesados`, `duracion_segundos`, `execution_url`) (`CERVEZAS CODE\ARQUITECTURA.md` § 13, a confirmar en H0); los estados `iniciado` …
`fallido`. La maqueta C aporta el diseño de la lista. **No existe:** la pestaña, la tabla, la
resolución automática. `ERRORES MONEYS` solo manda «workflow» y «mensaje», sin enlace a la ejecución
[INV, comprobación 1]: en MONEYS «Abrir ejecución» se construye con el id que da la lectura de
ejecuciones (**hipótesis**: se comprueba en el hito H0).

**Lo que hay que construir.**
1. Tabla `avisos` y su generación desde los eventos. *Hecho si:* un evento `fallido` de FOTOS WEB
   crea un aviso `nuevo`; reenviar el mismo `id_evento` no crea otro.
2. Agrupación a 30 min. *Hecho si:* tres fallos de FOTOS WEB en 20 min dan una fila «3 errores» y no
   tres.
3. Resolución automática de errores. *Hecho si:* tras un error, un `completado` posterior del mismo
   proceso deja «resuelto solo a las HH:MM». **Caso de control:** si el `completado` es de otro
   proceso, el error sigue sin resolver.
4. Pantalla de lista y detalle en móvil (360 px) con filtros. *Hecho si:* con 200 avisos, el filtro
   «Sin resolver» enseña solo los pendientes y no hay desplazamiento horizontal.
5. Marcar y reabrir a mano, con registro. *Hecho si:* cada cambio deja evento con la hora.
6. Número de avisos nuevos en la vista, en cada pestaña de proyecto y en el icono de la app.
   *Hecho si:* abrir los avisos nuevos lo baja a 0.
7. «Revisión» (C-AV-REV) y los avisos sin proceso de n8n quedan **sin** resolución automática.
   *Hecho si:* una revisión sigue abierta aunque el proceso termine bien (§ A11.5).

**Seguridad y riesgo.** Solo Nieto entra (§ A2). Los avisos de MONEYS no llevan `resumen` ni
`procesados` (§ A4, P15); el texto de error de n8n puede traer fragmentos de una petición, así que
para MONEYS se guarda **recortado y sin cuerpos** (ver `C-TG.md`). El texto de un emisor se pinta como texto, nunca como HTML (§ A20.10). Riesgo: si se silencia Telegram y
una regla pone un error en «solo registro», el fallo desaparece del radar: C-AV-REGLAS lo impide para
lo grave. Si falla el Centro, Telegram sigue recibiendo lo mismo (§ A10).

**Cómo se prueba sin tocar producción.** Con eventos sintéticos enviados a `POST /api/eventos` de un
entorno local, con proceso `prueba.cm`: error → aviso nuevo; completado → resuelto solo; tres
errores seguidos → agrupados; revisión → no se resuelve. Los avisos de prueba llevan proyecto
`prueba` y se borran. Para el recorrido completo con n8n, el flujo de prueba nuevo de § A18 (H1).

**Depende de / bloquea a.** Depende de: C-ARM-ACCESO, C-ARM-VISTAS, C-ARM-PANT, el almacén de
eventos (§ A4) y C-AV-REGLAS. Bloquea a: C-AV-N8N (todos los tipos), C-TG, C-TRA-AVISOS, C-CER-PROT
(su aviso agrupado), C-REV y la guía de MONEYS.

**Preguntas abiertas.** Sin `Q-` propia. Por [Q-M5](../PREGUNTAS.md): asumo la recomendación
(MONEYS sin números en los eventos). Por [Q-A1](../PREGUNTAS.md): el enlace de un push usa el
dominio que se elija.

**Coste.** Construcción: 4 jornadas (estimación, con la agrupación y la resolución automática).
Recurrente: ninguno (SQLite en el mismo servidor).
