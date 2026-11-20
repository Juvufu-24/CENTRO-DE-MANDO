# C-RUT — Rutinas («varios mandos encadenados»)

**Cubre:** C-RUT (el motor, visto desde la pantalla). La rutina concreta de «la playa» es
C-RUT-PLAYA. La rutina `cerrar-el-dia` de la maqueta queda fuera (encadena cosas que no existen,
catálogo § 11).

**Qué ve y qué hace Nieto.** Una lista de rutinas; toca una, elige sus parámetros, la confirma con
la huella y ve sus pasos avanzar uno a uno hasta que le llega un aviso de que ha terminado o se ha
parado.

**Estados que muestra.**
- **Rutina:** Lista · **Comprobando** (antes de arrancar) · En curso «paso 2 de 5» · Terminada ·
  Terminada con avisos («31 publicadas; 9 en protocolo») · Parada en el paso N · Cancelada.
- **Cada paso:** pendiente · en curso desde HH:MM (con «tanda 2 de máx. 5» si repite) · hecho ·
  parcial · fallido · **esperando** (el flujo ya corría por su horario, o falta un interruptor) ·
  sin confirmación (pasó su `tiempo_max_min` sin evento).
- **Botones:** «Reintentar desde este paso» y «Cancelar» (no lanza el siguiente paso; lo que ya
  corre en n8n o en Claude termina solo: parar una ejecución no está en v1, C-PROC-STOP).

**De dónde sale el dato.** Las rutinas: `config/rutinas/<id>.yaml` (§ A8). Los pasos: procesos del
registro (§ A3). El avance: los eventos de cada paso, casados por `lanzamiento_id` (§ A4). El estado
de la rutina: una tabla de la base, para que sobreviva a un reinicio (§ A8).

**Qué pasa al tocarlo, paso a paso.**
1. Nieto elige la rutina y sus parámetros (lista cerrada, como `coleccion`).
2. **Comprobación previa** (§ A19.11): el servidor mira **todos** los pasos antes
   de arrancar: que cada flujo tenga entrada invocable, si H0 exige que esté publicado y lo está,
   que no haya otra ejecución de la misma rutina, y el motor de Claude (rutina en la nube
   disponible; si es del portátil, cuándo se le vio). Lo que falte se enseña junto a su interruptor:
   «El paso 3 necesita RAMA LOTE encendido». **Nieto decide; la rutina no lo enciende** (P10).
3. Confirmación con huella (§ A2: las rutinas siempre la piden), una vez para toda la rutina.
4. `centro-tareas` lanza el paso 1 por su adaptador (puente para n8n § A6.1, rutina en la nube
   § A7.2) y **espera su evento de confirmación** (`confirma` del registro).
5. Si el paso tiene `repetir_hasta`, vuelve a lanzarlo mientras no llegue ese estado, hasta
   `max_repeticiones`. Si llega al máximo sin terminar, la rutina se para («quedan fotos tras 5
   tandas»).
6. Con el evento bueno, pasa al siguiente. Con `fallido` o sin confirmación, aplica `si_falla:
   parar`, avisa (suena) y ofrece «Reintentar desde este paso».
7. Al terminar, un aviso que **suena** con el resumen y los enlaces.

**Tres reglas de la pantalla que § A8 no fija:**
- **Si el proceso de un paso ya está en curso** (por su horario o por Telegram), el paso queda
  «esperando», no se lanza encima (§ A6.1). Si esa ejecución acaba en un estado de `confirma.ok`,
  cuenta como el paso; si no, la rutina lanza la suya (§ A20.14).
- **El fin de una rutina suena aunque sea bueno.** § A9 dice que el resultado de lo lanzado desde el
  Centro no suena «porque Nieto está mirando»; una rutina de una hora no la mira nadie.
- **La huella vale para toda la rutina** y para sus repeticiones; «Reintentar desde este paso» la
  pide otra vez.

**Piezas que necesita.** Rutinas (§ A8), registro (§ A3), eventos (§ A4), puente (§ A6.1), rutinas
de Claude (§ A7.2), vigilante para `tiempo_max_min` (§ A5), reconfirmación (§ A2), avisos y push
(§ A9), SSE (§ A1).

**Lo que existe hoy y se reutiliza.** Nada en forma de rutina: hoy Nieto encadena a mano desde
Telegram y Claude. Sí se reutilizan los estados `sin_pendientes` y `parcial` que ya emiten los
flujos de Cerveza por `10.` [INV § 10]: son los que hacen posible `repetir_hasta`.

**Lo que hay que construir.**
- Máquina de estados persistente en `centro-tareas`. *Hecho:* reiniciar el servicio en mitad del
  paso 2 de una rutina de prueba y, al volver, el paso 2 sigue esperando su evento y no se relanza.
- Comprobación previa. *Hecho:* con un flujo de prueba apagado (si H0 lo exige), la rutina no
  arranca y señala el paso y el interruptor.
- Pantalla con pasos y botones. *Hecho:* cada estado de paso se ve con eventos simulados.
- `repetir_hasta` con tope. *Hecho:* un flujo de prueba que responde `completado` tres veces y luego
  `sin_pendientes` produce exactamente cuatro lanzamientos.

**Seguridad y riesgo.** Una rutina puede lanzar muchas cosas con una huella: solo encadena procesos
del registro, sus parámetros salen de listas cerradas y **nunca** toca interruptores (§ A8). Una
misma rutina no corre dos veces a la vez. No usa ningún secreto propio: los de sus adaptadores
(§ A16). Si el servidor cae, la rutina queda parada en su paso; nada se relanza solo al volver sin
que el evento lo justifique.

**Cómo se prueba sin tocar producción.** Una rutina de prueba de cinco pasos sobre `CM · PRUEBA`
(C-LAN-N8N) y una rutina de Claude de prueba (H2), con duraciones y resultados forzados por
parámetro: fallo en el paso 3, repetición, «ya en curso», reinicio del servidor.

**Depende de / bloquea a.** Depende de C-LAN-N8N, C-SW-FLUJO, H0, H2. Bloquea a C-RUT-PLAYA.

**Preguntas abiertas.** Q-C1 (qué pasos se pueden lanzar), Q-A3 (duración de la sesión; no afecta a
la huella de la rutina).

**Coste.** 3 días (motor 1,5, pantalla 1, pruebas 0,5). Recurrente: el de cada paso; el motor, nada.
