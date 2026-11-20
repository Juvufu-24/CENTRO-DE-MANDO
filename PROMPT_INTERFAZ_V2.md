# PROMPT — Interfaz del Centro de mando, versión 2 (20/11/2026)

> **Para Nieto, cómo lanzarlo.** Abre una sesión nueva de Claude Code en
> `C:\Users\aleja\Claude\Projects\CENTRO DE MANDO\` y escribe: «Lee `PROMPT_INTERFAZ_V2.md` y
> ejecútalo». No se para a preguntarte: lo que no pueda decidir lo deja anotado, y tú lo revisas
> todo de una vez junto con el plan.

---

## 0. Qué se te pide, en una línea

Rehacer la **maqueta de la interfaz** del Centro de mando para que enseñe **lo que el plan ha
decidido que existirá**, con la estructura de la propuesta C y los elementos de la D que tú elijas.
Es una maqueta con datos de ejemplo: **no se conecta a nada ni construye la app**.

## 1. Lo que hay

- **Propuesta C, «Consola de procesos»** (la elegida, la estructura de partida):
  https://claude.ai/artifact/6asrcnpsfN3AUvXPMp8MAC
- **Propuesta D, «Mesa de mandos»** (de donde tomas elementos):
  https://claude.ai/artifact/9JawkSMHDcAgH32eJUJqJK
- **El plan**, terminado el 20/11/2026, en `PLAN\`. Léelo en este orden, y no más de lo necesario:
  1. `PLAN\RESUMEN.md`: qué se construye.
  2. `REQUISITOS_NIETO.md`: lo que Nieto quiere. **Manda sobre las dos maquetas.**
  3. `PLAN\01_CATALOGO.md`: **cada elemento de la interfaz con su ID**, y en su § 11 lo que la
     maqueta C inventó y **no debe volver a aparecer**.
  4. `PLAN\02_ARQUITECTURA.md`, solo lo que afecta a la pantalla: § A4 y § A19.5 (los **siete
     estados** y su precedencia), § A6.3 (el interruptor de «todos»), § A8 y § A19.11 (rutinas),
     § A9 (avisos: tipos, estados, qué suena), § A11 (guía de MONEYS, revisiones y desbloqueo),
     § A2, § A19.1 y § A20.6–A20.7 (acceso y huella), § A12 y § A20.9 (salud y pie), § A14
     (Transcripciones y «Compartir»).
  5. `PLAN\fichas\<ID>.md`: **cada ficha dice, en «Qué ve y qué hace Nieto» y en «Estados que
     muestra», lo que tiene que enseñar su elemento.** Es tu especificación pantalla a pantalla.
     Léelas por familias, a medida que las necesites.
  6. `PLAN\PREGUNTAS.md`: donde una pantalla dependa de una pregunta sin contestar, **dibuja la
     recomendación** y márcala en la maqueta con una etiqueta discreta («pendiente: Q-A6»).
- **No abras** los JSON de n8n (`JSON N8N */`) ni ningún archivo de claves. El inventario
  (`PLAN\00_INVENTARIO.md`) tiene los nombres reales que necesitas.

## 2. Qué entregas

1. **Un artifact nuevo, «Centro de mando · v2»**, publicado con la herramienta de Artifacts. **No
   sobrescribas** la C ni la D: Nieto tiene que poder compararlas.
2. **`INTERFAZ_V2.md`** en la raíz del proyecto, de una página como máximo, con:
   - el enlace al artifact;
   - **qué tomaste de la D y por qué**, elemento a elemento, y lo que descartaste de ella;
   - la tabla «ID del catálogo → dónde está en la maqueta» (pantalla o pestaña), para que Nieto
     compruebe que no falta nada;
   - lo que no pudiste representar, y por qué.
3. Al terminar, un resumen en el chat de menos de 20 líneas.

## 3. Qué tiene que enseñar (lo que cambia frente a la C)

La C se hizo antes del plan. Estos son los cambios que el plan obliga a hacer; **la ficha de cada
uno manda sobre esta lista**.

**Estructura.** Mantén la de la C: cabecera con buscador, pestañas de proyecto, contadores-filtro,
tabla densa, barra de estado al pie, oscuro por defecto y móvil primero. Añade las vistas que exigen
los requisitos y la C no tenía (C-ARM-VISTAS):

| Vista | Fichas |
|---|---|
| **Avisos**: la pestaña troncal, con el estado de cada aviso (nuevo, visto, resuelto) y agrupados | C-AV-PEST, C-AV-N8N, C-AV-REGLAS |
| **Protocolo**: códigos de Cerveza en `pendiente_revision` y `pdt_identificación`, con lo nuevo marcado | C-CER-PROT |
| **Guía de MONEYS**: fase por mes, próximo paso, bloqueos, desbloqueo y revisiones | C-MON-GUIA, C-MON-BLOQ-DESBLOQ, C-REV |
| **Enviar**: el antiguo formulario de Transcripciones, lo más rápido posible desde el móvil | C-TRA-ENVIO |

**Contenido real, no el inventado.** Usa los procesos, flujos y comandos **reales** del inventario
y del catálogo (`5. FOTOS WEB`, `/sync`, fase II de MONEYS, la identificación de PDT LISTAR,
`protocolo-marcas`…), con sus horarios reales. **Nada de lo del § 11 del catálogo**
(`snapshot-patrimonio`, `limpieza-audios`, `vaciar-cola`…). Para enseñar el aviso «Sin señal», usa
un proceso real (por ejemplo `6. SQL`, que debía correr a las 04:00).

**Lo que el plan añade y la pantalla debe enseñar:**

- **Siete estados**, no seis: se suma **«Apagado»** (gris), con la precedencia de § A19.5.
- **Interruptor de «todos»** por proyecto y global, con el estado **«mixto: 14 de 16»**, el aviso de
  borradores sin publicar, los receptores **con candado** y el resultado flujo a flujo
  (C-SW-TODOS).
- **La rutina «Publicar las fotos de una colección»**, la de «la playa»: elegir colección, la
  **comprobación previa**, la huella, el progreso por pasos (sin porcentajes inventados: el plan
  dice que no hay avance en vivo), y el aviso final con «N en la web · M en protocolo»
  (C-RUT, C-RUT-PLAYA, C-RUT-PLAYA-FALLOS).
- **Los botones de Claude con sus estados reales**: «en cola en el portátil, último contacto hace
  3 h», «corriendo en la nube», «caducada» (C-CMD).
- **El canal de consultas**: pregunta → «Preguntando a Splitwise… 0:42» con cancelar →
  respuesta en pantalla con la marca «no se guarda» (C-CON-CANAL).
- **La huella para reconfirmar** las acciones de riesgo, con la lista de § A20.7, y la pantalla de
  acceso con **huella y contraseña de respaldo, sin el PIN de 6 cifras** (C-ARM-ACCESO).
- **«Compartir» de Android**: cómo llega un link de YouTube o X a «Enviar», y una foto a
  «Cambiar la foto de una pieza», que pide solo el código (C-TRA-ENVIO, C-CMD-FOTO).
- **El pie** con lo que de verdad se puede medir: «n8n en línea · portátil: hace 3 h · última
  lectura 09:42», y no «Claude en línea» (C-ARM-PIE).
- **La guía de MONEYS con el caso de octubre**: tiene que decir «Octubre: consolidación pendiente de
  revisión. Próximo paso: fase III de octubre», con la fase III bloqueada hasta cerrar la revisión,
  y los avisos de datos «posible duplicado» y «grupo sin consolidar» (C-MON-GUIA).
- **Lo que el plan quita o cambia:** el **medidor de cuota** desaparece (C-CUOTA; si lo dejas, que
  sea «última lectura conocida, hace N h»); el botón **«Variantes»** se convierte en
  **Preferencias** (C-ARM-VISTAS); la barra de progreso en porcentaje solo donde haya un recuento
  real (C-PROC-PROG); «Detener» no aparece (C-PROC-PROG); las cifras de MONEYS van **marcadas como
  provisionales** (C-CAB-MON), y «Minutos» de Transcripciones pasa a «Fallidas esta semana»
  (C-CAB-CER-TRA, Q-T5).
- **Estados de pantalla**: cargando, vacío, error con «última lectura buena» y lectura vieja
  (C-ARM-PANT).

## 4. Diseño: la C como estructura, la D como cantera

- **La C manda en la estructura**: navegación, densidad, tabla, jerarquía, colores de estado.
- **De la D tomas lo que tú decidas** que mejora la C sin romperla. Mira sobre todo lo que la D
  resuelva mejor en lo que la C no tenía (mandos táctiles, interruptores, rutinas, avisos). Cada
  elemento que tomes, justifícalo en `INTERFAZ_V2.md` con una frase: qué problema de la C resuelve.
  Lo que no aporte, no se toma.
- **No es un collage.** Lo que venga de la D se rehace con los tokens, la tipografía y los
  componentes de la C, para que parezca una sola app.
- **Android con Chrome, móvil primero** (P11). La prueba de fuego es «la playa»: una mano, sol,
  prisa. Botones de 44 px como mínimo y lo principal a mano del pulgar.

## 5. Reglas

1. **Datos de ejemplo, siempre.** Ningún dato real de Splitwise, ningún importe real, ningún
   identificador, chat ID ni token (P15, regla de secretos). Los nombres de procesos, flujos y
   estados sí son reales; los números, inventados y verosímiles. La maqueta lo dice a la vista, como
   la C («Datos de ejemplo · ningún motor está conectado de verdad»).
2. **No construyes ni cambias nada** fuera de lo que entregas: ni el plan, ni las fichas, ni el
   servidor. Si al dibujar descubres que una ficha se contradice, o que algo no se puede enseñar
   como dice, **no lo cambies**: anótalo en `INTERFAZ_V2.md` («Para el plan») con el ID y la ficha.
3. **Una pantalla por función real.** Si un elemento del catálogo no tiene ficha o su ficha dice que
   no entra en v1 (C-CMD-PANEL, la fase IV de MONEYS, «Detener»), no aparece, o aparece desactivado
   y con su motivo.
4. **Antes de escribir el artifact**, carga la skill de diseño de artifacts que tenga la sesión y
   sigue sus reglas (título, tema claro y oscuro, librerías permitidas, ancho de móvil).
5. **Sin subagentes** salvo que haga falta de verdad: es un trabajo de diseño, mejor de una sola
   mano.

## 6. Cuándo está terminado

- Cada ID de los §§ 1 a 10 de `PLAN\01_CATALOGO.md` aparece en la tabla de `INTERFAZ_V2.md` con su
  sitio en la maqueta, o con el motivo de por qué no está.
- Se puede recorrer **«la playa»** en la maqueta, toque a toque, desde el móvil.
- La guía de MONEYS dice **la frase de octubre**.
- Nada del § 11 del catálogo aparece.
- El artifact se ve bien a 375 px de ancho, y en tema claro y oscuro.
