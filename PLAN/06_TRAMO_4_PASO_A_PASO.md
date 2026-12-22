# 06 · Tramo 4, bloques 1 y 2: paso a paso

Pedido por Nieto el 22/12/2026. **El orden y el cómo son una propuesta hasta que Nieto los dé por buenos**; nada está
construido. El detalle de cada pieza sigue en su ficha; donde choquen, manda esto.

**Lo que Nieto decidió el 22/12/2026:**

- **MONEYS se queda para fin de mes.**
- **Armonización, fuera.** No se construye ni la puerta 1 ni la 2.
- **Marcas se lleva entero desde el Centro**, por fases, como la guía de MONEYS: leer los candidatos por su enlace,
  contestar, subirlos y verlos llegar. Nieto no tiene que tocar nada más.
- **Subir un artículo ya**, desde el Centro: «el artículo de la ET-00084 lo quiero en la web ya».
- **Cambiar la foto insignia de una marca.** El artículo y su foto dejan de ir atados a la misma pieza.

## Cómo funciona marcas hoy

Leído el 22/12/2026 en Notion (`PROTOCOLO DE MARCAS`, `LOG DE MARCAS`, `BIBLIOTECA CERVEZA` y el Frente 8), en las tareas
programadas de claude.ai y en este repositorio.

| Fase | Qué pasa | Quién | Cuándo |
|---|---|---|---|
| 0. Pulir | Deja los artículos nuevos bien escritos (`PULIDO`) | **Claude, en la nube** («BIBLIOTECA CERVEZA») | Cada día, 06:00. Encendida; el 22/12 acabó bien |
| 1. Proponer | Unifica nombres de marca en el Sheet y deja candidatos en el LOG | **Claude, en el portátil** (`protocolo-marcas-semanal`) | Martes, 10:00. **Apagada** el 20/11; última pasada, el 17/11, a medias |
| 2. Decidir | Lee, contesta en el LOG y marca `¿ARTÍCULO WEB?` en la BIBLIOTECA | **Nieto, en Notion** | Entre martes y viernes |
| 3. Publicar | Sube lo marcado y pone `¿PUBLICADO?` | **n8n**, flujo 8 | Viernes, 12:00, o desde el Centro |

**Dónde se atasca:**

- La fase 2 pide **dos gestos en dos bases**. Aceptar en el LOG no publica: Kronenbourg lleva desde octubre con «Aceptada,
  es perfecta» y sin marcar.
- La fase 1 depende de que el portátil esté abierto, y si no corre nadie se entera.
- «Aceptado» y «en la recámara» se escriben igual (Carlsberg). Falta un estado «Más adelante».
- La foto insignia sale del código del artículo. Estrella Damm, Guinness y Stella Artois se cambiaron a mano en la base de
  la web, y **volverían a la antigua si el artículo se reenvía**. En Paulaner, Nieto también pidió otra.

**Sin comprobar desde la nube:** si el flujo 8 está encendido hoy, si sigue con su límite de 2 por vez y si la tarea del
portátil sigue apagada.

## Cómo quedaría

Una pestaña «Marcas» en Cerveza, con la semana en cuatro fases y siempre el siguiente paso arriba:

1. **Proponer.** Claude, en la nube, los martes o con un botón.
2. **Decidir.** Cada candidato, con el enlace al artículo, el motivo y la foto. Botones: **Subir ya**, **Aceptar** (sale el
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

### Paso 6 · Foto insignia de una marca

- Se elige la marca, se escribe el código y se ven la foto de ahora y la nueva. La foto se guarda **aparte** del código del
  artículo, para que reenviarlo no la cambie.
- Si la pieza es de otra marca, avisa y pide confirmarlo. La ET-00084, por ejemplo, consta como Mercadona, no como Mahou.
- Toca la web de la colección, que está en otro repositorio. Dónde se guarda se decide con lo que salga del paso 1.
- De paso se pasan al sistema nuevo las tres cambiadas a mano: Estrella Damm (ET-00003), Guinness (ET-00043) y Stella Artois
  (ET-00076).
- **Hecho cuando** Nieto cambia la de Paulaner desde el móvil. *Caso de control:* se reenvía el artículo y la foto elegida sigue.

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

## Lo que se queda fuera

| Qué | Cuándo |
|---|---|
| Armonización | Fuera (Nieto, 22/12/2026) |
| Dar formato a lo transcrito | Bloque 3, tras el repaso de Nieto |
| Cola del portátil | No hace falta mientras marcas corra en la nube |
| «Compartir» una foto desde la galería | Bloque 4 |
