# C-CUOTA — Medidor «Cuota de Claude»

**Origen ❌: la maqueta pinta «38 %» y no hay de dónde sacarlo.** Esta ficha propone **quitarlo de
v1** (Q-A6, recomendación (a)) y dice qué se puede hacer con honestidad si Nieto prefiere (b).

**Qué ve y qué hace Nieto.** En la maqueta, un medidor de cuota en vivo. En el v1 propuesto: **nada**.
Con la opción (b), una línea «última lectura: 38 % · hace 2 h» que solo informa.

**Estados que muestra.** *Opción (a), recomendada:* ninguno; el elemento no se dibuja. *Opción (b):*
«última lectura: 38 % (5 h) · 61 % (7 días) · hace 2 h» · **vieja** (de más de 6 h, en gris y con
la hora destacada) · «sin lectura» (nunca llegó) · se oculta a las 24 h. **Jamás un porcentaje sin su hora.**

**De dónde sale el dato.** **No hay forma oficial de leer la cuota** de la suscripción [INV, Claude].
Lo único que consta es que la línea de estado de una sesión de Claude Code recibe `rate_limits` con
ventanas de 5 horas y de 7 días, y solo **dentro de una sesión activa** [INV, Claude; fuente: informes
de la comunidad, sin documentación oficial: **hipótesis**]. Nada de esto sale de n8n, de la
API de pago ni de las rutinas de Claude en la nube, que no dan esa lectura (hipótesis). Por lo tanto la
única fuente posible es el **agente del portátil** (§ A7.3), y solo cuando el portátil esté encendido y
con una sesión que la reciba.

**Qué pasa al tocarlo, paso a paso.** *(a)* No hay nada que tocar. *(b)*
1. Al terminar cada tarea de la cola, el agente del portátil manda la última lectura de cuota que tiene, con su hora, a `POST /api/eventos` (token propio en una variable de entorno del portátil, § A4).
2. El Centro guarda **solo** dos porcentajes, dos horas de reinicio y la hora de lectura; no guarda nada de la sesión.
3. La pantalla muestra siempre la edad de la lectura, calculada en el navegador.
4. Nunca se usa para decidir o bloquear nada.

**Piezas que necesita.** (a) Ninguna. (b) Entrada de eventos (§ A4), agente del portátil (§ A7.2),
SSE (§ A1).

**Lo que existe hoy y se reutiliza.** Nada. En la maqueta, un número fijo.

**Lo que hay que construir.**
- *(a)* Quitar el elemento de la interfaz. *Hecho cuando:* ninguna pantalla enseña un porcentaje de cuota, y la cabecera y el pie no dejan un hueco.
- *(a)* Lo que **sí** mantiene sentido, sin medidor: el texto de confirmación de lo que gasta cuota («esto usa tu cuota de Claude»), regido por `reconfirmar` en el registro (§ A2, C-ARM-REAUTH). Quitar el medidor **no** quita la reconfirmación. *Hecho cuando:* lanzar una rutina sigue pidiendo huella.
- *(a, opcional)* Un contador real y propio: «rutinas lanzadas hoy: 3», porque cada lanzamiento pasa por el Centro (§ A7.2). Útil **solo si H2 revela un límite diario de ejecuciones de rutinas** (hipótesis de § A7.2). *Hecho cuando:* el número coincide con los lanzamientos del registro del día.
- *(b)* Campo de lectura, edad, ocultación a las 24 h. *Hecho cuando:* una lectura de hace 7 h sale en gris con «hace 7 h», y a las 25 h desaparece.

**Seguridad y riesgo.** Sin secretos: son dos porcentajes. El riesgo es **engañar**: una cuota
«38 %» de hace un día puede hacer creer que hay margen cuando no lo hay. Por eso la edad va pegada al
número, y por eso se recomienda (a). El portátil suele estar apagado [INV § TRANS], así que (b) estaría
viejo casi siempre. No se manda nada más de la sesión de Claude (ni texto ni rutas).

**Cómo se prueba sin tocar producción.** (b): el agente envía una lectura inventada con hora de
hace 7 h y otra de hace 26 h. **Casos de control:** a las 7 h se ve en gris con su edad; a las 26 h no se
ve. Si apareciera «38 %» sin hora, la regla de honestidad estaría rota. (a): recorrer todas las pantallas
y buscar «%»: solo los de progreso de pasos, ninguno de cuota.

**Depende de / bloquea a.** Depende de (b): agente del portátil, C-ARM-PIE (comparten el dato de
«portátil: hace 3 h»). No bloquea a nada. Sobre ella decide la ficha C-ARM-REAUTH (qué cuenta como «gasta
cuota»).

**Preguntas abiertas.** **Q-A6** (¿quitamos el medidor?). Recomendación: (a). Sin respuesta de
Nieto, el plan **asume (a)** y esta ficha queda en «quitar». *Falta en el inventario:* si una rutina en la
nube tiene alguna forma de saber lo que lleva gastado la suscripción (hito H2).

**Coste.** (a): 0,5 hora para quitarlo. (b): 0,5 día más la parte del portátil, que aún no existe.
Recurrente: cero. Lo que gaste Claude sale de la suscripción (P2), no de este elemento.
