# C-MON-BLOQ · C-MON-DESBLOQ — Botón bloqueado con su motivo («Noviembre no está consolidado») y «Saltar el bloqueo»

> **Construida el 10/12/2026.** Lo que cambia respecto a esta ficha está en `02` § A26, que manda.

Cubre: **C-MON-BLOQ**, **C-MON-DESBLOQ**. Usa § A11.1, § A11.3, § A11.4, § A2 (reconfirmación),
§ A4, § A6.1.

**Qué ve y qué hace Nieto.** En la guía y en la fila de cada fase, el botón de lanzar sale gris con el
motivo debajo («Noviembre no está consolidado»); al lado, «Saltar el bloqueo», que enseña el riesgo,
pide la huella y, si Nieto acepta, deja lanzar **una vez**.

**Estados que muestra.**

| Estado | Qué se ve |
|---|---|
| Libre | Botón normal |
| Bloqueado | Gris + motivo + regla («requiere: fase II revisada») + «Saltar el bloqueo» si la regla lo admite |
| Confirmando el salto | Riesgo de la regla en rojo, «Saltar y lanzar» → huella |
| Permiso vivo | «Puedes lanzar durante 10 min (una vez)», cuenta atrás |
| Bloqueado al lanzar | «Ha cambiado algo desde que abriste la pantalla: <motivo>» y no lanza |
| Permiso caducado / gastado | Vuelve a *Bloqueado* |

**De dónde sale el dato.** De las reglas del ciclo (`requiere`, `bloquea`, `reglas` en
`config/ciclos/moneys-mensual.yaml`, § A11.1), evaluadas sobre `ciclo_estado` y `revisiones`. Los
motivos y riesgos son texto de la configuración. Los dos ejemplos de Nieto (REQUISITOS, MONEYS 4):
- «Ya se importó un fichero de noviembre» → regla `ya_hecha` de I-TR, riesgo «la fase I no comprueba
  duplicados» [INV § MON 1].
- «Noviembre no está consolidado» → `requiere: [{fase: II, revisada: true}]` de la III.

**Qué pasa al tocarlo, paso a paso.**
1. Al pintar: el servidor evalúa las reglas del mes y fase y devuelve `libre` o `bloqueado` con
   motivo. El gris es **solo una ayuda** (§ A11.3).
2. Al pulsar lanzar: el servidor **vuelve a deducir** ese mes (detectores frescos, no la caché) y evalúa
   otra vez. Si está bloqueado y no hay permiso que cubra **esa** regla, responde «bloqueado» y no llama
   al puente.
3. «Saltar el bloqueo»: enseña el `riesgo`; «Saltar y lanzar» pide la huella (§ A2.3).
4. El servidor crea un permiso `{regla, fase, mes, usuario, caduca: +10 min, usado: no}` y escribe un
   evento `desbloqueo` (quién, cuándo, qué regla, qué riesgo se enseñó) en el almacén (§ A4).
5. El lanzamiento con permiso: paso 2 otra vez; si la única regla que bloquea es la cubierta, lanza por
   el puente (§ A6.1), marca el permiso como usado **en la misma transacción** y el evento de lanzamiento
   lleva el id del desbloqueo. Si bloquea **otra** regla distinta, no lanza: un permiso no vale para dos.
6. Al cerrar: el registro (C-REG) enseña «Fase III de noviembre lanzada saltando "requiere fase II
   revisada" — riesgo aceptado a las 18:02».

**Piezas que necesita.** § A11.1 (reglas), § A11.3 (doble comprobación), § A11.4 (permiso de un uso,
10 min), § A2.3 (huella), § A4 (evento `desbloqueo`), § A6.1 (puente). Propia: tabla `permisos_ciclo`
con los campos del paso 4. Una regla puede llevar `saltable: false` (propuesta: ninguna en v1).

**Lo que existe hoy y se reutiliza.** Nada: hoy el `LANZADOR` no bloquea nada y lanza cualquier fase de
cualquier mes [INV § MON 0]. Se reutilizan las entradas del `LANZADOR` a través del puente.

**Lo que hay que construir.**
- El evaluador de reglas, el mismo en los dos momentos. *Hecho:* un test cambia el estado entre el
  pintado y la pulsación y el servidor responde «bloqueado» sin llamar al puente.
- El permiso. *Hecho:* un permiso se gasta en el primer lanzamiento; un segundo lanzamiento dentro de
  los 10 min vuelve a estar bloqueado; un permiso de hace 11 min no vale.
- El evento `desbloqueo` en el registro. *Hecho:* cada salto aparece en C-REG con regla y riesgo, y no
  se puede borrar desde la app.
- **Fase I por mes:** la fase I importa el CSV entero, sin mirar el mes [INV § MON 1]. Para que
  `ya_hecha` tenga sentido, Nieto elige el mes al subir el CSV (C-LAN-MON-F1) y la regla mira ese mes.
  *Hecho:* subir un segundo CSV marcado «noviembre» sale bloqueado con el riesgo de duplicado.

**Seguridad y riesgo.** El salto pide huella y queda registrado. El permiso no es transferible ni
reutilizable. **Riesgo que este bloqueo no cubre:** los lanzamientos desde **Telegram** no pasan por el
Centro; hoy no se bloquean (estudio de § A11.7, P12, sin hacer). La guía los ve después, por el aviso o
por la deducción. Si los detectores fallan al lanzar, el botón queda **bloqueado** («no puedo
comprobar el estado de Splitwise») y se puede saltar con el mismo procedimiento: ante la duda, bloquea.
Sin secretos propios.

**Cómo se prueba sin tocar producción.** Tests con estado fijado y el puente sustituido por un doble
que solo registra la llamada. En el servidor, un ciclo de prueba `prueba-mensual` con dos fases que
lanzan flujos de prueba vacíos (§ A18), nunca `moneys.fase*`.

**Depende de / bloquea a.** Depende de C-MON-GUIA, C-REV, C-ARM-REAUTH, C-REG. Bloquea a C-LAN-MON-F1,
C-LAN-MON-F2, C-LAN-MON-F3.

**Preguntas abiertas.** Q-M3 (si hay duplicado, la regla `ya_hecha` de la fase I sube de prioridad),
Q-M1 (la fase I no arranca al momento), Q-M9.

**Coste.** Construcción: 1,5–2 días. Recurrente: 0 €.
