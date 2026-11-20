# C-TRA-ENVIO — Enviar un link a transcribir (pestaña «Enviar» y «Compartir»)

**Cubre:** C-TRA-ENVIO y C-LAN-TRA (es el único «lanzar» de este flujo). La foto compartida se
entrega a `C-CMD-FOTO` (no es de esta ficha).

**Qué ve y qué hace Nieto.** Abre «Enviar», pega un link y toca «Enviar»; o, desde YouTube o X,
elige «Compartir → Centro de mando» y el link ya está puesto: un toque más.

**Estados que muestra.**

| Estado | Cómo se ve |
|---|---|
| Reposo | Campo de link enfocado, botón «Pegar», botón «Enviar» grande |
| Link reconocido | Etiqueta pequeña con el origen que dirá n8n: YouTube, X, otro link |
| Enviando | Botón con «Enviando…» |
| Éxito | «Aceptado: está en la cola» (con el texto que devuelva n8n) y el campo vacío y listo |
| Rechazado | Lo que diga n8n (`Responder Rechazado`), con el link conservado |
| Repetido | «Este link lo enviaste hace 2 h. ¿Enviar otra vez?» |
| Flujo apagado | «El flujo de Transcripciones está apagado: no recibirá nada» + enlace a su interruptor |
| Sin red | «Guardado en el móvil: se enviará al volver la red» |
| Error del servidor | «No llegó a n8n» con «Reintentar»; el link no se pierde |

**De dónde sale el dato.** El formulario actual está en `https://juvufu.duckdns.org/entrada/` y envía al
webhook `/webhook/cola-transcripcion` de n8n (flujo `862yEdXdOdWJGnui`), que clasifica el origen
(YouTube, X, archivo local, otro link, rechazado) y crea la fila en Notion [INV § TRANS, servidor].
**Falta en el inventario:** los campos exactos de `entrada.html` y del cuerpo del webhook (no se abrió
el archivo del servidor), y si el webhook pide cabecera de autenticación (**hipótesis**: no, porque lo
llama un navegador). La versión v2 añade `forzar_whisper`; si está desplegada, hay una casilla
([Q-T1](../PREGUNTAS.md); asumo que no hasta comprobarlo). El origen «archivo local» no tiene sentido
desde el móvil: se oculta.

**Qué pasa al tocarlo, paso a paso.**
1. Nieto abre «Enviar». La pantalla pregunta por el estado del flujo (adaptador de n8n, § A6.2) y
   deshabilita «Enviar» con el aviso si está despublicado.
2. «Pegar» lee el portapapeles (Chrome pide permiso la primera vez, **hipótesis**) y, si es un link,
   lo pone en el campo; «Enviar» queda a un toque. Una opción «enviar al pegar» queda desactivada.
3. «Enviar»: el navegador manda `POST /api/transcripciones` al Centro (con la sesión). **El servidor**
   reenvía al webhook por `http://127.0.0.1:5678` (sin salir a internet; § A14) y responde con lo que
   diga n8n. Así no hay problema de dominios cruzados y queda en el registro.
4. El servidor guarda en `envios` (hora, link, origen, respuesta). Si el mismo link está en las últimas
   24 h, antes de reenviar pregunta (estado «Repetido»).
5. **Compartir:** el manifiesto declara `share_target` (`POST`, `multipart/form-data`, `title`, `text`,
   `url` y archivos de imagen; § A14). En Android `url` llega vacío y el link viene en `text`: el
   servidor busca el **primer** `http(s)://` en `url`, `text` y `title`, en ese orden.
6. Si hay link: abre «Enviar» con él puesto (sin ponerlo en la barra de direcciones: se guarda en el
   almacén temporal de § A19.1, 10 min, con los límites de § A20.8). Un toque lo manda. Si no hay link ni imagen: «No he encontrado ningún
   link» y los textos recibidos para copiarlos a mano.
7. Si llega una **foto**, abre «Cambiar la foto de una pieza» (C-CMD-FOTO → 9C), no esta pantalla.
8. Sin red, un service worker guarda el link y lo envía al volver (§ A13); se muestra como pendiente.

**Piezas que necesita.** § A14 (envío por el servidor y `share_target`), § A13 (app instalable,
service worker), § A2 (sesión), § A6.2 (estado del flujo), § A4 (el envío es un evento `iniciado`/
`completado` del proceso `transcripciones.envio`). **Propias:** tabla `envios`; ruta `POST /compartir`;
la extracción del primer link.

**Lo que existe hoy y se reutiliza.** El formulario `/entrada/` (se queda tal cual; [Q-T3](../PREGUNTAS.md))
y el flujo `862yEdXdOdWJGnui`. El Centro no cambia el flujo: manda lo mismo que el formulario.

**Lo que hay que construir.**
1. Pestaña «Enviar» con pegar y enviar. *Hecho si:* desde la pantalla de inicio, con link en el
   portapapeles, son **dos toques** (Pegar, Enviar) y la fila aparece en Notion.
2. Reenvío por el servidor con la respuesta de n8n tal cual. *Hecho si:* un link no reconocido muestra
   el rechazo de n8n.
3. `share_target` y extracción. *Hecho si:* compartiendo desde YouTube y desde X en el Android real, el
   link llega puesto (hito 4 de § A13). **Caso de control:** si llega vacío, el link estaba en `text` y
   no se leyó.
4. Estado de flujo apagado. *Hecho si:* con el flujo despublicado, «Enviar» está deshabilitado y lo
   dice. Esto importa hoy: con todo sin publicar, el envío fallaría.
5. Aviso de repetido y cola sin red. *Hecho si:* el mismo link dos veces pregunta; en modo avión se
   guarda y se envía al volver.
6. **Riesgo de acceso:** la cookie de sesión es `SameSite=Strict` (§ A2) y el `POST` de «Compartir» llega
   desde fuera de la app. *Hecho si:* compartiendo con la sesión abierta no se pide el acceso; si se
   pide, el link queda en el almacén temporal (§ A19.1) hasta entrar. Se comprueba en el hito 4.

**Seguridad y riesgo.** El link no es secreto, pero lo compartido sin sesión va al almacén temporal (§ A19.1, límites de § A20.8), no a la dirección.
El reenvío no expone el webhook: el navegador solo habla con el Centro. Enviar un link **crea una fila
y gasta tiempo de GPU del portátil**: no es una acción de riesgo (no gasta cuota ni escribe en
Splitwise), sin huella. Si el flujo falla, Nieto lo ve en pantalla y la fila no existe: no se pierde
ningún link porque queda en `envios`.

**Cómo se prueba sin tocar producción.** Un webhook de prueba en un flujo nuevo (`prueba.cm`) con la
misma forma, que responde aceptado o rechazado; el Centro apunta a él en pruebas. Para «Compartir», la
app instalada en el Android desde un entorno de pruebas. No se envían links al webhook real hasta el
último paso, con un link de prueba inofensivo que se borra de Notion.

**Depende de / bloquea a.** Depende de: C-ARM-PWA, C-ARM-ACCESO, § A14. Bloquea a: C-CAB-TRA (usa
`envios` para «esta semana», hipótesis) y al retiro de `/entrada/` ([Q-T3](../PREGUNTAS.md)).

**Preguntas abiertas.** [Q-T1](../PREGUNTAS.md) (casilla «Forzar Whisper»; asumo que no).
[Q-T3](../PREGUNTAS.md) (`/entrada/` se queda un mes). [Q-A1](../PREGUNTAS.md) (dominio).

**Coste.** Construcción: 3 jornadas (estimación; el hito de «Compartir» en el móvil puede alargarla).
Recurrente: ninguno.
