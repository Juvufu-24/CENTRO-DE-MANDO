# C-CAB-MON — Cabecera de MONEYS («Tesorería», «Sin conciliar», «Último cierre» y enlace al panel)

Cubre: **C-CAB-MON**. Usa § A12 (salud y dato viejo), § A16, § A17. Regla de MONEYS: su
`ARQUITECTURA.md` § 3 (reparto de cálculos) y **Q-M8**.

**Qué ve y qué hace Nieto.** Arriba de la pestaña MONEYS, una línea de descripción, dos o tres cifras
del panel con la hora de la lectura y un botón «Abrir el panel» (`moneys-juvufu.duckdns.org`).

**Estados que muestra.**

| Estado | Qué se ve |
|---|---|
| Datos reales | Cifras + «leído a las 09:42» |
| **Provisional** (hoy) | Cifras de ejemplo con la etiqueta «Datos de ejemplo», como hace el panel: p. ej. «Tesorería 1.234 € · ejemplo» |
| Dato viejo | Última lectura buena con su hora, en gris (§ A12) |
| Panel caído | «El panel no responde» (sonda `127.0.0.1:8010/salud`, § A12) y el enlace sigue |

**De dónde sale el dato.** Regla: **el Centro no recalcula ninguna cifra; la toma del mismo sitio que el
panel.** El panel lee `GET /api/moneys`, que pide la sesión del panel y hoy responde **503 «contrato
incompleto»** a propósito (`MAPEO_COMPLETO = False`) [INV § MONEYS octubre; MONEYS § 4]. El reparto
de MONEYS § 3: lo contable lo calcula el Sheet; el panel, proyecciones y presentación; el servicio,
nada. Medido en el panel (`panel/v22.html`) y en `servicio/contrato.py`:

| Cifra de la maqueta | Dónde vive hoy | Propuesta sin duplicar |
|---|---|---|
| Tesorería | Clave `tesoro.actual` del contrato: viene del Sheet | Se toma tal cual. Sin cálculo |
| Último cierre | **Solo en `derive()`**: cuenta meses con `libreAsig`/`lpAsig` (MONEYS § 3). Acotado por `NM`, fijo en el panel (MONEYS § 8) | El cierre de meses es contable, y § 3 lo asigna **al Sheet**. Que MONEYS lo saque a una celda del Sheet y a una clave del contrato; `derive()` y el Centro la leen. Trabajo de MONEYS |
| Sin conciliar | **No existe** con ese nombre. Lo más cercano es «Diferencia con el banco» = saldo que teclea Nieto − `tesoro.actual`, con su margen; **solo en el panel** (función `upd()`), con el saldo guardado en el navegador y camino de `/api/supuestos` | Depende de un supuesto tecleado, no de un hecho. Propongo **quitarla de v1**; si Nieto la quiere, MONEYS la devuelve ya calculada en su endpoint, y el Centro no repite la resta |

La cabecera es **configuración**: `config/cabeceras/moneys.yaml` lista las cifras como `{etiqueta,
campo, formato}`. Nieto aún no ha elegido cuáles (REQUISITOS, MONEYS 5): el sitio y el camino quedan
hechos, y elegir es editar ese archivo.

**Qué pasa al tocarlo, paso a paso.**
1. Cada 5 minutos, `centro-tareas` pide las cifras a MONEYS por `127.0.0.1:8010` (sin salir a internet),
   con un acceso de máquina de solo lectura (**Q-M8**, asumo la recomendación (b): un endpoint pequeño
   de MONEYS solo con las cifras elegidas).
2. Si responde bien, guarda las cifras **solo en memoria** con su hora; la pantalla las formatea sin
   operar con ellas.
3. Si responde 503 o no hay acceso: estado *provisional* con las de ejemplo y la etiqueta.
4. «Abrir el panel» abre el panel en el navegador con la sesión del panel (30 días, MONEYS § 5).

**Piezas que necesita.** § A12 (salud del panel y pantalla de dato viejo), § A16 (dónde vive el
acceso). Propia: lector de cabeceras configurable, común a C-CAB-CER y C-CAB-TRA.

**Lo que existe hoy y se reutiliza.** El servicio de MONEYS, su contrato de 24 claves y su sonda
`/salud` (200 el 20/11, § A12); el enlace al panel.

**Lo que hay que construir.**
- En el Centro: el lector y la cabecera. *Hecho:* con el 503 de hoy se ve «Datos de ejemplo»; con una
  respuesta de prueba, las cifras y la hora; con el panel parado, «El panel no responde».
- **En MONEYS (no lo hace el plan, § A17):** el endpoint de Q-M8 y llevar «último cierre» al Sheet y al
  contrato. *Hecho:* el panel y el Centro muestran el mismo último cierre leyendo la misma clave, y
  `derive()` deja de contarlo por su cuenta.
- *Caso de control:* si la Tesorería del Centro y la del panel difieren a la misma hora, alguien está
  calculando: el diseño ha fallado.

**Seguridad y riesgo.** El acceso es de solo lectura y vive donde decida MONEYS; en el Centro, en
`/opt/centro/.env` (§ A16). Las cifras no se guardan en `centro.db`: tras un reinicio, «—» hasta la
siguiente lectura. Se ven detrás del acceso del Centro (§ A2), como en el panel. Riesgo descartado:
leer el Sheet directamente (Q-M8 (c)), porque `derive()` y el panel no están en el Sheet y saldrían
cifras distintas. La cuenta de servicio de MONEYS puede escribir (MONEYS § 7, 18/11): el Centro no la
usa para esto.

**Cómo se prueba sin tocar producción.** Contra un servicio de MONEYS de prueba en local (su
`test_humo.py` ya usa el cliente de test de Flask) o una respuesta fijada; en el servidor, solo
lecturas.

**Depende de / bloquea a.** Depende de Q-M8 (MONEYS), C-ARM-PANT, C-AV-SALUD. No bloquea a nadie.

**Preguntas abiertas.** Q-M8 (acceso a las cifras); qué cifras quiere Nieto (pendiente en REQUISITOS,
MONEYS 5); si «Sin conciliar» se queda.

**Coste.** Centro: 0,5 días. MONEYS: el endpoint y la clave de cierre, a estimar allí. Recurrente: 0 €.
