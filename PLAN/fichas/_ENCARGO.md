# Encargo común de las fichas (fase 3)

Lo leen todos los redactores de fichas. Tu encargo particular solo dice qué IDs te tocan.

## Qué lees (y qué no)

1. `C:\Users\aleja\Claude\Projects\CENTRO DE MANDO\PLAN\02_ARQUITECTURA.md` — **aprobada por Nieto el
   20/11/2026**. Las piezas transversales están decididas ahí: tu ficha las **usa por su sección**
   (`§ A6.1`), no las rediseña ni inventa otras.
2. `...\PLAN\01_CATALOGO.md` — tus elementos, su fuente y su origen.
3. `...\PLAN\00_INVENTARIO.md` — la realidad medida. Cita así: `[INV § 5]`.
4. `...\PLAN\PREGUNTAS.md` — las preguntas abiertas. Nieto **no las ha contestado**: donde una
   ficha dependa de una, asume la recomendación, dilo, y enlaza la pregunta.
5. `C:\Users\aleja\Claude\Projects\CENTRO DE MANDO\REQUISITOS_NIETO.md` — lo que manda sobre la
   maqueta.

**No abras** ningún JSON de n8n (`JSON N8N */`, `*.json` de workflows), ni archivos de claves. Si
te falta un dato que no está en el inventario, **no lo busques en los JSON**: escríbelo en la ficha
como «Falta en el inventario: …» y en tu resumen final.

## Reglas

- **No construyes ni cambias nada.** Solo escribes tus fichas en `...\PLAN\fichas\<ID>.md`.
- **Ningún secreto ni identificador sensible**: ni tokens, ni chat IDs, ni IDs de Splitwise, ni
  importes. Los ids de workflow de n8n sí se pueden citar.
- **Mide, no estimes**: lo que exista hoy lleva su cita; lo no comprobado se escribe
  **hipótesis**. Cada «esto funciona así» lleva su **caso de control** (qué se vería si no).
- Las reglas duras del servidor (`02_ARQUITECTURA.md` § A1) mandan. Un secreto: dónde vive (§ A16),
  nunca su valor.
- Si tu ficha necesita una **pieza común que no está en `02`**, no la inventes: escríbela en tu
  resumen final como «Pieza común que falta: …». La añade el planificador.
- Si un elemento de la maqueta no tiene sentido real (ver «Origen ❌» del catálogo), la ficha lo
  dice y propone qué hacer; no lo maquilla.
- **Máximo dos páginas por ficha** (≈110 líneas). Si no cabe, parte el elemento en dos fichas.
- Español claro, frases cortas, sin jerga innecesaria. Nieto lee estas fichas.

## Plantilla fija (no cambies los títulos ni su orden)

```
# <ID> — <nombre del elemento tal como se ve en la interfaz>

**Qué ve y qué hace Nieto.** (una frase, desde su lado de la pantalla)

**Estados que muestra.** (reposo, confirmación, ejecutando, éxito, error… los que apliquen)

**De dónde sale el dato.** (fuente real, con cita al inventario)

**Qué pasa al tocarlo, paso a paso.** (de la pantalla al sistema que actúa y de vuelta)

**Piezas que necesita.** (las transversales por su sección de 02; las propias, descritas)

**Lo que existe hoy y se reutiliza.**

**Lo que hay que construir.** (lista; cada punto con su criterio de hecho verificable)

**Seguridad y riesgo.** (confirmación, permisos, qué secreto usa y dónde vive, qué pasa si falla)

**Cómo se prueba sin tocar producción.**

**Depende de / bloquea a.** (IDs)

**Preguntas abiertas.** (enlazadas a PREGUNTAS.md: `Q-…`)

**Coste.** (tiempo de construcción estimado y gasto recurrente: cuota, API, servidor)
```

Una ficha puede cubrir una **familia** (p. ej. todos los botones de lanzar de n8n) si comparten
recorrido; entonces lleva una tabla con los miembros y sus diferencias.

## Qué devuelves

Solo: la lista de rutas de las fichas que escribiste y un resumen de **diez líneas como máximo** con
lo que encontraste (contradicciones, piezas comunes que faltan, datos que faltan en el inventario).
No pegues el contenido de las fichas.
