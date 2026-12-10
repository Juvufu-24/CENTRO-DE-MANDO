# Traspaso para la nueva interfaz (10/12/2026)

Lo escribe el chat que ha construido el Centro. Lo lee primero el chat que prepara la interfaz nueva y
después el chat que las una. Cuenta **lo que hay hoy en producción**; lo que aún no existe se dice aparte (§ 6).

**Reparto:** el chat de la interfaz **solo analiza** y deja su documento, `INTERFAZ_V3.md`, en la raíz (§ 8).
No toca código, no despliega y no cambia flujos. Un chat nuevo cruza los dos documentos, lleva las
diferencias a Nieto y construye.

## 1. Qué leer y qué no

| Orden | Documento | Para qué |
|---|---|---|
| 1 | `CLAUDE.md` | Decisiones firmes y reglas duras. No se vuelven a preguntar |
| 2 | `REQUISITOS_NIETO.md` | Lo que quiere Nieto. Manda sobre cualquier maqueta |
| 3 | Este documento | Lo construido |
| 4 | `PLAN/03_HOJA_DE_RUTA.md`, «Orden vigente» | Dónde encaja la interfaz |
| 5 | `app/centro/static/app.js`, `app.css` y `templates/index.html` | La interfaz entera: tres archivos |
| Consulta | `PLAN/fichas/<ID>.md` | Cada elemento, con sus estados. Es el plan: si choca con el código, dilo |

`INTERFAZ_V2.md` describe la **maqueta** de noviembre, con cosas que no se construyeron (§ 6). No vale como
inventario. La web pide la sesión de Nieto; para verla sin ella, se arranca en local con datos de ejemplo:
`python app/arrancar_local.py` y http://localhost:8020 (`app/LEEME.md`). La contraseña sale en la terminal.

## 2. Las pantallas de hoy

Una sola página. La vista va en el `#` de la dirección, y la pestaña de proyecto filtra todas las vistas.

| Vista | Qué enseña | Qué se puede hacer |
|---|---|---|
| **Acceso** | Contraseña; en el móvil, huella si está registrada | Entrar; registrar la llave del móvil |
| **Procesos** | Tabla de todos los procesos con uno de siete estados, contadores que filtran, franja «Requiere tu atención» y próximas ejecuciones (columna en escritorio) | Abrir una fila: último resultado, horario, lanzar o reintentar, ver log en n8n, ir al interruptor, ver la revisión |
| **Mandos** | Las dos rutinas de Cerveza, el interruptor de «todos» (global y por proyecto), los flujos de n8n y las tareas de Claude | Encender o apagar, lanzar, encender el horario de la identificación, seguir una rutina paso a paso |
| **Avisos** | Nuevo, visto o resuelto; por tipo; agrupados | Abrir, resolver, reabrir; cerrar una revisión («Dar por buena» o «Rechazar») |
| **Protocolo** (solo Cerveza) | Códigos pendientes, leídos del Sheet; los nuevos, marcados | Leer el Sheet ahora |
| **Guía** (solo MONEYS) | Siguiente paso, las fases de cada mes abierto, por qué está bloqueada cada una | Subir el CSV, actualizar, saltar un bloqueo, «Está hecha», cerrar o reabrir el mes |
| **Enviar** (solo Transcripciones) | Formulario y últimos enviados | Mandar un link a la cola |
| **Registro** | Lo que pasó y lo que hizo Nieto | Nada: es de consulta |
| **Preferencias** (capa) | Lista, densidad, tema, qué suena, llaves, sesión | Cambiarlo, revocar una llave, salir |
| **Salud** (capa, desde el pie) | Cada motor y el vigilante | Nada |

En el móvil (por debajo de 860 px) la navegación baja al pie: Procesos, Mandos, Avisos, Enviar y Más
(Guía, Protocolo, Registro, Preferencias). En escritorio va arriba.

**Estados de un proceso**, por orden de gravedad en pantalla: Sin señal, Error, Revisión, En curso,
Programado, Confirmado, Apagado. Los calcula el servidor; la pantalla nunca los deduce.

**Estados de la propia pantalla** que el diseño tiene que cubrir: cargando, vacío, vacío por filtro, n8n no
responde (dato viejo con su hora), sin conexión, el Centro no responde, solo lectura, datos simulados en
local, y el aviso flotante de éxito y el de error.

## 3. Lo que ofrece el servidor

Todo exige sesión y contesta JSON. Las lecturas principales llevan `datos`, `leido_en` y `fuente_estado`
(`fresco`, `viejo` o `sin_dato`). Las de ajustes, llaves y enviados solo llevan `datos`, y `/api/revisiones`
lleva `revisiones`. Rechazar una revisión exige una nota.

| Para | Leer | Actuar |
|---|---|---|
| Procesos | `/api/procesos` | `/api/procesos/<id>/lanzar` |
| Mandos | `/api/mandos` | `/api/flujos/<id>/interruptor`, `/api/todos/<ámbito>/interruptor`, `/api/horarios/<id>/interruptor` |
| Rutinas | `/api/rutinas` | `…/<id>/comprobar`, `…/<id>/empezar`, `…/ejecuciones/<id>/cancelar` y `/reintentar` |
| Avisos | `/api/avisos`, `/api/preferencias/avisos` | los mismos, por POST |
| Revisiones | `/api/revisiones` | `/api/revisiones/<id>/cerrar` |
| Guía | `/api/ciclo` | `/api/ciclo/confirmar`, `/cerrar-mes`, `/saltar` |
| Protocolo | `/api/protocolo` | `/visto`, `/leer` |
| Enviar | `/api/enviar/ultimos` | `/api/enviar` |
| Registro y salud | `/api/actividad`, `/api/salud` | — |
| Acceso | `/api/acceso/llaves` | contraseña, llaves, reconfirmar, salir |

- **No hay canal en vivo.** Se pregunta cada 5 s con la pestaña a la vista, y solo se repinta si algo cambió.
- Lo que se puede lanzar, sus parámetros y el motivo si no se puede vienen del servidor (`lanzable`,
  `parametros`, `motivo_no`). Un proceso nuevo entra por su archivo en `config/procesos/`, sin tocar la
  pantalla. **La interfaz nueva tiene que conservar eso**: nada de listas de procesos escritas a mano.

## 4. Lo que no se puede romper

1. **Confirmar cada acción.** El servidor contesta 403 con la acción y sus datos; la pantalla pide la huella
   (móvil) o la contraseña (ordenador) y repite la llamada con `X-Permiso`. El permiso es de un uso, vale 5
   minutos y solo para esos datos. Tres contraseñas mal seguidas cierran la sesión.
2. **Decir antes lo que va a pasar**: qué hace, su riesgo y su lista de efectos, en la misma hoja de confirmar.
3. **Los interruptores se quedan como Nieto los deje** (P10). Ninguna pantalla los cambia de paso. Encender un
   flujo con cambios sin publicar los publica: lleva su propio aviso.
4. **MONEYS sin detalle** (P15): ni importes ni textos de Splitwise, tampoco en el navegador.
5. **Los bloqueos los decide el servidor**, y saltarse uno lleva su riesgo, vale una vez y queda en el Registro.
6. **Una revisión no se cierra nunca sola.**
7. **No se inventa dato**: si es viejo, se dice con su hora; si no hay, «sin dato». No hay porcentajes, porque
   los flujos no emiten avance. «Claude en línea» no existe.
8. **Solo archivos propios** (la política de seguridad de la página): sin scripts ni estilos dentro del HTML,
   sin fuentes, librerías ni imágenes de otros dominios. Una fuente nueva se aloja en el Centro. `innerHTML`
   está prohibido y hay una prueba que lo vigila.
9. **Android con Chrome** (P11): botones de 44 px como mínimo, uso con una mano y contraste al sol. En el
   ordenador no hay Windows Hello.
10. **Accesible**: foco visible, capas que se cierran con Escape, nombres para el lector, y menos movimiento si
    el sistema lo pide.
11. **La voz**: español sencillo y directo, en segunda persona. «La playa» es un nombre de trabajo: no sale
    nunca en el producto.

## 5. Cómo está hecha

JavaScript y CSS a mano, sin marco ni compilación: el servidor manda los archivos tal cual. Colores,
espacios y radios son variables al principio de `app.css`, con tema oscuro (el de por defecto) y claro.
Logotipo, símbolo y favicons: `identidad/`.

**Recomendación:** conservar el servidor y su API, y rehacer solo `app.js`, `app.css` e `index.html`. Si el
diseño pide un marco con compilación, hay que justificarlo: en el servidor no hay ese paso, y habría que
añadirlo al despliegue y a las pruebas. Lo decide Nieto con las dos opciones delante.

## 6. Lo que no existe todavía

El diseño puede dejarle sitio, pero **no enseñarlo como si funcionara**:

| Qué | Cuándo |
|---|---|
| Avisos en el móvil con la app cerrada, y «Compartir» desde otra app | Tramo 4 |
| El portátil como motor: sus tareas se quedan en cola y nadie las recoge | Tramo 4 |
| Marcas, armonización y formato de Claude | Tramo 4 |
| Cifras de MONEYS y de Transcripciones en la cabecera | Tramo 4 |
| Formularios de Cerveza dentro del Centro | Tramo 4 |
| Salud de CPU, memoria, disco, certificados y Notion | Sin fecha |
| «Preguntar a Splitwise», bots de Telegram en Mandos, atajos | Sin fecha |
| Fase IV de MONEYS; que la guía mire Splitwise o el Sheet | Fuera del alcance |

**Textos viejos de la pantalla actual que no hay que copiar:** la rutina dice «de 40 a 90 min: estimación sin
medir», y se midió en 8 min 32 s con 3 fotos (M-58); Mandos nombra «H0-a» e hitos, que a Nieto no le dicen nada.

## 7. Lo aprendido con el uso

- **La guía es lo que más ha confundido.** El 10/12 Nieto dio por buena una revisión y no encontraba cómo
  cerrar el mes. Había un fallo, ya corregido, pero además la pantalla no explica **qué falta para poder
  cerrar**. El diseño debería decirlo siempre, no solo hacer aparecer un botón.
- Una revisión se abre desde tres sitios (Avisos, la fila del proceso y la Guía). Tiene que ser la misma hoja.
- Nieto manda desde el móvil: lanzar y seguir una rutina tiene que caber en una mano.
- Las acciones tardan: entre el toque y el resultado hace falta un estado intermedio claro, y poder salir y
  volver sin perder el hilo.

## 8. Qué tiene que traer `INTERFAZ_V3.md`

1. Enlace al diseño y, por pantalla, qué cambia y por qué.
2. **Tabla de cobertura:** cada acción del § 2 y cada estado de pantalla → dónde queda. Si algo desaparece, se
   dice y se pregunta.
3. **Lo que pide y hoy no da la API**, dato a dato.
4. Lo que choca con el § 4 o con el § 6.
5. Variables de diseño (colores, letra, espacios) en claro y en oscuro, y componentes con todos sus estados.
6. Móvil y escritorio de cada pantalla.
7. Un orden de construcción por trozos que se puedan desplegar por separado.
8. Las preguntas para Nieto, cada una con su recomendación.

## 9. Cómo se construye después

- Rama propia desde `main`. Pruebas: `python -m pytest app -q -p no:anyio`, 231 en verde el 10/12/2026.
- El commit se sube antes de desplegar, y despliega Nieto con `despliegue/desplegar.sh`, que hace copia y pasa
  las pruebas. Vuelta atrás: `despliegue/DESPLIEGUE.md`.
- **Está terminada cuando** Nieto hace en producción, desde el ordenador y desde el Android, todo lo del § 2.
