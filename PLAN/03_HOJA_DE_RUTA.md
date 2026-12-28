# 03 · Hoja de ruta — Centro de mando

20/11/2026. El orden de construcción, por dependencias. Cada hito termina en algo que Nieto puede
**comprobar con el móvil**, con su caso de control (qué se vería si no estuviera hecho). Las
jornadas son estimaciones de las fichas, sin medir.

## Orden vigente (Nieto, 10/12/2026)

**Manda sobre el orden de los hitos de abajo**, que se quedan como detalle de cada pieza (fichas, «hecho
cuando» y casos de control). El proyecto va en cuatro tramos.

### Tramo 1 · Hasta la nueva interfaz

Sin pantallas nuevas: en la interfaz actual solo se arreglan fallos, porque se va a sustituir.

1. **Desplegar la rama**: hecho el 10/12/2026. **Noviembre de MONEYS, cerrado**
   en el Sheet, en el Lanzador (§ A26.9) y en la guía (10/12/2026).
2. **Probar de verdad «la playa»**, la rutina «Publicar las fotos de una colección» (hito 7): **hecho el
   10/12/2026** con 3 fotos de NACHO TALONA, de la carpeta a la web en 8 min 32 s (duraciones en M-58). Antes,
   los pasos 2 a 5 con «RAMA LOTE completa» (M-56).
   - Del «hecho cuando» del hito 7 queda por confirmar que se puede lanzar **desde el móvil**, fuera de casa.

### Tramo 2 · Nueva interfaz en producción

Nieto ha preparado en otro chat una actualización profunda de la interfaz. Su tamaño no se sabe hasta que
entregue el documento.

1. `TRASPASO_INTERFAZ.md`: lo que hay hoy y lo que no se puede romper. **Hecho el 10/12/2026.**
2. El chat de la interfaz lo lee, analiza la web y deja `INTERFAZ_V3.md`. Solo analiza: no toca código.
3. **Un chat nuevo** lee los dos, los cruza y lleva las diferencias a Nieto. Desde ahí todo se dirige en ese
   chat; el de la interfaz y el de la construcción se cierran.
4. Construirla en local, contra simulados, sin tocar las reglas del servidor (permisos, bloqueos, P15).
5. Desplegarla, con copia y vuelta atrás.

**Hecho cuando** Nieto hace con ella, en producción, desde el ordenador y desde el Android, lo mismo que
con la actual: entrar, ver, encender, lanzar, revisar y seguir la guía.

**Dado por bueno por Nieto el 11/12/2026**, en el ordenador y en el Android. Quedaban dos cosas que no frenan el tramo 3:
el ciclo completo de MONEYS con las tres revisiones, que hará en unos días, y retirar `/clasica` (trozo 11) desde el
25/12/2026, con su visto bueno. Lo dio el 28/12/2026: `/clasica` se retira y lleva a la portada.

### Tramo 3 · Mover este proyecto a la nueva versión de Claude para proyectos

Añadido por Nieto el 10/12/2026. Va justo después de la interfaz y antes de todo lo del final.

**Qué es** (anuncio de Anthropic del 17/09/2026, `claude.com/resources/articles/projects-redesigned`): un
proyecto pasa a ser una conversación que reparte el trabajo entre varias sesiones de Claude Code **en la
nube**, cada una con su rama y su copia del repositorio, con memoria compartida, conectores, instrucciones y
una biblioteca de archivos. Se anunció en beta, para parte de las cuentas Pro y Max **sin proyectos previos**;
los proyectos que ya existían se actualizarían más adelante. No cuenta cómo trasladar uno.

**Lo primero, al llegar aquí:** comprobar el estado de ese día y si la cuenta de Nieto ya lo tiene. Lo de
arriba es lo publicado en septiembre y puede haber cambiado.

1. **Inventario de lo que hoy depende de este ordenador**: los archivos fuera de git (`n8n/copias/`, las
   exportaciones de n8n, `H0/`), la memoria de Claude, la guardia de n8n, los conectores (n8n, Drive, Sheets),
   la llave SSH del servidor y los documentos de otras carpetas (`fuentes/INDICE.md`).
2. **Decidir con Nieto qué pasa y qué no.** Los secretos no se suben (regla 4): lo que necesite el servidor
   por SSH se queda en el portátil mientras no haya otra forma.
3. **Crear el proyecto** con este repositorio, sus instrucciones y sus conectores. Lo crea Nieto.
4. **Probarlo con un cambio pequeño** de principio a fin, sin dejar de poder trabajar como ahora.

**Hecho cuando** un cambio real se hace, se prueba y se sube desde el proyecto nuevo. *Caso de control:* la
sesión nueva conoce las decisiones firmes sin que Nieto se las repita.

**Mirado el 11/12/2026:** esta versión de Claude ya trae `/send-to-project`, que crea el proyecto con el repositorio de
GitHub; solo lo puede lanzar Nieto. Lo que **no** viaja con el repositorio y hoy solo está en el portátil:

| Qué | Sin ello, desde la nube no se puede |
|---|---|
| La llave SSH y `conectar.sh` (`SERVIDOR ORACLE/`) | Desplegar ni mirar el servidor |
| El acceso de Claude a n8n (OAuth, ámbito local de esta carpeta) y su guardia | Ver ni cambiar flujos |
| `n8n/copias/` y las exportaciones de n8n | Volver a una copia de un flujo |
| Los documentos de otras carpetas (`fuentes/INDICE.md`) | Leer las fuentes de Cerveza, MONEYS y Transcripciones |

Propuesta: en el proyecto nuevo, código, pruebas y documentos; en el portátil, desplegar y n8n, hasta la línea L.

**Por confirmar:** si hace falta GitHub, si valen los conectores propios como el de n8n, cuánta cuota gasta
(el anuncio avisa de que más que un chat) y si la rutina de identificar fotos sigue igual.

### Tramo 4 · Al final

Paso a paso propuesto para los bloques 1 y 2 (22/12/2026): `06_TRAMO_4_PASO_A_PASO.md`.

1. **Claude en la nube y en el portátil**, lo que queda del hito 6: marcas, armonización, formato, cola del
   portátil y consultas.
2. **Formularios de Cerveza** (sección «Al final», más abajo) y las **cifras de MONEYS** (C-CAB-MON).
3. **Transcripciones** (hito 4). Antes, Nieto repasa ese proyecto entero por su lado: no se toca hasta
   entonces.
4. **Avisos en el móvil y «Compartir»**, juntos (hito 2 y C-ARM-PWA): los dos necesitan la app instalada.
   Va detrás de Transcripciones porque «Compartir» envía a su cola.
5. **No depender del portátil** (línea L).

**Fuera del alcance:** que la guía de MONEYS mire Splitwise o el Sheet (§ A27).

## Antes de empezar: lo que solo puede hacer Nieto

| Qué | Pregunta | Bloquea |
|---|---|---|
| Crear el dominio de DuckDNS (`central-juvufu`) | Q-A1 | Hito 1 |
| Parar el `python3` colgado (decidido: se para, Q-A5) | Q-A5 | Hito 1 (recomendado) y línea L |
| ~~Aprobar el cierre del puerto 5678~~ **No por ahora** (25/11). Se vuelve a preguntar antes de publicar el puente | Q-A7, § A23.2 | Ya no bloquea H0 |
| Crear la clave de la API de n8n, propia del Centro y con sus ámbitos | Q-N4, § A23.3 | H0 y Hito 1 |
| Crear la rutina de prueba de Claude y darle su token | — | H0 (H2) |
| Aprobar los cambios en Cerveza: entradas invocables y bifurcación de `10.` | Q-C1, § A17 | Hitos 2 y 6 |
| Aprobar la bifurcación en MONEYS | § A17 | Hito 2 (MONEYS) |
| Crear la integración de Notion de solo lectura y dar la URL de la vista | Q-T2 | Hito 4 |
| ~~Crear la cuenta de servicio lectora~~ Se reutilizan las existentes (Q-M7 b) | Q-M7, § A23.7 | Nada |

## H0 · Comprobaciones previas (≈ 1,5 jornadas)

Deciden piezas de la arquitectura (§ A18). Se hacen con flujos **de prueba nuevos** (`CM · PRUEBA`,
`CM · PRUEBA-SUB`) y en lectura sobre los de producción.

| # | Comprobación | Resultado que cambia el plan |
|---|---|---|
| H0-a | Un flujo publicado ejecuta con Execute Workflow un sub-flujo **sin publicar** | Sí → «la playa» no toca interruptores y los sub-flujos no entran en «todos». No → entran, y la rutina pide encenderlos |
| H0-b | Qué campos da la API para versión publicada y borrador | Sí los da → aviso de borradores (§ A6.2). No → se compara por `versionId` y fecha, con menos certeza |
| H0-c | Duraciones reales de importador, 1, 4, 5 y 6 en el historial (lectura) | Sustituye los 40–90 minutos de «la playa» por la cifra medida |
| H0-d | `activate` y `deactivate` publican y despublican en 2.30.8 | No → el interruptor necesita otro camino (CLI dentro del contenedor: **descartado** por la regla 1 del servidor) y se replantea C-SW |
| H0-e | El servidor puede enviar un formulario de n8n por POST (9C) | No → acción en el puente (§ A19.8 b) |
| H0-f | El `errorWorkflow` de las fases de MONEYS salta cuando las lanza el puente | No → el puente avisa él mismo del fallo |
| H0-g | Si la pantalla de crear clave de n8n 2.30.8 ofrece ámbitos (prueba: `POST /api/v1/workflows` de un flujo vacío con la clave, y borrarlo) | Sin ámbitos → la clave solo la toca `centro-n8n` (§ A20.2), que es el diseño por defecto |
| H0-h | Si el 5678 responde desde fuera (hoy sí: Q-A7 «no por ahora») | Solo informa. Antes de publicar el puente se vuelve a preguntar (§ A23.2) |
| H1 | El contenedor de n8n llega a la IP pública propia | No → Q-A2 (b), con regla de `iptables` |
| H2 | Rutina de prueba con Drive y Notion, por API, que avisa al terminar; arranque y límites diarios | Sin Drive → la identificación va a la cola del portátil |

**Hecho cuando:** un archivo nuevo del repo, `MEDICIONES.md`, tiene el resultado de cada fila con la
salida de la orden, y las secciones de `02` que dependían de él están corregidas. *Caso de control:* una fila sin salida pegada no está hecha.

## Hito 1 · Cimientos: ver sin tocar (≈ 18 jornadas)

**Fichas:** C-ARM-ACCESO, C-ARM-VISTAS, C-ARM-PANT, C-ARM-PIE, C-PROC-LISTA, C-REG; piezas § A1, A2,
A3, A4 (solo la lectura de ejecuciones), A5, A12, A19.2, A19.5, A19.6 (latido; el vigía va en el
hito 2).

**Qué se ve:** la app abre con la huella y enseña los procesos reales con su estado real, leído de
la API de n8n. No lanza ni apaga nada.

**Hecho cuando:** desde el Android, la tabla dice «Apagado» o «Programado» para cada flujo del
registro, igual que la interfaz de n8n. *Caso de control:* despublicar `CM · PRUEBA` en n8n y ver que
la tabla cambia en menos de 2 minutos; si no cambia, la lectura no es real.

## Hito 2 · Avisos que suenan (≈ 17 jornadas)

**Fichas:** C-AV-PEST, C-AV-REGLAS, C-AV-N8N (familia), C-TG, C-ARM-PWA (instalación y push).
**Cambios en otros proyectos:** bifurcación en `10.`, en `ERRORES MONEYS` y en el LANZADOR (§ A10),
con su copia y la aprobación de Nieto. Vigía `CM · VIGÍA`. **Salud del servidor** (§ A23.10): la
skill-tarea de solo lectura que mira CPU, memoria, procesos colgados, servicios, certificados y disco,
y avisa por el Centro.

**Hecho cuando:** un error real de un flujo de Cerveza o de MONEYS suena en el móvil **con la
pantalla apagada y la app cerrada**, y Telegram sigue recibiendo lo mismo. *Caso de control:* apagar
`centro-web` y comprobar que el vigía avisa en el chat no silenciado en menos de 15 minutos.

## Hito 3 · Mandos de n8n (≈ 10 jornadas)

**Fichas:** C-LAN-N8N, C-LAN-MON (fases II y III; la I con el CSV), C-SW-FLUJO, C-SW-TODOS,
C-PROC-ACC, C-PROC-PROG; piezas § A6.1 a A6.3, A19.12.

**Partido en dos (02/12/2026, § A25):**

- **3a, interruptores:** se puede ya. Falta el modo intermedio y `CM · PRUEBA` con interruptor.
- **3b, lanzar:** depende del puente y de las entradas invocables. Las primeras acciones reales de
  MONEYS son los dos recorridos de § A25: «Actualizar el mes» y «Subir el CSV de Trade Republic»,
  los dos a través del Lanzador v2.

**Orden interno:** primero todo contra `CM · PRUEBA`; luego una acción real de Cerveza de bajo riesgo
(`cerveza.sql`, que es idempotente [INV § 6]); luego el resto.

**Hecho cuando:** desde el móvil se lanza `/sync` y se ve «En curso» → «Confirmado» con el mismo
aviso que llega a Telegram. *Caso de control:* lanzarlo dos veces seguidas: la segunda debe quedar
rechazada («ya está en curso»).

## Hito 4 · Transcripciones (≈ 7 jornadas, en paralelo al 3)

**Fichas:** C-TRA-ENVIO, C-TRA-COLA, C-TRA-AVISOS, C-CAB-CER-TRA (la parte de Transcripciones).
Antes: Q-T4 (¿una base o dos?).

**Hecho cuando:** compartir un vídeo desde YouTube y desde X en el Android abre la pestaña con el link
puesto, se envía con un toque, y al día siguiente llega «Transcripción lista». *Caso de control:* una
fila de prueba en `En proceso` con más de 6 horas debe dar el aviso «atascada».

## Hito 5 · Cerveza: protocolo y cabecera (≈ 4 jornadas)

**Fichas:** C-CER-PROT, C-CAB-CER-TRA (Cerveza).

**Hecho cuando:** la pestaña enseña los códigos en `pendiente_revision` y `pdt_identificación` del
Sheet real y su número coincide con un filtro hecho a mano en el Sheet. *Caso de control:* cambiar el
`ESTADO` de una fila de prueba y ver «nuevo» en menos de 10 minutos.

## Hito 6 · Claude: comandos y consultas (≈ 12 jornadas)

**Fichas:** C-CMD (familia), C-CMD-IDENT, C-CMD-MARCAS, C-CMD-ARMON, C-CMD-FORMATO, C-CMD-FOTO,
C-CON-CANAL, C-CON-SPLIT (solo el contrato y la guía de alta: las skills son de MONEYS); piezas
§ A7, A19.3, A19.8, A19.9.

**Hecho cuando:** (a) con el portátil apagado, el botón de marcas dice «en cola»; al encenderlo, corre
y avisa. (b) La identificación corre en la nube sobre una carpeta **de prueba** y deja su
`_listado.txt`. (c) Una consulta de prueba vuelve a la pantalla y el `grep` de § A7.4 no la encuentra
en el servidor. *Caso de control de (c):* repetir el `grep` con un texto que sí se registró (el id de
la consulta): debe aparecer, para demostrar que el `grep` busca bien.

## Hito 7 · Rutinas y «la playa» (≈ 4 jornadas): escenario de aceptación

**Fichas:** C-RUT, C-RUT-PLAYA, C-RUT-PLAYA-FALLOS. Necesita los hitos 3 y 6, y Q-C1.

**Hecho cuando:** con Nieto delante, el hermano sube **3 fotos** a su carpeta y Nieto, desde el
móvil y lejos del ordenador, las publica con un toque y la huella. Se anota la duración real de cada
paso. *Caso de control:* repetirlo con RAMA LOTE apagado y comprobar que la comprobación previa lo
detecta (o que H0-a lo hace innecesario).

## Hito 8 · MONEYS: guía, bloqueos, revisiones y cifras (≈ 9 jornadas)

**Fichas:** C-MON-GUIA, C-MON-BLOQ-DESBLOQ, C-REV, C-CAB-MON; pieza § A11, A19.7. Antes: Q-M3
(¿duplicado de octubre?), Q-M7, Q-M9.

**Hecho cuando:** la guía dice, con los datos de ese día, lo que diría Nieto mirando Splitwise y el
Sheet. **Caso de control fijo: octubre** debe salir «consolidación pendiente de revisión; próximo
paso: fase III» (si aún no se ha hecho la III) y la fase III debe estar **bloqueada** hasta cerrar la
revisión.

**Las cifras de MONEYS** (C-CAB-MON) esperan a Q-M8 y Q-M11, que son trabajo de MONEYS.

## Línea L · Independencia del portátil (no bloqueante, al final)

§ A7.5. **Primer paso, medir:** Whisper `small` y `medium` en `int8` sobre un audio de 10 minutos en
el Oracle, con las demás apps en marcha. **Criterio:** `medium` en ≤ 2× la duración del audio →
viable. Después, Claude Code en ARM64 con `setup-token`: 10 ejecuciones sin colgarse, < 60 s cada una.
Cada pieza que pase la prueba se mueve con su propia ficha; la que no, se queda en el portátil.

## Al final · Los formularios de Cerveza en el Centro (Nieto, 09/12/2026)

**Lo que quiere Nieto.** Lanzar 9B o 9D sueltos le sirve de poco: solo aplican lo que ya se pidió en
un formulario. Quiere que el botón que hoy solo está en la web se «pulse» desde el Centro: que le
salga el formulario, y subir una foto o cambiar un campo del Sheet rápidamente. No es de los usos más
importantes: **se deja para el final.**

**Propuesta** (sin construir):
- **«Editar una pieza»** (9A → 9B) y **«Cambiar la foto»** (9C → 9D; `C-CMD-FOTO`), en Cerveza. Se
  escribe el código y sale su formulario.
- Al enviarlo, el Centro lanza 9B o 9D, para no esperar a su horario (9B, a las 00:00; 9D, a las 00:00
  y a las 12:00; M-45). Esa es la utilidad de las entradas de Q-C1.
- 9B y 9D dejan de ser botones sueltos: quedan como el segundo paso del formulario.

**Ya está:** las entradas de 9B y 9D y su resultado (`n8n/PUENTE_CERVEZA.md`); el reenvío de la foto a
9C por `POST` (M-27). **Por decidir al hacerlo:** abrir el formulario de n8n con el código puesto
(`?code_item=`, como hace la web; es lo más corto, pero el Centro no sabe cuándo se envía) o una
pantalla propia que reenvíe a 9A y 9C.

## Grafo de dependencias

```
Nieto (Q-A1, Q-A5, Q-N4) ─► H0 ─► Hito 1 ─┬─► Hito 2 ─┬─► Hito 3 ─┬─► Hito 7 (la playa)
                                          │           │           │
                                          │           ├─► Hito 4  │
                                          │           │           │
                                          │           └─► Hito 6 ─┘
                                          ├─► Hito 5
                                          └─► Hito 8 (necesita Hito 2 para los avisos de las fases)
                                                              └─► Línea L, al final
```

## Total

**≈ 80 a 90 jornadas** de construcción (suma de las fichas, unas 80, más los cimientos comunes que no
tienen ficha propia), más el trabajo de Cerveza y MONEYS de § A17. **Gasto recurrente nuevo: cero
euros.** El servidor es el mismo, Web Push es gratuito, y Claude va a cargo de la suscripción (P2). La
única API de pago en juego ya existía (Q-C6).
