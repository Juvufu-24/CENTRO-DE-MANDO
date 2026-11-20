# C-CMD — Botón de comando de Claude (el adaptador visto desde la pantalla)

**Cubre:** el recorrido común de C-CMD-IDENT, C-CMD-MARCAS, C-CMD-ARMON1, C-CMD-ARMON2 y
C-CMD-FORMATO (y de cualquier tarea de Claude futura). C-CMD-FOTO no lo usa (pasa a n8n) y
C-CMD-PANEL queda fuera de v1. Cada tarea tiene su ficha; aquí solo lo que comparten. No es una
fila del catálogo: es la ficha de familia.

**Qué ve y qué hace Nieto.** Un botón por tarea, con una etiqueta de dónde corre («nube» o
«portátil»); lo toca, confirma con la huella, y el botón le va diciendo dónde está la tarea hasta
que termina bien, a medias o mal.

**Estados que muestra.**

| Estado | Motor | Qué se ve | Mapa a C-PROC-EST |
|---|---|---|---|
| Reposo | los dos | «Lanzar» · etiqueta del motor · «última vez: hace 2 días, bien» | Confirmado / Programado |
| Confirmación | los dos | Qué hace, qué toca (Drive, Notion, Sheet), que gasta cuota, huella (§ A2) | — |
| Arrancando | nube | «Pidiendo la rutina a la nube…» (hasta el acuse de la API) | En curso |
| Corriendo | nube | «Corriendo en la nube desde 10:42» | En curso |
| En cola | portátil | «En cola: correrá cuando el portátil se encienda (último contacto: hace 3 h)» · «Quitar de la cola» | Programado |
| Recogida | portátil | «El portátil la recogió a 10:50» → «Corriendo en el portátil» | En curso |
| Esperando turno | portátil | «En cola detrás de *Protocolo de marcas*» (el agente corre una a una) | Programado |
| Hecho | los dos | «Hecho a las 11:03 · resumen» (el `resumen` del evento) | Confirmado |
| A medias | los dos | `parcial`: «Terminó con avisos · ver detalle» | Revisión |
| Error | los dos | `fallido` o fallo del disparo, con el motivo y «Reintentar» | Error |
| Sin señal | los dos | Pasó `tiempo_max_min` desde «corriendo» sin evento final (§ A5) | Sin señal |
| Caducada | portátil | En cola más de 24 h sin recoger: «No se ejecutó: el portátil no se encendió». No suena | Error (gris) |
| Ocupado | los dos | Gris: «Ya está en curso» (el Centro no lanza dos veces lo mismo, § A6.1) | — |

**De dónde sale el dato.** El motor y los tiempos, del registro (§ A3, `motor: claude-nube` o
`claude-portatil`, `confirma.tiempo_max_min`). El estado, de la tabla de lanzamientos y de los
eventos (§ A4) que mandan la rutina o el agente. «Último contacto», del latido del agente (§ A12).
Hoy no existe nada de esto: las tareas son de Claude Code / Cowork, todas `enabled:false`, y no
avisan a nadie [INV § Tareas programadas].

**Qué pasa al tocarlo, paso a paso.**

*Nube (§ A7.2).* (1) Huella. (2) El servidor crea `lanzamiento_id` y llama al endpoint de la rutina
con su token, pasando el `lanzamiento_id` y los parámetros como un **bloque JSON aparte**, con tipos y listas
cerradas; el prompt de la rutina dice que lea solo ese bloque como datos (§ A20.10). (3) Acuse de la API →
«Corriendo». (4) Al empezar y al terminar, la rutina hace `POST /api/eventos` con su token de
emisor. (5) El evento final cambia el botón y genera el aviso (C-AV-CLAUDE). (6) Sin evento en
`tiempo_max_min` → «Sin señal».

*Portátil (§ A7.2).* (1) Huella. (2) El servidor deja la tarea en la cola. (3) El agente del
portátil (tarea de Windows al iniciar sesión y cada 10 min, como «Worker Transcriptor»
[INV § TRANS]) pide `GET /api/portatil/tareas` con su token; cada petición es su latido. (4) Si hay, la reclama
(plazo de 30 min, con latido; si vence, vuelve a la cola una vez; en cola caduca a las 24 h: § A19.9),
valida los parámetros contra su lista local y ejecuta `claude -p` con la sesión de la suscripción. (5) Manda `iniciado` y, al
terminar, el evento final con `resumen` (las primeras líneas de la respuesta final) y
`duracion_segundos`. (6) Si no pudo enviarlo, lo guarda en un archivo y lo reintenta (§ A4.4).

**Regla de seguridad del agente (§ A19.9):** el servidor solo manda **el id del proceso y los parámetros ya
validados**. El texto del prompt y la carpeta de trabajo viven en una **lista local del portátil**
(`proceso → carpeta, archivo de prompt`). Así, alguien que tomara el servidor no podría hacer que el
portátil ejecute lo que quiera: solo lo que ya está en esa lista.

**Piezas que necesita.** Registro (§ A3), almacén de eventos y su entrada (§ A4), vigilante
(§ A5), adaptador de Claude (§ A7.1, § A7.2), reconfirmación (§ A2), salud del motor «portátil» y
«Claude en la nube» (§ A12), secretos (§ A16). Propia: la **tabla de la cola** (`lanzamiento_id`,
proceso, parámetros, estado `en_cola | recogida | terminada | caducada | quitada`, horas).

**Lo que existe hoy y se reutiliza.** Los prompts y los `SKILL.md` de las tareas programadas
[INV § Tareas programadas]; el patrón de tarea de Windows del worker de Transcripciones; el
contrato de eventos de `10.` [INV § 10].

**Lo que hay que construir.**

- Cola y sus estados en el servidor. *Hecho:* una tarea en cola se ve en pantalla y «Quitar de la
  cola» la borra antes de que la recoja el agente; después ya no se puede quitar.
- Agente del portátil (script + tarea de Windows + lista local). *Hecho:* con el portátil
  encendido, una tarea lanzada desde el móvil pasa a «recogida» en ≤ 10 min y su evento final llega.
- Disparo de rutinas en la nube. *Hecho:* una rutina de prueba lanzada desde el Centro manda su
  `completado` con el mismo `lanzamiento_id` (hito H2).
- Caducidad de la cola a las 24 h (provisional). *Hecho:* una tarea con 24 h en cola pasa a
  «caducada» y no se ejecuta aunque el portátil se encienda después.

**Seguridad y riesgo.** Todo lanzamiento gasta cuota → `reconfirmar: true` (§ A2). Tokens: uno por
rutina en `/opt/centro/.env`; token de emisor del agente en una variable de entorno del portátil y
su hash en `.env` (§ A16). Si el portátil se apaga a mitad: la tarea queda «corriendo» hasta
`tiempo_max_min` y sale «Sin señal»; **no se reintenta sola** (podría escribir dos veces).

*Caso de control:* Lanzar una tarea de portátil con el portátil apagado: debe quedar «En cola» y
**no** «Sin señal». Si saliera «Sin señal», el vigilante estaría contando el tiempo desde el
lanzamiento y no desde la recogida.

**Cómo se prueba sin tocar producción.** Una tarea de prueba `prueba.eco` (en la lista local y en
una rutina de prueba) que solo responde «hola» y manda sus eventos. Ninguna tarea real hasta que
el eco pase en los dos motores.

**Depende de / bloquea a.** Depende de C-ARM-REAUTH, C-ARM-PIE (latido), C-AV-CLAUDE, C-AV-LANZ.
Bloquea a C-CMD-IDENT, C-CMD-MARCAS, C-CMD-ARMON1/2, C-CMD-FORMATO, C-RUT-PLAYA, C-PROC-ACC.

**Preguntas abiertas.** Q-C4 (qué tareas pueden ir a la nube), Q-A6 (cuota: se asume quitarla).
Hito H2 (§ A18): si una rutina no tiene conectores, sus tareas pasan a la cola del portátil.

**Coste.** Construcción: 2–3 días (cola y agente) + 1 día (disparo de rutinas). Gasto recurrente:
cuota de la suscripción por cada ejecución (sin medir); ningún coste de API ni de servidor nuevo.
