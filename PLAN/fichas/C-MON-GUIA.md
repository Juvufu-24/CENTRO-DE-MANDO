# C-MON-GUIA — Guía del ciclo mensual («Consolidación pendiente de revisión. Próximo paso: fase III de octubre»)

> **Construida el 10/12/2026.** Lo que cambia respecto a esta ficha está en `02` § A26, que manda.
> **Los detectores de Splitwise y del Sheet salen del alcance** (Nieto, 10/12/2026, § A27).

Cubre: **C-MON-GUIA**. Usa § A11 (motor de ciclos), § A3, § A4, § A9, § A12, § A16.

**Qué ve y qué hace Nieto.** En la pestaña Guía, una frase arriba con el siguiente paso del ciclo y,
debajo, una fila por mes abierto y fase, con su estado, de dónde sale ese estado y el botón de la fase.

**Estados que muestra.** Por fase: *Pendiente* · *Bloqueada* (con motivo, C-MON-BLOQ) · *En curso* ·
*Hecha, pendiente de revisión* · *Revisada* · *Rechazada: rehacer* · *Discrepancia* («Los datos dicen
que no; el aviso de las 10:12 dijo que sí; tú no lo has confirmado», § A11.2). Por mes: *Abierto*,
*Cerrado* (todas las fases revisadas) o *Bloqueado hasta cerrar <mes anterior>*. Si un detector no
responde: la última deducción buena con su hora, como la pantalla de error de § A12; nunca «hecha» por
un fallo de lectura.

**De dónde sale el dato.** De la tabla `ciclo_estado` (§ A11.2), por mes y fase, con tres columnas:
- `deducido`: los detectores. `n8n.ejecucion_ok` lee ejecuciones por la API (§ A6.4);
  `splitwise.hay_gastos` y `splitwise.hay_consolidados` los hace **n8n** (acción `moneys.detectar`, § A20.11, Q-M12) y guardan **solo sí/no y fecha**;
  `sheet.filas_del_mes` cuenta filas de la hoja `MONEYS`, columna `MES` [INV § MONEYS octubre].
- `por_aviso`: el último evento de la fase (§ A4), p. ej. «Consolidación de octubre completada» del
  `LANZADOR` cuando lleve su bifurcación (§ A17).
- `confirmado`: lo que diga Nieto. **Gana Nieto; si calla, el aviso más reciente; si no hay aviso, la
  deducción.** Lo *revisada* sale de la tabla `revisiones` (C-REV).

La frase se compone así: primer mes abierto → primera fase no revisada. Si está hecha sin revisar:
«<Fase> pendiente de revisión. Próximo paso: <fase siguiente> de <mes> (se desbloquea al cerrar la
revisión)». Si está pendiente y sin bloqueo: «Próximo paso: lanzar <fase> de <mes>». Si fue rechazada:
«Rehacer <fase> de <mes>».

**Caso de control: lo que diría hoy, con los datos reales de octubre** [INV § MONEYS octubre, § A11.8].

| Fase | Deducción | Con la regla de arranque |
|---|---|---|
| I-TR | Gastos de Trade Republic en el destino (≈35 parejas sospechosas) | Sin deducir; revisada por la regla de arranque (§ A20.13) |
| I-REV | 20 movimientos en «REVOLUT - MONEYS» | Hecha, se da por revisada |
| II | Tanda `[Grupo] …` de octubre | **Hecha: abre su revisión** (la última hecha) |
| III | 1 fila de OCTUBRE frente a ≈110 gastos: < 90 % | Pendiente, bloqueada por la revisión de II |

Frase: **«Octubre: consolidación pendiente de revisión. Próximo paso: fase III de octubre (se
desbloquea al cerrar la revisión)».** Noviembre: «Bloqueado hasta cerrar octubre» (regla
`mes_anterior_cerrado`). Y dos avisos al lado de la fase III: «posible duplicado de Trade Republic en
octubre: si lo es, la fase III lo llevará al Sheet» (**Q-M3**) y «20 movimientos de REVOLUT - MONEYS sin
consolidar» (**Q-M4**). **Falla el diseño** si sale «fase I pendiente de revisión» (falta la regla de
arranque) o «fase III hecha» (el umbral cuenta mal una fila suelta).

**Regla de arranque (Q-M9, asumo la recomendación (a)).** En la primera lectura, la última fase hecha
de cada mes abierto abre su revisión y las anteriores se dan por revisadas. Los meses anteriores al
último con fase III hecha (enero a septiembre) se dan por cerrados sin consultar Splitwise. Nieto
puede corregir cualquier fila con «Confirmar» (opción (c) solo como corrección).

**Qué pasa al tocarlo, paso a paso.**
1. Abrir la guía: el servidor recalcula los meses abiertos (también cada 30 min y al llegar un evento
   de una fase) y pinta la frase y las filas.
2. **Corrección por aviso:** Nieto lanza la III desde Telegram; el `LANZADOR` avisa «Exportación de
   octubre completada»; `por_aviso` pasa a hecha al instante **solo si la lectura de ejecuciones confirma esa ejecución, de ese flujo y con ese estado** (§ A20.5), y se abre «Revisión fase III · octubre».
   Si la siguiente deducción no ve las filas, la fila muestra la discrepancia.
3. **Confirmación de Nieto:** en cada fila, «Está hecha» / «No está hecha» / «Quitar mi confirmación».
   Se guarda en `confirmado` con la hora y deja un evento en el registro.
4. El botón de la fase lleva al lanzamiento (C-LAN-MON-F1 a F3) con el bloqueo de C-MON-BLOQ.

**Piezas que necesita.** Motor de ciclos y `ciclo_estado` (§ A11.1–A11.2), almacén de eventos (§ A4),
lectura de ejecuciones (§ A6.4), avisos (§ A9), registro de procesos con `ciclo: {guia, fase}` (§ A3).
Propias: dos detectores nuevos para los avisos (por n8n, `moneys.detectar`, § A20.11), `splitwise.posibles_duplicados` (misma fecha y mismo
importe en el mes; guarda solo sí/no) y `splitwise.grupo_sin_consolidar`, y un bloque `vigilar:` en la
configuración del ciclo que los declare.

**Fase IV o una regla nueva son configuración.** Añadir la IV (cuando exista su JSON, **Q-M2**) es:
```yaml
  - id: IV
    nombre: Fase IV · Report
    proceso: moneys.fase4
    requiere: [{fase: III, revisada: true}]
    hecho_si: {detector: n8n.ejecucion_ok, flujo: xieYbInrDIQzPPiQ}
    revisar: ["El correo del report de {mes}"]
```
Cambiar una regla es una línea: `minimo_relativo: 0.95`, o quitar `mes_anterior_cerrado`. **Caso de
control:** un test carga la configuración con la IV y, sin tocar código, la frase de un mes con la III
revisada pasa a «Próximo paso: fase IV». Si hiciera falta tocar código, el motor no es configurable.

**Lo que existe hoy y se reutiliza.** Los flujos y sus entradas (`LANZADOR`, fases II y III con
`targetMonth`/`targetYear`) [INV § MONEYS]; la API de Splitwise; la hoja `MONEYS` con su columna `MES`.

**Lo que hay que construir.**
- Los cuatro detectores de § A11.1 y los dos de avisos. *Hecho:* con datos de prueba devuelven sí/no y
  fecha, y la base no contiene ningún importe ni descripción (búsqueda en `centro.db`).
- El cálculo de la frase y la regla de arranque. *Hecho:* con los sí/no de octubre como datos de prueba,
  sale exactamente la frase del caso de control.
- La pantalla con discrepancias y «Confirmar». *Hecho:* una confirmación cambia la frase y queda en el
  registro.
- **Calibrar el umbral de la fase III** (hipótesis: la III solo exporta lo que debe Nieto y los
  duplicados inflan el destino). *Hecho:* con septiembre, ya exportado, el detector dice «hecha».

**Seguridad y riesgo.** Solo lectura: no lanza nada. Sin clave de Splitwise en el Centro (§ A20.11, **Q-M12**); lectura del Sheet donde dice
§ A16 (**Q-M6**, **Q-M7**). Ningún dato de Splitwise guardado (P15, **Q-M5**). Si el detector de la
fase I mira solo ejecuciones de n8n, **no verá octubre** si n8n ya borró esas ejecuciones (hipótesis):
`hecho_si` admite una lista `cualquiera_de` (§ A19.7).
**Falta en el inventario:** cómo distinguir en Splitwise un gasto creado por la fase I de uno a mano, y
cuántos días guarda n8n las ejecuciones. La API de Splitwise tiene límites no publicados [INV]: solo se
consultan los meses abiertos y se espera si responde 429.

**Cómo se prueba sin tocar producción.** Tests con resultados de detectores fijados (octubre,
septiembre, un mes rechazado). Después, **modo sombra**: los detectores leen Splitwise y el Sheet
reales, escriben en una base de prueba y no hay ningún botón de lanzar activo.

**Depende de / bloquea a.** Depende de C-REV, C-AV-REV, C-AV-PEST, C-REG. Bloquea a C-MON-BLOQ,
C-MON-DESBLOQ, C-LAN-MON-F1, C-LAN-MON-F2, C-LAN-MON-F3.

**Preguntas abiertas.** Q-M9 (arranque), Q-M3 (duplicado), Q-M4 (Revolut), Q-M6, Q-M7, Q-M5, Q-M2,
Q-M1.

**Coste.** Construcción: 4–5 días (detectores 2, motor y frase 1, pantalla 1, calibrado y pruebas 1).
Recurrente: 0 €; unas 100–200 llamadas diarias a Splitwise y al Sheet, sin coste.
