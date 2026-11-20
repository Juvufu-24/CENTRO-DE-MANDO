# C-ARM-VISTAS — El armazón de navegación

**Cubre:** C-ARM-CAB (cabecera y reloj), C-ARM-BUSC (buscador), C-ARM-TABS (pestañas de proyecto),
C-ARM-VISTAS (selector de vista), C-ARM-VAR (de «Variantes» a «Preferencias») y C-ARM-ATAJOS
(atajos de teclado). La barra del pie (C-ARM-PIE) no es de esta ficha.

**Qué ve y qué hace Nieto.** Arriba, «Centro de mando» con la hora de Madrid; debajo, las pestañas de
proyecto (Todos, MONEYS, Cerveza, Transcripciones) y el selector de vista (Procesos, Mandos, Registro,
Avisos, Protocolo, Guía, Enviar); con ellos y con un buscador cambia de pantalla y filtra lo que mira.

**Estados que muestra.**

| Elemento | Estados |
|---|---|
| Cabecera | Hora de Madrid en marcha; hora atenuada con «reloj sin sincronizar» si no llega el servidor |
| Buscador | Vacío (con su pista); con texto y resultados; con texto y **sin resultados** («Nada coincide con "x"») |
| Pestañas | Activa; con número; con **punto rojo** si el proyecto tiene un aviso grave sin resolver |
| Vistas | Activa; con número en Avisos (sin ver); deshabilitada solo si el proyecto elegido no la tiene |
| Preferencias | Cerrado; abierto (lista, densidad, tema) |
| Atajos | Visibles solo en escritorio; en móvil no se pintan |

**De dónde sale el dato.**
- **Hora:** el reloj del servidor, que va en UTC (la comprobación del 20/11 se hizo «a las 15:45 UTC»
  [INV § Servidor]) y se pinta en Madrid. La pantalla guarda la **diferencia** con su propio reloj
  y la corrige en cada mensaje de `/api/vivo` (§ A1).
- **Pestañas y buscador:** el registro de procesos (§ A3): proyecto, nombre, id y motor de cada
  proceso. El número de cada pestaña es la cantidad de procesos de ese proyecto (**hipótesis** de
  lo que quiere decir «su número» en la maqueta; ver preguntas).
- **Número de Avisos:** los avisos en estado `nuevo` (§ A9).
- **Preferencias:** el propio aparato (`localStorage`, con `try/catch`; si no hay, valores por
  defecto). No van a la base: cada móvil tiene su gusto.

**Qué pasa al tocarlo, paso a paso.**
1. *Pestaña de proyecto:* filtra en la pantalla (sin pedir nada al servidor) la lista que ya tiene;
   recuerda la última elegida.
2. *Vista:* cambia la ruta (`#/procesos`, `#/avisos`…), de modo que el botón «atrás» del móvil
   funciona y un aviso empujado puede abrir su vista (§ A13).
3. *Buscador:* filtra al escribir, en el navegador, sobre los procesos, flujos y comandos del registro;
   `Esc` lo vacía. No hay petición.
4. *Preferencias:* aplica al instante y guarda en el aparato.
5. *Reloj:* se actualiza cada segundo en local; cada mensaje del servidor lo recalibra.

**Piezas que necesita.**
- Registro de procesos: § A3 (nombre, proyecto, motor). Actualizaciones en pantalla: § A1 (`/api/vivo`
  por SSE, y sondeo cada 15 s si falla).
- Estados de pantalla (vacío, cargando): C-ARM-PANT, § A12.
- Avisos nuevos: § A9. Sesión: C-ARM-ACCESO (§ A2).
- **Propias:** el endpoint `GET /api/estado` con el registro, los recuentos por pestaña y la hora del
  servidor; el enrutado por `#`.

**Lo que existe hoy y se reutiliza.** La estructura visual de la maqueta C (cabecera, pestañas,
selector, buscador). Su contenido es de ejemplo: 16 procesos, 8 flujos y 8 comandos ficticios
(catálogo, § 11), que no pasan a la app. De «Variantes» solo sobreviven lista/tarjetas/grupos,
densidad y tema.

**Lo que hay que construir.**
1. Cabecera con la hora de Madrid sincronizada. *Hecho si:* con el reloj del móvil adelantado 10 min,
   la hora que se ve es la de Madrid del servidor; en horario de verano y de invierno es correcta
   (caso de control: si saliera la de UTC, la conversión no se aplica).
2. Pestañas con número desde el registro. *Hecho si:* añadir un archivo YAML nuevo al registro cambia
   el número sin tocar código; una carpeta de proyecto nueva crea su pestaña.
3. Selector de las siete vistas con ruta propia. *Hecho si:* «atrás» vuelve a la vista anterior y
   recargar mantiene la vista.
4. Buscador en el navegador. *Hecho si:* escribir «foto» deja los procesos y comandos con «foto» y,
   si no hay ninguno, sale el estado «sin resultados».
5. Preferencias (lista, densidad, tema) en el aparato. *Hecho si:* sobreviven al cierre de la app y,
   bloqueado el almacenamiento, la app funciona con los valores por defecto.
6. Atajos (`Ctrl K`, `1`…`7`, `Esc`), solo con ratón o teclado físico. *Hecho si:* en el móvil no se
   muestra el bloque y no hay atajos activos.
7. Quitar de producción «estado de la pantalla» y «ver bloqueo». *Hecho si:* no existe ningún control
   que simule un estado en la app instalada.

**Seguridad y riesgo.** Nada de esto cambia datos ni lanza procesos. El buscador no manda texto al
servidor, así que no deja rastro. Riesgo: si el registro crece mucho, filtrar en el navegador se
nota; con unas decenas de procesos, no.

**Cómo se prueba sin tocar producción.** Con un registro de ejemplo en local: dos proyectos, un
proceso con nombre largo, un proyecto sin procesos. *Casos de control:* proyecto sin procesos →
pestaña con «0» y vista vacía (ver C-ARM-PANT); reloj del dispositivo manipulado → se corrige. Probar
en 360 px de ancho y en escritorio.

**Depende de / bloquea a.** Depende de: C-ARM-ACCESO, el registro (§ A3) y C-ARM-PANT. Bloquea a:
todas las fichas de pantalla, que viven dentro de una vista.

**Preguntas abiertas.** Sin `Q-` propia. Para el planificador: ¿el número de cada pestaña cuenta
procesos o avisos? Asumo procesos. Ver el resumen. Interacción con
[Q-A1](../PREGUNTAS.md) solo por el dominio.

**Coste.** Construcción: 3 jornadas (estimación). Recurrente: ninguno.
