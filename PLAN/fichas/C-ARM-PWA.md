# C-ARM-PWA — Instalar la app en el móvil: icono, avisos y «Compartir»

**Cubre:** C-ARM-PWA (REQ P6 y P11). Aquí vive también el destino de «Compartir» de Android
(`share_target`, § A14), que alimenta C-TRA-ENVIO y C-CMD-FOTO.

**Qué ve y qué hace Nieto.** Instala el Centro de mando desde Chrome, lo abre como una app con su icono
y a pantalla completa, recibe los avisos con el móvil bloqueado, y desde YouTube, X o la galería toca
«Compartir» y elige «Centro de mando».

**Estados que muestra.**

| Momento | Estado | Qué se ve |
|---|---|---|
| Instalación | No instalada | Ajustes: «Instalar en este móvil» (si Chrome lo ofrece) o la pista «Menú de Chrome → Instalar app» |
| Instalación | Instalada | Se abre sin barra del navegador; el botón de instalar desaparece |
| Avisos | Sin permiso | «Activar avisos» (se pide **al tocar**, no al abrir) |
| Avisos | Concedido | «Avisos activos en este móvil» y botón «Mandar un aviso de prueba» |
| Avisos | Denegado | «Chrome los tiene bloqueados: ajustes del móvil → Avisos» |
| Avisos | Suscripción caducada | «Hay que reactivar los avisos» (se detecta al abrir) |
| Compartir | Llega un link | Se abre **Enviar** con el link puesto y el botón listo (un toque) |
| Compartir | Llega una foto | Se abre «Cambiar la foto de una pieza» con la foto; solo pide el código |
| Compartir | Sin sesión | Pide la huella y, tras entrar, **continúa** con lo compartido |
| Compartir | Sin link ni foto | Enseña el texto recibido y «No encontré un link» |

**De dónde sale el dato.** Instalación y suscripción son del propio móvil y se guardan (la parte pública)
en la tabla de suscripciones del Centro, una por aparato. Las claves VAPID viven en
`/opt/centro/.env` (§ A9, § A16). Lo compartido llega por `POST` del sistema Android. **Falta en el
inventario:** cómo entrega Android los campos a un `share_target` instalado; § A14 afirma que `url`
llega vacío y el link viene en `text` citando «[INV]», pero el inventario no lo recoge. Se trata como
**hipótesis** y se mide en la prueba 4.

**Qué pasa al tocarlo, paso a paso.**

*Instalar.* Chrome comprueba el manifiesto (HTTPS, nombre, iconos, `start_url`, service worker) y
ofrece instalar; se crea el icono.

*Activar avisos.* (1) Nieto toca «Activar avisos». (2) Chrome pide el permiso. (3) El service worker
crea la suscripción con la clave pública VAPID. (4) El Centro la guarda. (5) Un aviso de prueba sale
por Web Push con urgencia alta y caducidad de 24 h (§ A9) y el service worker lo muestra.

*Compartir un link.* (1) Android muestra el Centro de mando entre las apps. (2) Manda `POST
/compartir` (`multipart/form-data` con `title`, `text`, `url`). (3) El servidor busca **el primer
enlace** en los tres campos (§ A14). (4) Responde con una redirección a `#/enviar` con el link. (5)
Nieto toca enviar y el **servidor** reenvía al webhook de transcripciones (ver C-TRA-ENVIO).

*Compartir una foto.* Igual, con `files` de imagen. El servidor guarda la foto en un sitio temporal
(10 minutos, § A19.1), abre C-CMD-FOTO con ella, y al terminar el flujo 9C la borra.

**Piezas que necesita.**
- App instalable: § A13 (manifiesto, service worker). Destino de «Compartir»: § A14.
- Push, VAPID, reglas de qué suena: § A9. Sesión y huella: § A2. Secretos: § A16.
- **Propias:** (a) manifiesto con `display: standalone`, iconos 192 y 512 más uno «maskable», y
  `share_target` solo con `image/*` y texto (§ A20.8; el CSV de MONEYS nunca entra por aquí); (b) la ruta `POST /compartir`; (c) la tabla de suscripciones;
  (d) el almacén temporal de § A19.1 (tope de 50 MB o 20 entradas, 2 KB de texto, 10 MB por envío: § A20.8); (e) el «pendiente de compartir» que sobrevive a la
  pantalla de acceso.

**Lo que existe hoy y se reutiliza.** Nada de la app: es nueva. Se reutiliza el patrón de un servicio
de Flask propio (§ A1) y el webhook de transcripciones que ya recibe links [INV § TRANS]. El Web Push
en Android «con HTTPS, service worker y permiso» está documentado por Chrome, pero **no probado aquí**
[INV § Claude, Splitwise y Telegram].

**Lo que hay que construir.** Cada punto es una **prueba real en el móvil de Nieto**:
1. **Instalar.** *Hecho si:* desde el menú de Chrome aparece «Instalar app»; queda un icono propio; se
   abre a pantalla completa sin barra de direcciones.
2. **Push con pantalla apagada.** *Hecho si:* con el móvil bloqueado, la pantalla apagada y la app
   **cerrada** (quitada de recientes), un aviso de prueba llega en menos de 30 s y suena. *Caso de
   control:* si solo llega al desbloquear, la urgencia o el ahorro de batería de Android para Chrome
   están mal (§ A13).
3. **Push tras 24 h.** *Hecho si:* sin abrir la app en un día entero, un aviso de prueba sigue
   llegando.
4. **Compartir desde YouTube y desde X.** *Hecho si:* el Centro aparece en «Compartir» de ambas apps;
   el link llega entero (con el texto de YouTube que lo rodea ya descartado) y abre Enviar con él. *Caso
   de control:* si llegara vacío, el servidor no está mirando `text`.
5. **Foto desde la galería.** *Hecho si:* con una foto de la galería, «Compartir → Centro de mando» abre
   el cambio de foto con la foto visible; con el código puesto, 9C la recibe; la copia temporal ya no existe
   a los 10 minutos.
6. **Compartir con la sesión caducada.** *Hecho si:* tras la huella, la app abre lo compartido, no la
   pantalla de inicio.
7. Caparazón sin conexión. *Hecho si:* en modo avión la app abre y dice «Sin conexión» (C-ARM-PANT).

**Seguridad y riesgo.** La cookie es `SameSite=Strict`; el reparto de Android puede llegar como
navegación sin cookie y mandar a Acceso (**hipótesis**, se mide en 6). Si ocurre, la ruta de
compartir usa un token de un solo uso en vez de relajar la cookie. Lo compartido no se guarda en la base
ni en logs. Nada de Splitwise pasa por el caparazón (P15). Los avisos push no llevan importes.
El permiso de avisos se pide con un toque, nunca al cargar.

**Cómo se prueba sin tocar producción.** Estas pruebas necesitan HTTPS y un Android real, y no se pueden
simular: se hacen en el dominio definitivo **antes** de que haya datos o flujos conectados, con
el aviso de prueba y un link inventado (nada llega a n8n hasta que C-TRA-ENVIO esté listo). Antes, en
local, se comprueba el manifiesto con las herramientas de Chrome (Lighthouse/«Application»).

**Depende de / bloquea a.** Depende de: C-ARM-ACCESO, § A1 (dominio y certificado), C-AV-PEST (qué
avisa). Bloquea a: C-TRA-ENVIO y C-CMD-FOTO en su entrada desde «Compartir», y a todos los avisos
fuera de la app.

**Preguntas abiertas.** [Q-A1](../PREGUNTAS.md): el manifiesto y las suscripciones se atan al dominio;
cambiarlo obliga a reinstalar y reactivar avisos. [Q-C7](../PREGUNTAS.md): la foto compartida solo tiene
sentido si se elige 9C + 9D (asumo la recomendación). [Q-T3](../PREGUNTAS.md) no afecta.

**Coste.** Construcción: 4 jornadas (estimación), más la tanda de pruebas en el móvil. Recurrente:
ninguno (Web Push no cuesta).
