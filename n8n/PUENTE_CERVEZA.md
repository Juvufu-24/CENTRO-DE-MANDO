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
`alwaysOutputData`; «Resultado · Cerveza» convierte `{error}` en «fallido» y `{}` en «sin_pendientes»
(9B, 9D y RAMA LOTE) o «completado» (los demás). Que n8n entregue `{}` en una ejecución de verdad vacía
es **hipótesis** hasta la primera (en las pruebas se fijó a mano).

**Q-C1 hecho.** RAMA LOTE, 9D y 9B tienen «MANDO - Recibir ejecución» (`executeWorkflowTrigger`,
passthrough) conectado a su primer nodo, como 4, 5, 6 y 8. Copias previas en
`n8n/copias/2026-12-09/` (fuera de git). 9D y 9B estaban publicados y se han vuelto a publicar con la
entrada (9D `e803343e…`, 9B `b9bb49f3…`); RAMA LOTE sigue **sin publicar**, como lo dejó Nieto (P10).

**Apagados (M-43).** Un flujo publicado no puede llamar a uno sin publicar. 3, 4 y RAMA LOTE están
sin publicar a propósito: el Centro no los lanza mientras su interruptor esté apagado (respuesta 409,
«está apagado en n8n»), y si su lectura está vieja, el puente devuelve «fallido» con el motivo.

**Pruebas (modo prueba, destino fijado):** 3639 (importar A.NIETO → `a_nieto` a 3), 3640 (colección
fuera de lista → 400), 3641 (sql), 3643 (error del destino → «fallido»), 3644 (sin resultado →
«completado»), 3645 (9B «parcial» tal cual). 

**Sin probar de verdad:** ninguna ejecución real de Cerveza desde el Centro; la primera la lanza Nieto.

## 9B y 9D dicen qué han hecho (09/12/2026)

Los dos terminan en «MANDO - Resultado», un Code que solo cuenta y devuelve `{estado, procesados, resumen}`.
En 9B cuelga de «LEER SOLICITUDES SIN RESOLVER» y tiene que quedar **por debajo** de «ORDENAR Y
SELECCIONAR»: n8n ejecuta las ramas de arriba abajo, así que corre la última y ve también las retenidas.

**Fallo corregido en 9B (M-44).** «REGISTRAR ERROR», «COMPROBAR COINCIDENCIA ÚNICA», «LEER PIEZA
ACTUALIZADA» y «VERIFICAR CAMBIOS APLICADOS» buscaban su solicitud con `$runIndex`. En cuanto una fallaba,
el error se apuntaba en otra y las siguientes podían fallar en cadena. Ahora leen la vuelta actual.

**Solicitudes atascadas en 9B** (leídas en la ejecución 3612; no se han tocado): CP-01321, CP-00138 y
CP-01148 en «error» y CP-00567 en «procesando», desde octubre. Retienen cualquier solicitud posterior de
esas piezas. Decide Nieto.

Pruebas con todo lo externo fijado: 9B 3649 (mala primero, buena después, una retenida) y 3650 (solo
retenidas); 9D 3647; puente 3651. Publicadas: 9B `0108848b…`, 9D `4a352f58…`, puente `9221c2b8…`. Anteriores: 9B
`b9bb49f3…`, 9D `e803343e…` (historial de n8n); las copias JSON son las del mismo día, previas a la entrada.
