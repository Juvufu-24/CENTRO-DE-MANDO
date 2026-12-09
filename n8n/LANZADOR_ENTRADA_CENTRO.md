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
