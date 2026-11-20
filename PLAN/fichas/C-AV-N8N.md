# C-AV-N8N — Los tipos de aviso (familia)

**Cubre:** C-AV-N8N, C-AV-CLAUDE, C-AV-PROX, C-AV-SINSENAL, C-AV-SALUD, C-AV-LANZ, C-AV-REV.
(Comparten recorrido: un productor emite un evento, las reglas lo clasifican y la pestaña lo enseña.
La pestaña es `C-AV-PEST.md`; las reglas, `C-AV-REGLAS.md`; el aviso de transcripciones, `C-TRA-AVISOS.md`;
el de protocolo, `C-CER-PROT.md`.)

**Qué ve y qué hace Nieto.** Cada tipo aparece en la pestaña de avisos con su icono y su frase propia
(«Error en FOTOS WEB», «En 8 h: SINCRONIZACIÓN WEB», «n8n no responde»); toca, ve el detalle y actúa.

**Estados que muestra.** Los de § A9 (`nuevo`, `visto`, `resuelto`), con estas diferencias:

| ID | Tipo | Productor | Se resuelve solo | Suena (§ A9) | Dato clave del detalle |
|---|---|---|---|---|---|
| C-AV-N8N | Error / ejecución de n8n | Bifurcación en `10.`, `ERRORES MONEYS`, `LANZADOR` (§ A10) + lectura de ejecuciones (§ A4, § A6.4) | Error: sí, con el siguiente `completado` del proceso. Ejecución: no aplica | Error sí; `parcial` sí; inicio, fin y sin pendientes no | Proceso, estado, hora, `execution_url` |
| C-AV-CLAUDE | Tarea o skill de Claude terminada / fallida | `POST /api/eventos` de la rutina o del portátil (§ A7.2) | Fallo: con la siguiente terminada | Fallida sí; terminada no | Motor (nube o portátil), tiempo, «en cola desde». Solo cubre lo lanzado por el Centro (§ A20.15, Q-C9) |
| C-AV-PROX | Próxima ejecución | Horarios del registro (§ A3), calculados en Madrid | Se resuelve al empezar la ejecución | No; solo los que Nieto fije en `avisos_proximos` | Proceso y cuánto falta |
| C-AV-SINSENAL | Sin señal | Vigilante (§ A5) | Cuando llega una ejecución o evento del proceso | Sí | «Debió empezar a las 04:00; sin evento ni ejecución» |
| C-AV-SALUD | Salud de un motor | Sondas de § A12 | Cuando la sonda vuelve a dar bien | Sí | Qué motor, desde cuándo, última lectura buena |
| C-AV-LANZ | Acuse y resultado de lo lanzado desde el Centro | Puente y adaptadores (§ A6, § A7) | Acuse: al llegar el resultado. Fallo: no (manual) | Acuse y éxito no; fallo sí | `lanzamiento_id`, quién lo lanzó, «sin acuse en 60 s» |
| C-AV-REV (tipo «dato a revisar») | Detectores `vigilar:` de la guía (§ A19.7) | Al cesar el detector | **No suena** (§ A19.7) | Qué detectó y de qué fase |
| C-AV-REV | Revisión pendiente | Motor de revisiones (§ A11.5) | **Nunca**: solo con «Dar por buena» o «Rechazar» | Sí, una vez | Qué hizo la fase y qué mirar |

**De dónde sale el dato.** Hoy existe **solo C-AV-N8N en Telegram** (`10.` manda seis estados de
Cerveza; `ERRORES MONEYS` manda solo errores; el `LANZADOR` manda «recibido» y «completada») [INV § 10,
MON 0, ERRORES]. La Fase I de MONEYS no avisa al terminar [INV § MON 1]. El resto no existe: C-AV-PROX,
C-AV-SINSENAL, C-AV-SALUD, C-AV-LANZ y C-AV-REV son productores nuevos del Centro; C-AV-CLAUDE depende
de que existan las rutinas (hito H2).

**Qué pasa al tocarlo, paso a paso (el recorrido común).**
1. Un productor genera un evento con su `id_evento` (§ A4); el Centro lo guarda o lo ignora si ya lo
   tenía.
2. `centro-tareas` aplica la regla (C-AV-REGLAS): `suena`, `silencio` o `solo registro`; agrupa; crea
   o actualiza el aviso.
3. Si suena, sale el push; si no, sube el número de la vista.
4. Nieto toca el aviso (o el push) y llega al detalle de C-AV-PEST con el botón propio del tipo:
   «Abrir ejecución», «Reintentar» (C-PROC-ACC), «Ir al interruptor» o «Cerrar revisión».
5. Detalle por tipo:
   - **C-AV-PROX:** `centro-tareas` calcula cada hora la próxima ejecución de cada proceso con
     `cron` + `zona` y, si el proceso tiene `avisos_proximos: [{antes_h: 8}]`, crea el aviso a
     esa hora. **No avisa** si el flujo está despublicado (§ A5.4: «Apagado: no correrá»).
   - **C-AV-SINSENAL:** § A5 tal cual. **Caso de control:** con el flujo despublicado no debe salir.
   - **C-AV-SALUD:** una sonda que falla **2 veces seguidas** (umbral único de § A20.9, configurable
     en `config/salud.yaml`) crea el aviso; la barra del pie se pone en ámbar a la primera.
   - **C-AV-LANZ:** el acuse (202 del puente) y el evento final comparten `lanzamiento_id`; si en
     60 s no hay acuse, aviso de «error de lanzamiento» (§ A5.5).
   - **C-AV-REV:** nace de la ejecución de una fase (§ A11.5) o de la llegada de Revolut.

**Piezas que necesita.** § A4 (eventos), § A5 (vigilante), § A6.1 y § A6.4 (puente y ejecuciones),
§ A7.2 (confirmar Claude), § A9 (tipos y estados), § A10 (bifurcación), § A11.5 (revisiones), § A12
(sondas), § A13 (push). **Propias:** el cálculo de próximas ejecuciones (`cron` en Madrid, con el
cambio de hora); el texto de cada tipo (plantilla por tipo); la sonda «un proceso > 90 % de CPU
durante más de 1 h».

**Lo que existe hoy y se reutiliza.** El contrato de `10.`; las cabeceras ya definidas
(▶️ ⏳ ✅ ℹ️ ⚠️ ❌) como iconos de estado; los horarios reales del inventario (Cerveza: FOTOS WEB
03:00 y 14:00, SQL 04:00 y 15:00, BARRIDO 02:00 y 13:00, importador 06:00, MARCAS semanal; MONEYS: fase
I por sondeo semanal). **No sirven para C-AV-PROX:** 3.A y 9B tienen una regla de horario vacía `{}`,
frecuencia por defecto desconocida [INV, hipótesis 4]; RAMA LOTE (cada 60 min), 0.4 (cada 1 min) y los
formularios no tienen «hora»: no entran en próximas.

**Lo que hay que construir.**
1. Un productor por tipo, con su plantilla. *Hecho si:* un evento de prueba de cada tipo produce el
   aviso con su frase y su botón.
2. **Aviso de salud que hoy saltaría:** el `python3` colgado (§ A12). *Hecho si:* antes de activar la
   sonda se ha resuelto [Q-A5](../PREGUNTAS.md) o se acepta que el primer aviso sea ese.
3. Próximas ejecuciones con hora de Madrid. *Hecho si:* para `0 3,14 * * *` el aviso a 8 h sale a las
   06:00 y a las 17:00 y es correcto el día del cambio de hora (último domingo de marzo y de octubre).
4. Fusión de duplicados entre el evento de `10.` y el de la lectura de ejecuciones. *Hecho si:* un
   fallo real produce **un** aviso (con detalle), no dos.
5. Revisión que no se resuelve sola. *Hecho si:* ver C-AV-PEST, punto 7.

**Seguridad y riesgo.** Los avisos de MONEYS: sin `resumen` ni `procesados` (§ A4, [Q-M5]). Una
sonda de salud no manda datos de las apps, solo códigos HTTP. C-AV-PROX nunca cambia un interruptor
(P10). Riesgo: avisos falsos de Sin señal por horarios mal copiados al registro (se valida contra la
lectura de ejecuciones en H0).

**Cómo se prueba sin tocar producción.** Eventos sintéticos por tipo en local; el vigilante contra un
registro con un proceso de prueba cuyo flujo no existe; la sonda de CPU con un proceso de prueba
(`yes > /dev/null`, solo en una máquina de pruebas). Para n8n real, el flujo de prueba nuevo de H1.

**Depende de / bloquea a.** Depende de: C-AV-PEST, C-AV-REGLAS, § A4–§ A6, § A11 (REV). Bloquea a:
C-TG (sin tipos no hay paridad con Telegram) y al silenciado de Telegram.

**Preguntas abiertas.** [Q-A5](../PREGUNTAS.md) (el proceso colgado dispara el primer aviso de salud).
[Q-M5](../PREGUNTAS.md) y [Q-C5](../PREGUNTAS.md) (revisiones en Cerveza: no en v1). Sin `Q-` nueva.

**Coste.** Construcción: 7 jornadas entre los siete tipos (estimación; REV y CLAUDE dependen de
otras fichas). Recurrente: ninguno.
