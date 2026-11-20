# C-SW-TODOS — Interruptor de «todos los flujos»

**Cubre:** C-SW-TODOS (uno por proyecto —Cerveza, MONEYS, Transcripciones— y uno global).

**Qué ve y qué hace Nieto.** Arriba de cada pestaña de proyecto, un interruptor «Flujos: encendidos
/ apagados / mixto 9 de 12»; lo toca, ve la lista de lo que va a cambiar, pone la huella y lo ve
cambiar flujo a flujo.

**Estados que muestra.**
- **Encendido** (todos los del grupo publicados) · **Apagado** (ninguno) · **Mixto: N de M**, con la
  lista. El estado se **deduce de n8n en cada lectura**, no de lo último que se pulsó (§ A6.3).
- **Confirmación:** riesgo («Enciende 9 flujos: los programados empezarán a correr a su hora; RAMA
  LOTE mirará PDT LISTAR cada 60 min» y el aviso de la carrera con `_listado.txt`, § A20.14), la lista, los **excluidos con su motivo**, y la huella.
- **Aplicando: 5 de 9**, con cada flujo en ✓, ✗ o en espera.
- **Resultado:** «9 de 9 encendidos» o «mixto: 7 de 9 · Reintentar los 2», con el error de cada uno.
- **Candados:** `10.`, `ERRORES MONEYS` y `CM · PUENTE` se ven encendidos con candado; si uno
  aparece apagado, aviso de salud (§ A12, Q-N3).

**De dónde sale el dato.** El grupo: los procesos del registro con `en_todos: true` (§ A3). El
estado: `GET /api/v1/workflows` de n8n, vía `centro-n8n` (que guarda la clave, § A20.2), al abrir la pestaña, cada minuto y tras
cada cambio. La API existe y pide clave [INV, medido: `401` sin clave].

**Qué es «todos»** (§ A6.3, ajustado a Q-N2 con su recomendación):

| Proyecto | Entran | Fuera, y por qué |
|---|---|---|
| Cerveza | 0.4, 1 RAMA LOTE (hasta que tenga entrada invocable, Q-C1; luego sale, § A20.14), importador, 4, 5, 6, 8, 9B, 9D, **11** (§ A19.13) | 7, 9A, 9C (Q-N2 (b): son la consulta y los formularios de la web, no hacen nada solos); `10.` (receptor); 3.A (no está en el registro) |
| MONEYS | LANZADOR, fase I | `ERRORES MONEYS` (receptor); fase IV (Q-M2) |
| Transcripciones | La cola `862yEdXdOdWJGnui` | — |
| Global | La suma de los tres | `CM · PUENTE` |

**Sub-flujos** (0.1, 0.2, 0.3, 2, fases II y III): dependen de H0 (a). Si n8n 2.30.8 ejecuta un
sub-flujo sin publicar, **no entran** (solos no hacen nada). Si exige publicarlos, entran, se
encienden **antes** que quien los llama y se **apagan después** de las entradas (§ A20.14).

**Qué pasa al tocarlo, paso a paso.**
1. La pantalla pide el plan: `GET /api/interruptor/<grupo>?quiero=encender`.
2. El servidor lee el estado de cada flujo **y si tiene cambios guardados sin publicar** (§ A6.2,
   campo por confirmar en H0 (b)). Los que los tienen salen del bloque: «tiene cambios sin publicar:
   encenderlo los publicaría. Hazlo uno a uno» (C-SW-FLUJO). Los que ya están como se pide, también.
3. Nieto confirma con la huella (§ A2). El servidor guarda la orden (quién, cuándo, lista).
4. `centro-tareas` aplica en orden, **una llamada cada medio segundo**:
   - **Encender:** comprobar receptores → sub-flujos (si H0 lo exige) → entradas por su `orden` (9D,
     importador, 1, 4, 5, 6, 8 y el resto). `POST /api/v1/workflows/{id}/activate`.
   - **Apagar:** al revés, entradas primero, para que nada empiece a medias. `/deactivate`. Los
     receptores no se apagan nunca; los sub-flujos, solo si H0 los hizo entrar, y después de las entradas.
5. Tras cada llamada vuelve a leer ese flujo: **cuenta como hecho lo que diga n8n**, no el `200`.
6. Al final, un evento `interruptor` en el registro con el resultado flujo a flujo.

**Si falla a mitad.** Sigue con los demás y **no deshace nada**: deshacer también sería cambiar
interruptores por su cuenta (P10). Queda «mixto» con «Reintentar los 2», que vuelve a pedir la
huella. Si el servidor se reinicia a mitad, la orden guardada se marca «interrumpida» y **no se
reanuda sola**: se enseña el estado real y el botón de reintentar. Si n8n no responde, no se toca
nada y se dice «n8n no responde: no se ha cambiado ningún flujo» (o cuántos sí).

**Estado mixto.** Es un estado legítimo, no un error: lo produce un fallo, un excluido, o que Nieto
publique algo desde la interfaz de n8n. **El Centro nunca lo «arregla».** Tocar el interruptor en
mixto pregunta: «¿Encender los 3 que faltan o apagar los 9?».

**P10, persistente y manual.** Ninguna rutina, botón de lanzar ni horario cambia un interruptor
(§ A8). La única excepción que no lo es: si un receptor aparece apagado, el Centro **avisa**, no lo
enciende. *Caso de control:* el estado de todos los flujos leído antes y después de una rutina
completa debe ser idéntico, y el registro no debe tener ningún evento `interruptor` sin una orden
de Nieto con su huella.

**Piezas que necesita.** API pública (§ A6.2, A6.3), registro con `en_todos` y `orden` (§ A3),
reconfirmación (§ A2), vigilante «Apagado: no correrá» (§ A5, punto 4), salud (§ A12).

**Lo que existe hoy y se reutiliza.** La API pública viva en 2.30.8 [INV]; nada más: hoy Nieto
publica uno a uno en la interfaz de n8n.

**Lo que hay que construir.**
- Lectura del estado y del «tiene borrador». *Hecho:* un flujo de prueba con un cambio guardado sin
  publicar aparece excluido del bloque.
- Aplicador ordenado con relectura. *Hecho:* con 3 flujos de prueba y uno con id falso, queda
  «mixto 2 de 3» y el registro dice cuál falló y por qué.
- Interruptor por proyecto y global, con su confirmación. *Hecho:* «Apagar todos» y releer la API da
  0 publicados entre entradas y sub-flujos (el caso de control cuenta ambos, § A20.14) y los receptores en 1 (caso de control de § A6.3).

**Seguridad y riesgo.** Es la acción más peligrosa de n8n: encender pone en marcha horarios (el
importador moverá fotos a las 06:00, 0.4 leerá correo cada minuto, RAMA LOTE mirará PDT LISTAR) y
**puede publicar borradores**. Por eso: huella, lista explícita y exclusión de borradores. La clave
de la API la guarda `centro-n8n`, no `centro-web` (§ A20.2, Q-N4). Apagar la cola de
Transcripciones hace fallar la pestaña «Enviar», y apagar LANZADOR y 11 deja mudos los bots de
Telegram: la confirmación lo dice.

**Cómo se prueba sin tocar producción.** Con flujos de prueba (`CM · PRUEBA 1..3`) declarados en un
grupo de prueba del registro. Las comprobaciones de H0 (b) y (d) se hacen con ellos. Contra los
reales, la primera vez solo **lectura** del estado.

**Depende de / bloquea a.** Depende de H0 (a, b, d), Q-N1, Q-N2, Q-N3, Q-N4. Bloquea a C-SW-FLUJO
(comparte el aplicador) y, si H0 (a) sale mal, a C-RUT-PLAYA.

**Preguntas abiertas.** Q-N1 (si es (b), los borradores se excluyen; ya está en el diseño), Q-N2
(se asume (b)), Q-N3 (se asume sí). 11 ya entra en «todos» (§ A19.13).

**Coste.** 2 días. Recurrente: ninguno (llamadas locales a n8n).
