# C-ARM-PANT — Estados de pantalla: cargando, vacío, error y aviso flotante

**Cubre:** C-ARM-PANT. Es lo que ve Nieto cuando no hay datos, o los hay viejos, o algo falla.

**Qué ve y qué hace Nieto.** Cuando una pantalla no tiene nada que enseñar, o el dato es viejo, la app se
lo dice con claridad y con la hora de la última lectura buena; y cuando toca algo, un aviso flotante
le confirma o le cuenta el fallo.

**Estados que muestra.**

| Estado | Cuándo | Qué se ve |
|---|---|---|
| Cargando | La primera lectura de una vista tarda más de 300 ms | Esqueleto con la forma de la lista (no un círculo girando) |
| Vacío | La lectura llegó y no hay filas | Texto propio de la vista: «Nada vivo ahora mismo» (Procesos), «Sin avisos» (Avisos), «Sin códigos en protocolo» (Protocolo) |
| Vacío por filtro | Hay datos, pero el buscador o la pestaña los ocultan | «Nada coincide…» con botón «Quitar filtros» |
| Dato viejo | La fuente no responde pero hay una lectura guardada | Franja arriba: «Lo de abajo es la última lectura buena (09:42) y puede estar vieja» |
| Fuente caída | Un motor no responde (n8n, web, panel…) | Misma franja, con el nombre del motor; lo demás sigue vivo |
| Sin conexión | El móvil no llega al Centro | «Sin conexión. Se enseña lo guardado a las HH:MM. No se puede lanzar nada» y **botones de lanzar desactivados** |
| Aviso flotante, ok | Una orden se aceptó | Se va solo a los 4 s |
| Aviso flotante, error | Una orden falló o fue rechazada | Se queda hasta que Nieto lo cierra; trae el motivo y, si cabe, el reintento |

**De dónde sale el dato.** Cada respuesta de la API lleva `leido_en` (hora de la lectura buena) y
`fuente_estado` (`fresco` | `viejo` | `sin_respuesta`, § A19.2). Las fija el servidor con las sondas de § A12 (n8n
`/healthz`, web de la colección, panel, conversor, servidor), que corren cada minuto; por eso «viejo»
es una lectura de más de 3 minutos (**propuesta**; la cadencia de 1 min está en § A12). El caso «n8n no
responde» es real en el diseño: el Centro pinta lo último guardado (§ A12). Frescura
medida el 20/11 en las sondas: n8n, colección y panel dieron 200, y el conversor, activo [INV § Servidor].

**Qué pasa al tocarlo, paso a paso.** Estos estados no se tocan; se producen.
1. La vista pide su lectura a la API → muestra *Cargando* si pasa de 300 ms.
2. Llega la respuesta: si trae filas → la lista; si no → *Vacío*; si `fuente_estado` ≠ `fresco` → además la
   franja de *Dato viejo* o *Fuente caída* (`sin_respuesta`), con `leido_en`.
3. Si la petición falla por red, la app mantiene en pantalla lo último que pintó y pasa a *Sin
   conexión*; reintenta con espera creciente (15 s, 30 s, 60 s) y al volver quita la franja.
4. Cada acción devuelve un resultado a la capa de avisos flotantes: aceptado, rechazado, bloqueado
   (con el motivo de la guía, § A11.3) o error.
5. Un aviso flotante **no sustituye** al aviso de la pestaña: lo que importa de verdad (errores,
   sin señal) lo registra § A9; el flotante solo acompaña la acción de ahora.

**Piezas que necesita.**
- Salud de los motores y última lectura: § A12. Entrada de eventos y red de seguridad: § A4.
- Actualizaciones en vivo (SSE y sondeo de 15 s): § A1. Caparazón sin conexión: § A13.
- Bloqueos de la guía en el mensaje de error: § A11.3. Canal de consultas (P15): § A7.4.
- **Propias:** (a) el **contrato de lectura** `{datos, leido_en, fuente_estado}`, común a todas las
  vistas; (b) el componente de franja; (c) la cola de avisos flotantes (máximo 3 a la vez).

**Lo que existe hoy y se reutiliza.** Los cuatro estados están dibujados en la maqueta C (esqueleto,
«Nada vivo ahora mismo», «n8n no responde… última lectura buena», aviso flotante). Son solo diseño:
no hay ninguna fuente de datos detrás; la C usa datos ficticios (catálogo, § 11).

**Lo que hay que construir.**
1. El contrato de lectura en todas las respuestas. *Hecho si:* ninguna vista pinta datos sin `leido_en`.
2. Franja de dato viejo y de fuente caída. *Hecho si:* con n8n parado en el entorno de pruebas, la
   franja nombra a n8n y enseña la hora de la última lectura buena; arrancado, desaparece en menos de 90 s.
3. Estado *Sin conexión* con botones desactivados. *Hecho si:* en modo avión, lanzar no hace nada y el
   motivo se ve; al volver la red, se reactivan solos.
4. Vacíos por vista. *Hecho si:* cada vista tiene su texto y el de «filtro» ofrece quitar filtros.
5. Avisos flotantes con dos duraciones. *Hecho si:* el ok desaparece a los 4 s, el de error no,
   y un tercero apila a los dos primeros sin taparlos.
6. **La caché de la app no guarda respuestas de consultas** (P15). *Hecho si:* tras una consulta a
   Splitwise (C-MON-*), el almacenamiento de la app no contiene ningún importe (se mira en las
   herramientas de Chrome).

**Seguridad y riesgo.** Mostrar un dato viejo **como si fuera actual** es el fallo que esta ficha
evita: por eso `leido_en` es obligatorio y, si falta, se pinta la franja. En *Sin conexión* se desactiva
todo lanzamiento: lanzar «a ciegas» podría duplicar una fase de MONEYS. Los avisos flotantes de
acciones de riesgo no incluyen datos de Splitwise.

**Cómo se prueba sin tocar producción.** En local, un servidor con sondas simuladas que se pueden poner
en `fresco`, `viejo` y `sin_respuesta` por entorno, y un registro vacío y otro lleno. *Casos de control:* con el
servidor local parado, la app instalada enseña «Sin conexión» y no un error en blanco; con todas las
sondas en `fresco`, no debe verse ninguna franja. El simulador de estados existe **solo en el entorno de
pruebas** (la maqueta tenía «ver estado de pantalla»; no pasa a producción).

**Depende de / bloquea a.** Depende de: C-ARM-PIE y § A12 (sondas), C-ARM-PWA (caparazón), la API.
Bloquea a: todas las vistas, porque es su contrato de lectura.

**Preguntas abiertas.** Sin `Q-` propia. Asumo «viejo» a los 3 minutos; es una constante de
configuración. Afecta a [Q-A5](../PREGUNTAS.md) solo en que hoy la sonda de servidor saltaría por el
`python3` colgado.

**Coste.** Construcción: 2 jornadas (estimación). Recurrente: ninguno.
