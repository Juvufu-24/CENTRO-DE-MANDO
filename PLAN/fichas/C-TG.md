# C-TG — Telegram: convivir y silenciar sin perder nada

**Cubre:** C-TG (el bloque «Telegram», la bifurcación de avisos en origen y el procedimiento para
silenciar los chats).

**Qué ve y qué hace Nieto.** Un bloque «Telegram: el bot sigue donde estaba» con un botón por bot
(«Abrir el bot»), y una comprobación de paridad que le dice cuándo puede silenciar Telegram sin
perder nada.

**Estados que muestra.**

| Elemento | Estados |
|---|---|
| Bloque | Reposo con los enlaces a los bots |
| Paridad | «Aún no comparada» · «Cuadra: N de N en 7 días» · «Faltan M avisos en el Centro» |
| Bifurcación en origen | Por flujo (`10.`, `ERRORES MONEYS`, `LANZADOR`): «Activa» · «Falta» (sin evento reciente) |

**De dónde sale el dato.** El enlace: `tg://` al bot, que existe hoy [C-TG, catálogo]. **Falta en el
inventario:** los nombres de usuario de los bots (hacen falta para el enlace). Hay **dos bots de
avisos**: `TELEGRAM CERVEZAS` (lo usan `10.` y `11.`; el sticky de 11 dice que no se publique otra copia
con el mismo bot) y `TELEGRAM MONEYS` (`LANZADOR` y `ERRORES MONEYS`); el bot «Cerveza Consultas»
(flujo 7) es otro [INV § 7, 10, 11, MON 0]. La paridad la calcula el Centro comparando los eventos
recibidos con los avisos que **debió** mandar cada flujo (lectura de ejecuciones, § A6.4); el
**recuento de Telegram no se puede leer** (un bot no ve sus propios mensajes ni los de otros bots
[INV, Telegram]), por eso la paridad compara contra n8n, no contra Telegram.

**Qué pasa al tocarlo, paso a paso.**
1. «Abrir el bot» abre la conversación en la app de Telegram con el enlace `tg://`.
2. **Qué cambia en `10.`:** un nodo HTTP en paralelo a `TELEGRAM - Enviar Notificación`, a la salida
   de `EVENTO - Preparar aviso` y de `ERROR - Preparar aviso`, que manda el mismo objeto a
   `POST /api/eventos` (§ A4, § A10). Telegram sigue recibiendo exactamente lo mismo.
3. **`ERRORES MONEYS`:** nodo HTTP en paralelo al de Telegram, con **proceso, estado `fallido`, hora e
   id de ejecución, sin el texto del error**: ese texto puede traer partes de la petición a Splitwise
   (P15). Telegram sigue recibiéndolo completo.
4. **`LANZADOR`:** un nodo HTTP tras cada aviso de éxito («Consolidación… completada», «Exportación…»,
   «Reporte…», «CSV subido») para lo lanzado **desde Telegram**. Lo lanzado desde el Centro vuelve
   por el puente (§ A6.1). La fase I no avisa al terminar [INV § MON 1]; la cubre la lectura de
   ejecuciones.
5. Cada nodo lleva reintento (3 × 10 s) y «continuar si falla», para que Telegram reciba el aviso
   aunque el Centro esté caído (§ A4). Credencial: Header Auth de n8n con el token del emisor (§ A16).
6. **Silenciar Telegram** es de Nieto: en la app de Telegram, silenciar los chats de los dos bots de
   avisos («Silenciar» → «Para siempre»). Reversible; no cambia ningún flujo; todo sigue llegando.
7. **Cuándo hacerlo:** cuando la paridad diga «Cuadra» siete días seguidos y la prueba de push de
   C-AV-REGLAS haya salido bien en el Android.

**Piezas que necesita.** § A4 (entrada y reintentos), § A9 (tipos), § A10 (la decisión), § A16
(token por emisor), § A17 (son cambios de Cerveza y MONEYS, con su copia y aprobación). **Propia:** la
comprobación de paridad (cuenta de la lectura de ejecuciones frente a eventos recibidos, por flujo).

**Lo que existe hoy y se reutiliza.** `10.` ya tiene un punto único por donde pasan todos los avisos
de Cerveza; el `LANZADOR` y `ERRORES MONEYS` son cortos. El contrato de `10.` se reusa tal cual.
**Falta en el inventario:** si `EVENTO - Preparar aviso` conserva el objeto original además del texto
(el código enmascara tokens): si solo deja el texto, el nodo HTTP debe colgar **antes** de preparar el
aviso, no después.

**Lo que hay que construir.**
1. Bloque «Telegram» con un enlace por bot. *Hecho si:* tocar abre Telegram en el bot correcto.
2. Los tres cambios de n8n (proyectos Cerveza y MONEYS). *Hecho si:* un evento de prueba llega a
   Telegram **y** al Centro; con el Centro parado, llega a Telegram y el flujo no falla.
3. Paridad por flujo. *Hecho si:* al ejecutar a mano un flujo de prueba con error, el contador sube en
   ambos lados; si una bifurcación falta, sale «Falta».
4. **Huecos conocidos que el Centro cubre mejor que Telegram:** 1 RAMA LOTE, 7 y 11 no tienen
   `errorWorkflow` y hoy no avisan de sus fallos [INV, errorWorkflow]; la lectura de ejecuciones los
   detecta (aviso mínimo, sin detalle). Proponer a Cerveza añadirlo (§ A17).
5. Guía de «cómo silenciar» (texto en el bloque).

**Seguridad y riesgo.** El chat ID de Nieto está **literal** en varios nodos [INV]: no se copia a
ningún nodo nuevo ni a esta ficha. Hueco real: **con Telegram silenciado y el Centro caído, nadie
suena.** Telegram sigue recibiendo, pero sin sonido. Se ve en la barra del pie («última lectura
09:42») solo si se abre la app. Lo cubren `CM · VIGÍA`, que avisa por un chat que Nieto no silencia (§ A19.6, § A20.9), y,
para la caída de la máquina entera, el vigía externo de Q-A9. Mientras no existan, Nieto puede dejar
sin silenciar el bot de MONEYS o de Cerveza para lo grave.
Mantener sin silenciar el bot «Cerveza Consultas» (es una conversación, no un aviso). Las respuestas de
`11.` a `/ayuda` y a órdenes desconocidas siguen yendo solo a Telegram: no son avisos.

**Cómo se prueba sin tocar producción.** Copia de `10.` con el nodo nuevo y un flujo de prueba
(`prueba.cm`) que lo llame por su `executeWorkflowTrigger`; la copia manda a un chat de prueba, no al
de Nieto. Caso de control: la copia sin el nodo HTTP no debe generar evento. Nada se prueba con los
flujos de producción.

**Depende de / bloquea a.** Depende de: C-AV-PEST, C-AV-REGLAS, C-AV-N8N, el almacén de eventos (§ A4).
Bloquea a: silenciar Telegram.

**Preguntas abiertas.** [Q-N3](../PREGUNTAS.md) (receptores siempre encendidos: recomendado sí).
[Q-M5](../PREGUNTAS.md) (sin texto de error en MONEYS). [Q-A2](../PREGUNTAS.md) (ruta de los avisos
de n8n al Centro; asumo dominio público, H1).

**Coste.** Construcción: 2 jornadas del Centro más 1 jornada entre Cerveza y MONEYS (estimación).
Recurrente: ninguno.
