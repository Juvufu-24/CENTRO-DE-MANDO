# Resumen — Plan del Centro de mando (v1, 20/11/2026)

**Qué es.** Una app web propia en el servidor Oracle, instalable en el Android de Nieto, que vigila y
lanza los procesos de MONEYS, Cerveza y Transcripciones (n8n y Claude), avisa con push de lo que
importa, y deja silenciar Telegram sin perder nada. Interfaz de partida: la maqueta C.

## Qué hay que construir

| Pieza | Qué hace | § de `02` |
|---|---|---|
| App `centro` en Oracle | Flask, su dominio, su puerto (8020), sus servicios y su bloque de nginx; un usuario sin privilegios | A1, A20.1 |
| Acceso | Huella (llave de acceso) + contraseña de respaldo; la huella otra vez en todo lo que escribe o gasta | A2, A20.6, A20.7 |
| Registro de procesos | Archivos de configuración: añadir un proceso o un proyecto es escribir uno | A3 |
| Eventos y vigilante | Lo que avisa n8n entra también al Centro; «Sin señal» cuando algo no corre | A4, A5, A20.5 |
| Puente y vigía en n8n | `CM · PUENTE` lanza los mismos flujos que Telegram; `CM · VIGÍA` vigila al Centro | A6.1, A19.6, A20.4 |
| Interruptores | Uno por flujo y uno de «todos», sobre la API de n8n, guardada aparte | A6.2, A6.3, A20.2 |
| Claude | Rutinas en la nube para lo que solo usa conectores; cola que recoge el portátil para el resto; canal de consultas sin guardar nada | A7, A19.9 |
| Rutinas | Cadenas de pasos: «Publicar las fotos de una colección» en un toque | A8, A19.11 |
| Avisos | Pestaña troncal con estado, reglas de lo que suena, push en Android | A9, A10 |
| Guía de MONEYS | Fases como configuración, bloqueos, desbloqueo confirmado y revisiones de Nieto | A11, A19.7 |
| Transcripciones | Pestaña de envío y «Compartir» de Android; avisos vigilando la cola de Notion | A14 |

39 fichas en `fichas/` cubren los 69 elementos del catálogo.

## En qué orden

**Desde el 10/12/2026 manda el «Orden vigente» de `03_HOJA_DE_RUTA.md`:** hasta la nueva interfaz → nueva
interfaz en producción → al final. Lo de abajo es el orden original.

H0 (comprobaciones en n8n, la red y las rutinas, y cerrar el 5678) → 1 cimientos: ver sin tocar →
2 avisos que suenan → 3 mandos de n8n · 4 Transcripciones · 5 protocolo de Cerveza → 6 Claude →
**7 «la playa»** (aceptación) → 8 guía de MONEYS → línea L: independencia del portátil. Detalle y
criterios de hecho en `03_HOJA_DE_RUTA.md`.

## Cuánto cuesta

**≈ 80–90 jornadas** de construcción (estimación de las fichas, sin medir), más los cambios de
Cerveza y MONEYS de § A17. **Gasto recurrente nuevo: 0 €**: el mismo servidor, Web Push gratuito y
Claude a cargo de la suscripción (P2). La API de pago de Anthropic que ya usaban los flujos sigue
igual (Q-C6).

## Lo que este plan cambia de lo que se creía

- **«La playa» en cinco minutos no; «esta tarde», sí, y en un toque** (más la huella), si Cerveza da
  una entrada invocable a RAMA LOTE (Q-C1). Estimación: 40–90 minutos, que se medirán en H0 y H2.
- n8n es la **2.30.8: «publicar», no «activar»**, y publicar sube el borrador guardado.
- El puerto 3000 es el **conversor a PDF**; el 5678 sigue **abierto**, y cerrarlo exige una regla en
  `DOCKER-USER`, no borrar la de `INPUT`.
- Un **`python3` colgado** lleva 37 días ocupando una CPU y 3,9 GB.
- **Octubre** de MONEYS: la guía dice «consolidación pendiente de revisión; próximo paso: fase III»,
  y avisa de un **posible duplicado** de Trade Republic (≈35 parejas) que convendría mirar antes de
  la fase III.
- `actualizar-foto-drive` no sirve desde el móvil: se usa 9C + 9D, que ya existen.

## Lo que falta

**De Nieto** (`PREGUNTAS.md`, 40 preguntas; las seis primeras son las que pesan): dominio (Q-A1),
entradas invocables de Cerveza (Q-C1), regla de arranque de la guía (Q-M9), duplicado de octubre
(Q-M3), el `python3` (Q-A5) y el 5678 (Q-A7). Además, crear lo que solo él puede crear: la clave de
n8n, las rutinas de Claude, la integración de Notion y la cuenta de servicio lectora.

**De medir al construir** (H0–H2): si n8n ejecuta sub-flujos sin publicar, qué da su API, las
duraciones reales, la red, y qué permiten las rutinas de Claude.

**Fuera de v1:** los elementos de la maqueta D, la fase IV de MONEYS (sin JSON), el medidor de cuota
(no hay forma real de leerla) y las skills de Splitwise (solo su contrato).
