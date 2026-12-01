# C-LAN-MON — Lanzar las fases de MONEYS (I a IV)

> **Al día con `02` § A24 (01/12/2026):** se lanza a través del Lanzador v2, con su bloqueo de 30
> minutos y `ULTIMO_CERRADO`, cuando MONEYS le dé una entrada invocable. La fase I recibe el CSV
> directamente, sin sondeo, y la fase IV queda fuera. Donde esta ficha diga otra cosa, manda § A24.

**Cubre:** C-LAN-MON-F1, C-LAN-MON-F2, C-LAN-MON-F3, C-LAN-MON-F4. Usa el recorrido de C-LAN-N8N;
aquí va solo lo particular de MONEYS. La guía y sus bloqueos son de C-MON-GUIA.

**Qué ve y qué hace Nieto.** En la pestaña MONEYS, cada fase tiene su botón con el mes ya elegido
por la guía («Fase III · octubre»); si la guía la bloquea, el botón está gris con el motivo.

**Estados que muestra.** Los de C-LAN-N8N, más:
- **Bloqueado** con motivo («Octubre: la consolidación no está revisada») y «Saltar el bloqueo»
  (C-MON-DESBLOQ, § A11.4).
- **Confirmación con huella:** las de v1 (I a III) escriben en Splitwise o en el Sheet de MONEYS (§ A2).
- **Fase I:** «CSV subido · la fase I correrá en el próximo sondeo» (ver abajo), y luego
  «Fase I hecha» cuando la lectura de ejecuciones ve terminar `Nr7Chj5RIUqzwBvV`.
- **Al terminar:** «Confirmado» y una «Revisión fase X · mes» abierta (§ A11.5, C-REV).

**De dónde sale el dato.** Las fases y sus reglas: `config/ciclos/moneys-mensual.yaml` (§ A11.1).
Los destinos: [INV § MON 0–3]. El estado: eventos sin `resumen` ni `procesados` (§ A4, P15) y
ejecuciones sin datos de nodos (§ A6.4).

**Qué pasa al tocarlo, paso a paso.**
1. Nieto toca la fase con su mes. La pantalla pide la huella.
2. **El servidor vuelve a deducir el mes y evalúa las reglas** (§ A11.3). Si algo cambió desde que
   se pintó el botón, responde «bloqueado» con el motivo y no lanza.
3. Si pasa: igual que C-LAN-N8N (puente → Execute Workflow → evento con `lanzamiento_id`).
4. El evento final actualiza `ciclo_estado.por_aviso` y abre la revisión (§ A11.2, § A11.5).

| ID | Fase | Acción · destino | Parámetros | Hoy | Falta |
|---|---|---|---|---|---|
| F1 | I · Trade Republic | **Subir el CSV** a la carpeta TRADE REPUBLIC de Drive (no lanza la fase) | archivo CSV + mes que declara Nieto | Solo por Telegram: `ENVÍO CSV` → `CSV A DRIVE_ARRANCA FASEI` del LANZADOR [INV § MON 0] | Acción del puente con archivo (ver abajo). Q-M1 |
| F2 | II · Consolidación | `moneys.fase2` → `A99pEc08Gdw2Hw0h` | `targetMonth`, `targetYear` | `executeWorkflowTrigger`; anti-duplicado por `expense_id` [INV § MON 2] | Puente |
| F3 | III · Exportación | `moneys.fase3` → `MbU7OlFoNgqi6uIH` | `targetMonth`, `targetYear` | `executeWorkflowTrigger`; **sin** anti-duplicado [INV § MON 3] | Puente |
| F4 | IV · Report | **Fuera de v1** (§ A19.13) · `moneys.fase4` → `xieYbInrDIQzPPiQ` | `targetMonth`, `targetYear` (como en el LANZADOR) | **No exportado** [INV, lo que falta] | Su JSON (Q-M2) |

**Lo particular de la fase I.**
- **El botón no puede decir «lanzada».** El LANZADOR contesta «se disparará automáticamente en un
  momento», pero el Drive Trigger de la fase I sondea **una vez por semana** (el sticky dice lunes
  14:00) [INV, hipótesis 6]. Mientras no se resuelva Q-M1, el botón dice la verdad: «CSV subido; la
  fase I correrá en el próximo sondeo (lunes 14:00, según el sticky)». *Caso de control:* si la
  ejecución apareciera minutos después de subirlo, el sondeo no sería semanal y el texto cambiaría.
- **Cómo llega el CSV.** El LANZADOR solo tiene Telegram Trigger: el Centro no puede usar su entrada.
  La acción `moneys.csv` del puente (ya en el catálogo, § A19.12) recibe el archivo y lo sube con **el
  mismo nodo y la misma credencial** que `CSV A DRIVE_ARRANCA FASEI`. Entra **solo** por
  `POST /api/moneys/csv` con el selector de archivos, nunca por «Compartir» (§ A20.8).
- **P15:** el CSV lleva movimientos bancarios. El Centro lo pasa al puente en la misma petición,
  sin escribirlo en disco, en la base ni en los logs. *Caso de control:* tras una subida, buscar en
  `/data` y en los logs de nginx y gunicorn el nombre del archivo debe dar solo la línea de acceso,
  sin contenido.
- **El mes lo declara Nieto** (la guía propone el mes abierto): la fase I no filtra por mes y coge
  el CSV más reciente de la carpeta [INV § MON 1]. El Centro no lee el CSV.
- **El bloqueo `ya_hecha` se comprueba antes de subir**, no antes de que corra: subir es lo que
  provoca la importación. Es la regla que protege del duplicado de octubre (Q-M3).
- **Con Q-M1 (a)** (MONEYS da a la fase I una entrada invocable), `moneys.csv` sube el archivo y
  ejecuta la fase en la misma llamada: «En curso» real.

**Lo particular de la fase IV.** Sin JSON no se sabe qué entradas tiene, qué escribe ni si avisa
(«Revisa tu email» apunta a Gmail). **Fuera de v1** (§ A19.13): no se pinta ni está en el catálogo del puente hasta Q-M2. Entrará con
un bloque de seis líneas en la configuración del ciclo (§ A11.1) cuando se exporte.

**Piezas que necesita.** Puente (§ A6.1), motor de ciclos y bloqueo al lanzar (§ A11.1–A11.4),
revisiones (§ A11.5), reconfirmación (§ A2), eventos sin datos de Splitwise (§ A4).

**Lo que existe hoy y se reutiliza.** Los destinos de las fases II y III con sus parámetros; el
nodo de subida del CSV del LANZADOR como modelo; `ERRORES MONEYS` para los fallos.

**Lo que hay que construir.**
- Acciones `moneys.fase2`, `moneys.fase3` y `moneys.csv`. *Hecho:* con flujos de prueba con las
  mismas entradas, cada una deja un evento con el mes y sin ningún número.
- Comprobación del bloqueo en el servidor. *Hecho:* con un estado de prueba que bloquea, una llamada
  directa a `POST /api/procesos/<id>/lanzar` (§ A20.14, sin pasar por el botón) responde «bloqueado» y no llega al puente.
- Textos honestos de la fase I. *Hecho:* tras subir, el botón no dice «en curso» hasta que exista
  la ejecución.

**Seguridad y riesgo.** Huella en todas. Las fases III y I no comprueban duplicados [INV § MON 1, 3]:
un segundo lanzamiento duplica datos de Nieto; por eso el bloqueo se mira en el servidor. Si se
lanzan desde el Centro, el LANZADOR no interviene y **Telegram no recibe** su «⏳ Recibido» ni su
«✅ completada»; los errores sí llegarían a `ERRORES MONEYS` si el `errorWorkflow` del sub-flujo
salta al ser llamado por el puente (**hipótesis**, se prueba en H0). Secretos: los de C-LAN-N8N.

**Cómo se prueba sin tocar producción.** Copias de prueba de las fases II y III que no llaman a
Splitwise (solo esperan y responden), en una carpeta de prueba de n8n. Para `moneys.csv`, una
carpeta de Drive de prueba y un CSV inventado. Nunca se ejecuta una fase real como prueba.

**Depende de / bloquea a.** Depende de C-LAN-N8N, C-MON-GUIA, C-MON-DESBLOQ, Q-M1, Q-M2. Bloquea a
C-REV (las revisiones nacen de estos lanzamientos).

**Preguntas abiertas.** Q-M1 (se asume (a) como objetivo; hasta entonces, el texto honesto), Q-M2,
Q-M3, Q-M5 (se asume: sin números), Q-N4.

**Coste.** 1,5 días (incluida la subida del CSV). Recurrente: ninguno.
