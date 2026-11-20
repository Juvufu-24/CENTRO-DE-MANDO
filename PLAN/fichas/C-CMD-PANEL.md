# C-CMD-PANEL — MONEYS · Subir el panel (`/subir-panel-moneys`)

**Cubre:** C-CMD-PANEL. **Decisión de esta ficha: no entra en v1.** Se quita de la maqueta.

**Qué ve y qué hace Nieto.** En v1, nada: no hay botón. El panel sigue subiéndose como hoy, desde el
ordenador, con la skill. Lo que sí ve del panel en el Centro es su salud en la barra del pie (§ A12)
y el enlace de la cabecera de MONEYS (C-CAB-MON).

**Estados que muestra.** Ninguno propio en v1.

**De dónde sale el dato.** Skill local `subir-panel-moneys`: publica una versión nueva del HTML del
panel en el servidor, con copia de seguridad y vuelta atrás, por SSH con la clave del portátil
[INV § Skills]. Se usa cuando sale un HTML nuevo **del chat de diseño del panel**. No está en
`REQUISITOS_NIETO.md` (C-CMD-PANEL lo marca «fuera de los requisitos» en el catálogo).

*Por qué no entra en v1.*
1. **No tiene sentido desde el móvil.** Su entrada es un archivo HTML recién salido de una
   conversación de diseño en el ordenador. Desde la playa no hay HTML que subir.
2. **Su motor sería el portátil** (SSH con clave local, § A7.1): pulsarlo desde el móvil lo dejaría
   en cola hasta volver a casa, que es justo cuando Nieto ya la puede lanzar en el chat.
3. **Es un despliegue a producción.** La skill trabaja en una conversación donde Nieto ve la copia,
   el resultado y puede decir «vuelve a la anterior». Un botón sin esa conversación pierde esa
   supervisión y añade un camino más para cambiar el servidor.
4. **No resuelve ningún caso de los requisitos** ni de «la playa».

**Qué pasa al tocarlo, paso a paso.** No aplica en v1.

**Piezas que necesita.** Ninguna en v1. Si entrara más adelante, sería un proceso más del registro
(§ A3) con `motor: claude-portatil` y el recorrido de `C-CMD.md`, sin piezas nuevas.

**Lo que existe hoy y se reutiliza.** La skill, tal cual. La sonda `GET 127.0.0.1:8010/salud` del
panel ya está en § A12 (respondía 200 el 20/11).

**Lo que hay que construir.** Nada. *Hecho:* la maqueta C, en su repaso, ya no muestra
`/subir-panel-moneys` entre los comandos.

**Seguridad y riesgo.** Dejarlo fuera evita que el Centro tenga un camino para desplegar en el
servidor. Ningún secreto nuevo.

**Cómo se prueba sin tocar producción.** No aplica.

**Depende de / bloquea a.** No depende de nada ni bloquea a nadie.

**Preguntas abiertas.** Ninguna `Q-` existente. Si Nieto quisiera desde el móvil solo la **vuelta
atrás** («deshaz la última subida»), sería otro elemento: un script del servidor lanzado por el
Centro, no esta skill. Se apunta como idea para la revisión de la D, sin construirlo.

**Coste.** Cero.
