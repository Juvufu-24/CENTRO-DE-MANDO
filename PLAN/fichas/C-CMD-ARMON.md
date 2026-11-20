# C-CMD-ARMON — Cerveza · Armonización, puerta 1 y puerta 2

**Cubre:** C-CMD-ARMON1 y C-CMD-ARMON2. Van juntas porque son dos mitades de un mismo trabajo con
Nieto en medio. Recorrido común en `C-CMD.md`.

**Qué ve y qué hace Nieto.** Dos botones seguidos: «Armonización · proponer» (nube) y
«Armonización · aplicar lo aceptado» (portátil). Entre uno y otro, Nieto acepta o rechaza las
propuestas en el LOG DE ARMONIZACIÓN de Notion, como hoy.

**Estados que muestra.** Los de `C-CMD.md` (nube para la 1, portátil para la 2). Bajo el botón 2,
«Última propuesta: martes 11:04» (la hora del último `completado` de la puerta 1). **No** enseña
cuántas propuestas están aceptadas: el Centro no lee ese LOG (ver Preguntas).

**De dónde sale el dato.** Dos tareas de Claude Code, `enabled:false` [INV § Tareas programadas]:

| | Puerta 1 (C-CMD-ARMON1) | Puerta 2 (C-CMD-ARMON2) |
|---|---|---|
| Tarea | `armonizacion-puerta-1-semanal`, cron martes 11:00 (su nombre dice «miércoles») | `armonizacion-puerta-2-semanal`, cron sábado 17:00 |
| Hace | Lee una columna del maestro (FORMA/TAMAÑO) y escribe propuestas en el LOG (Notion). **No escribe en el Sheet** | Aplica lo `Aceptado` del LOG al maestro y lo cierra como `Aplicado`, con copia previa |
| Necesita | Prompt local `prompt_protocolo_armonizacion_v1.md`, lectura del Sheet **por conector**, Notion | Prompt local, **clave de cuenta de servicio local**, Drive `copy_file`, Notion |
| Motor | **nube** | **portátil, con cola** |

*Por qué cada motor.* La puerta 1 solo usa conectores: pasa a una rutina en la nube con el prompt
dentro. La puerta 2 escribe con la clave local, como marcas: se queda en el portátil (**Q-C4**, se
asume (b)). **Ninguna se convierte en skill**, por las mismas razones que marcas: la 1 gana más
siendo rutina (se lanza por API), la 2 seguiría atada a la clave.

**Qué pasa al tocarlo, paso a paso.** *Puerta 1:* huella → rutina `cerveza.armon-proponer` →
propuestas en el LOG → `completado` con el número de propuestas en `resumen`. *Puerta 2:* huella →
cola → el agente ejecuta `claude -p` con el `SKILL.md` de la puerta 2, **fuera de las ventanas de n8n**
que el propio texto cita (como en marcas) → `completado` con cuántas aplicó.

**Piezas que necesita.** § A7.1–A7.2, § A4, § A5, § A2, § A3 (dos entradas). Propias: el prompt de la
rutina de la puerta 1, y la entrada de la puerta 2 en la lista local del agente.

**Lo que existe hoy y se reutiliza.** Los dos `SKILL.md`, el prompt de armonización, la copia previa
de la puerta 2. El LOG de Notion como sitio donde Nieto decide.

**Lo que hay que construir.**

- Rutina de la puerta 1 con conectores de Sheets (lectura) y Notion. *Hecho:* tras lanzarla, el LOG
  tiene propuestas nuevas con la fecha de esa ejecución y **ninguna celda del maestro cambió**
  (comparar la última edición del Sheet antes y después).
- Entrada de la puerta 2 en el agente. *Hecho:* tras un `completado`, las filas `Aceptado` del LOG
  pasan a `Aplicado` y existe la copia previa en Drive.

**Seguridad y riesgo.** La 1 solo escribe en Notion: reconfirmar por cuota. La 2 **escribe en el
maestro**: reconfirmar, y la confirmación lo dice («aplicará lo aceptado en el LOG al Sheet
maestro»). Si la 2 se lanza sin nada aceptado, no hace nada: no es peligroso, solo gasta cuota.

*Caso de control:* Puerta 1: si tras su `completado` hay una celda del maestro editada a esa hora,
la rutina está haciendo de puerta 2 y hay que pararla.

**Cómo se prueba sin tocar producción.** La 1 es de solo lectura sobre el Sheet: se prueba en real.
La 2, primero con `prueba.eco` y luego en real con una sola propuesta aceptada y Nieto delante.

**Depende de / bloquea a.** Depende de `C-CMD.md` y del hito H2 (la 1). No bloquea a nadie.

**Preguntas abiertas.** Q-C4. Contradicciones que hay que aclarar antes de construir (no tienen `Q-`
todavía): **la carpeta de trabajo** de la puerta 1 es `...\Desktop\CLAUDE CODE\CERVEZAS CODE` y la de
marcas `...\CERVEZA\CERVEZAS CODE` [INV]: ¿hay dos copias de `CERVEZAS CODE`? **§ A7.1 supone que el
prompt vive en un repositorio de GitHub: es hipótesis** (§ A20.13); el prompt va dentro de la rutina y
ninguna rutina recibe acceso al repositorio de Cerveza (§ A20.12).
La puerta 2 cita ventanas de n8n antiguas (01 y 12 h) [INV, hipótesis 8]: el agente usará las del
registro, no las del texto. Para enseñar «N propuestas aceptadas» haría falta que la integración de
Notion de solo lectura (§ A14) vea también el LOG: **no se propone en v1**.

**Coste.** Construcción: 1 día (rutina + entrada del agente). Gasto: cuota por pasada (sin medir).
