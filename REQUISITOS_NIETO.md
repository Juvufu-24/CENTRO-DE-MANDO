# Requisitos de Nieto para el Centro de mando

Recogidos el 20/11/2026. Interfaz elegida: **C, «Consola de procesos»**. Los elementos de la **D**
y el repaso de la interfaz quedan para más adelante. Este documento lo lee el planificador como fuente de verdad de **qué** se quiere;
el **cómo** lo decide el plan.

## Escenario de aceptación: «la playa»

Es la prueba que el plan tiene que superar. Si al final no se puede contar paso a paso cómo se
resuelve este caso, el plan no está terminado.

> Nieto está en la playa, lejos del ordenador, solo con el móvil. Su hermano le escribe: «acabo de
> subir 40 fotos a mi carpeta, ¿las puedo tener esta tarde en la web? Es para enseñárselas a un
> amigo».
>
> **Hoy:** todos los flujos de n8n están sin publicar y todas las tareas programadas desactivadas.
> Tendría que entrar en n8n desde el móvil, publicar uno a uno unos 20 flujos, ejecutar a mano el que
> mueve las fotos de la carpeta del hermano a PDT LISTAR y, después, el que sincroniza la web; entre
> medias, entrar en Claude y lanzar a mano la identificación de PDT LISTAR. Y como las quiere por la
> tarde, no puede esperar a la ejecución programada de la mañana siguiente.
>
> **Con el Centro de mando:** abrir la app, activar el interruptor de los flujos, pulsar el «play» del
> que mueve las fotos, el botón de invocar la identificación y el de sincronización. Tres toques, y el
> hermano tiene las fotos en la web unos cinco minutos después de pedirlas.

Lo que el plan debe demostrar con este caso: cada toque, qué sistema actúa, cuánto tarda (medido o
justificado, no supuesto), qué ve Nieto mientras tanto, qué pasa si falla un paso a mitad, y si
podría ser **un solo toque** (una rutina) en vez de tres.

## Cerveza — funciones imprescindibles

1. **Activar y desactivar todos los flujos de n8n** con un solo interruptor.
2. **Ejecutar en el momento cada flujo de n8n**, uno a uno.
3. **Invocar las tareas programadas de Claude** (o convertirlas en skills, si es mejor; el plan lo
   decide y lo justifica):
   - Identificar fotos de PDT LISTAR (RAMA LOTE).
   - `protocolo-marcas-semanal`.
   - `actualizar-foto-drive` (skill). Necesita más que un botón: recibe una foto y un código de ítem.
4. **Pestaña de notificaciones**: parte troncal del sistema, pestaña propia y limpia, con indicador
   de estado en cada notificación. Al menos tres tipos (el plan puede identificar más):
   1. Ejecuciones de n8n que hoy llegan por Telegram; las más importantes, los **errores**.
   2. Tareas programadas y skills de Claude ejecutadas; sobre todo si **fallan**.
   3. **Próximas ejecuciones**: avisos del tipo «en 8 horas se ejecutará SINCRONIZACIÓN WEB». Esto es
      programación propia del Centro de mando, no lectura de Telegram.

   Las notificaciones suenan **desde la propia app**. Uno de los fines del Centro de mando es poder
   silenciar Telegram y atender solo lo relevante, sin perder nada de lo que hoy llega por allí.
5. **Pestaña de códigos en protocolo de errores**: la lista, siempre al día, de los CODE ITEM del Sheet
   maestro que están pendientes de revisión o pendientes de identificación, con seguimiento y con las
   incorporaciones nuevas según entren.

## Para todos los proyectos

- **Los interruptores de n8n son manuales y persistentes**: se quedan como Nieto los deje. Ninguna
  rutina ni ningún botón los cambia por su cuenta.
- **Solo Nieto** entra en el Centro de mando.
- **Nada gasta API de pago**: solo la cuota de la suscripción.
- A largo plazo, **no depender del portátil**: pasar al servidor todo lo posible.
- El formulario de Transcripciones pasa a ser una **pestaña** del Centro de mando.

## MONEYS — funciones imprescindibles

Recibido el 20/11/2026. Las fases son las del glosario de MONEYS (`GLOSARIO_MONEYS.md` § 2): I
Imputación (Trade Republic y Revolut → Splitwise), II Consolidación de Splitwise, III Exportación al
Sheet MONEYS, IV Report y V `LANZADOR MONEYS` + `ERRORES MONEYS`.

1. **Interruptores de todos los flujos**, como en Cerveza.
2. **Ejecutar cualquier flujo** en el momento.
3. **Notificaciones** de los flujos de n8n que hoy llegan por Telegram, en la misma pestaña troncal.
4. **Guía del ciclo mensual, con bloqueos.** Un proceso que siempre dice **cuál es el siguiente
   paso** del ciclo en curso y que **bloquea** lo que no toca. Ejemplos de Nieto:
   - Si ya se importó un fichero de noviembre, no deja importar otro (fase I).
   - Si noviembre no está consolidado en Splitwise (fase II), no deja exportar al maestro (fase III).

   Las fases exactas y sus reglas **se configuran más adelante**: el plan diseña el mecanismo para
   que se puedan definir y cambiar sin reprogramarlo, y trae un ejemplo con las fases I a III.

   Cómo sabe en qué fase está (respuesta de Nieto): la **deduce** de los datos y Nieto la
   **confirma**, y además **aprende de los avisos**: si acaba de llegar «importado octubre», sabe
   que lo siguiente es consolidar octubre. Los bloqueos viven **en el Centro de mando** primero, y
   se pueden saltar con un **desbloqueo confirmado** que avisa del riesgo y queda en el registro.

   **Revisiones de Nieto.** Los procesos automáticos solo informan al Centro de mando, así que las
   comprobaciones de Nieto también viven ahí. Hasta ahora no formaban parte del proceso. **Por cada
   ejecución de cualquier fase, el Centro de mando le asigna una «Revisión fase X»**, y la fase
   siguiente no se desbloquea hasta que esa revisión está cerrada.

   **Origen de los datos de la fase I.** Revolut llega a Splitwise por su propia integración. Trade
   Republic no la tiene, y por eso existe el workflow de la fase I.

   **Caso real que el plan tiene que acertar** (20/11/2026): estamos en noviembre y octubre sigue
   sin cerrar. Está importado (fase I de Trade Republic; Revolut ya estaba en Splitwise) y consolidado (fase II:
   todos los gastos en «Mismamente Yo Mismo»), y falta la fase III. Lo que debería decir ahora la
   guía es algo como: **«Consolidación pendiente de revisión. Próximo paso: activar la fase III de
   octubre»**.
5. **Cifras propias de MONEYS** en el Centro de mando: algunos de los totales más importantes del
   panel. **Cuáles, se define más adelante**; el plan prepara el sitio y el camino del dato.
6. **Invocar skills que leen Splitwise en tiempo real y contestan en pantalla.** Las skills están
   pendientes de diseño dentro de MONEYS: el plan diseña el canal (pregunta, espera, respuesta en
   pantalla), no las skills. Las respuestas **solo se ven en pantalla**: no se guarda ningún dato
   de Splitwise en el servidor.

## Transcripciones — funciones imprescindibles

Recibido el 20/11/2026.

1. **Avisos y cola.**
   - Un **acceso directo a la cola pendiente** de Notion.
   - Avisos de las transcripciones **terminadas** y de las **fallidas**, en la misma pestaña
     troncal.
2. **El flujo de n8n** de Transcripciones (`Cola Transcripción - Entrada (Webhook a Notion)`), con
   su interruptor y su ejecución, como los de los otros proyectos.
3. **El formulario pasa a ser una pestaña propia.** El Centro de mando se convierte en **la entrada
   habitual para enviar links**: tiene que ser lo más rápido de usar desde el móvil.

## Qué entra de la propuesta D — más adelante

Nieto lo decidirá cuando repase la interfaz. El plan v1 no lo cubre, y su arquitectura debe
permitir añadirlo como fichas nuevas.
