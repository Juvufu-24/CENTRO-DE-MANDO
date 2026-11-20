# C-CON-SPLIT — MONEYS · Consultas de Splitwise

**Cubre:** C-CON-SPLIT. Aplica el contrato de C-CON-CANAL a las futuras skills de Splitwise. **Las
skills no existen** y las diseña MONEYS (`REQUISITOS_NIETO.md`, MONEYS 6): aquí solo las reglas
que tendrán que cumplir para entrar en el Centro.

**Qué ve y qué hace Nieto.** En «Preguntar», bajo MONEYS, las consultas que MONEYS haya dado de
alta; elige una, pone el mes si lo pide, confirma con la huella y lee la respuesta en pantalla. No
la ve en ningún otro sitio después.

**Estados que muestra.** Los de C-CON-CANAL. Propio: «Splitwise no responde» cuando la skill
devuelve `estado: error` por un fallo de su API (incluido el límite de peticiones).

**De dónde sale el dato.** De la API de Splitwise, leída **en el momento** por la skill, con la
clave de Nieto. Es de uso personal, con límites prudentes **sin publicar** [INV § Claude, Splitwise].
Nada de Splitwise está hoy en el Centro, y nada lo estará (§ A4: los eventos de MONEYS van sin
`resumen` ni `procesados`).

*Reglas para cada skill de consulta de Splitwise.*

| Regla | Por qué |
|---|---|
| Se declara en el registro como `moneys.consulta-<nombre>`, con `consulta: true`, `motor: claude-nube` | Así aparece en «Preguntar» sin tocar el Centro (§ A3) |
| `parametros` solo con valores del mundo de Nieto: mes, año, **nombre** de grupo de una lista cerrada. **Nunca ids de Splitwise ni importes** | Los ids son datos personales y no deben salir del sitio donde ya viven [INV, secretos]; el Centro valida contra la lista |
| Solo lee: únicamente peticiones `GET` a Splitwise | Una consulta no cambia nada. Escribir en Splitwise es otra cosa, con huella y por la guía (§ A2, § A11) |
| Responde en ≤ 120 s, con **una** llamada a `responder_a` | Contrato de C-CON-CANAL |
| El `cuerpo` es Markdown sin imágenes ni enlaces externos; puede llevar importes | Solo se ve en pantalla |
| No guarda nada entre consultas (ni caché ni archivos) | P15, y la rutina no tiene dónde guardarlo con seguridad |
| Pocas peticiones por consulta (propuesta: ≤ 10) y una consulta a la vez | Límites de Splitwise sin publicar |

**Qué pasa al tocarlo, paso a paso.** El recorrido de C-CON-CANAL. La rutina de MONEYS recibe el
`consulta_id` y los parámetros, lee Splitwise con la clave de su entorno, compone la respuesta y la
manda a `responder_a`. **El servidor del Centro no llama a Splitwise para la consulta.**

**Piezas que necesita.** § A7.4 (contrato), § A7.2 (rutinas), § A16 (clave de Splitwise como secreto
del entorno de la rutina, **Q-M6** se asume (a)). Propias: ninguna; las skills las pone MONEYS.

**Lo que existe hoy y se reutiliza.** La clave de la API de Splitwise de Nieto (hoy como `Bearer
Auth account` en n8n [INV]); para la rutina hará falta darla de nuevo como secreto, no copiarla de
n8n.

**Lo que hay que construir** (en el Centro).
- Que el registro admita las consultas de MONEYS y su lista cerrada de grupos por nombre. *Hecho:*
  un parámetro fuera de la lista se rechaza en el servidor sin disparar la rutina.
- Una **guía de alta** de una consulta para MONEYS (qué declarar, qué devolver). *Hecho:* MONEYS
  puede dar de alta su primera consulta sin cambiar código del Centro.

**Seguridad y riesgo.** Huella por consulta (§ A2). **Riesgo que el Centro no puede cerrar:** la clave
personal de Splitwise **permite también escribir**; «solo `GET`» es una regla del prompt y del script
de la skill, no un permiso de la API. Para MONEYS: que la skill use un script mínimo que solo sepa
hacer `GET`, y que la rutina no tenga otras herramientas de red. Si la clave se filtrara, se revoca en
Splitwise y se cambia en la rutina, el único sitio donde vive (la guía deduce por n8n: § A20.11, Q-M12). La respuesta queda
en el historial de la rutina en claude.ai (ver C-CON-CANAL).

**Cómo se prueba sin tocar producción.** Primero el eco de C-CON-CANAL. Después, la primera skill
real con una consulta de un mes ya cerrado. *Caso de control:* buscar con `grep`, en todos los sitios
de C-CON-CANAL, **un importe concreto** de esa respuesta: cero resultados. Y en el historial de
peticiones de Splitwise (si la skill lo registra en su respuesta) **ningún método distinto de `GET`**.

**Depende de / bloquea a.** Depende de C-CON-CANAL y de las skills de MONEYS (fuera de este plan).
No bloquea a nadie del Centro; la guía del ciclo (C-MON-GUIA) **no** usa este canal.

**Preguntas abiertas.** Q-M6 (dónde corre Claude con Splitwise; se asume la nube), Q-M5 (qué cuenta
como dato de Splitwise). Para MONEYS, sin `Q-`: qué consultas quiere primero.

**Coste.** En el Centro: medio día (registro y guía de alta). Gasto: cuota por consulta y peticiones
a Splitwise dentro de sus límites; nada de API de pago.
