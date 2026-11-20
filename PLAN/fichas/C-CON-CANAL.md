# C-CON-CANAL — El canal de consultas con respuesta en pantalla

**Cubre:** C-CON-CANAL. Define el **contrato** que cumplirá cada skill de consulta; no diseña
ninguna skill. Su primera aplicación es C-CON-SPLIT.

**Qué ve y qué hace Nieto.** En «Preguntar» elige una consulta de la lista (p. ej. una de MONEYS),
rellena sus campos si los tiene, confirma con la huella, ve un cronómetro «Preguntando… 0:42» y,
en menos de dos minutos, la respuesta en la pantalla; al cerrarla, desaparece.

**Estados que muestra.**

| Estado | Qué se ve |
|---|---|
| Reposo | Lista de consultas (las del registro), con sus campos |
| Confirmación | Qué consulta, que gasta cuota, huella (§ A2) |
| Esperando | «Preguntando a <skill>… 0:42» y «Cancelar» |
| Respuesta | El `cuerpo` en Markdown, con «generado a las HH:MM» y «Cerrar» |
| Error | `estado: error` de la skill, con su texto; o «La consulta no respondió a tiempo» (180 s) |
| Cancelada | «Cancelada. Si la respuesta llega, se tirará» |
| Caducada | «Respuesta caducada: vuelve a preguntar» (más de 10 min sin pantalla que la recoja) |
| Ocupado | «Ya hay una consulta en marcha» (una a la vez en v1, por la cuota) |

**De dónde sale el dato.** De la skill, en el momento. **No existe nada hoy:** es una pieza nueva
(§ A7.4). El registro (§ A3) declara cada consulta: `motor`, `parametros` (nombre, tipo, opciones) y
`consulta: true`, que la saca de la tabla de procesos y la pone en «Preguntar».

*El contrato (§ A7.4), tal como lo cumple cada skill.*

| | |
|---|---|
| Recibe | `consulta_id`, `skill`, `parametros` (solo los declarados, ya validados), `responder_a` (URL fija, **sin datos en la URL**) y un **token de un solo uso**, válido 180 s |
| Devuelve | Una sola llamada `POST responder_a` con cabecera `Authorization: Bearer <token>` y cuerpo `{consulta_id, estado: ok \| error, formato: markdown, cuerpo, generado_en}`. Máximo 64 KB |
| Tiempo | ≤ 120 s desde que arranca; el Centro corta a los 180 s (provisional, hito H2) |
| No hace | Escribir la respuesta en ningún otro sitio; poner imágenes o enlaces externos en el `cuerpo`; escribir en el sistema que consulta |

**Qué pasa al tocarlo, paso a paso.** (1) Huella. (2) `POST /api/consultas`: el servidor crea
`consulta_id` y el token (guarda solo su hash, en memoria). (3) Dispara la skill por su motor (rutina
en la nube, § A7.2). (4) La pantalla escucha por SSE (§ A1). (5) Llega el `POST` de la skill: el
servidor comprueba token y tamaño, **quema el token**, pasa el cuerpo a la pantalla desde la memoria
y lo borra. (6) La pantalla lo pinta y, al cerrar, lo descarta. (7) En la base queda solo:
consulta, skill, hora, duración y si terminó bien (§ A7.4).

*Dónde se podría quedar escrita una respuesta, y cómo se cierra cada sitio (P15):*

| Sitio | Medida |
|---|---|
| Base y logs de la app | Nunca se escribe el cuerpo; en una excepción se registra solo `consulta_id` |
| nginx | No registra cuerpos; **pero guarda en disco los cuerpos de petición grandes**: en esa ruta, `client_body_buffer_size` y `client_max_body_size` de 64 KB, para que nunca toque disco. En el SSE, `proxy_buffering off` (ya en § A1) |
| Service worker y navegador | `/api/consultas*` y `/api/vivo` con `Cache-Control: no-store`, y el service worker **no** los cachea (§ A13) |
| Push | Si la pantalla está cerrada, el push dice solo «Tu respuesta está lista (10 min)», **sin contenido**: el push pasa por los servidores de Google |
| Pantalla | Markdown saneado: sin HTML crudo ni imágenes remotas (una imagen remota filtraría que se consultó) |

**Piezas que necesita.** § A7.4 (contrato), § A7.2 (disparo de la rutina), § A1 (SSE), § A2, § A3,
§ A13. Un **solo trabajador de gunicorn** (§ A1, ya corregido): la respuesta guardada en memoria la ve el
SSE. Los parámetros van en un bloque JSON con tipos y se validan también en el destino (§ A20.10).
`actualizar-foto-drive` no usa este canal (va por 9C) y el contrato v1 solo admite texto (§ A20.15).

**Lo que existe hoy y se reutiliza.** Nada propio. Usa el disparo de rutinas de `C-CMD.md`.

**Lo que hay que construir.**
- `POST /api/consultas`, `POST /api/consultas/<id>/respuesta`, el evento SSE y la memoria con
  caducidad de 10 min. *Hecho:* con la skill de prueba, la respuesta aparece en ≤ 5 s tras el `POST`.
- Medidas de la tabla de arriba. *Hecho:* pasan el caso de control.
- Pantalla «Preguntar». *Hecho:* un segundo `POST` con el mismo token recibe 410 y no cambia nada.

**Seguridad y riesgo.** Huella por consulta (gasta cuota, § A2). El token de un solo uso viaja en el
texto con que se dispara la rutina: queda en el historial de esa rutina en claude.ai, pero caduca a
los 180 s. «Cancelar» **no para la rutina** (no hay forma confirmada, ver C-PROC-STOP): solo hace que
el Centro tire la respuesta; la cuota se gasta igual.

**Cómo se prueba sin tocar producción.** Una skill de prueba `prueba.eco-consulta` que devuelve un
texto fijo con una cifra **inventada** y única (p. ej. «7319,42»). *Caso de control:* tras la
consulta, buscar esa cifra con `grep` en `/data`, en `/var/log/nginx`, en los logs de gunicorn, en
`journalctl`, en los temporales de nginx y en la caché del service worker del móvil: **cero
resultados**. Si aparece en uno, el canal incumple P15 (§ A7.4).

**Depende de / bloquea a.** Depende de `C-CMD.md` (disparo), C-ARM-REAUTH, C-ARM-PWA, hito H2.
Bloquea a C-CON-SPLIT.

**Preguntas abiertas.** Q-M6. Nueva, sin `Q-`: el historial de la rutina en claude.ai guarda la
consulta y su respuesta; P15 habla del servidor del Centro, pero conviene que Nieto lo sepa.

**Coste.** Construcción: 3 días. Gasto: cuota por consulta (sin medir; arranque de rutina sin medir).
