# Entrada del Centro en el Lanzador MONEYS v2 (09/12/2026)

Cambio hecho desde el Centro de mando (MONEYS en pausa, CLAUDE.md 02/12/2026), con copia previa en
`n8n/copias/2026-12-09/` (fuera de git). Flujo `0. LANZADOR MONEYS v2` (`6t8kjfoPJ44p9Fmh`).
El código de origen de MONEYS (`MONEYS CODE\n8n\lanzador-v2\lanzador.sdk.js`) queda **por detrás** de
este cambio hasta que MONEYS vuelva a tener sesiones propias.

## Qué se añadió (19 operaciones, todas aditivas salvo dos)

| Nodo | Qué hace |
|---|---|
| `Orden del Centro` (Execute Workflow Trigger, passthrough) | Entrada para `CM · PUENTE`: `{orden: "csv" \| "actualiza", nombre, archivo (base64), mes, anio}` |
| `Adaptar orden del Centro` | Convierte la orden en lo que mandaría Telegram (`message.document` o `message.text = "/actualiza M A"`) y la pasa a `Parsear_Orden`: mismas comprobaciones (mes cerrado, futuro, `.csv`). Se salta `ACCESO`: el acceso lo han comprobado el Centro y el puente |
| `¿CSV del Centro?` | Entre `Tipo de orden` (salida csv) y `Bajar CSV`: si la orden vino del Centro, el archivo ya está en la orden |
| `Recuperar CSV del Centro` → `CSV del Centro a archivo` | base64 → binario `data` (`text/csv`) → `CSV a Drive (TRADE REPUBLIC)` |
| `Resultado para el Centro` | Tras `Aviso final`, `Aviso fallo`, `Contestar bloqueo` y `Contestar`: devuelve `{estado, procesados, resumen}`; un rechazo sale como `estado: "rechazado"` |

Los dos cambios que no son añadidos:
- `Tipo de orden` (salida csv) ya no va directa a `Bajar CSV`, sino a `¿CSV del Centro?` (rama falsa → `Bajar CSV`).
- `CSV a Drive` toma el nombre de `Parsear_Orden.nombreCsv` en vez de `Telegram Trigger…file_name` (es el mismo valor por Telegram).

## Pruebas en modo prueba (datos fijados, el borrador; nada llega a Telegram, Drive ni Splitwise)

| Ejecución | Caso | Resultado |
|---|---|---|
| 3627 | Centro, `actualiza` noviembre 2026 (cerrado, § A25.6) | `rechazado`: «noviembre 2026 está cerrado y no se toca… No he lanzado nada.» Ni registro ni fase |
| 3628 | Centro, `csv` de 33 B, con «orden en marcha» forzada | Rama del Centro, binario `text/csv` correcto, `rechazado` con el motivo del bloqueo |
| 3629 | Telegram, documento `.csv` | Rama de siempre (`Bajar CSV`): el camino de Telegram no cambia |

**Estado:** borrador guardado, **sin publicar** (Telegram sigue con la versión anterior, `a6358f89…`).

## Hallazgo: el CSV sí pisa el disco del servidor, dentro de n8n

`CSV del Centro a archivo` guarda el binario en el almacén de n8n (`filesystem-v2:…/binary_data/…`), en el
disco del servidor, igual que hace hoy el camino de Telegram con `Bajar CSV`. La regla de C-LAN-MON
(«el CSV no toca el disco») se puede cumplir en la app del Centro, pero no dentro de n8n mientras su
almacén binario sea `filesystem`. Lo decide Nieto (pregunta abierta).

## El puente: acción `moneys.csv` (09/12/2026)

`CM · PUENTE` (`WjcdejeAAMb1pGrT`); la versión anterior, `ece6017b…`, sigue en su historial de n8n.

| Nodo | Qué hace |
|---|---|
| `Huella del archivo` (Crypto, SHA256) | Entre el webhook y `Validar orden`: sha256 del `archivo` (base64) que trae la orden |
| `Validar orden` | Catálogo con `moneys.csv` → `moneys.fase1`. Exige `parametros = {archivo: {nombre .csv, sha256, tamano ≤ 2 MB}}` y que el sha256 del contenido sea el que firmó el Centro. Una acción sin archivo que traiga uno se rechaza |
| `Según la acción` | Segunda salida, `moneys.csv` |
| `Entradas · CSV` → `Ejecutar Lanzador MONEYS v2` | `{orden: "csv", nombre, archivo}` a la entrada «Orden del Centro»; error → `Evento de fallo` |
| `Evento final` | `rechazado` del Lanzador → `fallido` con «Rechazado: <motivo>» |

El Centro verifica por la URL solo `{nombre, sha256, tamano}`: el contenido no viaja por la URL ni se
guarda en la base del Centro (`app/tests/test_lanzar.py`, `test_csv_llega_al_puente_fuera_de_parametros_y_no_se_guarda`).

| Ejecución | Caso | Resultado |
|---|---|---|
| 3630 | CSV correcto, Lanzador fijado a «rechazado» | Pasa la verificación; evento `fallido` «Rechazado: …» |
| 3631 | Contenido cambiado (sha256 distinto) | 400 «el archivo no es el que firmó el Centro»; nada se ejecuta |
| 3632 | `centro.prueba` | Igual que antes (`completado`, sub-ejecución 3633 de CM · PRUEBA-SUB) |

**Estado:** borrador, **sin publicar**, igual que el Lanzador.

## El Centro

- Parámetro de tipo `archivo` (`registro.py`, `lanzar.py`): `.csv`, hasta 2 MB; solo sus datos van a
  `parametros`, a la huella y al registro; el contenido, solo en memoria durante la petición, al puente.
- La ruta de lanzar admite 4 MB (Flask y nginx); el resto sigue en 16 KB / 64 KB.
  `despliegue/poner_limite_csv.sh` lo pone en el bloque vivo de nginx (con copia y vuelta atrás).
- `moneys.fase1` tiene `accion_puente: moneys.csv`; en Mandos sale con ▶ y un formulario para elegir el CSV.
- «Actualizar el mes» **aún no**: Q-M13 pide su «Revisión actualizar · mes» (P16), que no está hecha.

## Publicado (09/12/2026, con el OK de Nieto)

- Lanzador MONEYS v2: versión activa `445251e2…` (antes `a6358f89…`).
- CM · PUENTE: versión activa `b67edfb6…` (antes `ece6017b…`).
- Centro desplegado; límite de nginx medido desde fuera: 1,5 MB a `/api/procesos/x/lanzar` → 401 (llega al
  Centro, sin sesión); 200 KB a `/api/acceso/contrasena` → 413 (el resto sigue en 64 KB).
- Pendiente: la prueba real con un CSV solo de meses cerrados.

## Actualizar el mes (09/12/2026, autonomía total en n8n)

Puente (borrador; la versión publicada sigue siendo `b67edfb6…`):
- `Validar orden`: acción `moneys.actualiza` → `moneys.actualizar`, con `enteros: {mes: [1, 12], anio: [2024, 2030]}`.
- `Según la acción`: tercera salida → `Entradas · actualiza` (`{orden: "actualiza", mes, anio}`) → el mismo
  `Ejecutar Lanzador MONEYS v2`. El Lanzador vuelve a comprobar el mes (cerrado, futuro) en `Parsear_Orden`.
- `Evento final`: `rechazado` pasa **tal cual** (antes se convertía en `fallido`), con «Rechazado: <motivo>».
  El Centro lo entiende desde el commit `7ee236c`: **hay que desplegar el Centro antes de publicar el puente**.

| Ejecución | Caso | Resultado |
|---|---|---|
| 3634 | Actualizar noviembre 2026, Lanzador fijado a «rechazado» | `{orden: actualiza, mes: 11, anio: 2026}` al Lanzador; evento `rechazado` con su motivo |
| 3635 | Mes 13 | 400 «parámetro fuera de rango: mes»; nada se ejecuta |
| 3636 | `centro.prueba` con `falla: si` | Igual que antes: `fallido` |

Centro (`7ee236c`): `moneys.actualizar` con `accion_puente: moneys.actualiza`; `revisiones.py` abre la
«Revisión actualizar · mes» al terminar (no con un rechazo), bloquea otro ACTUALIZAR y la fase I hasta
cerrarla, y se cierra «buena» o «rechazada» con nota desde Avisos.

## Consolidar y Exportar sueltos (11/12/2026)

Copias previas en `n8n/copias/2026-12-11/`. Cuatro nodos cambiados, ninguno añadido:

| Flujo | Nodo | Qué cambia |
|---|---|---|
| Lanzador v2 | `Adaptar orden del Centro` | Acepta también `consolida` y `exporta`: `/consolida M A` y `/exporta M A` para `Parsear_Orden` |
| `CM · PUENTE` | `Validar orden` | Acciones `moneys.consolida` → `moneys.fase2` y `moneys.exporta` → `moneys.fase3`, con mes y año |
| `CM · PUENTE` | `Según la acción` | La salida de `moneys.actualiza` recoge las tres órdenes con mes |
| `CM · PUENTE` | `Entradas · actualiza` | La orden sale del nombre de la acción |

| Ejecución de prueba | Caso (todo lo de fuera, fijado) | Resultado |
|---|---|---|
| 3782 | Lanzador, consolidar noviembre (cerrado) | `rechazado`: «noviembre 2026 está cerrado y no se toca» |
| 3783, 3784 | Lanzador, consolidar y exportar diciembre, con otra orden en marcha (fijada) | Fase II y fase III bien elegidas; `rechazado` por la orden en marcha |
| 3785, 3786 | Puente, `consolida` y `exporta` | La orden correcta al Lanzador; evento de `moneys.fase2` y de `moneys.fase3` |
| 3787, 3789 | Control: `actualiza` y `cerveza.sql` | Igual que antes |
| 3788 | Mes 13 | 400 «parámetro fuera de rango: mes» |

**Publicado:** Lanzador `4526f202…` (antes `3661f16a…`), puente `dd943aa5…` (antes `9221c2b8…`). Ninguna fase ha
corrido de verdad: la primera orden real de Consolidar o Exportar la dará Nieto.
