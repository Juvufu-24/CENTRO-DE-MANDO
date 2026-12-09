# El puente y Cerveza (09/12/2026)

`CM · PUENTE` (`WjcdejeAAMb1pGrT`) lanza Cerveza con una sola rama: «Según la acción» manda todo
`cerveza.*` a «Entradas · Cerveza», que tiene la lista cerrada de destinos (el id no llega de fuera) y
construye la misma entrada que `11.` por Telegram, con `origen: 'mando'`.

| Acción | Proceso del Centro | Flujo | Entrada |
|---|---|---|---|
| `cerveza.sync` | `cerveza.fotos-web` | 5. FOTOS WEB (llama al 6) | `{origen}` |
| `cerveza.enriquecer` | `cerveza.barrido` | 4. BARRIDO | `{origen}` |
| `cerveza.importar` | `cerveza.importador` | 3. IMPORTADOR | `{origen, coleccion}`: EDU→`edu`, NACHO TALONA→`nacho_talona`, JORGE→`jorge`, A.NIETO→`a_nieto` |
| `cerveza.marcas` | `cerveza.marcas` | 8. MARCAS | `{origen}` |
| `cerveza.sql` | `cerveza.sql` | 6. SQL | `{origen}` (con `mando` no avisa por Telegram) |
| `cerveza.lote` | `cerveza.rama-lote` | 1. RAMA LOTE | `{origen}` |
| `cerveza.aplicar-foto` | `cerveza.aplicar-foto` | 9D | `{origen}` |
| `cerveza.solicitudes` | `cerveza.solicitar-formulario` | 9B | `{origen}` |

**Un solo final.** «Ejecutar destino · Cerveza» sigue con la salida normal ante un error y con
`alwaysOutputData`; «Resultado · Cerveza» convierte `{error}` en «fallido» y `{}` (el flujo no devolvió
nada: 9D o 9B sin solicitudes, RAMA LOTE sin fotos) en «completado» con ese resumen. Que n8n entregue
`{}` en una ejecución de verdad vacía es **hipótesis** hasta la primera (en las pruebas se fijó a mano).

**Q-C1 hecho.** RAMA LOTE, 9D y 9B tienen «MANDO - Recibir ejecución» (`executeWorkflowTrigger`,
passthrough) conectado a su primer nodo, como 4, 5, 6 y 8. Copias previas en
`n8n/copias/2026-12-09/` (fuera de git). 9D y 9B estaban publicados y se han vuelto a publicar con la
entrada (9D `e803343e…`, 9B `b9bb49f3…`); RAMA LOTE sigue **sin publicar**, como lo dejó Nieto (P10).

**Apagados (M-43).** Un flujo publicado no puede llamar a uno sin publicar. 3, 4 y RAMA LOTE están
sin publicar a propósito: el Centro no los lanza mientras su interruptor esté apagado (respuesta 409,
«está apagado en n8n»), y si su lectura está vieja, el puente devuelve «fallido» con el motivo.

**Pruebas (modo prueba, destino fijado):** 3639 (importar A.NIETO → `a_nieto` a 3), 3640 (colección
fuera de lista → 400), 3641 (sql), 3643 (error del destino → «fallido»), 3644 (sin resultado →
«completado»), 3645 (9B «parcial» tal cual). Versión publicada del puente: `a5a8fa81…`.

**Sin probar de verdad:** ninguna ejecución real de Cerveza desde el Centro; la primera la lanza Nieto.
