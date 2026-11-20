# C-PROC-LISTA — Tabla de procesos, contadores y estados

**Cubre:** C-PROC-LISTA (la tabla), C-PROC-CONT (los contadores-filtro), C-PROC-EST (los seis estados).

**Qué ve y qué hace Nieto.** Ve, en una lista ordenada por gravedad, cada proceso de la pestaña elegida con su estado, su nombre, «proyecto · motor» y cuándo; toca una fila para desplegar el detalle y toca un contador para quedarse solo con los de ese estado.

**Estados que muestra.** Una fila tiene siempre **un solo estado**:

| Estado | Cuándo (evento de § A4) | Aviso que lo acompaña |
|---|---|---|
| Sin señal | El vigilante (§ A5) lo declara: no empezó a su hora, o sigue «en curso» pasado su `tiempo_max_min` | Sí, grave (C-AV-SINSENAL) |
| Error | `fallido` | Sí |
| Revisión | `parcial` | Sí |
| En curso | `iniciado` o `esperando`, sin fin | No |
| Confirmado | `completado` o `sin_pendientes` en las últimas 24 h | No |
| Programado | Espera su disparo: con hora (cron del registro) o sin hora (mensaje, archivo, formulario) | No |
| Apagado (gris, no suena) | El flujo está despublicado (§ A5 punto 4) | Solo si es un receptor (§ A6.3) |

Contadores: Todos · Sin señal · Error · Revisión · En curso · Programado · Confirmado, más **Apagado**
(oculto si vale 0). **Suma de contadores = Todos.** Pantalla: cargando (esqueleto), vacío («ningún
proceso con este filtro») y error de lectura (lista con lo último guardado y su hora, § A12).

**De dónde sale el dato.** Tres fuentes, que la ficha no mezcla en el navegador:
1. **Registro de procesos** (§ A3): qué filas existen, su nombre, motor, horario y margen. Una fila nueva es un archivo YAML.
2. **Almacén de eventos** (§ A4): el último evento de cada proceso. Los de MONEYS llegan **sin `resumen` ni `procesados`** (P15, Q-M5).
3. **Ejecuciones de n8n** (§ A6.4) y **estado publicado** de cada flujo (§ A6.3, «el estado que se ve es el real»).

Hoy no existe nada de esto: el origen es 🔧 en todo [catálogo § 2]. Los 16 procesos de la maqueta son
ficticios [catálogo § 11]; las filas reales salen del inventario [INV § tablas por proyecto]. `3. A`
no figura (id duplicado, retirado, [INV, hallazgos transversales]).

**Qué pasa al tocarlo, paso a paso.**
1. La página pide `/api/procesos` al servidor, que devuelve las filas **ya con su estado calculado**; el navegador no deduce nada.
2. `centro-tareas` mantiene ese estado: recalcula cada minuto (vigilante § A5 y lectura § A6.4) y al entrar un evento. `/api/vivo` (SSE) lo empuja a la pantalla; si el SSE falla, la página pregunta cada 15 s (§ A1).
3. Tocar una **fila** despliega el detalle (resumen, procesados, duración, próxima hora, motor, enlace al log: C-PROC-LOG). No llama a nada.
4. Tocar un **contador** filtra en el navegador, sin pedir nada. El buscador y las pestañas (C-ARM-BUSC, C-ARM-TABS) filtran con el mismo mecanismo.

**Piezas que necesita.** Registro (§ A3) · eventos (§ A4) · vigilante (§ A5) · lectura de ejecuciones
(§ A6.4) · lectura de publicado/borrador (§ A6.2) · SSE (§ A1) · salud para la pantalla de error
(§ A12). **Propias:** el calculador de estado (una función pura: último evento + hora + estado
publicado → estado) y la ordenación.

**Regla de estado (§ A19.5).** Orden de
prioridad cuando varias cosas son ciertas: Apagado > Sin señal > En curso > Error > Revisión >
Confirmado > Programado. Un error sigue siendo «Error» hasta que la siguiente ejecución termina bien
(§ A9). Ventana de «Confirmado»: 24 h, configurable (`ventana_confirmado_h`). Orden en pantalla:
gravedad (el de los contadores), y dentro de cada grupo lo más reciente primero (lo programado, lo
más próximo primero). Apagado, al final.

**Lo que existe hoy y se reutiliza.** El contrato de eventos de `10.` (seis estados; nombres de campo de `CERVEZAS CODE\ARQUITECTURA.md` § 13, a confirmar en H0); los
horarios de los disparadores [INV, tabla resumen]; la lectura de ejecuciones por la API de n8n,
viva (responde 401 sin clave) [INV, servidor]. Nada de interfaz.

**Lo que hay que construir.**
- Calculador de estado con los siete estados. *Hecho cuando:* una tabla de pruebas (evento, hora, publicado → estado) da lo esperado en los siete casos y en la precedencia.
- Contadores. *Hecho cuando:* la suma de contadores es igual a Todos en cualquier combinación de pestaña y buscador.
- Cálculo de «cuándo»: «desde 03:00 (lleva 12 min)», «hoy 03:04 · 4 min», «en 8 h (14:00)», todo en hora de Madrid con cambio de hora. *Hecho cuando:* una prueba con los cambios de hora del 25/10/2026 y del 28/03/2027 da la hora correcta.
- Fila de detalle sin importes ni textos de Splitwise para MONEYS. *Hecho cuando:* la respuesta de `/api/procesos` de un flujo de MONEYS no contiene `resumen` ni `procesados`.

**Seguridad y riesgo.** Solo lectura: tocar filas y contadores no cambia nada. Requiere sesión (§ A2).
Si falla la lectura de n8n, la lista enseña lo último guardado **marcado como viejo**; nunca un
«Confirmado» fresco inventado. Todo texto de un emisor se pinta como texto (§ A20.10). Sin secretos propios: no lee la clave de n8n: pide los datos a `centro-n8n` por su socket local (§ A20.2).

**Cómo se prueba sin tocar producción.** Base SQLite de prueba con eventos sintéticos y reloj
simulado; flujos de prueba nuevos en n8n (nunca ejecutar uno de producción). **Casos de control:**
(a) con `6. SQL` publicado y sin evento ni ejecución a las 04:20, la fila sale «Sin señal»; con el
flujo despublicado, sale «Apagado» y no suena (si saliera «Sin señal», el punto 4 de § A5 estaría
mal). (b) Una fila con `fallido` y luego `completado` pasa de Error a Confirmado sola. (c) Si la
suma de contadores no cuadra, hay un proceso sin estado: es un fallo, no un redondeo.

**Depende de / bloquea a.** Depende de: registro (§ A3), C-ARM-TABS, C-ARM-BUSC, C-SW-FLUJO (estado
publicado), C-AV-SINSENAL. Bloquea a: C-PROC-ACC, C-PROC-PROG, C-REG (comparte filtros), C-MON-GUIA
(necesita el estado de cada fase).

**Preguntas abiertas.** Q-N1 (qué es «sin publicar»: cambia qué fila sale Apagada) · Q-M5 (qué cifras
de MONEYS pueden guardarse). **Resuelto en § A19:** precedencia, ventana de 24 h y «Revisión» (§ A19.5) y el evento mínimo de éxito
para Fase I y RAMA LOTE (§ A19.4). *Falta en el inventario:* cuántas ejecuciones por día genera n8n (decide si
hay que podar).

**Coste.** Construcción: 2 a 3 días (estimación, no medida). Recurrente: cero; una lectura por minuto
a `127.0.0.1:5678`.
