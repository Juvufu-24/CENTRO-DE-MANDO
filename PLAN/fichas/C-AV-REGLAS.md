# C-AV-REGLAS — Qué suena y qué se guarda (reglas de relevancia)

**Cubre:** C-AV-REGLAS (las reglas, las horas de silencio y la prueba de que llegan al Android).

**Qué ve y qué hace Nieto.** En Ajustes ve una lista corta de reglas («Errores de n8n: suena»,
«Ejecución terminada: solo se guarda»…), cambia cada una con un toque, fija las horas de silencio y
pulsa «Probar» para comprobar que un aviso llega al móvil con la pantalla apagada.

**Estados que muestra.**

| Elemento | Estados |
|---|---|
| Regla | `suena` · `silencio` · `solo registro`; con marca «cambiada por ti» si difiere de la de fábrica, y «Restablecer» |
| Horas de silencio | Activas (23:00–08:00, propuesta) · desactivadas |
| Aparato | «Recibe avisos» con la hora del último recibido · «Sin permiso» · «Suscripción caducada: vuelve a activar» |
| Prueba | Reposo · «Enviada 10:02» · «Recibida a los 3 s» · «No confirmada tras 60 s» |

**De dónde sale el dato.** Reglas de fábrica: `config/avisos.yaml` en el repositorio (§ A9). Cambios
de Nieto: tabla `reglas_aviso` de la base, que manda sobre el archivo. Cada regla casa por **tipo,
proyecto y gravedad** y decide una de tres salidas. Hoy no existe nada de esto: Telegram avisa de
todo lo que `10.` y `ERRORES MONEYS` mandan, sin filtro [INV § 10].

Significado de las tres salidas (precisión mía sobre § A9):
- **suena:** aparece en la pestaña y llega como push al móvil con sonido.
- **silencio:** aparece en la pestaña y suma al número; **no** hay push.
- **solo registro:** no aparece en Avisos; queda en el Registro (C-REG).

Gravedad por tipo: **grave** = error de n8n, sin señal, salud, fallo de lanzamiento, tarea de Claude
fallida, transcripción fallida o atascada. **Normal** = revisión pendiente, parcial. **Info** = el
resto. La tabla completa de qué suena por defecto es la de § A9 y se carga tal cual.

**Qué pasa al tocarlo, paso a paso.**
1. Nieto abre Ajustes → Avisos y toca el estado de una regla. El servidor guarda la fila en
   `reglas_aviso`; vale para los avisos **nuevos** (los ya guardados no cambian).
2. Si pone una regla **grave** en «solo registro» o «silencio», sale una confirmación simple: «Si
   silencias Telegram, un error así solo se verá en el Registro». Sin huella: no toca procesos.
3. Cuando entra un evento, el servidor busca la regla más específica (proyecto + tipo antes que solo
   tipo), aplica las horas de silencio y decide.
4. **Horas de silencio:** de 23:00 a 08:00 solo suena lo grave; lo demás pasa a `silencio`. No se
   aplaza ni se reenvía por la mañana: queda en la pestaña con su número.
5. **Agrupar:** avisos del mismo proceso y tipo en 30 min = uno solo; suena el primero, no los
   siguientes (§ A9).
6. **Push:** Web Push con VAPID, urgencia alta para lo que suena y caducidad de 24 h (§ A9). El
   service worker, al recibirlo, avisa al servidor (`/api/push/acuse`) y enseña la notificación.
7. **Probar:** «Probar» manda un aviso de prueba de gravedad grave **a ese aparato**; el acuse del
   paso 6 pinta «recibida a los N s». Si no hay acuse en 60 s, «No confirmada».

**Piezas que necesita.** Almacén de eventos § A4; tipos y estados § A9; push y service worker
§ A13 (hitos 2 y 3); claves VAPID en `.env` § A16; sesión § A2. **Propias:** `config/avisos.yaml`
con esquema validado al arrancar; tabla `reglas_aviso`; tabla `suscripciones_push` (aparato, endpoint,
creada, último acuse).

**Lo que existe hoy y se reutiliza.** Las reglas de § A9 como valores por defecto. El patrón de
`config/` validada del registro (§ A3). **No existe:** push, service worker, ni acuse.

**Lo que hay que construir.**
1. Archivo de fábrica y su carga. *Hecho si:* un `avisos.yaml` con un tipo mal escrito impide
   arrancar el servicio con un mensaje que dice cuál.
2. Cambios de Nieto sobre el archivo. *Hecho si:* cambiar «Ejecución de n8n» a `suena` no toca el
   archivo, sobrevive a un despliegue y «Restablecer» vuelve al valor de fábrica.
3. Horas de silencio. *Hecho si:* un error a las 03:00 suena y una revisión a las 03:00 no suena
   pero aparece. **Caso de control:** si la revisión sonara, la gravedad está mal asignada.
4. Suscripción push por aparato y manejo de caducidad. *Hecho si:* un `410 Gone` del servicio push
   marca la suscripción como caducada y Ajustes lo dice (es lo que pasa cuando Android la retira).
5. Botón «Probar» con acuse. *Hecho si:* con el móvil bloqueado, la pantalla se enciende con sonido y
   la tabla guarda el retraso. **Caso de control:** si solo llega al desbloquear, el ahorro de batería
   de Chrome está bloqueando el service worker (§ A13).
6. Comprobación de los cuatro hitos de § A13 en el Android real (instalar, pantalla apagada, 24 h
   sin abrir, «Compartir»). *Hecho si:* se anota la fecha y el modelo de móvil en el registro de
   hitos.
7. Que el sonido sea el de Android. Un sitio web **no elige el sonido**: lo da el canal de
   notificaciones que Android asigna a la app instalada. *Hecho si:* Nieto confirma que lo oye;
   si no, se ajusta en Android → Notificaciones → Centro de mando (**hipótesis**, se prueba en H1/§ A13).

**Seguridad y riesgo.** Las claves VAPID viven en `.env` (§ A16); la suscripción es un secreto de
entrega: se guarda en la base, no en el registro de nginx ni en logs. Riesgo grande: **quien silencia
Telegram deja de tener respaldo**. Mitigación: lo grave no puede pasar a «solo registro» sin la
confirmación del paso 2, y la barra del pie dice «portátil/n8n: hace…» (§ A12). Si el Centro está caído
no hay push: ver el hueco en `C-TG.md`.

**Cómo se prueba sin tocar producción.** Reglas con un `avisos.yaml` de prueba y eventos sintéticos
(`prueba.cm`); horas de silencio probadas cambiando el reloj del servidor de pruebas, no el de
producción. El push se prueba con el botón «Probar» (no toca n8n ni Telegram) en un Android real.

**Depende de / bloquea a.** Depende de: C-AV-PEST, C-ARM-PWA (instalación), § A13. Bloquea a: todos
los avisos que han de sonar, y a la decisión de silenciar Telegram (C-TG).

**Preguntas abiertas.** Las horas de silencio (23:00–08:00) son una propuesta de § A9 que Nieto no ha
confirmado: sin `Q-` en `PREGUNTAS.md`; asumo la propuesta. Sin otras.

**Coste.** Construcción: 3 jornadas más las pruebas en el móvil (estimación). Recurrente: ninguno; el
servicio de push es gratuito.
