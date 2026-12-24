# C-CMD-MARCAS — Cerveza · Protocolo de marcas

> **Sustituida el 24/12/2026** por el paso 5 de `PLAN/06_TRAMO_4_PASO_A_PASO.md`: propone Claude en la nube, sin tocar el
> Sheet. Lo de abajo describe la tarea del portátil, que sigue apagada.

**Cubre:** C-CMD-MARCAS. Recorrido común en `C-CMD.md`.

**Qué ve y qué hace Nieto.** Un botón «Protocolo de marcas» (etiqueta «portátil»); lo toca, confirma
con la huella y ve «En cola: correrá cuando el portátil se encienda»; cuando termina, el resumen de
la pasada.

**Estados que muestra.** Los del portátil en `C-CMD.md`. Propio: «Esperando a que pase la ventana
de n8n» si el agente la recoge dentro de una hora en que el protocolo no debe escribir (ver abajo).

**De dónde sale el dato.** Tarea de Claude Code `protocolo-marcas-semanal`, cron martes 10:00,
**`enabled:false`**, última ejecución 17/11/2026 (probablemente a mano) [INV § Tareas programadas,
hipótesis 10]. Normaliza MARCA en el Sheet maestro, concilia la Biblioteca de Notion, propone
candidatos y aplica solo los niveles A/B y lo `Aceptado`. Deja una fila en el LOG DE MARCAS de
Notion. Carpeta de trabajo `...\CERVEZA\CERVEZAS CODE`. No escribe en las horas de n8n 02, 03, 04,
13, 14 y 15 [INV].

*Motor: portátil, con cola.* Lo que necesita de verdad: el prompt local
`prompt_protocolo_marcas_v1.md`, **la clave de la cuenta de servicio local** y Python para firmar y
escribir celdas, más Drive (`copy_file`, copia previa) y Notion [INV]. Lo que lo ata al portátil
es la clave, no la GPU ni Chrome. **No pasa a la nube** mientras Nieto no decida que esa clave
viaje (**Q-C4**, se asume (b)). **No se convierte en skill:** seguiría necesitando la clave local y
el portátil encendido; la skill no gana nada sobre la tarea que ya existe.

**Qué pasa al tocarlo, paso a paso.** (1) Huella. (2) Cola. (3) El agente la recoge y ejecuta
`claude -p` en la carpeta `CERVEZAS CODE` con el texto del `SKILL.md` de la tarea programada (no se
reescribe). (4) Si la hora cae en una ventana de n8n, **el agente espera** a que termine antes de
lanzar `claude -p`, y lo comunica como `esperando` (§ A4). (5) Al terminar manda `completado` con las
primeras líneas de la respuesta final como `resumen`; `fallido` si `claude -p` sale con error.

**Piezas que necesita.** § A7.1–A7.2, § A4, § A5, § A2, § A3 (entrada `cerveza.marcas-protocolo`,
`motor: claude-portatil`). Propia: la **lista de ventanas** de n8n en la lista local del agente
para este proceso.

**Lo que existe hoy y se reutiliza.** El `SKILL.md` de la tarea, su prompt, su script de Python y
su copia previa con `copy_file`. La tarea programada sigue desactivada: el Centro **no la
reactiva** (sería cambiar algo por su cuenta).

**Lo que hay que construir.**

- Entrada en la lista local del agente (carpeta, prompt, ventanas). *Hecho:* lanzada desde el móvil
  a las 14:30, pasa a `esperando` y empieza después de las 16:00.
- Declaración en el registro, `tiempo_max_min` provisional 45. *Hecho:* tras una ejecución real se
  fija con la duración medida.
- *Hecho global:* tras un `completado` hay una fila nueva en el LOG DE MARCAS con la fecha de esa
  pasada.

**Seguridad y riesgo.** **Escribe en el Sheet maestro**: reconfirmar con huella (§ A2), y el aviso
de confirmación lo dice. La clave de la cuenta de servicio **no sale del portátil** ni pasa por el
Centro. Si el portátil se apaga a mitad: «Sin señal» y **sin reintento solo**; la copia previa del
propio protocolo permite volver atrás. Token de emisor del agente: variable de entorno del portátil
(§ A16).

*Caso de control:* Un `completado` sin fila nueva en el LOG DE MARCAS es un fallo: el agente
estaría dando por buena la salida de `claude -p` sin que el protocolo terminara.

**Cómo se prueba sin tocar producción.** Primero con `prueba.eco` (ver `C-CMD.md`). Después, una
ejecución real con Nieto delante, el martes y fuera de ventanas, que es lo que ya hace a mano hoy.
**Falta en el inventario:** si el prompt tiene un modo «solo proponer, no aplicar» que sirva de
ensayo (el prompt no se leyó).

**Depende de / bloquea a.** Depende de `C-CMD.md`. No bloquea a nadie. Relacionado con C-LAN-CER-MARCAS
(el flujo 8 de n8n, que **es otra cosa**: publica los artículos aprobados en la web).

**Preguntas abiertas.** Q-C4 (con (c), la escritura pasa al conector de Sheets y la tarea se va a la
nube; trabajo de Cerveza). Si Nieto quiere que vuelva a correr los martes, el horario vive en el
registro y **solo encola**: con el portátil apagado, caduca (falta decidirlo).

**Coste.** Construcción: medio día sobre la cola. Gasto: cuota por pasada (sin medir). Sin API de
pago.
