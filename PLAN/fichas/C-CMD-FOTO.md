# C-CMD-FOTO — Cerveza · Cambiar la foto de una pieza (foto + código)

**Cubre:** C-CMD-FOTO. **Ya no es un comando de Claude:** se resuelve con los flujos 9C + 9D de
n8n. No usa `C-CMD.md`.

**Prioridad (Nieto, 09/12/2026): para el final.** Va junto con «Editar una pieza»; ver
`03_HOJA_DE_RUTA.md`, «Al final · Los formularios de Cerveza».

**Qué ve y qué hace Nieto.** Desde la galería del móvil, «Compartir» → «Centro de mando»; se abre
«Cambiar la foto de una pieza» con la foto puesta; escribe el código (p. ej. ET-00024), toca
«Enviar» y ve «Solicitud guardada: la foto se aplicará en la próxima pasada (o «Aplicar ahora»)».

**Estados que muestra.**

| Estado | Qué se ve |
|---|---|
| Formulario | La foto, el campo del código, «Enviar». También se abre desde Cerveza sin foto («Elegir foto») |
| Enviando | «Subiendo la foto…» |
| Aceptada | «Solicitud guardada para ET-00024» + «Aplicar ahora» (solo con Q-C1) o «Se aplicará en la próxima pasada de 9D (cada 12 h)» |
| Rechazada | Lo que responda 9C («código desconocido», «archivo no válido»): se corrige y se reenvía |
| 9C apagado | «El formulario de cambiar foto está apagado» + su interruptor al lado (P10: no se enciende solo) |
| Aplicando / Aplicada / Error | Los de un lanzamiento de n8n (C-LAN-N8N) sobre 9D, con sus avisos vía `10.` |

**De dónde sale el dato.** Hoy hay dos caminos [INV § Skills, § 9C, § 9D]:
- Skill `actualizar-foto-drive`: lee el Sheet para pasar del código al archivo de `IMAGEN URL`, abre
  ITEMS LISTADOS en Drive con **Claude in Chrome** y sube una **versión nueva** del mismo archivo,
  así la URL no cambia. No toca el Sheet. Necesita el ordenador con Chrome y la imagen en local; la
  propia skill dice que **no funciona desde el móvil**.
- 9C (`NDliIMeWlmsz1ndj`, formulario «Cambiar la foto de una pieza», el botón «CAMBIAR FOTO» de la
  web) valida, busca la pieza, sube la foto a cuarentena y guarda la solicitud. 9D
  (`JKrTgteWNroNvfDM`, cada 12 h + manual) la descarga, la normaliza a JPEG, sustituye la foto en
  Drive, pone `borrador`, llama a 0.2 y 0.3 y deja `pdt_regeneración`; después 5 y 6 la publican.

*Por qué se sustituye (Q-C7, se asume la recomendación).* El requisito es hacerlo **desde el
móvil**. La skill depende de Chrome en el portátil: no hay motor del Centro que la arregle (ni la
nube ni el servidor tienen Chrome con la sesión de Nieto). 9C + 9D ya hacen foto + código en el
servidor, avisan por `10.` (errorWF = 10) y no gastan cuota de Claude. La skill **se queda** para
cuando Nieto esté en el ordenador.

*Qué se pierde frente a la skill.*
1. **Inmediatez:** la skill cambia la foto en minutos; 9C + 9D tardan hasta 12 h (9D) más la pasada
   de 5 (03:00 y 14:00), salvo con **Q-C1** («Aplicar ahora» lanza 9D y luego 5).
2. **Cambio mínimo:** la skill solo cambia la imagen. 9D **regenera la ficha** (0.2 enriquece, 0.3
   hace el PDF) y pasa la pieza por `borrador` → `pdt_regeneración` → `publicado`. Es más trabajo y
   usa la **API de pago** que ya usa 0.2 (**Q-C6**).
3. **La URL de la foto:** la skill garantiza la misma URL. **Falta en el inventario:** si
   `SUSTITUIR FOTO EN DRIVE` de 9D conserva el mismo archivo (y su URL) o crea otro.

**Qué pasa al tocarlo, paso a paso.** (1) `share_target` entrega la foto al Centro por POST
`multipart/form-data` (§ A13, § A14). (2) El Centro valida el formato del código y el tipo y tamaño
del archivo. (3) **El servidor reenvía** código y foto al formulario de 9C, igual que la pestaña de
envío reenvía al webhook de Transcripciones (§ A14). (4) Enseña la respuesta de 9C. (5) Con Q-C1,
«Aplicar ahora» lanza `cerveza.9d` por el puente (§ A6.1), y una rutina corta 9D → 5 (§ A8).

**Piezas que necesita.** § A13–A14 (`share_target`), § A6.1 (puente, para 9D), § A3, § A4, § A9.
«Reenviar a un formulario de n8n» está decidido en § A19.8 (9C es un formTrigger: primero un `POST`
multipart desde el servidor, hipótesis H0 (e); si no, `cerveza.cambiar_foto` en el puente).

**Lo que existe hoy y se reutiliza.** 9C y 9D completos, sus avisos vía `10.`, el Sheet y Drive.

**Lo que hay que construir.**
- Pantalla y `share_target` de imagen. *Hecho:* compartir una foto desde la galería abre la pantalla
  con la foto puesta.
- Reenvío a 9C. *Hecho:* la solicitud aparece en la tabla de solicitudes de 9C y la foto en la
  cuarentena, igual que si se hubiera usado el botón de la web. **Hipótesis:** que el formTrigger de
  9C acepte un POST del servidor; **falta en el inventario:** los nombres de sus campos.
- Con Q-C1: botón «Aplicar ahora». *Hecho:* llega el `completado` de 9D con el mismo `lanzamiento_id`.

**Seguridad y riesgo.** No pide huella para enviar (9C solo encola, como el botón público de la
web); «Aplicar ahora» **pide huella** (escribe en el Sheet y gasta API de pago; § A20.7, Q-A8).
Límite de tamaño y tipo de imagen en el servidor. Ningún secreto nuevo: el formulario de 9C es el
mismo que usa la web.

*Caso de control:* Tras «Solicitud guardada», la solicitud debe estar en la tabla de 9C. Si el
Centro dice «guardada» y la tabla no la tiene, el reenvío está leyendo mal la respuesta de 9C.

**Cómo se prueba sin tocar producción.** (1) Un formulario de prueba nuevo en n8n con los mismos
campos que 9C, que solo devuelve lo recibido: prueba el reenvío. (2) Una sola prueba real, con Nieto,
sobre una pieza elegida y su propia foto actual (el resultado visible no cambia).

**Depende de / bloquea a.** Depende de C-ARM-PWA, Q-C1 (para 9D), C-LAN-CER-9D, C-SW-FLUJO (9C).

**Preguntas abiertas.** Q-C7, Q-C1, Q-C6, Q-N2 (se asume que 9C queda fuera de «todos»).

**Coste.** Construcción: 1–1,5 días. Gasto: ninguno de cuota; la API de pago que ya gasta 0.2 por
cada ficha regenerada (Q-C6).
