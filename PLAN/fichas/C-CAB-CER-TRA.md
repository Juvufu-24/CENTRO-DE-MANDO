# C-CAB-CER · C-CAB-TRA — Cabeceras de Cerveza («Piezas», «Por revisar», «Último lote») y de Transcripciones («En cola», «Esta semana», «Minutos»)

Cubre: **C-CAB-CER**, **C-CAB-TRA**. Usa § A12, § A14, § A6.4, § A4, § A16. Mismo lector de cabeceras
configurable que C-CAB-MON (`config/cabeceras/<proyecto>.yaml`).

**Qué ve y qué hace Nieto.** Arriba de la pestaña de cada proyecto, tres cifras con la hora de la
lectura y un enlace: a la web de la colección en Cerveza y a la cola de Notion en Transcripciones.

**Estados que muestra.** *Con datos* («leído a las 09:42») · *Dato viejo* (gris, con su hora, § A12) ·
*Fuente caída* («La web no responde», sonda `127.0.0.1:8000/salud`; «Notion no responde») · *Sin dato*
(«—», p. ej. antes de la primera lectura).

**De dónde sale el dato.** Misma regla que en MONEYS: **el Centro no cuenta por su cuenta lo que otra
pieza ya cuenta**; reutiliza la lectura que ya hace.

| Cifra | Fuente | Estado |
|---|---|---|
| Cerveza · Piezas | Lo que enseña la web: `GET /api/stats` de la colección, por `127.0.0.1:8000`. **Hipótesis** (§ A20.13): sale de la ARQUITECTURA de Cerveza § 10 y no se ha llamado; se comprueba en H0. Si no existe: filas de la hoja `CERVEZAS` (2.357 el 20/11) [INV § Sheet maestro], con la cuenta lectora (**Q-M7**) | 🔧 hipótesis |
| Cerveza · Por revisar | **El mismo recuento que la pestaña de protocolo** (C-CER-PROT): `pendiente_revision` + `pdt_identificación` + `pdt_revisión` (≈8 + ≈25 + 1 a ojo, el 20/11) [INV § Sheet maestro]. Se toma de esa lectura, no se cuenta otra vez | 🔧 |
| Cerveza · Último lote | Fecha y hora de la última ejecución buena de RAMA LOTE, por la lectura de ejecuciones (§ A6.4). RAMA LOTE no avisa a `10.` ni tiene errorWF [INV § 1]: **solo fecha, sin cuántas piezas** | 🔧 parcial |
| Transcripciones · En cola | Filas en `Pendiente` de la vigilancia de la cola (§ A14), la misma lectura que C-TRA-COLA | 🔧 |
| Transcripciones · Esta semana | Paso a `Hecho` visto por la vigilancia desde el lunes, contado sobre los eventos del Centro (§ A4). La primera semana sale incompleta: lo dice («desde el jueves») | 🔧 |
| Transcripciones · Minutos | **No existe en la cola**: ninguna columna guarda la duración [INV § TRANS]; `worker.py` la conoce al transcribir, pero no la escribe | ❌ |

**Qué hacer con «Minutos» (Q-T5).** Opciones: (a) **quitarla** y poner en su sitio «Fallidas esta semana»
(`Fallido` + `Rechazado`, misma lectura, cero trabajo nuevo); (b) que `worker.py` escriba la duración en
una columna nueva de la cola (cambio del proyecto Transcripciones, con su copia) y el Centro la sume.
**Recomiendo (a)** en v1: (b) depende del portátil y solo vale para lo que pase por Whisper. Si Nieto
la quiere, (b) se añade como una línea en la configuración de la cabecera.

**«Último lote» con recuento.** Solo si Cerveza hace que RAMA LOTE avise a `10.` al terminar, con
`procesados`: ese cambio ya está en § A17.

**Qué pasa al tocarlo, paso a paso.**
1. `centro-tareas` lee cada fuente con su ritmo: la cola de Notion cada 5 min (§ A14), el Sheet con la
   lectura de C-CER-PROT, la web y las ejecuciones cada minuto (§ A12, § A6.4).
2. La cabecera junta los valores ya leídos y los formatea; no opera con ellos.
3. El enlace abre la web de la colección o la vista de `Pendiente` de Notion (su URL, **Q-T2**).

**Piezas que necesita.** § A14 (vigilancia de la cola), § A6.4 (ejecuciones), § A12 (salud y dato viejo),
§ A4 (eventos para «esta semana»). Propia: el lector de cabeceras de C-CAB-MON.

**Lo que existe hoy y se reutiliza.** La web y su sonda `/salud` (200 el 20/11); la cola de Notion y
sus estados [INV § TRANS]; la columna `ESTADO` (Q) del Sheet maestro.

**Lo que hay que construir.**
- Las dos configuraciones de cabecera. *Hecho:* cambiar «Minutos» por «Fallidas esta semana» es editar
  un archivo, sin código.
- Comprobar `/api/stats` en lectura. *Hecho:* respuesta y campos anotados en el inventario; si no
  existe, la cifra sale del Sheet y la ficha se corrige.
- *Caso de control:* «Por revisar» de la cabecera y el total de la pestaña de protocolo son siempre el
  mismo número. Si difieren, alguien cuenta dos veces.

**Seguridad y riesgo.** Solo lecturas. Notion con la integración de solo lectura limitada a la «Cola de
tareas» (**Q-T2**), en `/opt/centro/.env`; el Sheet con la cuenta lectora en `/opt/centro/credenciales/`
(§ A16). Si una fuente falla, la cifra queda gris con su hora, nunca a cero.

**Cómo se prueba sin tocar producción.** Respuestas fijadas de Notion, del Sheet y de la web en tests;
en el servidor, solo lecturas reales.

**Depende de / bloquea a.** Depende de C-CER-PROT, C-TRA-COLA, C-TRA-AVISOS, C-ARM-PANT, C-AV-SALUD.
No bloquea a nadie.

**Preguntas abiertas.** Q-T2 (integración y vista de Notion), Q-M7 (lectura del Sheet), Q-C3 (el
`pdt_revisión` cuenta en «Por revisar» marcado como fuera de vocabulario). Q-T5 («Minutos»).

**Coste.** Construcción: 0,5–1 día sobre las lecturas que ya hacen otras fichas. Recurrente: 0 €.
