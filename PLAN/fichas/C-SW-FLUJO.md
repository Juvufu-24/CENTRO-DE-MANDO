# C-SW-FLUJO — Interruptor de cada flujo

**Cubre:** C-SW-FLUJO.

**Qué ve y qué hace Nieto.** En la fila de cada flujo de n8n, un interruptor con su horario en
palabras («cada día a las 03:00 y 14:00») y, si apagarlo o encenderlo tiene consecuencias, el aviso
al lado; lo toca y el flujo se publica o se despublica en n8n.

**Estados que muestra.**
- **Encendido** · **Apagado: no correrá** (gris, no suena, § A5 punto 4) · **Con candado**
  (`interruptor: siempre`) · **Sin interruptor** (`ninguno`: sub-flujos, si H0 dice que no hace falta
  publicarlos).
- **⚠ Cambios sin publicar:** encenderlo los publicaría (§ A6.2). Pide confirmación explícita.
- **Cambiando…** → el estado que diga n8n al releer. **Error:** «n8n respondió X; sigue apagado».
- **Próxima ejecución** («próxima: hoy 14:00») solo si está encendido.

**De dónde sale el dato.** El estado, de la API de n8n (§ A6.2); el horario, del registro (§ A3),
que lo copia del inventario:

| Flujo | Horario [INV] | Aviso al cambiarlo |
|---|---|---|
| 0.4 Procesar correo | Gmail, cada 1 min | Encender: procesa los correos con foto que lleguen |
| 1 RAMA LOTE | Drive PDT LISTAR, cada 60 min | Encender: puede dar de alta lo que haya en PDT LISTAR con el `_listado.txt` que haya |
| Importador | 06:00 diario (4 colecciones) | Encender: mueve hasta 17/20 fotos por colección cada mañana |
| 4 Barrido | 02:00 y 13:00 | Gasta la API de pago que ya gastaba (Q-C6) |
| 5 Fotos web / 6 SQL | 03:00 y 14:00 / 04:00 y 15:00 | — |
| 8 Marcas | Semanal, día 5 (viernes), 12:00 | Publica en la web |
| 9B / 9D | Regla vacía (frecuencia sin verificar) / cada 12 h | — |
| 7, 9A, 9C | A demanda (consulta y formularios) | Apagar: fallan los botones de la web y el bot de consultas |
| 11 / LANZADOR | Telegram | Apagar: el bot deja de obedecer |
| Fase I | Drive, sondeo semanal (lunes 14:00, sticky) | Encender: importa el CSV más reciente que se suba (sin anti-duplicado) |
| Cola de Transcripciones | Webhook | Apagar: falla la pestaña «Enviar» y `/entrada/` |
| `10.`, `ERRORES MONEYS`, `CM · PUENTE` | Receptores | Candado (Q-N3) |

**Qué pasa al tocarlo, paso a paso.**
1. La pantalla enseña el aviso o borrador, si lo hay, y **todo cambio de interruptor pide huella**
   (§ A20.7, Q-A8).
2. El servidor comprueba de nuevo si hay borrador (puede haber cambiado) y llama a `activate` o
   `deactivate` (§ A6.2).
3. Relee el flujo y pinta lo que diga n8n. Deja un evento `interruptor` en el registro.
4. El interruptor de «todos» de ese proyecto se recalcula (puede pasar a «mixto»).

**Piezas que necesita.** API pública y aplicador de C-SW-TODOS (§ A6.2–A6.3), registro con
`interruptor`, `horario` y `riesgo` (§ A3), reconfirmación (§ A2), vigilante (§ A5).

**Lo que existe hoy y se reutiliza.** La API pública viva [INV]; los horarios de los JSON ya
inventariados; el aplicador de C-SW-TODOS (es el mismo con una lista de un elemento).

**Lo que hay que construir.**
- Traductor de cron a palabras en español. *Hecho:* «0 3,14 * * *» se lee «cada día a las 03:00 y
  14:00»; un horario no reconocido se enseña tal cual, no se inventa.
- Fila con interruptor, aviso y próxima ejecución. *Hecho:* con un flujo de prueba, encender,
  releer la API y apagar dejan el mismo estado en n8n y en la pantalla.
- Campo `riesgo` del registro para los avisos de la tabla. *Hecho:* todo cambio de interruptor pide huella.

**Seguridad y riesgo.** Lo mismo que C-SW-TODOS, de uno en uno: el peligro principal es publicar un
borrador sin querer. Los candados no tienen interruptor en la pantalla: apagarlos sería perder los
avisos de error. Si el cambio falla, el flujo queda como estaba y se dice. Nada lo cambia salvo
Nieto (P10). La clave de la API la guarda solo `centro-n8n` (§ A20.2).

**Cómo se prueba sin tocar producción.** Con los flujos de prueba de C-SW-TODOS. El borrador se
prueba guardando un cambio en un flujo de prueba sin publicarlo.

**Depende de / bloquea a.** Depende de C-SW-TODOS (aplicador), H0 (b, d), Q-N4. Bloquea a C-RUT
(el interruptor al lado del paso parado) y a C-AV-PROX (solo avisa de los encendidos).

**Preguntas abiertas.** Q-N1, Q-N2, Q-N3. *Falta en el inventario:* la frecuencia real del
`scheduleTrigger` con regla vacía de 9B (hipótesis 4).

**Coste.** 1 día (sobre el aplicador de C-SW-TODOS). Recurrente: ninguno.
