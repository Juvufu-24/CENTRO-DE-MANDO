# PROMPT — Plan de infraestructura del Centro de mando (v1, 20/11/2026)

> **Para Nieto, cómo lanzarlo.** Abre una sesión nueva de Claude Code en
> `C:\Users\aleja\Claude\Projects\CENTRO DE MANDO\`, con Opus 5.5 y en modo auto, y escribe: «Lee
> `PROMPT_PLAN_CENTRO_DE_MANDO.md` y ejecútalo». Parará dos veces a esperarte (§ 6).
>
> Las decisiones P1 a P16 están cerradas y los JSON, exportados. **Los elementos de la D quedan
> fuera de esta versión:** Nieto los elegirá cuando repase la interfaz, y entrarán como fichas
> nuevas (§ 1).

---

## 0. Quién eres y qué se te pide, en una línea

Eres el **planificador y orquestador principal** de un proyecto nuevo, el Centro de mando de Nieto.
No construyes nada: entregas un **plan de infraestructura completo, de punta a punta, elemento a
elemento**, para que cada pieza de la interfaz elegida llegue a ser real y funcione.

## 1. Contexto mínimo (y dónde está el resto)

- La interfaz está elegida: **Propuesta C, «Consola de procesos»**
  (https://claude.ai/artifact/6asrcnpsfN3AUvXPMp8MAC). Es una maqueta con datos ficticios: todo lo
  que hace está simulado.
  - Nieto añadirá más adelante algunos elementos de la **D, «Mesa de mandos»**
    (https://claude.ai/artifact/9JawkSMHDcAgH32eJUJqJK), y también revisará la propia interfaz.
    **No planifiques la D.**
  - Pero diseña `02_ARQUITECTURA.md` para que añadir o cambiar elementos de la interfaz sea escribir
    fichas nuevas, no rehacer las piezas comunes.
  - Lo que manda es lo que la interfaz tiene que **hacer** (`REQUISITOS_NIETO.md`), no su aspecto
    actual.
- Proyectos que vigila: **MONEYS**, **Cerveza** y **Transcripciones**. Debe crecer a más sin
  rediseñar.
- **`fuentes\INDICE.md` es el mapa de todo el contexto**: qué documento de cada proyecto sirve para
  qué, los originales en su sitio (no se copian) y lo que no se abre nunca. Si te falta un dato que
  Nieto conoce, pregúntalo y anótalo en el documento original del proyecto, no solo en el plan.
- Lee antes de nada, en este orden, y no reconstruyas de memoria lo que ya está escrito:
  1. `C:\Users\aleja\Claude\Projects\SERVIDOR ORACLE\LEEME.md` y `AUDITORIA-2026-11-08.md`
     (inventario de la máquina, reglas duras, hallazgos).
  2. `C:\Users\aleja\Claude\Projects\CERVEZA\CERVEZAS CODE\` → `ARQUITECTURA.md` §§ 1, 2 y 13, y los
     JSON de n8n **solo a través del índice de la fase 0** (ver § 6). Usa la exportación del
     20/11/2026 de este proyecto (`JSON N8N CERVEZAS (COPIA 20 nov )\`), no la del 27/10 de
     `0. N8N\`.
  3. `C:\Users\aleja\Desktop\CLAUDE CODE\CLAUDE.md` (Transcripciones: modelo de recogida, el portátil
     pregunta, nadie le manda trabajo) y su workflow de entrada, `cola-transcripcion-entrada.json`,
     en la misma carpeta.
  4. `C:\Users\aleja\Claude\Projects\MONEYS CODE\ARQUITECTURA.md` (sobre todo § 3, el reparto de
     cálculos), `despliegue\` y `GLOSARIO_MONEYS.md` § 2 (nombres de las fases I a V).
  5. Los workflows de n8n de MONEYS, exportados por Nieto el 20/11/2026 en `JSON N8N MONEYS\` de
     este proyecto: el lanzador, las fases I a III y `ERRORES MONEYS`. **No hay JSON de la fase IV
     (Report)**, que el glosario sí nombra: averigua si existe antes de dar por completo el
     inventario de MONEYS.
  6. `REQUISITOS_NIETO.md` de este proyecto: qué se quiere, el escenario de «la playa» y las
     funciones imprescindibles.
- **Las exportaciones de n8n llevan secretos.** El 20/11/2026 se encontró una cabecera
  `X-Auth-Token` escrita a mano en `0.3 Núcleo Generar Ficha` (el nodo `HTTP Request - Convertir
  Ficha a PDF`). Las dos carpetas `JSON N8N */` están fuera de git a propósito. No copies **ningún
  valor** de un nodo a los documentos del plan: el inventario dice «cabecera con token literal en
  el nodo X», nunca el token. El mismo token está en el repo de Cerveza en GitHub: Nieto lo sabe y
  lo resolverá aparte. Tú solo lo anotas en `04_RIESGOS.md`.
- **El campo `active` de las exportaciones** dice `true` en casi todos los flujos, y Nieto los
  describe «sin publicar». Averigua qué significa cada cosa en esta versión de n8n (activo,
  publicado, versión activa) antes de diseñar el interruptor.
- Hechos ya sabidos que condicionan el plan (compruébalos, no los des por buenos):
  - n8n corre en Docker en el servidor Oracle y **aloja workflows de producción de MONEYS**.
  - Cerveza ya tiene un centro de mando por Telegram (`11. CENTRO DE MANDO - CERVEZAS`, comandos
    `/sync`, `/enriquecer`, `/marcas`…) y un receptor central de avisos (`10. CONTROL Y
    NOTIFICACIONES`). El Centro de mando web **complementa** a Telegram; no lo sustituye.
  - MONEYS tiene en su fase V `LANZADOR MONEYS` y `ERRORES MONEYS`. Por el nombre parecen el
    equivalente del `11.` y del `10.` de Cerveza: **hipótesis**, compruébalo en sus JSON antes de
    construir nada encima.
  - **El proceso `node` de `172.18.0.1:3000`** que la auditoría del 08/11 dejó sin identificar es,
    muy probablemente, el **conversor a PDF** de las fichas de Cerveza: el nodo `HTTP Request -
    Convertir Ficha a PDF` de `0.3 Núcleo Generar Ficha` llama a `http://172.18.0.1:3000/pdf`. Es
    una hipótesis fuerte, sacada del JSON: confírmala con `comprobar_servidor.sh` y añádela a la
    vigilancia de salud de los motores.
  - **Transcripciones no avisa hoy por Telegram.** El resultado de cada tarea solo queda en el
    campo `Estado` de la «Cola de tareas» de Notion. Lo escriben dos procesos del portátil:
    - `worker.py` (Whisper y traducción) la deja en `Pendiente de formato`, o en `Fallido` /
      `Rechazado` con su motivo;
    - una **tarea de formato de Cowork** la pasa a `Hecho` con el enlace a «Lecturas pendientes».

    Terminada de verdad quiere decir `Hecho`, no `Pendiente de formato`. Las filas atascadas más de
    6 horas en `En proceso` pasan a `Fallido`. El token de Notion de esos scripts es una variable de
    entorno **del portátil**. La tarea de formato de Cowork no está entre las tareas programadas
    del punto de abajo: **localízala**.
  - El portátil de Nieto no es accesible desde fuera y a menudo está apagado. Lo que necesite el
    portátil (GPU, archivos locales) no puede recibir órdenes empujadas: solo recogerlas **[P1]**.
  - Un bot de Telegram no recibe por la Bot API ni sus propios mensajes enviados ni los de otros
    bots. «Leer Telegram en tiempo real» para conocer los avisos que emite n8n probablemente no es
    viable tal cual: verifícalo en la fase 0 y, si se confirma, el plan debe bifurcar el aviso **en
    su origen** (el mismo nodo que avisa a Telegram avisa también al Centro de mando).
  - **Las tareas programadas de Claude son locales del portátil.** A 20/11/2026 hay tres, en
    `C:\Users\aleja\.claude\scheduled-tasks\` (`protocolo-marcas-semanal`,
    `armonizacion-puerta-1-semanal`, `armonizacion-puerta-2-semanal`), las tres **desactivadas**, y
    solo corren con la app de escritorio abierta. La identificación de PDT LISTAR no está entre ellas:
    localízala. Ninguna se puede invocar desde el móvil tal como están; para cada una, el plan decide
    si pasa a la nube (rutina programada con conectores), si se queda en el portátil con cola de
    recogida, o si se convierte en skill, y lo justifica con lo que de verdad necesita (GPU, archivos
    locales, o solo Sheets, Drive y Notion).
- **El escenario de aceptación es «la playa»** (`REQUISITOS_NIETO.md`). El plan entero se mide contra
  él: si al final no se puede contar, toque a toque y con tiempos justificados, cómo el hermano tiene
  sus 40 fotos en la web desde un móvil en la playa, el plan no está terminado.

## 2. Qué entregas

La carpeta `PLAN\` dentro de `C:\Users\aleja\Claude\Projects\CENTRO DE MANDO\`, en su git, con esta
estructura exacta:

```
PLAN/
  00_INVENTARIO.md        realidad medida: qué existe hoy, dónde, con qué entradas y salidas
  01_CATALOGO.md          cada elemento de la interfaz con su ID (C-…), y de dónde sale su dato
  02_ARQUITECTURA.md      las piezas transversales, decididas o con su pregunta pendiente
  fichas/<ID>.md          una ficha por elemento o familia de elementos (plantilla del § 5)
  03_HOJA_DE_RUTA.md      orden de construcción por dependencias, con hitos verificables
  04_RIESGOS.md           qué puede salir mal, cómo se notaría, qué lo evita
  05_VALIDACION.md        hallazgos de los validadores y cómo se resolvió cada uno
  PREGUNTAS.md            todo lo que no pudiste decidir sin Nieto (ver § 3, regla 6)
  RESUMEN.md              una página: qué hay que construir, en qué orden, cuánto cuesta y qué falta
CLAUDE.md                 (en la raíz del proyecto) las decisiones firmes, para quien construya (§ 6, fase 4)
```

Las funciones imprescindibles de `REQUISITOS_NIETO.md` tienen prioridad sobre cualquier elemento
de la maqueta: si chocan, mandan los requisitos. Cinco de ellas necesitan diseño explícito, no solo
una ficha:

- **El interruptor de «todos los flujos»**: qué cuenta como «todos» (los retirados `3. A …` y las
  exportaciones con ID duplicado no; el receptor de errores `10.` quizá siempre), en qué orden se
  encienden, qué pasa si uno falla a mitad, y si n8n de esta versión habla de «activar» o de
  «publicar». El estado se queda siempre como Nieto lo deje (P10).
- **La pestaña de notificaciones**: los tres tipos de Nieto y los que faltan (como mínimo, «Sin
  señal», la salud de los propios motores, lo que se lanza desde el Centro de mando y las
  revisiones pendientes de P16), qué estado
  lleva cada aviso y cómo se marca como visto o resuelto.
- **La pestaña de códigos en protocolo de errores**: de dónde se lee el Sheet maestro, cada cuánto,
  qué valores de `ESTADO` entran (confirma contra el Sheet real si `pdt_regeneración` cuenta) y cómo
  se ve lo que acaba de entrar.
- **La guía del ciclo mensual de MONEYS** (ver § 4 bis): cómo se describe cada fase y su regla de
  bloqueo como configuración y no como código, de dónde deduce su estado, cómo lo corrige un aviso
  recién llegado, cómo lo confirma Nieto y cómo funciona el desbloqueo. Debe acertar el **caso real
  de octubre** de `REQUISITOS_NIETO.md`.
- **El canal de consultas a Claude con respuesta en pantalla**: uno solo para todo lo que pide
  datos y devuelve una respuesta. Sirve para las skills de Splitwise de MONEYS, que aún no existen,
  y para `actualizar-foto-drive`, que necesita una foto y un código. El plan define el contrato que
  cumplirá cada skill (qué recibe, qué devuelve y en cuánto tiempo como máximo), no las skills.

«Elemento» quiere decir **todo lo que el usuario ve o toca**: cada botón de lanzar, cada
interruptor de n8n, cada comando de Claude, cada rutina, cada estado de proceso, cada contador,
la cabecera de cada proyecto con sus cifras, el registro, el medidor de cuota, la pantalla de
acceso, el buscador, las pestañas, la barra de estado del pie, los estados de carga, vacío y
error, y la instalación en el móvil. Si un elemento de la maqueta no tiene sentido real, la ficha
lo dice y propone qué hacer con él; no lo maquilla.

## 3. Reglas que no se negocian

1. **No construyes ni cambias nada.** Ni código de la app, ni workflows, ni configuración del
   servidor, ni Notion, Drive, Sheets o Gmail. El único entregable es el plan.
2. **Lectura de la realidad, solo lectura.** En el servidor, únicamente
   `comprobar_servidor.sh` y órdenes que no modifiquen nada. En n8n, nada que active, desactive,
   ejecute o guarde un workflow **[P4]**. Ninguna ejecución de prueba de nada que exista.
3. **Mide, no estimes.** Toda afirmación sobre lo que existe hoy (un webhook, un nodo, un horario,
   una API, un límite) cita su fuente: archivo y nodo, salida de una orden, o documentación oficial
   con enlace. Lo que no hayas comprobado se escribe como **hipótesis** y se marca así.
4. **Toda verificación lleva su caso de control**: cuando digas «esto funciona así», di también qué
   habrías visto si no funcionara así.
5. **Las reglas duras del servidor mandan sobre cualquier diseño**: n8n no se rompe, una app no
   toca la configuración de otra (dominio, puerto, servicio y bloque de nginx propios), no hay git
   en el servidor, copia antes de desplegar, los secretos no entran en ningún repo ni en ningún
   documento del plan. El plan dice **dónde vivirá** cada secreto, nunca su valor.
6. **Ante un hueco de especificación, para y anótalo** en `PREGUNTAS.md` con: la duda, las opciones,
   lo que recomiendas y qué cambia en el plan según la respuesta. No lo resuelvas improvisando, y
   sigue con lo que no dependa de esa respuesta.
7. **Reutiliza antes de inventar.** Si un proceso ya se lanza desde Telegram, el botón web llama a
   la misma entrada; si un aviso ya existe, se bifurca en origen. Cualquier pieza nueva justifica
   por qué no sirve lo que ya hay.

## 4. Decisiones que gobiernan todo (cerrar antes de lanzar)

| | Decisión | Respuesta de Nieto (20/11/2026) |
|---|---|---|
| P1 | Comandos de Claude que necesitan el portátil cuando está apagado | **Quedan en cola** y el portátil los recoge al encenderse; el botón lo dice. **Objetivo de alcance:** dejar de depender del portátil, pasando al servidor todo lo posible, incluido instalar Claude allí si hace falta (ver § 4 bis) |
| P2 | ¿Pueden gastar API de pago, o solo la suscripción? | **Solo la suscripción.** Un camino que exija API de pago se marca en `PREGUNTAS.md` y no se da por bueno |
| P3 | Dónde vive el Centro de mando | **App propia en Oracle**, la quinta: dominio de DuckDNS, puerto, servicio de systemd y bloque de nginx propios. El formulario de Transcripciones de `/entrada/` pasa a ser **una pestaña del Centro de mando**, que sigue enviando al mismo webhook (ver § 4 bis) |
| P4 | Cómo conoce el planificador los workflows de MONEYS | **Nieto los exporta** a `JSON N8N MONEYS\` (hecho el 20/11/2026). El planificador no toca n8n en absoluto: ni la interfaz ni la API |
| P5 | Quién entra | **Solo Nieto.** Un usuario, con el sitio preparado para añadir más sin rehacer el acceso |
| P6 | Qué hace sonar el móvil | **La propia app**, con notificaciones push. Uno de los fines del Centro de mando es poder **silenciar Telegram** y atender solo lo relevante: el plan define qué avisos suenan y cuáles solo se guardan |
| P7 | Carpeta y repositorio | `C:\Users\aleja\Claude\Projects\CENTRO DE MANDO\`, con git propio. El plan va en `PLAN\` |
| P8 | Funciones clave, requisitos mínimos y qué entra de la D | **Cerveza, MONEYS y Transcripciones**, en `REQUISITOS_NIETO.md`. **La D queda fuera de esta versión**: entrará cuando Nieto repase la interfaz (§ 1) |
| P9 | Horizonte | **Solo plan**, de punta a punta. No se construye nada en esta tarea |
| P10 | Qué pasa con los interruptores tras una rutina | **Se quedan como Nieto los deje.** Son interruptores manuales y persistentes: ninguna rutina ni ningún botón los cambia por su cuenta |
| P11 | Sistema del móvil de Nieto | **Android, con Chrome.** El plan diseña para Android y no gasta trabajo en las limitaciones de iPhone; la versión exacta de Android y del navegador se comprueba al construir, no se supone |
| P12 | Guía de MONEYS: dónde viven los bloqueos | **En el Centro de mando primero**: no deja pulsar lo bloqueado. No se tocan flujos de producción. El plan deja estudiado, aparte, cómo llevar la misma comprobación a n8n |
| P13 | Guía de MONEYS: cómo sabe la fase de cada mes | **Deducida de los datos y confirmada por Nieto**, y corregida por los avisos: si llega «importado octubre», sabe que toca consolidar octubre |
| P14 | Guía de MONEYS: si un bloqueo estorba con razón | **Desbloqueo confirmado**: dice qué riesgo hay, pide confirmación y queda en el registro |
| P15 | Consultas a Splitwise: ¿se guardan las respuestas? | **Solo en pantalla.** Ningún dato de Splitwise se guarda en el servidor: tampoco en registros ni en el almacén de eventos |
| P16 | Comprobaciones de Nieto | **Viven en el Centro de mando.** Cada ejecución de cualquier fase le asigna una «Revisión fase X», que hay que cerrar antes de que se desbloquee la siguiente |

## 4 bis. Lo que se deduce de esas respuestas (el plan lo trata como requisito)

- **Independencia del portátil (P1).** El plan incluye una línea propia, no bloqueante y al final de
  la hoja de ruta, que estudia pasar al servidor todo lo que hoy depende del portátil. Para cada
  pieza: qué necesita de verdad (GPU, archivos locales, sesión de Claude), si puede correr en Oracle
  (ARM aarch64, 2 OCPU, 12 GB, sin GPU) y con qué coste. Si propone instalar Claude Code en el
  servidor, comprueba en la documentación oficial que corre en Linux ARM64, **que puede usar la
  suscripción sin API de pago (P2)** y cómo se autentica sin nadie delante. Lo que dependa de la GPU,
  como Whisper, no se da por viable ni por inviable: la hoja de ruta incluye **medirlo** en el
  servidor como primer paso de esa línea, con su criterio de decisión. En esta tarea no se instala
  ni se ejecuta nada (§ 3).
- **Formulario de Transcripciones como pestaña (P3).** Hoy es un `entrada.html` estático servido por
  un bloque `location` **dentro del sitio de nginx de n8n** (`juvufu.duckdns.org/entrada/`). Montar
  el Centro de mando entero ahí obligaría a meter un servidor con sesión y claves dentro de la
  configuración de n8n, que aloja producción de MONEYS: por eso va en app propia. La pestaña envía al
  mismo webhook (`/webhook/cola-transcripcion`). La URL antigua sigue funcionando hasta que Nieto
  decida retirarla; si el plan propone una redirección, es el único cambio en el bloque de n8n y va
  con su copia de seguridad y su aprobación expresa.
- **Interruptores manuales (P10) y el botón de ejecutar.** Que el interruptor no lo toque nadie más
  no impide ejecutar un flujo apagado, si se lanza a través de un flujo que esté siempre encendido.
  Es lo que ya hace `11. CENTRO DE MANDO - CERVEZAS` desde Telegram. **Hipótesis a verificar** en la
  documentación de n8n y en los nodos de `11.`: si un flujo apagado puede llamarse desde otro
  encendido (nodo de ejecutar un workflow), «la playa» quizá no necesite tocar ningún interruptor.
  Que el webhook de producción de un flujo apagado no responda también es hipótesis: compruébalo.
- **Avisos que suenan (P6).** Las notificaciones push salen de la propia app instalada. El plan
  diseña las **reglas de relevancia** (qué tipo, de qué proyecto y con qué gravedad suena; qué se
  agrupa; qué solo se guarda), cómo las cambia Nieto, y qué pasa con Telegram: sigue recibiendo lo
  mismo para quien lo quiera, pero Nieto debe poder silenciarlo sin perder nada. El móvil es Android
  (P11): el plan dice qué necesita una web instalada en Android para recibir avisos con la pantalla
  apagada y la app cerrada, y cómo se comprueba que llegan.
- **Guía del ciclo de MONEYS (P12–P14).**
  - **Las fases y sus reglas son configuración, no código.** Nieto las definirá más adelante; el plan
    trae un ejemplo con las fases I a III y demuestra que se puede añadir una fase, o cambiar una
    regla, sin reprogramar nada.
  - **El estado se lleva por mes**, y «no empezar diciembre hasta cerrar noviembre» es una regla
    más, no la forma del modelo. La fase I va **por origen**: Trade Republic entra por su workflow
    y Revolut llega solo a Splitwise, por su propia integración. Lo de Revolut no tiene ejecución que
    vigilar: su llegada se deduce de los datos de Splitwise.
  - **Revisiones de Nieto (P16).** Cada ejecución de una fase crea una tarea «Revisión fase X» para
    Nieto en el Centro de mando, y la fase siguiente sigue bloqueada hasta cerrarla. Es lo que dice
    el caso de octubre («consolidación pendiente de revisión»). El plan define:
    - qué abre una revisión: una ejecución que termina bien, una que falla y la llegada de Revolut;
    - qué ve Nieto para revisar: qué ha hecho la fase y dónde mirarlo;
    - cómo se cierra la revisión (dada por buena, o rechazada con lo que pasa después);
    - dónde se guarda;
    - cómo sale en la pestaña de avisos.

    El plan también dice si el mismo mecanismo sirve para otros proyectos: Cerveza ya tiene
    `pendiente_revision`.
  - **De dónde sale el estado**: lo deduce de Splitwise y del Sheet, y se corrige con los avisos de
    los flujos (bifurcados en origen, § 1). Si deducción y aviso no coinciden, gana lo que diga
    Nieto, y la discrepancia se ve.
  - **El bloqueo se comprueba justo antes de lanzar**, no solo al pintar el botón: si la fase cambió
    entretanto, el lanzamiento se para.
  - **Caso de control**: el plan enseña qué diría la guía hoy con los datos reales de octubre.
    Puede leerlos (solo lectura); si no tiene acceso, lo dice y lo deja como hipótesis. Si no sale
    algo como «consolidación pendiente de revisión, próximo paso: fase III de octubre», el diseño no
    vale.
- **Cifras de MONEYS.** El reparto de cálculos de MONEYS (`ARQUITECTURA.md` § 3) manda: lo contable
  lo calcula el Sheet, las proyecciones el panel, y el servicio no calcula nada. El Centro de mando
  **no recalcula ninguna cifra**: las toma del mismo sitio que el panel, para que nunca discrepen. Si
  una de ellas solo existe dentro del panel (en `derive()` o `proyCalc()`), el plan lo dice y propone
  dónde debe vivir, sin duplicarla. Leer `/api/moneys` exige pasar el acceso del panel: el plan
  decide cómo, y cualquier cambio en el servicio de MONEYS es trabajo de ese proyecto, no del Centro
  de mando. Las cifras concretas están por definir: el plan prepara el sitio (la cabecera de
  proyecto de la C) y deja las cifras de ejemplo marcadas como provisionales.
- **Transcripciones.**
  - **Avisos de terminadas y fallidas.** Como no hay ningún aviso que bifurcar, el plan decide de
    dónde salen. Dos caminos:
    - el Centro de mando vigila la cola de Notion desde el servidor, con qué credencial y cada
      cuánto;
    - los procesos del portátil avisan al Centro de mando al terminar (el portátil sí puede llamar
      hacia fuera; lo que no puede es recibir).

    Elige uno y justifícalo. Tiene que cubrir las dos etapas (`worker.py` y el formato de Cowork) y
    las filas atascadas.
  - **El acceso directo a la cola** abre la vista de `Pendiente` en Notion y enseña cuántas hay y la
    más antigua.
  - **La pestaña de envío es la entrada habitual de links (P3).** Debe ser lo más rápida posible
    desde el móvil. Estudia, sobre todo, que la app instalada en Android aparezca en el menú
    **Compartir** del sistema: compartir un vídeo desde YouTube o X y que llegue a la pestaña con el
    link ya puesto.
    - **Comprobado el 20/11/2026 en la documentación oficial** (MDN, `share_target`, y
      developer.chrome.com, «Web Share Target»):
      - existe el campo `share_target` del manifiesto;
      - la app **tiene que estar instalada**;
      - funciona en **Chrome 76 o posterior en Android**;
      - en Android el campo `url` llega **vacío**, y el link suele venir en `text` (a veces en
        `title`): la app lee los tres y saca el link del que lo traiga;
      - los archivos llegan por POST.
    - **Nieto usa Chrome en Android**, el navegador que la documentación confirma. La versión
      exacta se comprueba al construir. Falta probarlo de verdad compartiendo desde YouTube y
      desde X: es un hito de la hoja de ruta.
    - **Idea que el plan valora:** el mismo menú Compartir con una **foto** (POST con archivos)
      podría alimentar `actualizar-foto-drive`: se comparte la foto desde la galería y solo hay que
      escribir el código del ítem.
- **Consultas con respuesta en pantalla (P15).** Para las skills de Splitwise, el plan decide dónde
  corre Claude con acceso a Splitwise sin API de pago de Anthropic (la API de Splitwise es otra cosa:
  comprueba sus condiciones y sus límites), qué ve Nieto mientras espera y qué pasa si tarda o falla.
  La respuesta viaja hasta la pantalla y no se guarda en ningún sitio del servidor: ni registros, ni
  almacén de eventos, ni caché. En el registro solo queda que hubo una consulta, cuándo y si terminó
  bien.

## 5. Plantilla fija de cada ficha (`fichas/<ID>.md`)

Máximo dos páginas por ficha. Si no cabe, el elemento está mal partido.

```
# <ID> — <nombre del elemento tal como se ve en la interfaz>

Qué ve y qué hace Nieto        (una frase, desde su lado de la pantalla)
Estados que muestra             (reposo, confirmación, ejecutando, éxito, error… los que apliquen)
De dónde sale el dato           (fuente real, con cita al inventario)
Qué pasa al tocarlo, paso a paso (de la pantalla al sistema que actúa y de vuelta a la pantalla)
Piezas que necesita             (las transversales por su sección de 02_ARQUITECTURA; las propias, descritas)
Lo que existe hoy y se reutiliza
Lo que hay que construir        (lista concreta, cada punto con su criterio de hecho verificable)
Seguridad y riesgo              (confirmación, permisos, qué secreto usa y dónde vive, qué pasa si falla)
Cómo se prueba sin tocar producción
Depende de / bloquea a          (IDs)
Preguntas abiertas              (enlazadas a PREGUNTAS.md)
Coste                           (tiempo de construcción estimado y gasto recurrente: cuota, API, servidor)
```

## 6. Método: cinco fases y dos paradas

**Fase 0 — Inventario (un solo agente, barato).** Recorre las fuentes del § 1 y deja
`00_INVENTARIO.md`: un índice compacto de cada workflow (nombre, id, activo, disparadores, webhooks
y comandos que expone, a quién avisa, horario) y de cada skill, tarea programada y comando de Claude
que la interfaz menciona (dónde corre, qué necesita, cómo termina y cómo avisa). **Nadie más vuelve a
abrir los JSON**: el resto de fases trabaja sobre este índice y, si le falta un dato, lo pide.

**Fase 1 — Catálogo.** Lista cada elemento de la interfaz C, más los que exijan los requisitos y la
C no tenga (por ejemplo, la guía del ciclo de MONEYS o las revisiones), con su ID,
y lo cruza con el inventario: de dónde sale su dato y qué lo mueve. Lo que no tiene origen real sale
marcado.

**Fase 2 — Arquitectura transversal.** Decide, con sus razones y alternativas descartadas, las piezas
comunes que comparten muchas fichas. Como mínimo:

- el servidor del Centro de mando (dónde, con qué, cómo se despliega sin tocar las otras apps);
- el acceso: inicio de sesión, duración, y reconfirmación de las acciones de riesgo;
- el **registro de procesos**: dónde se declara cada proceso, su motor, cómo se lanza, cómo
  confirma, cuándo debía correr y con qué margen;
- el **almacén de eventos** y su entrada (quién escribe, con qué formato, cómo se evita perder uno);
- el **vigilante de «Sin señal»**: qué compara, cada cuánto, y qué hace cuando salta;
- el adaptador de **n8n**: lanzar, encender y apagar, leer ejecuciones (con qué API y qué clave);
- el adaptador de **Claude**: dónde corre cada comando, cómo se encola, cómo confirma [P1, P2],
  y el canal de consultas con respuesta en pantalla [P15];
- el **motor de la guía de ciclos**: dónde se declaran las fases, cómo se deduce y se corrige el
  estado, y cómo se comprueba un bloqueo antes de lanzar [P12–P14];
- **Telegram**: convivencia sin duplicar ni perder avisos [P6];
- la **cuota de Claude**: si existe una forma real de leerla; si no existe, la ficha lo dice;
- salud y estado de los motores (la barra del pie);
- la app instalable en el móvil.

> **PARADA 1.** Al terminar la fase 2, entrega `00`, `01`, `02` y `PREGUNTAS.md`, resume en el chat
> en menos de 40 líneas y **espera la aprobación de Nieto**. Si la arquitectura está mal, todas las
> fichas lo estarían: no se escribe ninguna antes de este visto bueno.

**Fase 3 — Fichas, en paralelo.** Un subagente por familia de elementos (por ejemplo: armazón y
acceso · estados y procesos · lanzar · interruptores de n8n · comandos de Claude y rutinas ·
consultas con respuesta en pantalla · registro y avisos · guía del ciclo de MONEYS · cifras de cada
proyecto · instalación y estados de pantalla). Cada uno recibe un
encargo de una página con las rutas de `00`, `01` y `02` y las IDs de sus elementos; devuelve sus
fichas y un resumen de diez líneas, no el contenido.

**Fase 4 — Validación y cierre.** Dos validadores **nuevos**, sin el contexto de quien escribió, cada
uno con su enfoque:

- **Fidelidad**: cada afirmación sobre lo que existe, contrastada con el inventario y sus fuentes;
  cada ficha cumple la plantilla; ningún elemento del catálogo se queda sin ficha.
- **Seguridad y servidor**: reglas duras del § 3, secretos, superficie expuesta (incluido el puerto
  5678 de la auditoría), acciones de riesgo con confirmación, qué pasa si cae cada pieza.

Cada hallazgo, con su caso de control. Tú corriges, una vez, y se revisa solo lo corregido. Después
escribes `03_HOJA_DE_RUTA.md`, `04_RIESGOS.md`, `05_VALIDACION.md` y `RESUMEN.md`.

Por último, escribe el **`CLAUDE.md` del proyecto**, en la raíz y de una página como máximo: las
decisiones firmes (P1 a P16, las que Nieto apruebe en la parada 1 y las reglas duras), y dónde está
cada cosa. Las sesiones que construyan el Centro de mando lo leerán solas al abrir la carpeta. Sin
él, cada una volvería a preguntar lo ya decidido.

> **PARADA 2.** Entrega final: commit con todo el plan y un resumen en el chat de menos de 30 líneas.

## 7. Eficiencia (obligatorio, no orientativo)

- **Una lectura por fuente.** Lo que se lee una vez se resume en `00_INVENTARIO.md`; ningún agente
  vuelve a abrir un JSON de workflow ni un documento ya indexado si el dato está en el índice.
- **Modelo por tarea.** Inventario y extracción: Sonnet. Arquitectura, fichas difíciles y validación:
  Opus. Nada de Opus para copiar datos de un archivo a otro.
- **Máximo seis subagentes a la vez** en la fase 3 y dos validadores en la fase 4. Ninguno se crea
  para algo que tú resuelves con dos lecturas.
- **Encargos cortos.** Cada subagente recibe rutas, no el contenido pegado; y devuelve rutas y un
  resumen, no el texto entero.
- **Las piezas transversales se deciden una vez**, en `02_ARQUITECTURA.md`. Una ficha que necesite
  otra pieza común no la inventa: la anota en `PREGUNTAS.md` y la pieza se añade a `02` por ti.
- **Plantilla y límite de extensión** en cada ficha (§ 5). Lo que no cabe se parte, no se alarga.
- **Una ronda de corrección** tras la validación, y una revisión solo de lo corregido.
- Si en cualquier momento ves que una fase va a costar mucho más de lo razonable, para y dilo antes
  de seguir, con la cifra.

## 8. Formato de tus respuestas en el chat

Breves. Qué hiciste, qué encontraste que contradice lo que se creía, qué queda abierto y dónde está
cada archivo. Nada de repetir lo que ya está en los documentos del plan.
