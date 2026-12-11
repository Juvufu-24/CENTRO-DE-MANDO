# Preguntas para Nieto

20/11/2026, parada 1. Lo que el plan no puede decidir sin ti. Cada una dice la duda, las opciones,
lo que recomiendo y qué cambia según tu respuesta. El plan sigue con lo que no depende de ellas.

**Las que más pesan están primero.** Si solo contestas unas pocas: Q-C1, Q-A1, Q-M9, Q-M3, Q-A5 y Q-A7
(el puerto 5678, que tras la validación es requisito previo).

---

## Respuestas de Nieto (25/11/2026)

Nieto ha contestado las 39 preguntas que quedaban abiertas en la hoja
(https://claude.ai/artifact/4yfe9rHTMJ3fMu552viPXX, colección `respuestas`). Q-A2, Q-T1 y Q-T4 ya se
habían resuelto midiendo. Al lado de cada pregunta queda su respuesta; lo que cambia en el plan está en
`02_ARQUITECTURA.md` § A23.

**Las que se apartan de la recomendación o traen una nota:**

| Pregunta | Respuesta | Qué cambia |
|---|---|---|
| Q-A1 Dominio | `central-juvufu.duckdns.org` | Sustituye a `mando-juvufu` en toda la configuración |
| Q-A5 `python3` colgado | Pararlo (él, o un agente con su permiso expreso). **Nota:** hace falta una skill-tarea que compruebe de vez en cuando la salud del servidor y de sus procesos, y que el Centro la tenga. Queda anotada como tarea | Tarea nueva: «Skill de salud del servidor» (§ A23) |
| Q-A7 Puerto 5678 | **No por ahora** | Deja de ser requisito previo de H0 (§ A20.3 queda en suspenso). Riesgo aceptado, y se vuelve a plantear antes de publicar el puente |
| Q-A9 Vigía externo | Acepta el hueco | No hay vigía fuera de la máquina. Si cae la VM y Telegram está silenciado, no suena nada |
| Q-N4 Clave de n8n | «No quiero darla todavía». **Superada el 25/11:** ya existe una clave, creada desde el proyecto MONEYS, sin todos los permisos | La instancia **sí ofrece ámbitos** (lo dice Nieto; se confirma en H0). Ver § A23 |
| Q-C2 Límite del importador | Subirlo a **50** en todas las colecciones («revisaremos») | Trabajo de Cerveza. La rutina de la playa hace menos tandas |
| Q-C4 Clave de Cerveza en la nube | Sí, como secreto de la rutina | `protocolo-marcas` y la puerta 2 pueden ser rutinas en la nube, no solo tareas de la cola del portátil |
| Q-M1 Fase I | Entrada invocable. **Nota:** se está cambiando en el proyecto MONEYS: se quita el sondeo de Drive y la fase I se lanzará siempre, con el adjunto | El botón de la fase I lanza con el CSV adjunto, sin esperar al sondeo |
| Q-M2 Fase IV | No existe o no se usa | Sale del inventario y de la guía |
| Q-M3 Octubre | **Nota:** el Centro no se encarga de nada anterior al **1 de noviembre de 2026**. Puede haber duplicados y da igual; se resuelve en el proyecto MONEYS | La guía arranca en noviembre. El caso de octubre se queda como forma del caso de control, aplicado al primer mes que vea el Centro |
| Q-M7 Identidad de los Sheets | Reutilizar las cuentas existentes | No hay cuenta de solo lectura (T12 desaparece). Riesgo aceptado: una brecha en el Centro tendría permiso de escritura en los Sheets |
| Q-M8 Cifras de MONEYS | Un token de solo lectura para `/api/moneys` | Trabajo de MONEYS: un acceso de máquina a `/api/moneys` |
| Q-M11 «Último cierre» | **Nota:** en MONEYS un mes está cerrado si su casilla de la **fila 4 de la hoja PRESUPUESTO** del Sheet maestro está a `TRUE`, y el panel ya lo tiene en cuenta | «Último cierre» = el último mes con esa casilla a `TRUE`. Ya existe: no hace falta celda nueva. «Sin conciliar» sigue fuera de v1 |
| Q-T6 Tarea de formato | Una rutina en la nube que corra sola cada día | C-CMD-FORMATO corre a diario, sin botón obligatorio |

**Las que siguen la recomendación:** Q-A3 (30 días), Q-A4 (huella y contraseña; en el ordenador solo
contraseña, § A22), Q-A6 (fuera el medidor de cuota), Q-A8 (la regla de huellas no cambia), Q-C1
(`executeWorkflowTrigger` en RAMA LOTE, 9D y 9B), Q-C3 (errata de `pendiente_revision`), Q-C5 (sin
revisiones en Cerveza en v1), Q-C6 (las API de pago que ya existían se aceptan), Q-C7 (9C + 9D desde
el Centro), Q-C8 (la colección del hermano es EDU), Q-C9 (`POST` de evento en las tareas programadas),
Q-C10 (el repositorio de Cerveza es privado), Q-C11 (la puerta 1 apuntará a la carpeta buena), Q-M4 (el
grupo de Revolut no se consolida a propósito), Q-M5 (los eventos no llevan números), Q-M6 (las consultas
de Splitwise van en una rutina en la nube), Q-M9 (la última fase hecha abre su revisión), Q-M10 (se
acepta el historial de claude.ai), Q-M12 (n8n responde sí o no), Q-N1 (se despublicaron después de
exportar), Q-N2 (7, 9A y 9C fuera de «todos»), Q-N3 (receptores y puente siempre encendidos), Q-T2 (la
vista y la integración, al llegar al hito 4), Q-T3 (`/entrada/` se queda un mes), Q-T5 («Fallidas esta
semana»).


---

## Las que bloquean o cambian mucho

### Q-C1 · ¿Puede Cerveza dar una entrada invocable a RAMA LOTE, 9D y 9B? — **contestada el 25/11: (a) Sí: que Cerveza les añada un executeWorkflowTrigger (cambio pequeño)**
- **Duda.** RAMA LOTE solo arranca con un Drive Trigger que sondea cada 60 minutos; 9D y 9B solo con
  su horario o a mano. Ninguno se puede lanzar desde fuera [INV § 1, 9D, 9B]. `11.` ya tiene
  preparada la llamada a RAMA LOTE, pero desactivada.
- **Opciones.** (a) Añadir un `executeWorkflowTrigger` a los tres, en el proyecto Cerveza (cambio
  pequeño, el mismo que ya tienen 4, 5, 6 y 8). (b) No tocarlos y esperar sus horarios.
- **Recomiendo (a).** Sin ella, «la playa» espera hasta 60 minutos en el paso 3.
- **Qué cambia.** Con (a), C-LAN-CER-LOTE, C-LAN-CER-9D y C-LAN-CER-9B existen y la rutina de la playa
  es de un toque. Con (b), esos botones no existen y la rutina tiene una espera larga en medio.

### Q-A1 · Dominio del Centro de mando — **contestada el 25/11: (b) Otro nombre (escríbelo en la nota)**
- **Duda.** Hace falta un dominio de DuckDNS propio; solo tú puedes crearlo en tu cuenta.
- **Opciones.** `mando-juvufu.duckdns.org`, u otro nombre que prefieras.
- **Recomiendo** `mando-juvufu.duckdns.org`, por coherencia con `moneys-juvufu`.
- **Qué cambia.** Solo el nombre en la configuración de nginx y del certificado.

### Q-M9 · Arranque de la guía: ¿las fases hechas antes del Centro cuentan como revisadas? — **contestada el 25/11: (a) La última fase hecha de cada mes abre su revisión; las anteriores se dan por revisadas**
- **Duda.** Las revisiones (P16) nacen con el Centro. Octubre tiene hechas la fase I y la II sin
  ninguna revisión. Sin una regla de arranque, la guía diría «fase I pendiente de revisión», y no lo
  que espera tu caso de octubre.
- **Opciones.** (a) La última fase hecha de cada mes abierto abre su revisión, y las anteriores se
  dan por revisadas (si lanzaste la II, es que diste por buena la I). (b) Todas las fases hechas abren
  revisión. (c) Confirmas tú, mes a mes, en una pantalla de arranque.
- **Recomiendo (a)**, con la pantalla de (c) solo para corregir lo que la deducción haga mal.
- **Qué cambia.** Con (a), la guía dice hoy «Consolidación pendiente de revisión. Próximo paso: fase
  III de octubre». Con (b), primero te pediría revisar la fase I.

### Q-M3 · Octubre: ¿hay gastos de Trade Republic duplicados en Splitwise? — **contestada el 25/11: (c) Lo miro y te digo**
- **Duda.** En «Mismamente Yo Mismo» hay ≈35 parejas de gastos de octubre con la misma fecha y el
  mismo importe, en dos tandas, una con las descripciones retocadas a mano [INV § MONEYS octubre].
  Es el riesgo conocido de la fase I (no comprueba duplicados).
- **Opciones.** (a) Es un duplicado y hay que limpiarlo antes de la fase III. (b) Es a propósito.
- **No recomiendo nada:** es una pregunta de datos. **Si es (a), lanzar la fase III ahora llevaría
  los duplicados al Sheet.** Esto es trabajo de MONEYS, no del Centro: lo anoto para que lo mires.
- **Qué cambia.** Si (a), la guía de octubre debería decir «revisa la fase I» antes que nada, y la
  regla `ya_hecha` de la fase I sube de prioridad.

### Q-A5 · El `python3` colgado del servidor — **contestada el 25/11: (a) Pararlo (yo, o un agente con mi permiso expreso)**
- **Duda.** Un proceso lleva 37 días al 100 % de una CPU y con 3,9 GB de RAM (casi un tercio). Su
  padre es un script de diagnóstico que buscaba `coleccion.db` por todo el disco [INV, servidor].
- **Opciones.** (a) Pararlo tú, o un agente con tu permiso expreso (es un `kill` de un proceso sin
  servicio, con la salida de `ps` guardada antes). (b) Dejarlo.
- **Recomiendo (a)**, fuera de este plan y antes de desplegar nada nuevo. No lo he tocado: el plan es
  de solo lectura.
- **Qué cambia.** Con él vivo, el Centro cabe, pero la línea de Whisper en el servidor no.

---

## Acceso y servidor

### Q-A2 · ¿Cómo llegan los avisos de n8n al Centro? — **resuelta por medición (M-05)**
- **21/11/2026:** el contenedor de n8n llega al dominio público propio (200). Vale la opción (a), sin
  tocar el cortafuegos. Se deja el texto original debajo como registro.
- **Opciones.** (a) Por el dominio público, con HTTPS y token: no toca el cortafuegos, pero necesita
  que el contenedor llegue a la IP pública propia (hito H1). (b) Por el puente de Docker
  (`172.18.0.1:8020`), como la web de la colección: exige una regla de `iptables` con `-I`.
- **Recomiendo (a)**, y (b) solo si H1 falla.
- **Qué cambia.** Con (b), hay un cambio en el cortafuegos con su copia y tu aprobación.

### Q-A3 · ¿Cuánto dura la sesión en el móvil? — **contestada el 25/11: (a) 30 días, como el panel de MONEYS**
- **Opciones.** 30 días (como el panel de MONEYS) o 8 horas (como la maqueta).
- **Recomiendo 30 días**, porque todo lo peligroso vuelve a pedir la huella.
- **Qué cambia.** Solo un valor de configuración.

### Q-A4 · ¿Huella y contraseña, en vez del código de 6 cifras de la maqueta? — **contestada el 25/11: (a) Huella como entrada normal y contraseña de respaldo**
- **Duda.** Un PIN de 6 cifras en una web abierta a internet es débil.
- **Recomiendo** huella (llave de acceso del Android) como entrada normal, y contraseña de respaldo.
- **Qué cambia.** La pantalla de acceso (C-ARM-ACCESO) pierde el teclado numérico.

### Q-A6 · ¿Quitamos el medidor de cuota de Claude? — **contestada el 25/11: (a) Quitarlo de la v1**
- **Duda.** No hay forma oficial de leer la cuota [INV, Claude].
- **Opciones.** (a) Quitarlo de v1. (b) «Última lectura conocida», enviada por el portátil al terminar
  cada tarea, con su hora.
- **Recomiendo (a).** Un medidor que miente es peor que ninguno.

### Q-A7 · El puerto 5678 de n8n (de la auditoría del 08/11) — **contestada el 25/11: (c) No por ahora**
- **Duda.** Sigue abierto en `0.0.0.0` y permitido por `iptables` (20/11). No sé si la lista de
  seguridad de Oracle lo bloquea.
- **Corregido tras la validación (§ A20.3): ya no es una pregunta suelta, es requisito previo de H0.**
  Antes de crear la clave de la API y el puente, el 5678 se cierra a internet con una regla `DROP` en
  la cadena `DOCKER-USER` (borrar la regla de `INPUT` no basta, por cómo publica Docker los puertos),
  con copia y **tu aprobación expresa**. El Centro llama a n8n por `127.0.0.1` y no lo necesita
  abierto.

---

## n8n

### Q-N1 · ¿Qué quiere decir «sin publicar» en tus flujos? — **contestada el 25/11: (a) Los despublicaste después de exportar**
- **Duda.** Las exportaciones dicen `active: true` en casi todos, y tú los describes «sin publicar».
  En n8n 2.30.8, publicar sube el borrador guardado.
- **Opciones.** (a) Los despublicaste después de exportar. (b) Están publicados, pero con cambios
  guardados sin publicar.
- **Qué cambia.** Si es (b), encender uno publicaría esos cambios: el Centro avisará y no los
  encenderá en bloque (§ A6.2). Se comprueba también con la API en el hito H0.

### Q-N2 · ¿Entran en «todos» los formularios y las consultas? — **contestada el 25/11: (a) Se quedan fuera, como los receptores**
- **Duda.** 9A y 9C son los botones «FORMULARIO DE EDICIÓN» y «CAMBIAR FOTO» de la web, y 7 responde a
  las consultas de la web y de Telegram. Si se apagan con «todos», esos botones de la web fallan.
- **Opciones.** (a) Entran. (b) Se quedan fuera, como los receptores.
- **Recomiendo (b)** para 7, 9A y 9C: no hacen nada si nadie los usa.

### Q-N3 · ¿Los receptores (`10.`, `ERRORES MONEYS`) y el puente, siempre encendidos? — **contestada el 25/11: (a) Sí, siempre encendidos**
- **Recomiendo sí**: si se apagan, se pierden los avisos de error. Se verán con candado.

### Q-N4 · Clave de la API de n8n — **contestada el 25/11: (b) No quiero darla todavía**
- **Duda.** Hay que crearla en la interfaz de n8n. Solo tú puedes.
- **Qué hace falta.** Ámbitos mínimos, si la versión los ofrece: leer flujos, publicar y despublicar,
  leer ejecuciones. **Ojo (§ A20.2):** es probable que en la edición comunitaria la clave no tenga
  ámbitos y equivalga a ser administrador de n8n. Por eso no la guarda la web del Centro, sino un
  proceso aparte con su propio usuario, que solo deja hacer esas tres cosas.

---

## Cerveza

### Q-C2 · ¿Se puede subir el límite del importador (17 para EDU, 20 para el resto)? — **contestada el 25/11: (b) Subirlo (di cuánto en la nota)**
- **Duda.** 40 fotos son tres ejecuciones. La rutina puede repetir hasta que no queden, así que no
  bloquea; solo alarga.
- **Recomiendo** dejarlo y que repita la rutina, salvo que el límite no tenga ya razón de ser.

### Q-C3 · El valor `pdt_revisión` del Sheet maestro — **contestada el 25/11: (a) Errata de pendiente_revision**
- **Duda.** Una fila tiene `ESTADO = pdt_revisión`, que ningún flujo escribe ni lee [INV § Sheet
  maestro]. ¿Es una errata de `pendiente_revision` o `pdt_identificación`?
- **Qué cambia.** La pestaña de protocolo la enseña como «fuera de vocabulario» hasta que lo digas.

### Q-C4 · ¿Puede viajar a la nube la clave de la cuenta de servicio de Cerveza? — **contestada el 25/11: (a) Sí, como secreto de la rutina**
- **Duda.** `protocolo-marcas` y la puerta 2 de armonización escriben en el Sheet con una clave local.
  Para que corran en una rutina en la nube, la clave tendría que ser un secreto del entorno de la
  rutina, en Anthropic.
- **Opciones.** (a) Sí. (b) No: se quedan en la cola del portátil. (c) Reescribir esa escritura para
  que use el conector de Sheets (trabajo de Cerveza).
- **Recomiendo (b) ahora y (c) más adelante.**
- **Qué cambia.** Con (b), esas dos tareas solo corren con el portátil encendido.

### Q-C5 · ¿Revisiones también en Cerveza? — **contestada el 25/11: (a) No en la v1: basta la pestaña de protocolo**
- **Duda.** El mecanismo de «Revisión fase X» de MONEYS serviría para los lotes de RAMA LOTE.
- **Recomiendo** no activarlo en v1: los `pendiente_revision` ya se siguen en la pestaña de protocolo.

### Q-C6 · La API de pago de Anthropic que ya usan los flujos — **contestada el 25/11: (a) Se aceptan porque ya existían (P2 aplica a lo nuevo)**
- **Duda.** `0.2` (enriquecer), `8.` (marcas) y la fase I de MONEYS llaman a `api.anthropic.com` con
  su credencial [INV]. P2 dice «solo la suscripción» para el Centro de mando. «La playa» usa `0.2`.
- **Opciones.** (a) Se aceptan porque ya existían (P2 aplica a lo nuevo). (b) Hay que migrarlas.
- **Recomiendo (a)** para este plan, y apuntar (b) como trabajo de Cerveza y de MONEYS.

### Q-C7 · ¿Cambiar la foto desde el móvil con 9C + 9D, en vez de `actualizar-foto-drive`? — **contestada el 25/11: (a) Sí: 9C + 9D desde el Centro; la skill para cuando esté en el ordenador**
- **Duda.** La skill necesita Chrome en el ordenador y la propia skill dice que no funciona desde el
  móvil. 9C (formulario: código + foto) y 9D (aplicar) ya lo hacen en el servidor.
- **Recomiendo** 9C + 9D desde el Centro, con la foto compartida desde la galería, y dejar la skill
  para cuando estés en el ordenador. Necesita Q-C1 para 9D.

---

## MONEYS

### Q-M1 · La fase I no arranca «en un momento» — **contestada el 25/11: (a) Que MONEYS le dé una entrada invocable**
- **Duda.** El Lanzador responde «Fase I se disparará automáticamente en un momento», pero el Drive
  Trigger de la fase I sondea una vez por semana [INV, hipótesis 6].
- **Opciones.** (a) Que MONEYS dé a la fase I una entrada invocable, para que el Centro la lance al
  subir el CSV. (b) Esperar al sondeo semanal.
- **Recomiendo (a)**, como trabajo de MONEYS. Mientras tanto, el botón dirá la verdad: «CSV subido; la
  fase I correrá en el próximo sondeo».

### Q-M2 · La fase IV (Report) — **contestada el 25/11: (b) No existe o no se usa**
- **Duda.** El Lanzador llama a `xieYbInrDIQzPPiQ` («MONEYS - FASE IV_Report»), pero no hay
  exportación [INV].
- **Qué hace falta.** Que la exportes a `JSON N8N MONEYS\`. Hasta entonces, la fase IV no entra en el
  inventario ni en la guía.

### Q-M4 · Los 20 movimientos de «REVOLUT - MONEYS» sin consolidar — **contestada el 25/11: (a) Es a propósito: no son gastos**
- **Duda.** Octubre tiene 20 movimientos en ese grupo (transferencias, cambios de divisa, algún gasto)
  que no están en «Mismamente Yo Mismo». La fase II filtra 7 grupos por id.
- **Opciones.** (a) Es a propósito (no son gastos). (b) Ese grupo debería consolidarse.
- **Qué cambia.** Con (a), el detector de Revolut de la guía mira ese grupo solo para saber que
  «llegó». Con (b), es un fallo de la fase II que la guía debería enseñar.

### Q-M5 · ¿Los eventos de MONEYS pueden guardar algún número? — **contestada el 25/11: (a) Dejarlo así**
- **Duda.** P15 prohíbe guardar datos de Splitwise. El plan guarda de cada flujo de MONEYS solo
  proceso, estado, mes y enlace; ni recuentos ni importes.
- **Recomiendo** dejarlo así. Si quieres ver «23 gastos consolidados», sería un recuento derivado
  de Splitwise: dime si cuenta como dato.

### Q-M6 · ¿Dónde corre Claude con acceso a Splitwise? — **contestada el 25/11: (a) En una rutina en la nube, con mi clave de Splitwise como secreto de la rutina**
- **Opciones.** (a) En una rutina en la nube, con tu clave de la API de Splitwise como secreto de la
  rutina. (b) En la cola del portátil (solo con el portátil encendido; para una consulta desde la playa
  no sirve).
- **Recomiendo (a).** No usa API de pago de Anthropic. La clave de Splitwise viviría solo en la rutina;
  la guía deduce por n8n, sin clave en el Centro (Q-M12, recomendación (a)).

### Q-M7 · ¿Con qué identidad lee el Centro los Sheets? — **contestada el 25/11: (b) Reutilizar las existentes**
- **Duda.** La cuenta de servicio de MONEYS es **editora** del Sheet y la usan n8n y el panel
  [INV, MONEYS]. La de Cerveza también escribe.
- **Opciones.** (a) Una cuenta de servicio nueva, **solo lectora**, para el Centro, compartida con
  los dos Sheets. (b) Reutilizar las existentes.
- **Recomiendo (a)**: una entrada en el servidor del Centro no podría tocar las cuentas.

### Q-M8 · Las cifras de MONEYS en el Centro — **contestada el 25/11: (a) Un token de solo lectura para /api/moneys**
- **Duda.** Deben salir del mismo sitio que el panel (`/api/moneys`), que pide la sesión del panel y
  hoy respondía 503 («contrato incompleto») [INV, MONEYS].
- **Opciones.** (a) MONEYS añade un acceso de máquina (token) de solo lectura a `/api/moneys`. (b) Un
  endpoint pequeño de MONEYS solo con las cifras que elijas. (c) El Centro lee el Sheet: **descartado**,
  porque las cifras que calcula el panel (`derive()`, `proyCalc()`) no están en el Sheet y saldrían
  distintas.
- **Recomiendo (b)**, cuando elijas las cifras. Es trabajo de MONEYS. Hasta entonces, la cabecera
  enseña las de ejemplo marcadas como provisionales.

---

## Transcripciones

### Q-T1 · ¿Está desplegada la v2 de la cola (con «Forzar Whisper»)? — **casi resuelta (M-09)**
- **21/11/2026:** el formulario del servidor, la base de Notion y `worker.py` ya la tienen. Falta ver
  en H0 que el flujo publicado la pasa a Notion. La pestaña «Enviar» lleva la casilla.
- **Duda.** Hay tres versiones del flujo, y la v2 añade un campo `forzar_whisper` [INV § TRANS].
- **Qué cambia.** Si está desplegada, la pestaña de envío tiene esa casilla.

### Q-T2 · La vista de `Pendiente` en Notion y una integración de lectura — **contestada el 25/11: (a) Las creo yo cuando toque el hito 4**
- **21/11/2026 (M-08):** la base solo tiene la vista por defecto; **no existe una vista de
  `Pendiente`**. Hay que crearla (un filtro por `Estado`) para el acceso directo.
- **Qué hace falta.** La URL de la vista de `Pendiente` (para el acceso directo) y una integración
  interna de Notion **solo de lectura**, con acceso únicamente a la «Cola de tareas». Solo tú puedes
  crearla.

### Q-T3 · ¿Se retira `/entrada/`? — **contestada el 25/11: (a) Dejarla un mes mientras la pestaña funciona**
- **Recomiendo** dejarla tal cual hasta que la pestaña lleve un mes funcionando. Retirarla, o poner una
  redirección, es el único cambio en el bloque de nginx de n8n, con su copia y tu aprobación.

---

## Nuevas, salidas de las fichas (fase 3)

### Q-C8 · ¿Cuál es la colección de tu hermano? — **contestada el 25/11: (a) EDU**
- **Duda.** El importador tiene cuatro: EDU, NACHO TALONA (el padre), JORGE y A.NIETO. «La playa» habla
  de «mi hermano» y de «su carpeta».
- **Qué cambia.** Solo el ejemplo de C-RUT-PLAYA y el límite que se aplica (17 para EDU, 20 el resto).

### Q-M10 · El historial de las rutinas de Claude guarda las consultas de Splitwise — **contestada el 25/11: (a) Lo acepto**
- **Duda.** P15 dice que no se guarda nada de Splitwise **en el servidor**, y el Centro lo cumple. Pero
  una rutina de Claude en la nube deja en tu historial de claude.ai la pregunta y la respuesta.
- **Opciones.** (a) Se acepta: es tu cuenta, no el servidor. (b) Las consultas de Splitwise van a la
  cola del portátil (y desde la playa no sirven).
- **Recomiendo (a)**, si lo ves bien; es una copia que antes no existía.

### Q-M11 · Dos cifras de la maqueta no existen como tales en MONEYS — **contestada el 25/11: (b) Otra cosa (nota)**
- **Duda.** «Último cierre» solo lo calcula el panel, en `derive()`, aunque `ARQUITECTURA.md` § 3 de
  MONEYS dice que el cierre de meses es del Sheet. «Sin conciliar» no existe; lo más parecido es la
  diferencia con el banco que calcula el panel a partir de un saldo tecleado.
- **Recomiendo** llevar «Último cierre» a una celda del Sheet y a una clave del contrato (trabajo de
  MONEYS), y quitar «Sin conciliar» de v1. Se decide junto con Q-M8.

### Q-T4 · ¿El webhook de la cola y el `worker.py` usan la misma base de Notion? — **cerrada (M-07)**
- **21/11/2026: sí, es la misma.** El flujo escribe en la base y el worker lee su fuente de datos. No
  hace falta que contestes nada.
- **Duda.** Según el inventario, el flujo vivo escribe en una base y el original importado a mano en
  otra, la que el `worker.py` llama `QUEUE_DATA_SOURCE_ID`. Puede ser lo mismo con dos ids (la API
  nueva de Notion distingue la base de su fuente de datos) o dos colas distintas.
- **Qué cambia.** Si son dos, lo que entra por el formulario no lo recoge nunca el worker, y el Centro
  tendría que vigilar la del worker. Se comprueba leyendo las dos al construir.

### Q-T5 · La cifra «Minutos» de Transcripciones — **contestada el 25/11: (a) Cambiarla por «Fallidas esta semana»**
- **Duda.** La cola no guarda la duración.
- **Opciones.** (a) Cambiarla por «Fallidas esta semana», que sale de la misma lectura. (b) Que
  `worker.py` escriba la duración (trabajo de Transcripciones).
- **Recomiendo (a).**

### Q-T6 · La tarea de formato está apagada desde el 23/09 — **contestada el 25/11: (a) Pasarla a una rutina en la nube que corra sola cada día**
- **Duda.** Sin ella, todo se queda en `Pendiente de formato` y el aviso «falta el formato» saltaría con
  cada transcripción.
- **Recomiendo** pasarla a una rutina en la nube (C-CMD-FORMATO) y decidir si corre sola cada día o
  solo con el botón.

---

## Nuevas, salidas de la validación (fase 4)

### Q-A8 · ¿Menos huellas en Cerveza? — **contestada el 25/11: (a) Dejar la regla como está**
- **Duda.** La regla de § A20.7 pide la huella para todo lo que escribe en tus datos: enriquecer,
  importar, marcas, 9D, sincronizar. En la playa eso es una huella por rutina, pero desde la pestaña de
  Cerveza sería una por botón.
- **Recomiendo** dejar la regla. Si te estorba, se puede eximir lo idempotente (`6. SQL`), y solo eso.

### Q-A9 · Un vigía fuera de la máquina — **contestada el 25/11: (b) Acepto el hueco**
- **Duda.** Si cae la VM entera, cae también el vigía de n8n, y con Telegram silenciado no suena nada.
- **Opciones.** (a) Un servicio externo gratuito de «hombre muerto», que avisa por correo si deja de
  recibir el latido del Centro (solo recibe una petición vacía cada 5 minutos: ningún dato). (b) Nada:
  aceptar el hueco.
- **Recomiendo (a).** Darse de alta en un servicio externo es decisión tuya.

### Q-M12 · ¿Dónde se guarda la clave de Splitwise para la guía? — **contestada el 25/11: (a) En ningún sitio nuevo: n8n responde sí o no con una acción de solo lectura**

**Sin efecto desde el 10/12/2026:** la guía no mira Splitwise (§ A27).
- **Opciones.** (a) En ningún sitio nuevo: n8n, que ya tiene la credencial, responde sí o no a los
  detectores mediante una acción de solo lectura del puente. (b) En el servidor del Centro, legible
  solo por su proceso de fondo.
- **Recomiendo (a):** una brecha en el Centro no podría escribir en Splitwise.
- **Qué cambia.** Con (a), la guía depende de que n8n esté vivo para deducir; si n8n cae, enseña la
  última deducción con su hora.

### Q-C9 · ¿Avisos también de lo que lanzas a mano en Claude? — **contestada el 25/11: (a) Sí, para las tareas programadas (un POST de evento al final del prompt)**
- **Duda.** Los avisos de Claude solo ven lo que lanza el Centro. Una skill o una tarea lanzada desde el
  chat no avisa.
- **Opciones.** (a) Añadir al final de cada prompt de tarea un `POST` de evento al Centro. (b) Aceptar el
  límite.
- **Recomiendo (a)** para las tareas programadas (marcas, armonización, formato) y (b) para las skills
  sueltas.

---

## Nuevas, salidas de las mediciones del 21/11/2026 (`MEDICIONES.md`)

### Q-C10 · ¿Es privado el repositorio de Cerveza en GitHub? — **contestada el 25/11: (a) Es privado**
- **Duda.** Tiene un remoto en GitHub (M-11), y en él está el `X-Auth-Token` literal de `0.3`. Desde el
  portátil no he podido ver si es público o privado.
- **Qué hace falta.** Que lo mires en GitHub. Si es público, el token debe rotarse cuanto antes, con o
  sin Centro de mando.

### Q-C11 · La puerta 1 de armonización no encontraría su prompt — **contestada el 25/11: (a) Apuntarla a la carpeta buena cuando pase a rutina o a la cola**
- **Duda.** La tarea trabaja en `Desktop\CLAUDE CODE\CERVEZAS CODE`, que no tiene los prompts de
  armonización; están en `CERVEZA\CERVEZAS CODE\5. PROMPTS\` (M-12).
- **Recomiendo** apuntarla a la carpeta buena cuando pase a rutina o a la cola del portátil
  (C-CMD-ARMON). Es trabajo de Cerveza; hoy la tarea está desactivada y no hace daño.

---

## Nuevas, salidas del alcance del 02/12/2026 (§ A25)

### Q-M13 · ¿Cómo encaja ACTUALIZAR con las revisiones de cada fase (P16)?
- **Duda.** P16 dice que cada fase abre una «Revisión fase X» y que hay que cerrarla antes de la
  siguiente. ACTUALIZAR, en cambio, hace la II y la III seguidas, sin parar entre medias.
- **Opciones.**
  - (a) Una sola «Revisión actualizar · mes», que hay que cerrar antes del siguiente ACTUALIZAR o de la
    fase I del mes siguiente.
  - (b) Dos revisiones, la de la II y la de la III, abiertas a la vez al terminar.
  - (c) Desde el Centro no se usa ACTUALIZAR: II y III por separado, con su revisión entre medias.
- **Recomiendo (a):** es como lo usas ya por Telegram, y deja una sola cosa que mirar.
- **Respuesta de Nieto (09/12/2026): (a)**, una sola «Revisión actualizar · mes».
- **Cambiada por Nieto (10/12/2026): (b)**, y además Consolidar y Exportar sueltos, cada uno con la suya (`02` § A28).
