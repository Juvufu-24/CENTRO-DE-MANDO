# C-CER-PROT — Códigos en protocolo de errores (Cerveza)

> **Construida el 10/12/2026.** Lo que cambia respecto a esta ficha está en `02` § A26, que manda.

**Cubre:** C-CER-PROT.

**Qué ve y qué hace Nieto.** Una lista siempre al día de las piezas de la colección que están
pendientes de revisar o de identificar, con lo nuevo marcado y el seguimiento de cada código; toca
una para ver su historia y abrir su fila en el Sheet.

**Estados que muestra.**

| Elemento | Estados |
|---|---|
| Grupo | **Pendiente de identificación** (`pdt_identificación`) · **Pendiente de revisión** (`pendiente_revision`) · **Fuera de vocabulario** (`pdt_revisión`) |
| Código | `nuevo` (entró desde la última vez que miraste) · en seguimiento (con «lleva N días») · `salió` (ya no está en protocolo; con su estado nuevo) |
| Pantalla | Cargando · lista · vacía («Ningún código en protocolo») · **lectura vieja** («No puedo leer el Sheet: esto es de las 09:42») |

Encabezado: «34 códigos · 3 nuevos · última lectura 09:42» y un botón «Actualizar ahora».

**De dónde sale el dato.** Hoja `CERVEZAS` del Sheet maestro, columna `ESTADO` (Q), 2.357 filas de
datos el 20/11/2026 [INV § Sheet maestro]. Hoy hay **≈25 `pdt_identificación`, ≈8 `pendiente_revision`
y 1 `pdt_revisión`** (recuento a ojo; el exacto lo dará la pestaña). Quién escribe cada estado, [INV,
comprobación 7]: `pdt_identificación` lo pone 1 RAMA LOTE si hay marca de revisión; `pendiente_revision`
lo ponen 2 (timeout del formulario), 4 (falla el enriquecimiento), 5 (falla la subida) y 9A/9B. **Nadie
filtra por esos dos valores**: ningún flujo los saca solos de ahí; por eso se quedan.
**Falta en el inventario:** los nombres de las demás columnas del Sheet (solo constan `CODE ITEM`,
`ESTADO`, `IMAGEN URL`, `ESTADO STOCK` y `MARCA`). Asumo `CODE ITEM`, `ESTADO`, `IMAGEN URL` y `MARCA`
para pintar cada fila (**hipótesis**).

**Qué pasa al tocarlo, paso a paso.**
1. `centro-tareas` lee el Sheet cada **10 minutos** (propuesta: los flujos de n8n escriben en
   ventanas de horas) con la cuenta de servicio **solo lectora** de [Q-M7](../PREGUNTAS.md), pidiendo
   únicamente las columnas necesarias, no la hoja entera (§ A16).
2. Se queda con las filas cuyo `ESTADO` está en el vocabulario de protocolo (un archivo
   `config/protocolo.yaml`: los dos valores y el alias `pdt_revisión` con la etiqueta «fuera de
   vocabulario»). **`pdt_regeneración` no entra:** lo escribe 9D y lo recogen 5 y 6 en su ciclo normal;
   no es un error y hoy hay 0 filas [INV, Sheet maestro].
3. Compara con la lectura anterior (tabla `proto_codigos`): un código nuevo en protocolo → `nuevo`;
   uno que cambia de grupo → se anota; uno que desaparece → `salió`, con el estado al que pasó.
4. **Primera lectura:** todo lo que ya estaba entra como «desde antes del Centro», **no** como nuevo
   (si no, Nieto vería 34 «nuevos» el primer día). Mismo criterio que [Q-M9](../PREGUNTAS.md).
5. Nieto abre la pestaña: lo `nuevo` va arriba con marca hasta que la abre; al salir, se guarda
   `visto_hasta`. En el móvil se ve una tarjeta por código.
6. Al tocar un código: foto (`IMAGEN URL`), grupo, desde cuándo, historial de estados vistos, «posibles
   causas» (texto fijo por estado, de la comprobación 7 del inventario) y **Abrir en el Sheet**.
   El Centro **no escribe en el Sheet**: el cambio de estado lo hace Nieto allí o un flujo.
7. Aviso (C-AV-PEST): cada lectura con códigos nuevos crea **un** aviso agrupado «3 códigos nuevos en
   protocolo» de gravedad info, que **no suena** (§ A9, tipo «Código nuevo en protocolo»).

**Piezas que necesita.** Registro de procesos § A3 (lectura del Sheet como proceso del Centro con su
`margen_min`); lectura de Sheets con credenciales § A16 ([Q-M7](../PREGUNTAS.md)); avisos § A9;
estados de pantalla C-ARM-PANT; pestañas y vistas C-ARM-VISTAS («Protocolo»). **Propias:** tablas
`proto_codigos` (`code_item`, `grupo`, `entro_en`, `visto_primera_vez`, `salio_en`, `estado_salida`,
`veces_reentra`) y `proto_lecturas`; `config/protocolo.yaml`.

**Lo que existe hoy y se reutiliza.** La columna `ESTADO` y su vocabulario (la comprobación 7 del
inventario); el conector de Sheets (lectura puntual del 20/11). El **mismo dato** alimenta la cifra
«Por revisar» de C-CAB-CER: una sola lectura para las dos. **No existe:** la lectura periódica, el
seguimiento, la pestaña.

**Lo que hay que construir.**
1. Lectura periódica de solo columnas necesarias. *Hecho si:* con el Sheet intacto devuelve ≈34
   códigos en tres grupos. **Caso de control:** si salen filas de `pdt_regeneración` o más de unos
   cientos, el filtro está mal.
2. Alias de `pdt_revisión`. *Hecho si:* la fila aparece en «Fuera de vocabulario»; y cualquier valor de
   `ESTADO` que no figure en la lista conocida (se añade `borrador`, `completo`, `pdt_publicar`,
   `publicado`, `pdt_regeneración`, `provisional`, `exportado`) sale en un pie «estados desconocidos»,
   para que una errata nueva no pase en silencio.
3. Seguimiento por código (cuándo entró, cuánto lleva, si salió y a qué estado, si reentra). *Hecho
   si:* cambiando a mano en una copia de prueba un código de `pendiente_revision` a `completo`, a la
   siguiente lectura sale como `salió` con «completo».
4. Marca de nuevos y número en la pestaña. *Hecho si:* añadir un código nuevo a la copia de prueba lo
   enseña como `nuevo` y sube el número; abrir la pestaña lo baja.
5. Pantalla y estados (lista, vacía, lectura vieja, error de lectura con aviso de salud tras 2 fallos seguidos, § A20.9).
   *Hecho si:* revocando el permiso de la cuenta en la copia de prueba sale «lectura vieja» con la
   hora, no una lista vacía.
6. Botones de enlace (Sheet y foto). *Hecho si:* abren la fila correcta en el Sheet desde el móvil.

**Seguridad y riesgo.** Cuenta de servicio de solo lectura, en `/opt/centro/credenciales/`, `chmod
600` (§ A16); nada de claves en el repo. El Sheet de Cerveza no contiene datos de MONEYS ni de
Splitwise. Riesgo: **perder el hecho de un código que entra y sale entre dos lecturas** (menos de 10
min): se acepta; el protocolo es de horas o días. Si falla la lectura, la pestaña muestra lo último
bueno con su hora, nunca vacía.

**Cómo se prueba sin tocar producción.** Una **copia del Sheet** (hoja `CERVEZAS` recortada a 50
filas) con códigos en cada estado, más `pdt_revisión`, `pdt_regeneración` y una errata inventada, y una
cuenta de servicio de lectura sobre la copia. Nada se lee en vivo hasta que la copia pase. Después, una
lectura del real, solo con la cuenta lectora.

**Depende de / bloquea a.** Depende de: C-ARM-VISTAS, C-ARM-PANT, C-AV-PEST (aviso agrupado),
[Q-M7](../PREGUNTAS.md). Bloquea a: C-CAB-CER («Por revisar») en su lectura compartida.

**Preguntas abiertas.** [Q-C3](../PREGUNTAS.md) (`pdt_revisión`: asumo «fuera de vocabulario»).
[Q-M7](../PREGUNTAS.md) (cuenta lectora nueva: asumo sí). [Q-C5](../PREGUNTAS.md) (revisiones de
Cerveza: no en v1; el seguimiento de esta pestaña las sustituye).

**Coste.** Construcción: 3 jornadas (estimación). Recurrente: ninguno; una lectura de columnas cada 10
min queda muy por debajo de los límites de la API de Sheets (**hipótesis**: se comprueba en la
construcción).
