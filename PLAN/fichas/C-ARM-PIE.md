# C-ARM-PIE — Barra del pie y salud de los motores

**Cubre:** C-ARM-PIE (la barra) y las sondas de salud de § A12 que la alimentan y que originan el
aviso C-AV-SALUD (el aviso en sí lo describe la ficha de avisos; aquí se fija **qué se mide y cuándo salta**).

**Qué ve y qué hace Nieto.** Abajo de la pantalla lee de un vistazo si n8n, el portátil y Claude están vivos y de cuándo es lo que está viendo; al tocarla, ve el detalle de cada motor.

**Estados que muestra.** Línea de reposo (§ A12): «n8n en línea · portátil: hace 3 h · última lectura
09:42 · 17 procesos». Por motor:

| Motor | Verde | Ámbar | Rojo (y suena) |
|---|---|---|---|
| n8n | responde | 1 fallo | **2 fallos seguidos** (2 min, § A20.9): «n8n no responde» |
| Web colección, panel MONEYS | `/salud` 200 | 1 fallo | 2 fallos seguidos |
| Certificados (5 dominios) | > 20 días de validez | — | < 20 días en alguno (§ A20.9) |
| Notion (cola) | última lectura buena < 15 min | — | más de 15 min (§ A20.9) |
| Conversor a PDF (`pdf-endpoint`) | unidad activa y conecta | — | inactiva o sin conexión |
| Servidor | carga, memoria, disco normales | umbral cercano | umbral superado, o **proceso > 90 % de CPU más de 1 h** |
| Claude en la nube | última rutina bien | — | última rutina fallida (suena como fallo de tarea) |
| Portátil | contacto reciente | «hace 3 h» (normal) | no suena nunca por estar apagado |

«Claude en línea» de la maqueta **no tiene sonda real**: no hay ping a Claude. Se sustituye por
«Claude: última rutina bien, hace 2 h», o «sin rutinas aún». Pantalla de error: si n8n cae, la lista
se pinta con la última lectura buena y su hora (§ A12); el pie pasa a ámbar/rojo con «n8n no responde
desde las 09:42».

**De dónde sale el dato.** Una sonda por motor, cada minuto, desde `centro-tareas` (§ A12, más certificados y Notion, § A20.9). `/salud` del Centro sigue la definición de § A20.9 (200 solo con `centro-web`, latido de `centro-tareas` < 3 min y base escribible). Valores
medidos el 20/11/2026 [INV, servidor]: n8n `/healthz` 200; web `/salud` 200 (`:8000`); panel `/salud` 200
(`:8010`); `pdf-endpoint` activo, `172.18.0.1:3000`; memoria 11 GiB, 6,2 disponibles; carga 1,00 sostenida.
La hora de «última lectura» es la de la última lectura **buena** de ejecuciones (§ A6.4).
*Falta en el inventario:* uso de disco del servidor (no se midió), y por tanto el umbral de disco.

**Qué pasa al tocarlo, paso a paso.**
1. Cada minuto cada sonda guarda su resultado y su hora; el pie sale del último resultado de cada una, no se mide al abrir la pantalla.
2. Una sonda que pasa a rojo escribe un evento de salud y el aviso (§ A9: «Salud de un motor», suena); vuelve a verde y el aviso se resuelve solo. Los repetidos en 30 min se agrupan (§ A9).
3. Tocar el pie abre el detalle: cada motor, su última comprobación y, para el servidor, el proceso culpable.
4. El pie llega por el SSE `/api/vivo` (§ A1); la hora de última lectura envejece sola en el navegador.

**La sonda «proceso > 90 % de CPU durante más de 1 h» (caso real).** Hoy hay uno:
un `python3` (pid 1047593) al **99,8 % de CPU y 3,9 GB (32 %) desde el 14/10/2026**, 37 días, que es un
diagnóstico de agente colgado [INV, servidor; Q-A5]. Qué dice la sonda:
- **Cómo mide:** cada minuto lee `/proc` (nombre, pid, CPU acumulada, RAM, hora de arranque). Salta si un proceso supera el 90 % durante **60 lecturas seguidas**. En la primera lectura tras desplegar, como no hay historial, usa la proporción CPU acumulada / tiempo vivo (≥ 90 % y > 1 h): es lo que `ps` ya enseña como 99,8 %. *Limitación:* un proceso que estuvo parado semanas y ahora gira saldría tarde; es **hipótesis** aceptable.
- **Qué enseña:** «python3 (pid 1047593): 99,8 % de CPU y 3,9 GB desde hace 37 días». Solo nombre, pid, CPU, RAM y antigüedad. **Nunca la línea de órdenes** (puede llevar secretos).
- **Qué NO hace:** no mata nada. Pararlo es decisión de Nieto (Q-A5) y del servidor, no del Centro (§ A1).
- **Lista de excepciones** en el registro, con caducidad, para procesos pesados legítimos (p. ej. Whisper, si un día corre en el servidor, § A7.5).
- **Caso de control:** la sonda, ejecutada **en modo lectura** contra el servidor, **debe señalar el pid 1047593**. Si no lo señalara, la sonda estaría mal. Tras pararlo (Q-A5), debe resolverse sola en el minuto siguiente. Si el aviso persistiera sin proceso, la resolución estaría rota.

**Piezas que necesita.** Sondas (§ A12) · `centro-tareas` (§ A1) · avisos y agrupación (§ A9) ·
push (§ A13) · SSE (§ A1) · estados de pantalla (C-ARM-PANT) · lectura de ejecuciones (§ A6.4) ·
estado publicado de los receptores (§ A6.3: si `10.`, `ERRORES MONEYS` o el puente aparecen apagados,
salta aviso de salud; **Q-N3**) · adaptador de Claude y agente del portátil (§ A7.2).

**Lo que existe hoy y se reutiliza.** Los cuatro `/healthz` y `/salud` [INV, servidor];
`systemctl is-active pdf-endpoint`; `comprobar_servidor.sh` (el script del planificador, solo como
referencia de qué medir). **No existe:** nada de esto dentro de una app; ni agente del portátil ni
rutinas de Claude todavía.

**Lo que hay que construir.**
- Las sondas con el umbral único de § A20.9 (suena tras 2 fallos seguidos, configurable por motor en `config/salud.yaml`). *Hecho cuando:* parar `coleccion` en un entorno de prueba da ámbar a 1 min y rojo a 2, y volver a arrancar lo deja verde sin tocar nada.
- Sonda de CPU de proceso. *Hecho cuando:* señala el pid 1047593 y, en pruebas, un proceso sintético con umbral de 2 min.
- Umbrales del servidor, **provisionales** (§ A12 no los da): memoria disponible < 1,5 GB, disco > 85 %, carga > 2 durante 15 min (2 CPU, § A7.5). Se fijan al medir. *Hecho cuando:* viven en configuración y la carga 1,00 de hoy no salta sola.
- Conversor a PDF: comprobar `systemctl is-active` y **solo abrir la conexión TCP**, sin pedir `/pdf` ni usar su token.
- Pie con detalle y «última lectura». *Hecho cuando:* con n8n parado, la hora de «última lectura» no avanza y el pie lo dice.

**Seguridad y riesgo.** Solo lectura del propio servidor; sin credenciales nuevas. No incluir
líneas de órdenes ni variables de entorno en ninguna salida. **Riesgo sin cubrir:** si
`centro-tareas` muere, el pie no cambia por sí solo. Lo cubren el latido y el pie rojo (§ A19.6), el
flujo `CM · VIGÍA` (§ A20.9) y, si cae la máquina entera, el vigía externo (Q-A9).

**Cómo se prueba sin tocar producción.** Sondas con la CPU y los umbrales inyectados en pruebas
locales; contra el servidor real, solo lecturas. **Casos de control:** pie con n8n parado en
local; envío de un aviso de prueba con el móvil bloqueado (§ A13, hito 2).

**Depende de / bloquea a.** Depende de: C-ARM-PANT, C-AV-SALUD, C-AV-PEST, agente del portátil (§ A7.2).
Bloquea a: C-PROC-LISTA (pantalla de error de lectura).

**Preguntas abiertas.** Q-A5 (el `python3` colgado) · Q-A7 (puerto 5678 abierto; no afecta a la sonda) ·
Q-N3 (receptores siempre encendidos).

**Coste.** 2 días (estimación). Recurrente: cero; una pasada por minuto.
