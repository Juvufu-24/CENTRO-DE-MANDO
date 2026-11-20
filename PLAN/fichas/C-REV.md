# C-REV — Revisiones de Nieto («Revisión fase II · octubre»)

Cubre: **C-REV**. Usa § A11.5, § A11.6, § A11.8, § A4, § A9. Se pinta como aviso en C-AV-REV.

**Qué ve y qué hace Nieto.** Una tarjeta «Revisión fase II · octubre» que dice qué hizo la fase y dónde
mirarlo; Nieto la mira en Splitwise o en el Sheet y la cierra con «Dar por buena» o «Rechazar» con una
nota.

**Estados que muestra.** *Abierta* (suena una vez) · *Vista* · *Buena* · *Rechazada* (con su nota) ·
*Sustituida* (se relanzó la fase y hay una revisión nueva). Nunca se cierra sola (§ A9).

**De dónde sale el dato.**
- **Qué la abre** (§ A11.5): un evento de fin bueno de una fase («Revisión fase II · octubre»); uno de
  fallo («Revisión del fallo de la fase II · octubre»); y la llegada de Revolut cuando la deducción la
  ve. Propuesta para Revolut, que llega a goteo durante el mes: se abre **después del fin de mes**, en
  la primera deducción que vea gastos. Si la fase se lanzó desde Telegram y el `LANZADOR` aún no avisa
  al Centro (§ A17), la abre la deducción o la red de seguridad de § A4 en la siguiente lectura.
- **Qué contiene:** el evento (proceso, estado, mes, hora, enlace a la ejecución) y los `revisar` de la
  fase en la configuración (§ A11.1), p. ej. «Gastos de Trade Republic del mes en "Mismamente Yo Mismo"»
  y su enlace. **Ningún dato de Splitwise** (P15): la tarjeta dice dónde mirar, no lo que hay.
- **Arranque (Q-M9, asumo (a)):** la última fase hecha de cada mes abierto abre su revisión con motivo
  «arranque»; las anteriores se guardan ya cerradas como «buena por arranque». Hoy: una sola,
  «Revisión fase II · octubre».

**Qué pasa al tocarlo, paso a paso.**
1. El evento entra (§ A4) o la deducción detecta el cambio (§ A11.2) → se crea la fila en `revisiones`
   y un aviso de tipo revisión que **suena una vez** (§ A9).
2. Nieto la abre: pasa a *vista*; ve el evento, el enlace a la ejecución y la lista de qué mirar.
3. «Dar por buena»: la fase queda revisada, la guía recalcula y la siguiente fase se desbloquea
   («Próximo paso: fase III de octubre»). El aviso pasa a *resuelto*.
4. «Rechazar» pide una nota corta: la fase vuelve a *pendiente*, la siguiente sigue bloqueada y la guía
   dice «Rehacer la fase II de octubre». El aviso pasa a *resuelto*, y la fase no sale como hecha hasta
   que una ejecución nueva abra otra revisión.
5. Relanzar una fase con su revisión abierta marca la vieja como *sustituida* y abre la nueva.
6. Todo cierre deja evento en el registro (C-REG): quién, cuándo, buena o rechazada.

**Piezas que necesita.** § A11.5 (tabla `revisiones`), § A11.2 (recalcular la guía), § A4 (evento de
origen y de cierre), § A9 (aviso de tipo revisión, que solo se resuelve a mano). Campos propuestos de
`revisiones`: `id, ciclo, mes, fase, motivo (ok | fallo | llegada | arranque), evento_id, abierta_en,
estado, nota, cerrada_en, cerrada_por`.

**Lo que existe hoy y se reutiliza.** Nada en los sistemas: «hasta ahora no formaban parte del proceso»
(REQUISITOS, MONEYS 4). Se reutiliza el enlace a la ejecución cuando el evento lo trae (en MONEYS,
`ERRORES` no lo manda, C-PROC-LOG).

**Lo que hay que construir.**
- Apertura por los tres orígenes y por arranque. *Hecho:* con los datos de prueba de octubre se abre
  exactamente una revisión, la de la fase II.
- Cierre bueno y rechazado. *Hecho:* «Dar por buena» cambia la frase de la guía a «Próximo paso: fase
  III de octubre» y desbloquea su botón; «Rechazar» deja la III bloqueada y la frase en «Rehacer la fase
  II de octubre».
- Idempotencia: *Hecho:* el mismo evento recibido dos veces (§ A4, `id_evento`) abre una sola revisión.
- Aviso que suena una vez. *Hecho:* una revisión abierta tres días no vuelve a sonar.

**Seguridad y riesgo.** Cerrar una revisión no lanza nada, así que no pide huella; queda registrada.
Riesgo: dar por buena sin mirar. Mitigación: la tarjeta lleva el enlace directo a lo que hay que mirar
y, si hay un aviso de datos abierto del mismo mes (Q-M3), «Dar por buena» lo enseña antes de cerrar.
La nota la escribe Nieto: la pantalla le pide que no copie importes (P15), sin poder impedirlo. Sin
secretos propios.

**¿Sirve para Cerveza? (Q-C5).** Sí, sin cambiar la pieza: una revisión es «una ejecución que Nieto
tiene que mirar» (§ A11.6), y bastaría declarar que `cerveza.rama-lote` abre revisión al terminar.
**No se activa en v1** (asumo la recomendación de Q-C5): los `pendiente_revision` ya se siguen en
C-CER-PROT, y RAMA LOTE hoy no avisa al terminar [INV § 1], así que solo se abriría por la red de
seguridad, sin detalle.

**Cómo se prueba sin tocar producción.** Eventos inyectados en una base de prueba (ok, fallo, duplicado,
relanzamiento) y comprobación de la tabla y de la guía. Ningún flujo real se ejecuta.

**Depende de / bloquea a.** Depende de C-MON-GUIA, C-AV-PEST, C-AV-REV, C-REG. Bloquea a C-MON-BLOQ
(el requisito `revisada: true`).

**Preguntas abiertas.** Q-M9 (arranque), Q-C5 (Cerveza), Q-M4 (si Revolut no se consolida a propósito,
su revisión solo dice «llegó»), Q-M5.

**Coste.** Construcción: 1,5 días. Recurrente: 0 €.
