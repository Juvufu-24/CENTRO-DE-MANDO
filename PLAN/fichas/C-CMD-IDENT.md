# C-CMD-IDENT — Cerveza · Identificar fotos de PDT LISTAR

**Cubre:** C-CMD-IDENT. Recorrido común en `C-CMD.md`.

**Estado (10/12/2026).** Construida la parte del Centro; falta que Nieto cree la rutina y la pruebe
(`GUIA_TAREAS_NIETO.md` T14). Manda sobre lo de abajo: el texto vive en `rutinas-claude/identificar-lote-cerveza.md`;
las fotos se abren con `download_file_content` (M-50); el `_listado.txt` anterior se **renombra**
(`_listado_procesado_<fecha>_<hora>.txt`), no se sobrescribe; la carpeta de prueba es fija (`modo=prueba`), nunca un
ID recibido; los secretos están en `/etc/centro/rutinas.env` y en la variable `CENTRO_TOKEN_RUTINA` de su entorno.

**Qué ve y qué hace Nieto.** Un botón «Identificar fotos de PDT LISTAR» (etiqueta «nube»); lo toca,
confirma con la huella y, al rato, ve «40 ítems · 3 sin identificar · 2 grupos de fotos repetidas».

**Estados que muestra.** Los de la nube en `C-CMD.md`. Propios: «Hecho» con el recuento del
`resumen`; «A medias» (`parcial`) si quedan fotos de la carpeta fuera del listado; «Nada que
identificar» (`sin_pendientes`) si PDT LISTAR está vacía.

**De dónde sale el dato.** Hoy es el prompt `5. PROMPTS\tarea_listado_pdt_lote.md`, que usa la skill
`inventario-visual-drive` sobre la carpeta PDT LISTAR de Drive, clasifica en Copa, Chapa, Etiqueta y
Posavasos, marca «SIN IDENTIFICAR» ante la duda, agrupa ángulos y **reemplaza `_listado.txt`** en
la propia carpeta. La lanza Nieto a mano; no hay tarea programada ni aviso
[INV § «Identificación de PDT LISTAR»]. La tarea de Cowork `identificar-lote-cerveza` que cita el
`CLAUDE.md` de Cerveza **no existe** en los ficheros de tareas [INV § Tareas de Cowork].

*Motor: nube.* Lo que necesita de verdad es **Drive (leer fotos y escribir un archivo) y
visión**: ni GPU, ni archivos locales, ni claves locales [INV]. Es el paso de «la playa» que hoy
obliga a abrir Claude (§ A15, paso 2). **No se convierte en skill:** una skill se invoca desde un
chat, que es justo lo que se quiere evitar desde el móvil; la rutina sí se dispara por API.

**Qué pasa al tocarlo, paso a paso.** (1) Huella. (2) El Centro dispara la rutina
`cerveza.identificar-pdt` (§ A7.2) sin parámetros (la carpeta es fija). (3) La rutina lista PDT
LISTAR, mira cada foto, escribe `_listado.txt` y manda `completado` con `procesados` y el recuento en
`resumen`. (4) RAMA LOTE (1) detecta el cambio de la carpeta en su sondeo de 60 min
[INV § 1] y da de alta; o, con **Q-C1**, la rutina de la playa lanza RAMA LOTE justo después (§ A8).

**Piezas que necesita.** § A7.1–A7.2, § A4, § A5, § A2, § A3 (entrada `cerveza.identificar-pdt`).
Propia: el **prompt de la rutina**, que debe llevar dentro las instrucciones de
`tarea_listado_pdt_lote.md` **y** de `inventario-visual-drive`: la rutina no tiene el disco del
portátil ni el plugin de skills. Que el prompt viva en un repositorio de GitHub es **hipótesis** (§ A20.13): va dentro de la rutina, y
ninguna rutina recibe acceso al repositorio de Cerveza (§ A20.12).

**Lo que existe hoy y se reutiliza.** El prompt y la skill (su texto). El formato de `_listado.txt`
que ya lee RAMA LOTE, que **no cambia**.

**Lo que hay que construir.**

- Rutina `cerveza.identificar-pdt` en claude.ai con el conector de Drive (lectura y escritura) y su
  token. *Hecho:* lanzada sobre una carpeta de prueba con 5 fotos conocidas, deja un `_listado.txt`
  equivalente al que produce hoy el prompt a mano en el portátil con las mismas 5 fotos.
- Aviso final al Centro. *Hecho:* llega `completado` con el `lanzamiento_id` correcto.
- Declaración en el registro con `tiempo_max_min` provisional de 30 (visión de 40 fotos **sin
  medir**, hito H2). *Hecho:* tras tres ejecuciones reales se fija con la duración medida.

**Seguridad y riesgo.** Reconfirmar con huella (gasta cuota). Escribe un solo archivo en Drive y no
toca Sheet ni n8n [INV]. Riesgo propio: **sobrescribe `_listado.txt`**. Si RAMA LOTE no ha
consumido el anterior, se pierde. **Falta en el inventario:** cómo marca RAMA LOTE que ya leyó un
listado. Hasta saberlo, el botón avisa: «Si hay un listado sin dar de alta, se reemplazará».
Concurrencia: no se lanza si ya está en curso. Token de la rutina en `/opt/centro/.env` (§ A16).

*Caso de control:* Después de un `completado`, la fecha de modificación de `_listado.txt` en Drive
debe ser posterior a la hora del lanzamiento. Si llega `completado` y el archivo es más viejo, la
rutina mintió o escribió en otra carpeta.

**Cómo se prueba sin tocar producción.** La rutina recibe la carpeta por parámetro **solo en
pruebas**; se usa una carpeta de prueba en Drive con fotos copiadas, fuera de la vista del Drive
Trigger de RAMA LOTE. En producción el parámetro desaparece y la carpeta queda fija en el prompt.

**Depende de / bloquea a.** Depende de `C-CMD.md`, hito H2. Bloquea a C-RUT-PLAYA (paso 2).

**Preguntas abiertas.** Q-C1 (si RAMA LOTE se puede lanzar justo después). Hito H2: si las rutinas
no tienen conector de Drive, esta tarea va a la **cola del portátil** (§ A18) y «la playa» deja de
ser posible desde el móvil con el portátil apagado.

**Coste.** Construcción: 1 día (rutina y pruebas). Gasto: cuota por ejecución (visión de N fotos,
sin medir). Sin API de pago.

**Horario y mando (10/12/2026, § A27.6).** Cada día a las 06:30 la lanza el Centro, con interruptor propio
en Mandos que nace apagado. También a mano, dentro de «Publicar las fotos de una colección» y dentro de
«RAMA LOTE completa» (§ A27.7). RAMA LOTE ya no tiene Drive Trigger. Las fotos SIN
IDENTIFICAR también se dan de alta (fila con ESTADO `pdt_identificación`, línea en `_log.csv` y a ITEMS
LISTADOS), así que no se vuelven a mirar. Solo se repiten las que no se pudieron abrir («sin ver»), que no
entran en el listado, y todas si RAMA LOTE está apagada.
