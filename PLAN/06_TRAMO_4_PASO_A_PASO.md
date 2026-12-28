# 06 · Tramo 4, bloques 1 y 2: paso a paso

Pedido por Nieto el 22/12/2026, que **aprobó el orden ese mismo día**. El detalle de cada pieza sigue en su ficha; donde
choquen, manda esto.

**En producción desde el 24/12/2026** (00cce4e): los pasos 2, 3 y 4. Nieto publicó San Miguel (ET-00015) desde el Centro
ese día; en Notion quedó aceptado en el LOG, y marcado y publicado en la BIBLIOTECA. Lo siguiente es el paso 5. Sin probar
con un caso real: «Aceptar», «Más adelante», «Rechazar» y los rechazos del Centro.

**Lo que Nieto decidió el 22/12/2026:**

- **MONEYS se queda para fin de mes.**
- **Armonización, fuera.** No se construye ni la puerta 1 ni la 2.
- **Marcas se lleva entero desde el Centro**, por fases, como la guía de MONEYS: leer los candidatos por su enlace,
  contestar, subirlos y verlos llegar. Nieto no tiene que tocar nada más.
- **Una sola respuesta** contesta al candidato en el LOG, para que Claude aprenda, y marca la BIBLIOTECA.
- **Subir un artículo ya**, desde el Centro, por su código.
- **El pulido de artículos pasa a semanal**, los martes a las 02:00, y **no sale en el Centro**. Cambiado el 22/12.
- **Cambiar la foto insignia de una marca.** El artículo y su foto dejan de ir atados a la misma pieza.

## Cómo funciona marcas hoy

Leído el 22/12/2026 en Notion (`PROTOCOLO DE MARCAS`, `LOG DE MARCAS`, `BIBLIOTECA CERVEZA` y el Frente 8), en las tareas
programadas de claude.ai y en este repositorio.

| Fase | Qué pasa | Quién | Cuándo |
|---|---|---|---|
| 0. Pulir (fuera del Centro) | Deja los artículos nuevos bien escritos (`PULIDO`) | **Claude, en la nube** («BIBLIOTECA CERVEZA») | Martes, 02:00, desde el 22/12 (antes, cada día a las 06:00) |
| 1. Proponer | Unifica nombres de marca en el Sheet y deja candidatos en el LOG | **Claude, en el portátil** (`protocolo-marcas-semanal`) | Martes, 10:00. **Apagada** el 20/11; última pasada, el 17/11, a medias |
| 2. Decidir | Lee, contesta en el LOG y marca `¿ARTÍCULO WEB?` en la BIBLIOTECA | **Nieto, en Notion** | Entre martes y viernes |
| 3. Publicar | Sube lo marcado y pone `¿PUBLICADO?` | **n8n**, flujo 8 | Viernes, 12:00, o desde el Centro |

**Dónde se atasca:**

- La fase 2 pide **dos gestos en dos bases**. Aceptar en el LOG no publica: Kronenbourg lleva desde octubre con «Aceptada,
  es perfecta» y sin marcar.
- La fase 1 depende de que el portátil esté abierto, y si no corre nadie se entera.
- «Aceptado» y «en la recámara» se escriben igual (Carlsberg). Falta un estado «Más adelante».
- La foto insignia sale del código del artículo. Estrella Damm, Guinness y Stella Artois se cambiaron a mano en la base de
  la web. Leído en su código el 28/12: si se reenvía uno de esos tres, la web lo **rechaza** (`marca_ya_publicada`) y el
  artículo no se actualiza. En Paulaner, Nieto también pidió otra.

**Lo que trae el pulido semanal:** un artículo nuevo puede esperar hasta una semana para poder subirse. «Aceptar» sí se
puede antes: sale cuando esté pulido. El BARRIDO también corre a las 02:00, así que lo que cree esa noche puede quedar para
el martes siguiente.

**Comprobado desde el portátil el 23/12:** el flujo 8 está apagado, con su límite de 2 por vez, y la tarea del portátil sigue
apagada.

## Cómo quedaría

Una pestaña «Marcas» en Cerveza, con la semana en cuatro fases y siempre el siguiente paso arriba:

1. **Proponer.** Claude, en la nube, los martes o con un botón.
2. **Decidir.** Cada candidato, con el enlace al artículo, y el motivo. Botones: **Subir ya**, **Aceptar** (sale el
   viernes), **Más adelante** y **Rechazar**, con un comentario opcional. El Centro escribe en el LOG y en la BIBLIOTECA.
3. **Publicar.** n8n, los viernes o al momento.
4. **Comprobar.** Cada artículo, con su enlace en la web. Si uno no llega, avisa.

Aparte, siempre a mano: **Subir un artículo** (por código) y **Cambiar la foto insignia** (por marca).

**Marcar y subir no necesitan a Claude**: es cambiar una casilla y lanzar n8n, que tarda menos y no gasta cuota. Claude
solo propone. El flujo 8 sigue usando la API de pago que ya usaba (Q-C6).

## El orden

| Paso | Qué | Depende de |
|---|---|---|
| 1 | Comprobar y traer lo del portátil | — |
| 2 | Subir un artículo ya | 1 |
| 3 | Pestaña «Marcas»: ver las fases y los candidatos | 1 |
| 4 | Contestar a los candidatos desde el Centro | 2 y 3 |
| 5 | Claude propone, desde la nube | 3 |
| 6 | Foto insignia de una marca | 1 |
| 7 | Cambiar la foto de una pieza | 1 |
| 8 | Editar una pieza | 7 |
| 9 a 11 | MONEYS | Fin de mes |

**En todos:** código y pruebas en la nube, en una rama. Desplegar, n8n, la web y el servidor, desde el portátil, con copia
previa. Crear rutinas en claude.ai y poner secretos es de Nieto.

### Paso 1 · Comprobar y traer

- El flujo 8 de verdad: si está encendido, su límite y cómo recibir **un solo código**.
- El texto de `prompt_protocolo_marcas_v1.md`, sin secretos, a la rama.
- Cómo guarda la web la foto de cada marca (`biblioteca.db`).
- Los campos de los formularios 9A y 9C, y las cuatro solicitudes atascadas de 9B (CP-01321, CP-00138, CP-01148 y
  CP-00567, vistas el 09/12). Qué se hace con ellas **lo decide Nieto**.
- **Hecho cuando** está todo en `MEDICIONES.md`.

### Paso 2 · Subir un artículo ya

- Se escribe un código, el Centro enseña qué artículo es y de qué marca, y pide la huella. n8n lo marca y publica
  **solo ese**, aunque haya otros marcados.
- Lo que no se puede, se dice antes: artículo sin pulir, pieza que no está en la web o marca que ya tiene artículo (la web
  admite uno por marca).
- **Hecho cuando** un artículo elegido por Nieto se lee en la web, lanzado desde el móvil. *Caso de control:* un código de una
  marca con artículo se rechaza, y el que había no cambia.

### Paso 3 · Pestaña «Marcas»

- Solo lectura de Notion. **Nieto crea una integración de lectura** para el LOG y la BIBLIOTECA.
- Salen también las propuestas de nombres y los conflictos pendientes, que hoy solo están en el LOG.
- La guía de MONEYS va por meses y esta por semanas: se reutilizan sus pantallas y su idea, no se fuerza su código.
- **Hecho cuando** los candidatos pendientes coinciden con los del LOG. *Caso de control:* un cambio hecho en Notion se ve
  en la pestaña en menos de 10 minutos.

### Paso 4 · Contestar desde el Centro

- Los cuatro botones y el comentario. Escribe n8n, que ya tiene acceso a Notion: el Centro no guarda otra clave.
- «Más adelante» es un estado nuevo en el LOG. Claude lo tiene que respetar al proponer.
- **Hecho cuando** una semana entera se lleva sin abrir Notion más que para leer. *Caso de control:* «Aceptar» deja marcada la
  BIBLIOTECA además del LOG.

### Paso 5 · Claude propone, desde la nube

- La rutina, con botón y con horario del Centro, como la de identificar fotos. El interruptor nace apagado (P10).
- **Primera versión, sin tocar el Sheet:** propone candidatos y, si ve nombres por unificar, los deja como propuesta. En
  las pasadas del 10 y del 17 de noviembre no hubo ninguno por unificar solo.
- **Después**, que aplique los nombres aceptados. Se mide antes si vale el conector de Sheets, sobre una copia; si no, la
  clave va como secreto de la rutina (Q-C4). Hace falta: la web une cada pieza con su artículo por el nombre de la marca.
- La tarea del portátil se queda apagada: nunca las dos.
- **Hecho cuando** hay candidatos nuevos en la pestaña con el portátil apagado. *Caso de control:* no repite uno rechazado.

**En producción desde el 24/12/2026** (c50a88b), con el botón apagado hasta conectar la rutina. El texto de la rutina, en `rutinas-claude/proponer-marcas.md`; el botón «Pedir
candidatos», en la pestaña. Lee por los conectores de Notion y Drive, sin la clave de Cerveza. No escribe en el Sheet ni en la
Biblioteca. Nunca deja más de 5 sin contestar, y una marca en «Más adelante» se queda quieta hasta que Nieto la recupere.
Ensayado a mano con los datos reales, sin escribir: con Kronenbourg pendiente, saldrían Leffe (ET-00018), Żywiec (ET-00044),
Bavaria (CP-00048) y El Águila (CP-01703); Cruzcampo, Voll-Damm y Super Bock se saltan, porque no tienen artículo de marca.
Falta, de Nieto: crear la rutina en claude.ai y `bash despliegue/poner_rutina.sh marcas` (`GUIA_TAREAS_NIETO.md`, T10 bis).

### Paso 6 · Foto insignia de una marca

- Se elige la marca, se escribe el código y se ven la foto de ahora y la nueva. La foto se guarda **aparte** del código del
  artículo, para que reenviarlo no la cambie.
- Si la pieza es de otra marca, no deja (Nieto, 28/12/2026; antes, avisaba y pedía confirmarlo).
- **Para no equivocarse de código** (Nieto, 28/12/2026): un enlace abre la web de la colección en las piezas de esa marca; se
  pega el enlace de la pieza, o su código, y antes de confirmar se ven su nombre, su marca y su foto. Sin galería ni
  buscador nuevo en el Centro.
- Toca la web de la colección, que está en otro repositorio. Dónde se guarda se decide con lo que salga del paso 1.
- De paso se pasan al sistema nuevo las tres cambiadas a mano: Estrella Damm (ET-00003), Guinness (ET-00043) y Stella Artois
  (ET-00076).
- **Hecho cuando** Nieto cambia la de Paulaner desde el móvil. *Caso de control:* se reenvía el artículo y la foto elegida sigue.

**En producción desde el 28/12/2026** (Centro `1eccea4`, web `3a9474f`). Falta que Nieto cambie la de Paulaner:

- **La web de la colección guarda la foto**, en una tabla suya (`insignias`, en `biblioteca.db`), aparte de `articulos`. Se
  cambia con `POST /internal/insignia`: `articulo`, `foto` (vacía: vuelve a la del artículo) y `otra_marca`. Su rama es
  `insignia-marca`; su guion `migrar_insignias.py` pasa las tres cambiadas a mano, después de desplegarla.
- **El Centro** (`app/centro/insignias.py`) lee las dos bases y las fotos de la web en solo lectura, y enseña el cambio como
  hecho cuando lo ve allí. Si en 10 minutos no lo ve, avisa.
- **n8n**: `CM · PUENTE` tiene la acción `cerveza.marca-insignia`, con `articulo`, `foto` y `otra_marca` (`si` o `no`). La
  lleva un subflujo propio, con la credencial de la web que ya tiene n8n. Ni el Centro ni Claude ven ese token.
- **Orden en que se desplegó:** la web, sus tres marcas, n8n y, al final, el Centro.
- De paso, al contestar a un candidato se ve la foto de su pieza.

### Paso 7 · Cambiar la foto de una pieza

- Pantalla propia: código, foto y «Enviar». El servidor lo manda a 9C (M-27) y lanza 9D, sin esperar a las 00:00 o las 12:00.
  Pide la huella. Propia y no la de n8n, porque con la de n8n el Centro no sabe cuándo se ha enviado.
- **Hecho cuando** la foto llega a la web desde el móvil. *Caso de control:* un código que no existe se rechaza y lo dice.

### Paso 8 · Editar una pieza

- Igual, con 9A y 9B: enseña lo que hay en el Sheet y deja cambiar los campos de 9A. Al cerrar, 9B y 9D dejan de ser botones
  sueltos.
- **Hecho cuando** un campo cambia en el Sheet sin esperar a medianoche. *Caso de control:* una pieza con una solicitud atascada
  avisa, en vez de decir «guardado».

### Pasos 9 a 11 · MONEYS, desde fin de mes

Después del ciclo completo de Nieto y sin ninguna ejecución real de MONEYS sin su orden (§ A24.9).

- **9. Cifras:** tesorería y último cierre, con un acceso de solo lectura que da MONEYS (Q-M8). *Caso de control:* coinciden
  con el panel a la misma hora.
- **10. Canal de consultas**, con una inventada. *Caso de control:* la cifra inventada no aparece en el servidor (P15).
- **11. Primera consulta de Splitwise.** Nieto dice cuál.

## Lo que ya está construido

- `app/centro/marcas.py`, `app/centro/notion.py`, `config/marcas.yaml` y la pestaña «Marcas» de Cerveza
  (`v3-marcas.js`). En local funciona entera contra un Notion y un puente simulados.
- Lee las dos bases cada 10 minutos, y cada minuto con una respuesta en camino.
- **Una respuesta se da por hecha cuando se ve escrita en Notion, en las dos bases**, no cuando el puente la acepta. Si en 30
  minutos no aparece, avisa.
- No deja subir: un artículo sin pulir, uno que ya está, una marca que ya tiene artículo (o ya tiene otro marcado), con el
  flujo 8 apagado o en marcha, ni con una lectura vieja de Notion.
- Los botones se encienden con `conectado: true` en `config/marcas.yaml` (23/12, con el puente y el flujo 8 ya publicados).
- La foto del candidato sale de la web de la colección (paso 6): si la pieza no está allí, no se ve.

## Lo que toca desde el portátil

**Hecho el 23 y el 24/12/2026.** Queda como referencia del contrato con n8n. Copias de los flujos, en `n8n/copias/2026-12-23/`.

1. **Notion (Nieto):** crear una integración con permiso de **solo lectura** y compartir con ella el LOG DE MARCAS y la
   BIBLIOTECA CERVEZA. Añadir el estado **«Más adelante»** al LOG.
2. **La clave de esa integración:** `bash despliegue/poner_notion.sh`, después de desplegar. La entrega systemd
   solo a `centro-tareas`, con el nombre `notion` (`LoadCredential`). Lo lanza Nieto.
3. **El puente**, con copia previa de los flujos que se toquen. `CM · PUENTE` recibe la acción `cerveza.marcas-responder` y la
   verifica como todas. Sus `parametros`:

   | Campo | Qué es |
   |---|---|
   | `codigo` | El CODE ITEM |
   | `respuesta` | `subir`, `aceptar`, `mas_adelante` o `rechazar` |
   | `comentario` | Texto de Nieto, hasta 300 letras. Vacío: se deja el que haya |
   | `pagina_log` | Página del LOG. Vacía si nadie lo había propuesto: solo se marca la BIBLIOTECA |
   | `pagina_biblioteca` | Página de la BIBLIOTECA. Vacía si el código no está en ella: solo se toca el LOG |

   | Respuesta | Estado en el LOG | `¿ARTÍCULO WEB?` | Además |
   |---|---|---|---|
   | `subir` | Aceptado | Sí | Publica **solo ese código** y pone `¿PUBLICADO?` |
   | `aceptar` | Aceptado | Sí | — |
   | `mas_adelante` | Más adelante | No | — |
   | `rechazar` | Rechazado | No | — |

   El comentario solo va a su propiedad de Notion: nunca a una expresión, a una consulta ni a un modelo.
   Hoy el puente solo admite listas cerradas, números y el CSV: hay que añadir texto validado para estos campos.
4. **El flujo 8**, que acepte un solo código, sin tocar los demás marcados. Leído en n8n el 23/12: está **apagado**; de la
   llamada solo usa `origen`; coge los 2 primeros marcados, pulidos y sin publicar; en Notion solo escribe `¿PUBLICADO?`.
5. Probarlo con un flujo de prueba (`CM · PRUEBA`). Después, `conectado: true`, un commit y desplegar.
6. **Casos de control:** los candidatos de la pestaña son los del LOG; «Aceptar» deja las dos bases cambiadas; «Subir ya»
   con otro artículo marcado publica solo el elegido; una marca con artículo se rechaza.

## Lo que se queda fuera

| Qué | Cuándo |
|---|---|
| Armonización | Fuera (Nieto, 22/12/2026) |
| Dar formato a lo transcrito | Bloque 3, tras el repaso de Nieto |
| Cola del portátil | No hace falta mientras marcas corra en la nube |
| «Compartir» una foto desde la galería | Bloque 4 |
