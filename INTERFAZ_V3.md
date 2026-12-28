# Interfaz v3 del Centro de mando: el documento de traslado

**10/12/2026.** Para el chat que va a construir la interfaz nueva. Es el **único documento que hay que leer
para empezar**: junta lo que sabía el chat que diseñó la interfaz y lo que sabía el chat que construyó el
Centro (`TRASPASO_INTERFAZ.md`, integrado aquí entero). Desde ahora Nieto solo habla contigo.

Cómo leerlo: los §§ 0 a 3 son el encargo; el § 4, las pantallas; los §§ 5 a 8, lo que falta, lo que choca y
las preguntas; los §§ 9 a 12, los datos para construir; los anexos, el diseño literal para copiar.

Lo escrito como **medido** se comprobó. Lo escrito como **hipótesis** o **propuesta**, no.

---

## 0. Antes de nada

### 0.1 Qué es el Centro y en qué punto está

Una web propia de Nieto, en su servidor Oracle, desde la que ve y manda sobre los procesos automáticos de
tres proyectos: **Cerveza** (la colección familiar: fotos → Sheet maestro → web), **MONEYS** (finanzas: el
ciclo del mes, de Trade Republic y Splitwise a un Sheet) y **Transcripciones** (links → cola de Notion). Los
procesos corren en **n8n** y en **Claude**; el Centro no los ejecuta, los enciende, los lanza y los vigila.

- **Producción:** `https://central-juvufu.duckdns.org`. Funciona entera. `main` está al día con ella (`1c90cd9`).
- **El proyecto va en cuatro tramos.** El 1 está hecho, salvo una prueba: lanzar la publicación de fotos desde el
  móvil, fuera de casa. **Este es el 2: la interfaz nueva en producción.** El 3 es mover el proyecto a la nueva
  versión de Claude para proyectos. El 4, lo que falta: resto de tareas de Claude, formularios de Cerveza, avisos en el
  móvil, independencia del portátil.
- **El diseño está aprobado** («está bien así»). No hay que volver a diseñar: hay que **traducirlo** a la
  aplicación real sin perder nada de lo que hoy funciona.

### 0.2 Tu encargo

1. Leer este documento. Lo demás, solo cuando haga falta (§ 0.5).
2. Llevar a Nieto las preguntas del § 8, **todas juntas y una vez**, con su recomendación.
3. Construir por trozos (§ 7), en local y contra datos simulados.
4. Cada trozo: pruebas en verde, commit, push, y despliega Claude (Nieto, 10/12/2026).

**Terminada cuando** Nieto hace en producción, desde el ordenador **y** desde el Android, todo lo de la tabla
de cobertura (§ 4.12).

### 0.3 Cómo trabajar con Nieto

- **Español sencillo y corto.** Primero qué pasa y qué tiene que hacer; el detalle técnico, solo si lo pide.
- **Da una recomendación, no un catálogo.** Las decisiones firmes (§ 2) no se vuelven a preguntar.
- **Mide, no estimes.** «Funciona» lleva su caso de control. Lo no comprobado se escribe como hipótesis.
- **No digas «no puedo» sin reintentar**: un fallo suelto no es un diagnóstico.
- **Antes de dar algo por cerrado, relee el alcance.**
- Manda sobre todo **desde un Android, con una mano**. El ordenador es una pantalla ancha.
- Cuida mucho la estética. Lo que ya ha dicho, y vale como ley del diseño:

| Dijo | Significa |
|---|---|
| «Me gusta la distribución de menús y los iconos» | Estructura e iconos **aprobados**: no se cambian |
| «¿Por qué el cambio a negro? Me gustaba más antes» | **Siempre en claro** al abrir, aunque el móvil esté en oscuro |
| «Trabajas en el centro de la página, dejando dos enormes columnas a cada lado» | En el ordenador, **a todo el ancho**, repartiendo en columnas |
| «En MONEYS falta una fase de revisión después de consolidar, así como el botón de Actualizar. 3 revisiones en resumen» | Tres revisiones y el botón Actualizar siempre a la vista |
| Iconos «ni simples ni sosos» | Nada de iconos de librería: los del Anexo B |
| Pide «un 10/10» | El listón es ese |

### 0.4 Lo que no se hace nunca

1. **n8n no se rompe**: aloja producción. No se reinstala, actualiza ni recrea nada de paso.
2. **Una app no toca la configuración de otra** (nginx, puertos, servicios).
3. **No hay git en el servidor**: se despliega un commit ya subido, y **copia antes de desplegar**. Despliega
   Claude, desde el 10/12/2026 (`CLAUDE.md`).
4. **Los secretos no entran en ningún repo, documento ni chat.** No se abre ningún `*.key`, `*.pem`, `.env`,
   `token*`, `TOKEN RUTINA CODE.txt`, ni `JSON N8N */` (llevan secretos dentro). La clave del servidor no se pide ni se pega.
5. **Pruebas solo con `CM · PRUEBA`** o datos fijados. **Ninguna ejecución real de MONEYS** sin orden de Nieto, y
   nunca de un mes cerrado.
6. **Los interruptores se quedan como Nieto los deje.** Tampoco se tocan para una prueba.
7. Copia del JSON (`n8n/copias/<fecha>/`) antes de cambiar un flujo de producción.
8. Se **reutiliza antes de inventar**: un botón llama a la misma entrada que Telegram.

### 0.5 Dónde está cada cosa

| Qué | Dónde |
|---|---|
| La maqueta, para verla y tocarla | https://claude.ai/artifact/17D7WEDozWafF1UsKAcoGv (privada, de la cuenta de Nieto; se lee con `read_artifact`) |
| Lo literal del diseño (estilo, iconos, emblemas, dibujo del día) | Anexos A, B, C y D de este documento |
| Decisiones firmes, con su fecha | `CLAUDE.md` |
| Qué quiere Nieto (manda sobre la maqueta) | `REQUISITOS_NIETO.md` |
| Detalle de arquitectura | `PLAN/02_ARQUITECTURA.md`; los §§ A24 a A27 mandan sobre lo anterior |
| Una ficha por elemento, con sus estados | `PLAN/fichas/<ID>.md` (es el plan: si choca con el código, vale el código y se dice) |
| La interfaz de hoy, entera | `app/centro/static/app.js` (1.339 líneas), `app.css` (495), `app/centro/templates/index.html` |
| Medidas | `MEDICIONES.md` |
| Despliegue y vuelta atrás | `despliegue/DESPLIEGUE.md`, `despliegue/desplegar.sh` |

`INTERFAZ_V2.md` describe la maqueta de noviembre, con cosas que no se construyeron: **no vale como inventario**.
Las carpetas `n8n/copias/`, `H0/` y las exportaciones de n8n están fuera de git y solo existen en este ordenador.

---

## 1. La idea del diseño

**El plano de líneas de una sala de control.** Cada proyecto es una línea de color; cada ejecución, una
estación en su hora; una raya blanca marca el «ahora». A la izquierda de la raya, lo que ha salido; a la
derecha, lo que saldrá. El rojo solo significa una cosa: **te toca**.

Formas, siempre las mismas en toda la app:

| Forma | Significa |
|---|---|
| Círculo blanco | Salió bien |
| Círculo hueco del color de la línea | Saldrá |
| Círculo blanco que late | En curso |
| Círculo rojo con aspa | Falló |
| Círculo rojo con «!» | Sin señal: tenía que salir y no salió |
| **Rombo** rojo | Una revisión: lo miras tú. **Redondo = lo hace la máquina; rombo = lo haces tú** |

**Dos niveles de menú**, que es lo que más ha gustado:

1. **Arriba, lo común:** Hoy · Mandos · Avisos · Registro, más buscar (lupa) y ajustes (rueda).
2. **Debajo, los tres proyectos**, como tres botones grandes con su emblema, su nombre, una frase de estado y,
   si hay algo, un número rojo: Cerveza (una chapa con su copa), MONEYS (un saco con el €), Transcribir (una casete).

En el móvil, lo común baja a una barra de pulgar de cuatro botones y los proyectos se quedan arriba.

**Qué arregla respecto a la de hoy** (vista en local el 10/12 a 1366×768 y a 390×844):

- Hoy hay cinco filas de cabecera (título, buscador, pestañas, contadores, vistas) antes del primer dato.
- La tabla de 32 procesos mezcla lo que pide atención con lo que nunca la pedirá (núcleos, receptores, pruebas).
- Los nombres son los de n8n («6. SQL (Sheet -> web)»), y las notas, técnicas («hasta H0-a (§ A6.3)»).
- Protocolo, Guía y Enviar son de un solo proyecto, pero están mezclados con las vistas generales; en el móvil,
  la Guía está escondida en «Más».
- La guía no dice **qué falta para poder cerrar** el mes.

---

## 2. Decisiones firmes: no se vuelven a preguntar

De Nieto, entre el 20/11 y el 10/12/2026:

- **P1** Lo que necesita el portátil queda en cola. Objetivo: no depender de él.
- **P2** Solo la suscripción de Claude. Nada nuevo con API de pago.
- **P3** App propia en Oracle. El formulario de Transcripciones es una pestaña que envía al mismo webhook.
- **P5** Solo entra Nieto. **P8** Tres proyectos.
- **P6** Los avisos suenan **desde la app**; Telegram se puede silenciar sin perder nada.
- **P10** Los interruptores se quedan como Nieto los deje: ninguna rutina ni botón los cambia por su cuenta, salvo P17: un protocolo enciende lo que necesita y después lo deja como estaba (`02` § A29).
- **P11** Android con Chrome. **La huella, solo en el Android**; en el ordenador se confirma con la contraseña.
- **P12 a P14** Los bloqueos de MONEYS viven en el Centro; se saltan con un desbloqueo confirmado que dice el
  riesgo, vale una vez y queda en el Registro.
- **P15** **Ningún dato de Splitwise** se guarda en el servidor ni se enseña: ni importes ni textos.
- **P16** **Cada ejecución de cualquier fase abre una «Revisión fase X»** que hay que cerrar antes de la siguiente.
- **MONEYS se lanza siempre por su Lanzador v2**, nunca llamando a sus fases directamente. La fase IV queda fuera.
- **La guía no mira Splitwise ni el Sheet**: sabe lo que se lanza desde el Centro y lo que Nieto le diga.
- **El Centro no se ocupa de nada anterior al 01/11/2026.**
- **«La playa» nunca sale en el producto**: ni en pantallas ni en avisos. Es un nombre entre Nieto y Claude.
- De la interfaz: estructura, iconos y emblemas aprobados; siempre en claro al abrir; a todo el ancho en el ordenador.
- **Autonomía total en n8n** desde el 09/12/2026, con las salvedades del § 0.4.

---

## 3. Lo que no se puede romper

El servidor ya cumple todo esto. La pantalla nueva tiene que seguir respetándolo.

1. **Confirmar cada acción.** La primera llamada recibe un `403` con `accion` y `parametros`; la pantalla pide la
   huella o la contraseña y repite la llamada con la cabecera `X-Permiso`. El permiso vale una vez, 5 minutos y
   solo para esos datos. Tres contraseñas mal seguidas cierran la sesión. **Qué acción lo pide lo dice el
   servidor, no la pantalla**: se llama, y si contesta 403 con `accion`, se confirma (función `conHuella`).
2. **Decir antes lo que va a pasar**, en la misma hoja: qué hace, su riesgo y su lista de efectos.
3. **Interruptores como los deje Nieto.** Encender un flujo con cambios sin publicar los publica: aviso propio.
4. **MONEYS sin detalle** (P15), tampoco en el navegador.
5. **Los bloqueos los decide el servidor.** La pantalla pinta el motivo y el riesgo que le llegan.
6. **Una revisión no se cierra nunca sola.**
7. **No se inventa dato.** Si es viejo, se dice con su hora; si no hay, «sin dato». Sin porcentajes: los flujos no
   emiten avance. «Claude en línea» no existe.
8. **Solo archivos propios.** Sin estilos ni scripts dentro del HTML, sin nada de otros dominios, sin `innerHTML`.
9. **Android con Chrome**: botones de 44 px o más, una mano, contraste al sol.
10. **Accesible**: foco visible, Escape cierra, nombres para el lector, menos movimiento si el sistema lo pide.
11. **La voz**: español sencillo, segunda persona.
12. **Nada de listas de procesos escritas a mano.** Un proceso nuevo entra por su archivo en `config/procesos/` y
    tiene que aparecer solo. Lo que se puede lanzar, sus parámetros y el motivo si no, vienen del servidor
    (`lanzable`, `parametros`, `motivo_no`). La maqueta sí los tiene a mano: **no copiar su lista**.

---

## 4. Las pantallas

Para cada una: qué se ve, qué cambia respecto a hoy y por qué, móvil y escritorio, y de dónde sale el dato.

Anchos: móvil hasta 620 px; barra de pulgar hasta 900; dos columnas desde 1081; tres desde 1240; letra y figuras
mayores desde 1700. Son los de la maqueta, comprobada sin desbordes a 360, 720, 1100, 1260, 1366, 1920 y 2560 px
**en claro**. En oscuro solo se midió una versión anterior, y **no se ha probado en un Android real**.

### 4.0 Armazón

- **Franja roja** arriba del todo cuando no hay conexión o el dato es viejo, con la hora de la última lectura buena.
- **Campo** verde botella: menú común, proyectos, y el titular de cada vista (h1 grande y una frase).
- **Cuerpo** blanco, a todo el ancho, en columnas.
- **Aviso flotante** (`.avisa`): el de éxito se va solo; el de error se queda hasta cerrarlo, como hoy.
- **Hojas** (`dialog`): en escritorio, panel lateral derecho de 480 px; en el móvil, suben desde abajo (88 % de alto).
- Direcciones: `#hoy`, `#mandos`, `#avisos`, `#registro`, `#cerveza`, `#moneys`, `#transcribir`. Las viejas siguen
  valiendo: `#procesos`→hoy, `#protocolo`→cerveza, `#guia`→moneys, `#enviar`→transcribir.
- Número rojo de Avisos: avisos `nuevos`. Número de cada proyecto: fallos, sin señal y revisiones abiertos.

### 4.1 Entrada

Fondo verde y el símbolo grande, un mando de tres posiciones. Al entrar, el mando gira y se encienden sus tres arcos.

- **Móvil:** «Entrar con la huella»; debajo, «Usar la contraseña». **Escritorio:** la contraseña directamente.
- La maqueta **no tiene** el campo de contraseña, los errores ni el registro de la llave: hay que dibujarlos con
  `.envio`, `.btn` y el texto rojo claro sobre verde. Estados: contraseña mal, demasiados intentos, sin llave
  registrada, llave cancelada, navegador sin llaves, sesión cerrada por tres fallos, y «Registrar la huella de
  este móvil» tras entrar con contraseña.
- La animación dura un segundo: que **no retrase** la carga. Los datos se piden mientras gira.

### 4.2 Hoy (sustituye a Procesos)

- **Titular:** «Dos cosas te esperan» o «Todo va a su hora», con una frase que las nombra.
- **El día dibujado** (Anexo D), con las tres líneas. Tocar una estación abre la ficha; tocar un emblema, su proyecto.
- **Te toca:** tarjetas con fondo rojo suave y **un botón que resuelve**: Lanzar ahora, Reintentar o Revisar.
- **Ahora y después:** lo que corre, con sus minutos, y las cuatro próximas salidas. **Ya ha salido:** lo último de hoy.
  «Ver el día entero» amplía las dos.
- **Motores** (n8n, Claude en la nube, portátil) y **Apagados**, con su interruptor al lado.

*Por qué:* la pregunta de Nieto al abrir es «¿tengo que hacer algo?», no «¿qué 32 procesos hay?».

*Qué pasa con la tabla de 32 procesos:* los contadores que filtran, la tabla y las dos densidades desaparecen como
pantalla. Sus procesos están todos en **Mandos** (por proyecto) y en **Buscar**. Se pregunta (P-4).

*Dato:* `/api/procesos` (estado, motivo, próxima, último), `/api/salud`, y el dibujo necesita `/api/dia` (§ 5).

*Móvil:* el dibujo mide 164 px y solo rotula las horas 0, 6, 12, 18 y 24; los nombres están en las listas de debajo.

### 4.3 Mandos

- **Arriba, «Publicar las fotos de una colección»:** elegir colección y un botón. Sus cinco pasos se dibujan como
  una ruta: Importar → Identificar → Dar de alta → Enriquecer → Publicar.
- **Hay una segunda rutina que la maqueta no tiene: «RAMA LOTE completa»**, la misma sin el primer paso y sin
  colección, para fotos que ya están en PDT LISTAR. Propuesta: **un solo módulo**, donde el selector lleva las
  colecciones y una opción más, «Lo que ya está en PDT LISTAR»; al elegirla, la ruta enseña cuatro pasos. Las
  rutinas llegan de `/api/rutinas`: si mañana hay una tercera, debe salir sola como otro módulo.
- **Debajo, los interruptores**, agrupados por proyecto: interruptor, nombre, cuándo sale y botón de lanzar.
  Cada grupo tiene el suyo (encendido, apagado o **mixto**) y arriba está «Encender/Apagar todos».
- Los receptores de errores llevan candado. Las tareas de Claude no tienen interruptor, **salvo la identificación de
  PDT LISTAR**, cuyo horario (06:30) lleva el Centro y se enciende aparte (`/api/horarios/…`).
- «Dentro de otros flujos» (núcleos, RAMA UNIDAD) y «Pruebas»: un desplegable cerrado al final de su grupo.

*La rutina, entera* (la maqueta solo enseña el caso feliz). Estado en `ejecucion.estado`: `curso`, `parada`,
`cancelada`, `fin`. Todo esto existe hoy y hay que conservarlo:

| Momento | Qué se ve |
|---|---|
| Al tocar Publicar | La comprobación previa (`/comprobar`): verde, aviso o rojo por paso. Con un rojo (algo sin conectar) no se puede empezar. Lo apagado no bloquea: dice que lo encenderá y que después lo deja como estaba (P17) |
| En marcha | El paso en curso, con el texto del servidor («Enriqueciendo · tanda 2 · 14 hechas»). Se puede salir y volver. Botón Cancelar |
| Parada | El paso en rojo con su motivo, «Reintentar desde aquí» y «Ver en n8n» |
| Terminada | Las sumas. Si hubo algo `parcial`, «Terminada con avisos», y cuáles |
| Cancelada | Hasta dónde llegó. Lo que ya corre en n8n no se para: decirlo |

*Tiempo:* medido, **8 min 32 s con 3 fotos** (M-58, 10/12/2026). No copiar «de 40 a 90 minutos».

*Todos a la vez:* la hoja enumera los que cambian y los excluidos; el resultado se da **flujo a flujo**, con los que
fallaron y «Reintentar esos». Va a uno cada medio segundo: mientras, el interruptor queda en mixto y ocupado.

### 4.4 Avisos

- Tarjetas con su botón, en dos apartados: **Abiertos** y **Todos**. Al lado, **Qué suena**.
- Se conserva lo de hoy: nuevo, visto y resuelto; agrupados con su número («×3 en 30 min»); «Marcar resuelto»,
  «Reabrir», «resuelto solo a las 14:10». Con más de 8 avisos, aparece el filtro por tipo. El botón de cada aviso lo dice el servidor (`boton`, § 9).
- Una revisión abre **la misma hoja** desde aquí, desde la ficha y desde MONEYS.
- **Qué suena** tiene hoy **diez reglas de tres valores** (suena, en silencio, solo Registro) más «silencio de 23:00
  a 08:00», donde los graves suenan igual. La maqueta las simplifica a cinco interruptores. Propuesta: las diez,
  en tres grupos (Fallos, Te toca, Informativos), con un selector de tres posiciones `.segm`.

### 4.5 Registro

Lista por días con hora, emblema y frase. Sin botones, salvo «Ver en n8n» donde haya enlace. Se guardan 90 días;
la API devuelve 200 líneas. En el ordenador, en varias columnas de lectura.

### 4.6 Cerveza

Pestañas **Errores · Su día · Flujos**. Arriba, su línea del día y el botón «Publicar fotos».

- **Errores** junta lo que hoy está separado: los flujos que han fallado (se relanzan) y las piezas pendientes del
  Sheet (Protocolo), con filtro Por revisar / Por identificar y los días que llevan.
- **Ficha de una pieza:** qué pasó, qué hacer, abrir su fila y su foto.
- **Por qué están aquí** y **Para vaciar la lista** (Identificar, Barrido).
- Hay que añadir lo que la maqueta no tiene y la API sí da: piezas **nuevas** marcadas, **errata**, **estados que no
  conozco** («publcado»), las que **han salido** y el historial, «de antes del Centro», **«Leer el Sheet ahora»** con
  su espera, el error de lectura, y la hora real.
- Los textos de causa y qué hacer vienen del servidor (`grupos[].causa`, `que_hacer`): no se escriben en la pantalla.
- El enlace a la web de la colección, que hoy está en la cabecera del proyecto, va en el titular.

### 4.7 MONEYS

Pestañas **El ciclo · Flujos**. La pantalla que más ha confundido a Nieto: el 10/12 dio por buena una revisión y no
encontraba cómo cerrar el mes. **Regla de oro: el titular dice siempre en qué punto está el mes y qué falta para
cerrarlo.**

- **La ruta del mes**, dibujada. Redondo, lo hace la máquina; rombo, lo miras tú.
- **Un botón principal**, el del paso que toca, y **Actualizar siempre a la vista**: lanza la fase II y la III
  seguidas. Si hay una revisión abierta, lleva candado y, al tocarlo, enseña el riesgo.
- **Qué mirar** en la revisión abierta y **«¿Algo no cuadra?» → Rechazar**.
- **Bloqueado por ahora:** cada cosa bloqueada, su motivo y «Ver el riesgo».
- **Meses:** los abiertos, con su paso, y el último cerrado.
- Se conserva de hoy: «Está hecha», «No está hecha» y «Quitar lo que dije»; elegir **de qué mes es el CSV** cuando hay
  varios abiertos; reabrir el último mes; los lanzamientos por Telegram, que salen sin mes; una revisión sin mes; la
  fase por rehacer, con su nota; y el permiso de salto ya concedido, con su hora (dura 10 minutos).
- El enlace al panel de MONEYS va en el titular.

**«Qué falta para cerrar»** (propuesta, sale de `/api/ciclo` sin tocar el servidor): una frase con lo que no esté
en `revisada`. Ejemplos: «Para cerrar diciembre falta: actualizar y su revisión», «Diciembre acaba el día 31: hasta
entonces no se puede cerrar», «Todo revisado: ya puedes cerrar diciembre».

**Las tres revisiones.** La maqueta tiene siete pasos: Fase I → Revisión 1 → Fase II → Revisión 2 → Fase III →
Revisión 3 → Cerrar. **El servidor de hoy tiene dos fases y dos revisiones** (CSV y ACTUALIZAR). Es el choque
principal: § 6, C-1. La ruta se dibuja con las fases que mande el servidor, así que el cambio de cinco a siete pasos
no debe pedir rehacer la pantalla.

| Fase del servidor | Se pinta |
|---|---|
| `pendiente` | Vacío, o «te toca» si es el `siguiente` |
| `en_curso` | Blanco, latiendo |
| `por_revisar` | La máquina, hecha; su rombo, en rojo |
| `revisada` | Los dos llenos |
| `rehacer` | El círculo en rojo, con la nota |

### 4.8 Transcribir

- Un campo grande para pegar el link y el botón. Pestañas **Links · Flujos**.
- Se conserva: **Pegar**, **Forzar Whisper** (no usar los subtítulos), el aviso de link repetido con «Enviar otra
  vez», el motivo si la cola lo rechaza, y el flujo de la cola apagado con «Encender».
- **Lo que no se puede enseñar todavía:** el avance de cada link en cuatro pasos y los números de la cola. El Centro
  solo sabe que el envío llegó a Notion: cada link dice «En la cola de Notion», «Rechazado: motivo» o «No llegó».
- «Abrir la cola en Notion»: pedir la dirección a Nieto (P-7).

### 4.9 Hojas

| Hoja | Lleva |
|---|---|
| **Ficha de un proceso** | Si falla, la causa arriba en rojo. Para qué sirve. Lanzar, Reintentar o el motivo por el que no se puede. Ver en n8n. Su interruptor. Cuándo, próxima, última, motor, nombre en n8n. Los últimos siete días |
| **Confirmar** | Qué hace, riesgo («Ojo.»), efectos, y huella o contraseña. Con la contraseña: campo, error y cuántos intentos quedan |
| **Lanzar con datos** | Lista, número o archivo `.csv` (2 MB), según `parametros` |
| **Revisión** | Qué mirar, Dar por buena, Rechazar con **nota obligatoria** (500 caracteres; recordar que no se copien importes) |
| **Bloqueo** | Motivo, riesgo y saltarlo, con confirmación |
| **Pieza** | § 4.6 |
| **Buscar y lanzar** | Todos los procesos, por su nombre corto, el de n8n, proyecto o motor. Tecla «/» |
| **Ajustes** | Tema, qué suena, llaves (ver, registrar, revocar), motores y vigilante, cerrar sesión |

### 4.10 Estados de la propia pantalla

| Estado | Cómo se ve en la v3 |
|---|---|
| Cargando | El campo verde y las líneas vacías. **No está en la maqueta**: sin destellos, tres filas grises fijas |
| Vacío | `.vacio`: «Nada te espera», con el visto verde |
| Vacío por filtro | Frase y «Quitar el filtro» |
| n8n no responde | Franja roja: «n8n no contesta. Esto es de las 13:08». Se ve todo; lanzar y encender, desactivados |
| Sin conexión | Franja roja y todo desactivado menos leer |
| El Centro no responde | Franja roja, con «Reintentar» |
| Solo lectura, o solo interruptores | Franja **gris**, no roja, con el texto del servidor. Botones desactivados |
| Datos simulados (local) | Franja gris fina: «Datos de ejemplo» |
| Sesión caducada | A la entrada, y al volver, donde estaba |

### 4.11 Del toque al resultado

Las acciones tardan. Al tocar: la hoja pasa a «Enviando», se cierra y sale «Fotos web: enviado». La estación aparece en
la línea latiendo cuando el servidor la da por `en_curso`, no antes. Si el puente no contesta en 60 s, el servidor
manda un error, y se enseña como tal. Salir y volver no pierde nada, porque el estado vive en el servidor.

### 4.12 Tabla de cobertura

Lo que se puede hacer hoy y dónde queda. Todo lo de esta tabla es la lista de comprobación final. «Falta» = la maqueta
no lo dibuja y hay que resolverlo con sus componentes.

| Hoy | En la v3 | Maqueta |
|---|---|---|
| Entrar con contraseña / con huella | Entrada | Contraseña y errores: falta |
| Registrar la llave del móvil | Tras entrar, y en Ajustes | Falta |
| Ver los 7 estados de cada proceso | Hoy, Mandos, ficha y Buscar | Sí |
| Contadores que filtran por estado | **Desaparecen**: lo grave está en «Te toca» | P-4 |
| Filtrar por texto | Buscar | Sí |
| Vista tabla / grupos, densidad | **Desaparecen** | P-4 |
| «Requiere tu atención» | Hoy, «Te toca» | Sí |
| Próximas ejecuciones | Hoy, «Ahora y después», y el dibujo | Sí |
| Ver último resultado, horario y log | Ficha | Sí |
| Lanzar y reintentar (con o sin parámetros) | Mandos, ficha, «Te toca», Buscar | Parámetros: falta |
| Motivo de no poder lanzar | Ficha y botón desactivado | Falta |
| Rutina: comprobar, empezar, seguir, cancelar, reintentar | Mandos | Solo el caso feliz |
| Segunda rutina (PDT LISTAR) | Mandos, mismo módulo | Falta |
| Interruptor de un flujo | Mandos, ficha, «Apagados» | Sí |
| Cambios sin publicar, versión desconocida | Aviso en la fila y en la confirmación | Falta |
| «Todos», global y por proyecto, con mixto | Mandos | Sí; el resultado uno a uno, falta |
| Excluidos de «todos» y candados | Mandos, dicho en la fila | Candados sí; excluidos, falta |
| Horario de la identificación | Mandos, interruptor en su fila | Falta |
| Avisos: abrir, resolver, reabrir, agrupados, por tipo | Avisos | Resolver, reabrir y tipo: falta |
| Qué suena (10 reglas × 3) y silencio de noche | Avisos, y en Ajustes | Simplificado: P-5 |
| Revisión: buena o rechazada con nota | La misma hoja desde tres sitios | La nota: falta |
| Protocolo: lista, nuevos, erratas, desconocidos, salidos | Cerveza, Errores | Solo la lista |
| Leer el Sheet ahora; abrir Sheet y foto | Cerveza | «Leer ahora» y foto: falta |
| Guía: siguiente paso y fases por mes | MONEYS, El ciclo | Sí, con un mes |
| Varios meses abiertos | MONEYS: el más antiguo, dibujado; los demás, en «Meses», y al tocarlos se cambia | Falta |
| Subir el CSV con su mes | MONEYS | Elegir mes: falta |
| Actualizar un mes | MONEYS y Mandos | Sí |
| Saltar un bloqueo | MONEYS, «Ver el riesgo» | Sí |
| Está hecha / No está hecha / Quitar lo que dije | MONEYS, en el menú de la fase | Falta |
| Cerrar y reabrir el mes | MONEYS | Sí |
| Lanzado por Telegram; revisión sin mes | MONEYS, al pie de la ruta | Falta |
| Enviar un link; Pegar; Forzar Whisper; repetido; rechazado | Transcribir | Solo enviar |
| Últimos enviados | Transcribir, Links | Sí, con el estado real |
| Registro | Registro | Sí |
| Tema claro, oscuro, sistema | Ajustes | Sí |
| Ver y revocar llaves; cerrar sesión | Ajustes | Llaves: falta |
| Salud de cada motor y vigilante | Hoy, «Motores», y Ajustes | Vigilante: falta |
| Pestaña «Pruebas» (`CM · PRUEBA`) | Mandos, desplegable al final | Falta |
| Enlaces a la web de la colección y al panel MONEYS | Titular de cada proyecto | Falta |
| Estados de la propia pantalla | § 4.10 | Solo vacío, sin resultados y sin conexión |

### 4.13 Móvil y escritorio, pantalla a pantalla

| Pantalla | Móvil (hasta 620 px) | Escritorio | Por qué cambia |
|---|---|---|---|
| Armazón | Cuatro botones en la barra de pulgar; los proyectos, arriba, con emblema y nombre, sin frase | Menú común en una fila con buscar y ajustes; los proyectos, a un tercio del ancho cada uno, con su frase | Dos niveles claros en vez de dos filas de pestañas iguales |
| Entrada | Botón de huella | Campo de contraseña con el foco puesto | Cada aparato confirma con lo suyo |
| Hoy | Dibujo bajo y sin rótulos; después «Te toca», con el botón **debajo** del texto; listas; motores al final | Dibujo a todo el ancho; tarjetas y listas en dos o tres columnas; a la derecha, Motores y Apagados | Lo primero es qué te espera |
| Mandos | Los cinco pasos en horizontal, solo icono y nombre; interruptores en una columna | Ruta con su detalle; Cerveza, dos tercios; MONEYS y Transcribir, el otro | Lanzar y encender, juntos |
| Avisos | Tarjetas en una columna; debajo, «Qué suena» | Tarjetas en rejilla; a la derecha, «Qué suena» | Cada aviso trae su botón |
| Registro | Una columna | Columnas de 460 px | Se lee de un vistazo |
| Cerveza | Piezas en una columna, con la etiqueta reducida a su icono | Piezas en rejilla; a la derecha, causas y atajos | Fallos y piezas, juntos: los dos piden algo |
| MONEYS | La ruta, **en vertical**; encima, el botón principal y Actualizar en la misma fila | La ruta, de lado a lado; a la derecha, los meses | Se ve qué falta para cerrar |
| Transcribir | Campo y botón, uno sobre otro | En una fila; links en rejilla | Pegar y enviar, sin más |
| Hojas | Suben desde abajo | Panel lateral derecho | La misma hoja, se abra desde donde se abra |

---

## 5. Lo que pide la v3 y hoy no da la API

Todo es **solo lectura** y sale de datos que el Centro ya guarda, salvo lo marcado. No hay que tocar n8n.

| # | Falta | Hoy hay | Propuesta |
|---|---|---|---|
| A-1 | **El día entero**: cada ejecución con inicio, fin y estado, y **todas** las salidas que quedan | `proxima` es una sola; `/api/actividad` da finales, no inicios, y mezcla acciones de Nieto | `GET /api/dia?fecha=`: une `ejecuciones` (tiene inicio y fin), `eventos` y `lanzamientos` (Claude) con las horas de `cron.siguiente()` repetido. Devuelve `ahora` del servidor |
| A-2 | **Los últimos 7 días** de un proceso | Nada | En el mismo módulo, `GET /api/procesos/<id>/dias`: por día, bien, fallo, sin señal o no tocaba |
| A-3 | **Nombre corto y para qué sirve**, en llano | `nombre` es el de n8n; `nota`, técnica | Campos `corto` y `para_que` en cada `config/procesos/*.yaml` (textos en el § 10), con el de n8n si faltan. La `nota` no se enseña |
| A-4 | **Qué avisar al encender** o apagar | El texto va en `app.js`, sin distinguir | Campos opcionales `ojo_encender` y `ojo_apagar` |
| A-5 | **Último uso de Claude** en la nube | No | `MAX(ocurrido_en)` de los procesos `claude-nube`; en `/api/salud` |
| A-6 | **Desde cuándo está encendido o apagado** | `flujos_encendidos.desde`, solo al encender | Opcional. No bloquea |
| A-7 | **Nombre del vídeo** y avance de cada link | `entrada`, `origen`, `en`, `resultado`, `motivo` | El avance exige leer Notion: tramo 4. Mientras, se enseña el link |
| A-8 | **Cola de Notion** en números | Nada | Igual: tramo 4 |
| A-9 | **Tres fases y tres revisiones** | Dos y dos | § 6, C-1 |
| A-10 | **Portátil encendido o apagado** | Nada: no hay agente | Tramo 4. Hoy se dice «Sin agente» |

Cuidado con A-1: `ejecuciones` incluye los flujos que corren dentro de otros y los que se disparan solos (correo,
bots). En el dibujo van **solo los procesos con hora y lo lanzado por Nieto**; los demás, en el Registro.

---

## 6. Donde choca el diseño, y qué recomiendo

No he resuelto ninguno por mi cuenta. Los marcados **P** van a Nieto (§ 8).

### C-1 · Las tres revisiones de MONEYS — **P-1**

**El choque.** Tres decisiones de Nieto que no encajan: P16 (cada ejecución de cada fase, su revisión), la respuesta a
Q-M13 del 09/12 («una sola Revisión actualizar», porque ACTUALIZAR hace II y III seguidas) y lo que pidió aquí al
ver la maqueta («3 revisiones en resumen», una tras consolidar). El servidor está hecho según Q-M13.

**Recomiendo** hacerlo en dos pasos, porque lo que pide es lo último y encaja con P16:

1. **Con la interfaz nueva:** la ruta pinta lo que hay (CSV → Revisión → Actualizar → Revisión → Cerrar). Nada se finge.
2. **Último trozo, aparte:** las tres.
   - ACTUALIZAR abre al acabar **dos** revisiones, la de la II y la de la III (la opción b de Q-M13). Toca
     `revisiones.py` (`ABREN`), `ciclo.py`, `config/ciclos/moneys-mensual.yaml` y sus pruebas. Sin tocar n8n.
   - **Consolidar** y **Exportar** sueltos, cada uno con la suya. Esto sí toca n8n: la entrada «Orden del Centro» del
     Lanzador v2 (hoy acepta `csv` y `actualiza`), el catálogo de `CM · PUENTE` y `lanzar.bloqueo_guia`, que hoy los
     rechaza. Con copia previa y probado con datos fijados. `/consolida` y `/exporta` ya existen por Telegram.

### C-2 · Tema — **decidido**

`app.css` arranca en oscuro y sigue al sistema. Nieto quiere **claro siempre**. Se cambia el valor por defecto; el
oscuro (verde, no negro) y «el del móvil» quedan en Ajustes. Van también a claro `color-scheme`, `theme-color` y el manifiesto.

### C-3 · La política de seguridad — **hay solución, medida**

La maqueta usa `innerHTML`, `<style>`, `style=""` y Google Fonts: **nada de eso vale en el Centro**. La cabecera es
`default-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'`. No hay que aflojarla:

| La maqueta | En el Centro | Medido el 10/12 en la app local |
|---|---|---|
| `style="--l:…"` | `el.style.setProperty("--l", …)` | Funciona |
| `style=""` en el HTML o en `innerHTML` | Clases | Bloqueado |
| `<style>` | Archivo `.css` propio | Bloqueado si se inserta |
| Iconos con `innerHTML` | `DOMParser` como SVG e `importNode`, como hace `ico()` hoy | Funciona |
| `light-dark()` | Igual | El navegador integrado lo admite; en el Android de Nieto, sin comprobar |
| Google Fonts | Sofia Sans y Sofia Sans Semi Condensed (licencia OFL) en `static/`, en `woff2` | Hipótesis: `default-src 'self'` las cubre |

Si el `light-dark()` fallara en su móvil: dos bloques de variables, como ahora. Bajar las fuentes es una descarga:
decir a Nieto el archivo, el origen y el tamaño antes.

### C-4 · Lo que la maqueta enseña y todavía no existe

| Dice la maqueta | Qué hacer ahora |
|---|---|
| «Puedes cerrar la app: te avisa al terminar» | Quitar «te avisa». Sí es verdad que **sigue sola**: «Puedes cerrar la app: sigue sin ella» |
| «O usa “Compartir” desde YouTube o X» | Quitar |
| «Portátil: apagado desde las 10:00», «lo recogerá al encenderlo» | «Portátil: sin agente». Sus tres tareas (armonización 1 y 2, protocolo de marcas) **no ofrecen lanzar**, y la ficha dice por qué: hoy nadie recoge esa cola. **P-6** |
| Avance de cada link, números de la cola | § 4.8 |
| Aviso «Transcripción lista» | Quitar: la regla de hoy es «Transcripción rechazada» |
| «Suena» en los avisos | Suena con la app abierta. Con ella cerrada, en el tramo 4: decirlo en «Qué suena» |

### C-5 · Datos de la maqueta que no son verdad

La maqueta lleva ejemplos del 08/01/2027. Lo real: RAMA LOTE corre **cada día a las 08:00** (no cada hora);
9B corre a las 00:00; la identificación tiene hora, 06:30, si Nieto la enciende; **el CSV no dice su mes**, lo elige Nieto;
rechazar pide nota; ni cerrar o reabrir el mes, ni cerrar una revisión, ni «Está hecha» piden huella en el servidor.

### C-6 · El icono de la app — **P-3**

Es nuevo: un mando con tres posiciones, en lugar de la fila con interruptor. Hay que regenerar `identidad/` y
`static/iconos/` (favicon, 192, 512, maskable, monocromo, apple) desde el Anexo C y pasar `test_iconos.py`. En el
Android, el icono instalado puede tardar en cambiar o pedir reinstalar: hipótesis.

### C-7 · Marco con compilación — **no hace falta**

Sigo la recomendación del traspaso: JavaScript y CSS a mano, sin marco. La maqueta entera son 85 KB así. Se conserva el
servidor y la API; se rehacen la pantalla, el estilo y la plantilla.

---

## 7. Orden de construcción

La v3 crece **al lado** de la actual, en `/v3`, con sus propios archivos. Producción no cambia de cara hasta el
trozo 9, y volver atrás es volver a la portada de antes. Cada trozo se puede desplegar solo.

**Estado (11/12/2026):** hechos del 1 al 10 (el 10, en `PLAN/02_ARQUITECTURA.md` § A28). Nieto dijo «cambia»: la v3 está en `/`, la de antes en `/clasica` (con enlace en Ajustes) y
`/v3` lleva a la portada.

**Hecho el 11 (28/12/2026):** con el OK de Nieto se quitan la interfaz de antes, sus archivos y el enlace de Ajustes; `/clasica` lleva a la portada.

| # | Trozo | Hecho cuando |
|---|---|---|
| 1 | **Base.** Ruta `/v3` con su plantilla; `v3.css`, `v3.js`, `v3-iconos.js`; fuentes; variables, iconos, emblemas; franjas de estado; claro por defecto | `/v3` abre en el ordenador y en el Android, en claro, sin ningún aviso de CSP en la consola, y `/` está igual |
| 2 | **Armazón y entrada.** Menús, barra de pulgar, direcciones viejas y nuevas, hojas, aviso flotante, contraseña, huella, llaves | Se entra y se confirma una acción de prueba (`CM · PRUEBA-SUB`) de las dos maneras |
| 3 | **Servidor de lectura.** A-1 a A-5, con pruebas | `/api/dia` cuadra con lo que enseña n8n ese día |
| 4 | **Hoy** y la ficha | «Te toca» coincide con «Requiere tu atención» de la actual |
| 5 | **Mandos**, con las dos rutinas y todos sus estados | `CM · PRUEBA` se enciende y se apaga; en local, rutina entera, parada, reintentada y cancelada |
| 6 | **Avisos, Registro y la hoja única de revisión** | Se cierra una revisión desde los tres sitios (en local) |
| 7 | **Cerveza y Transcribir** | Mismos códigos que Protocolo; un link repetido pregunta |
| 8 | **MONEYS**, con las dos revisiones de hoy | Recorrido completo del mes en local: CSV, revisión, actualizar, revisión, cerrar, reabrir, saltar un bloqueo, rechazar |
| 9 | **El cambio.** La v3 pasa a `/` y la actual a `/clasica`; icono y manifiesto nuevos | Nieto recorre la tabla del § 4.12 en producción, en los dos aparatos |
| 10 | **Las tres revisiones** (C-1), si Nieto dice que sí | Tres revisiones tras un mes de prueba con datos fijados |
| 11 | **Limpieza.** Se retira `/clasica` y sus archivos | Dos semanas sin volver a ella, y con el OK de Nieto |

**Detalles que se olvidan:**

- `version_estaticos()` solo mira los archivos que están **directamente** en `static/`. Los archivos de la v3, ahí; las
  fuentes pueden ir en subcarpeta si su nombre no cambia nunca de contenido.
- `test_la_pagina_no_lleva_scripts_en_linea` vigila `/` y `/static/app.js`. **Hay que ampliarla** a `/v3` y a sus archivos.
- Se aprovechan del `app.js` de hoy, tal cual: `h()`, `agrega()`, `vacia()`, `api()`, todo WebAuthn (`opcionesCrear`,
  `opcionesFirmar`, `aJSON`, `registrarLlave`), `conHuella()`, `fmtH`, `fmtDia`, `guarda`/`lee`. Están probados con la
  llave real del Android.
- Si la v3 repinta con cada sondeo, se pierden el foco, el texto a medio escribir y la posición: repintar solo si el
  dato cambió (hoy ya es así) y nunca con una hoja abierta o un campo con el foco.
- Las horas, siempre en `Europe/Madrid`, y el «ahora» del dibujo, con la hora del servidor.

---

## 8. Preguntas para Nieto

Todas juntas, antes de empezar. Si no contesta alguna, vale la recomendación, y se le dice.

**Contestadas el 10/12/2026: «Sí, a todo».** Vale la recomendación en las ocho. De la P-7 falta el enlace: hasta que
Nieto lo pegue, Transcribir no lleva el botón «Abrir la cola en Notion».

| # | Pregunta | Recomiendo |
|---|---|---|
| **P-1** | MONEYS: contestaste «una sola revisión» para Actualizar y después pediste tres. ¿Van las tres? | **Sí, las tres**, como último trozo. Hasta entonces, la pantalla enseña las dos que hay |
| **P-2** | Cuando pulses Actualizar, la II y la III salen seguidas y te deja dos revisiones a la vez. ¿Te vale? | **Sí.** Si prefieres parar en medio, usas Consolidar y luego Exportar |
| **P-3** | ¿Cambio también el icono de la app por el mando de tres posiciones? | **Sí**, junto con el cambio de portada |
| **P-4** | Desaparecen la tabla de los 32 procesos, sus contadores y la densidad. Todo sigue en Mandos y en Buscar. ¿Los echas de menos? | **Quitarlos.** Si en dos semanas los echas en falta, vuelven como «Ver todos» dentro de Hoy |
| **P-5** | Qué suena: ¿las diez reglas con tres posiciones, o cinco interruptores como en la maqueta? | **Las diez**, en tres grupos: con cinco perderías «solo Registro» |
| **P-6** | Las tres tareas del portátil no las recoge nadie todavía. ¿Las escondo o las enseño sin botón? | **Enseñarlas sin botón**, con el motivo |
| **P-7** | ¿Cuál es el enlace de la cola de Notion? | Pegarlo en el chat: se guarda en la configuración, no en la pantalla |
| **P-8** | ¿Te parece bien tener la nueva en `/v3` unas semanas, y la actual en la portada hasta que digas «cambia»? | **Sí** |

---

## 9. El servidor, para quien construye

Flask y SQLite, sin compilación. Tres servicios: `centro-web` (la web y su API), `centro-tareas` (cada minuto: lee n8n,
vigila, avanza rutinas, lanza horarios, crea avisos) y `centro-n8n`, el único que tiene la clave de n8n.

**No hay canal en vivo**: se pregunta cada 5 s con la pestaña a la vista. Lecturas: `{datos, leido_en, fuente_estado}`,
con `fuente_estado` `fresco`, `viejo`, `sin_dato` (Protocolo, sin leer nunca) o `sin_respuesta` (n8n). Los ajustes, las llaves y los enviados, solo
`datos`; `/api/revisiones`, `revisiones`. 🔒 = contesta 403 la primera vez y pide confirmación.

| Llamada | Cuerpo | Notas |
|---|---|---|
| `GET /api/procesos` | | `procesos[]`: id, proyecto, nombre, motor, estado, estado_nombre, cuando, motivo, proxima, candado, ultimo, revision. Y `contadores` |
| `POST /api/procesos/<id>/lanzar` 🔒 | `{parametros, ciclo_mes?}` | `202 {lanzamiento_id, estado}`. `409` si ya corre, está apagado o bloqueado (trae `bloqueo`). `ciclo_mes` («2026-12»), obligatorio con el CSV. Admite 4 MB |
| `GET /api/mandos` | | Por proyecto: `flujos`, `claude`, `sub`, `candados`. Cada uno: lanzable, motivo_no, parametros, interruptor, publicado, borrador_distinto, en_todos, programado, escribe, gasta, horario, nota. Y `todos` por ámbito: encendido, apagado, mixto |
| `POST /api/flujos/<id>/interruptor` 🔒 | `{encender, aceptar_borrador?}` | `409 borrador`: hay cambios sin publicar; se avisa y se repite con `aceptar_borrador: true` |
| `POST /api/todos/<ámbito>/interruptor` 🔒 | `{encender}` | Ámbito: `global` o proyecto. Devuelve `flujos[]` con `ok` y `motivo`, y `reintentar` |
| `POST /api/horarios/<id>/interruptor` 🔒 | `{encender}` | Solo la identificación de PDT LISTAR |
| `GET /api/rutinas` | | `pasos[]`, `parametros`, `ejecucion` (id, estado, paso, tanda, textos, sumas, parciales, motivo) |
| `POST /api/rutinas/<id>/comprobar` | `{parametros}` | `comprobaciones[]` (nivel `ok`, `av`, `ko`; `bloquea`) y `puede_empezar` |
| `POST /api/rutinas/<id>/empezar` 🔒 | `{parametros}` | `409` si ella u otra con los mismos pasos está en curso |
| `POST /api/rutinas/ejecuciones/<id>/cancelar`, `/reintentar` 🔒 | | Solo reintentar confirma |
| `GET /api/avisos?ver=sin\|todos` | | `avisos[]`, `nuevos`, `graves_abiertos`. `boton`, lo que abre: `reintentar`, `interruptor`, `salud`, `revision`, `rutina`, `protocolo` |
| `POST /api/avisos/<id>` | `{estado}` | `visto`, `resuelto` o `nuevo` |
| `GET`, `POST /api/preferencias/avisos` | `{regla, valor}` | `suena`, `silencio`, `registro`; `silencio_nocturno`: `si`, `no` |
| `GET /api/revisiones`, `POST …/<id>/cerrar` | `{resultado, nota}` | `buena` o `rechazada` (nota obligatoria, ≤ 500). `mirar[]` viene del servidor |
| `GET /api/ciclo` | | `siguiente {fase, mes, texto, tipo}`, `meses[]` con `fases[]` y sus `bloqueos[]`, `ultimo_cerrado`, `sin_mes`, `revision_sin_mes`, `cierre` |
| `POST /api/ciclo/confirmar` | `{mes, fase, valor}` | `hecha`, `no_hecha` o `null` para quitarlo |
| `POST /api/ciclo/cerrar-mes` | `{mes, cerrado}` | En orden, acabado el mes y todo revisado |
| `POST /api/ciclo/saltar` 🔒 | `{proceso, mes, regla}` | Un uso, 10 minutos, una sola regla. Después se lanza |
| `GET /api/protocolo`, `POST /visto`, `/leer` | `{codigos}` | `codigos[]`, `grupos[]`, `desconocidos`, `salidos`, `piezas`, `error`, `pedido` |
| `POST /api/enviar`, `GET /ultimos` | `{entrada, forzar_whisper, repetir}` | `409 repetido` o `apagado`; `422` con motivo; los últimos 10 |
| `GET /api/actividad` | | 200 líneas: eventos y acciones |
| `GET /api/salud` | | `motores[]`, `peor`, `ultima_lectura_n8n`, `vigilante_vivo`, `aviso_vigilante` |
| `/api/acceso/…` | | `contrasena`, `llave/opciones` y `/verificar`, `reconfirmar/…`, `llaves` (`confirma_con`: `llave` o `contrasena`), `llaves/registro/…`, `llaves/<id>/revocar` 🔒, `salir` |

**Estados de un proceso**, por gravedad: `sin_senal`, `error`, `revision`, `en_curso`, `programado`, `confirmado`,
`apagado`. Los calcula el servidor.

**Arrancar en local** (n8n, puente y Claude simulados): `python app/arrancar_local.py` → http://localhost:8020. La
contraseña sale en la terminal. `--desplazar 100` cambia los puertos; `--autenticador-prueba` prueba la huella desde el
ordenador. Se para con Ctrl+C; matarlo de otra forma deja vivos sus procesos en Windows.

**Pruebas:** `python -m pytest app -q -p no:anyio`. 231 en verde el 10/12/2026 según el traspaso; no las he pasado yo.

**Desplegar:** rama propia desde `main` → pruebas → commit → push → Claude lanza `bash despliegue/desplegar.sh`, que exige
el commit en GitHub, hace copia y pasa las pruebas en el servidor. Los archivos de `/v3` van en `app/`: entran solos.

---

## 10. Los procesos, con su texto llano

**Esto es una propuesta para `corto` y `para_que` (A-3)**, no una lista para la pantalla. Confirmar el sentido de cada
una con su flujo. «Dentro» = corre dentro de otro.

| id | Corto | Para qué sirve | Cuándo |
|---|---|---|---|
| `cerveza.importador` | Importador de colecciones | Trae las fotos nuevas de una colección a PDT LISTAR | 06:00 |
| `cerveza.identificar-lote` | Identificar PDT LISTAR | Claude mira las fotos y dice qué es cada pieza | 06:30, si está encendido |
| `cerveza.rama-lote` | Rama lote | Da de alta en el Sheet las piezas ya identificadas | 08:00 |
| `cerveza.barrido` | Barrido de enriquecimiento | Completa los datos de las piezas nuevas | 02:00 y 13:00 |
| `cerveza.fotos-web` | Fotos web | Sube las fotos de las piezas listas | 03:00 y 14:00 |
| `cerveza.sql` | Sincronización web | Pasa el Sheet maestro a la web | 04:00 y 15:00 |
| `cerveza.marcas` | Marcas y artículos | Repasa las marcas y los artículos nuevos | Viernes, 12:00 |
| `cerveza.aplicar-foto` | Aplicar foto nueva | Cambia la foto de una pieza ya publicada | Cada 12 h |
| `cerveza.solicitar-formulario` | Pedir datos por formulario | Pide los datos que faltan de una pieza | 00:00 |
| `cerveza.formulario` | Formulario de datos | El formulario que rellenas con esos datos | Al abrirlo |
| `cerveza.cambiar-foto` | Formulario de foto | El formulario para cambiar una foto | Al abrirlo |
| `cerveza.procesar-correo` | Procesar correo | Da de alta las piezas que llegan por correo | Mira cada minuto |
| `cerveza.centro-mando-tg` | Bot de Cerveza | Atiende las órdenes de Telegram | Espera órdenes |
| `cerveza.consultas` | Consultas | Contesta a la web y al bot | Cuando preguntan |
| `cerveza.control` | Errores y avisos | Recibe los fallos de los demás flujos | Siempre encendido |
| `cerveza.protocolo-marcas` | Protocolo de marcas | Claude repasa las marcas cada semana | Martes, 10:00 (portátil) |
| `cerveza.armonizacion-1` / `-2` | Armonización, puerta 1 / 2 | Claude propone, y después aplica, nombres coherentes en el Sheet | Martes 11:00 / sábado 17:00 (portátil) |
| `cerveza.nucleo-codigo`, `-enriquecer`, `-ficha`, `rama-unidad` | Asignar código, Enriquecer, Generar ficha, Rama unidad | Piezas que usan los demás flujos | Dentro |
| `moneys.fase1` | CSV de Trade Republic | Lleva los gastos del CSV a Splitwise | Al subirlo |
| `moneys.actualizar` | Actualizar el mes | Consolida Splitwise y exporta el mes al Sheet | Cuando lo lanzas |
| `moneys.fase2` / `fase3` | Consolidar / Exportar | Reúne los gastos del mes en Splitwise / los lleva al Sheet | Cuando lo lanzas, o dentro de Actualizar |
| `moneys.lanzador` | Lanzador | La puerta única de MONEYS: por aquí pasan todas las órdenes | Espera órdenes |
| `moneys.errores` | Errores de MONEYS | Recibe los fallos de las fases | Siempre encendido |
| `transcripciones.cola` | Entrada de la cola | Apunta en Notion cada link que envías | Recibe links |
| `transcripciones.formato` | Dar formato | Claude convierte la transcripción en una lectura | 09:00 |
| `centro.cm-prueba`, `-sub` | Prueba, Prueba por el puente | Comprobar el propio Centro | Nunca solos |

Avisos al encender o apagar que merecen texto (A-4): `transcripciones.cola`, al apagar («No podrás enviar links desde aquí»);
`moneys.lanzador`, al apagar («No se podrá lanzar nada de MONEYS, tampoco por Telegram»); `cerveza.sql`, al apagar («La web se
queda como está, y “Publicar fotos” no podrá empezar»).

**Las reglas de aviso** (valor de fábrica): Error de n8n, Sin señal, Salud de un motor y Tarea de Claude fallida (graves,
suenan); Revisión pendiente, Fin de una rutina, Transcripción rechazada y Orden rechazada (suenan); Código nuevo en
protocolo (en silencio); Lanzado desde el Centro (solo Registro).

---

## 11. MONEYS, lo mínimo para no equivocarse

- **Fase I:** el CSV de Trade Republic → Splitwise. Revolut llega solo, por su integración.
- **Fase II:** consolida los gastos del mes en un grupo de Splitwise. **Fase III:** los exporta al Sheet de MONEYS.
- **ACTUALIZAR** = II y después III. Se puede con el mes en marcha y sin CSV, y repetir. Si después entra un CSV, o si se
  hizo antes de acabar el mes, la guía pide repetirlo.
- **Las reglas que bloquean:** hay una revisión abierta; ese mes ya se importó; el mes anterior no está terminado. Todas se
  saltan con su riesgo.
- **Cerrar el mes** en la guía solo lo **apunta**. Las dos marcas de verdad las pone Nieto: la casilla del mes en
  PRESUPUESTO y `ULTIMO_CERRADO` en el Lanzador.
- **Estado al 10/12/2026:** noviembre, cerrado en los tres sitios; diciembre, en marcha. Un mes cerrado no se lanza.
- Los riesgos, literales, vienen en `bloqueos[].riesgo`. No reescribirlos en la pantalla.

---

## 12. Variables y componentes

El código literal está en el Anexo A. Aquí, lo que hay que saber para no estropearlo.

### 12.1 Colores

| Variable | Claro | Oscuro | Uso |
|---|---|---|---|
| `--bg` | `#ffffff` | `#15302a` | Fondo |
| `--tint` | `#f0f5f2` | `#1f3f37` | Fondo suave |
| `--ink` | `#10201a` | `#eaf1ed` | Texto |
| `--soft` | `#54665e` | `#b3c7be` | Texto secundario |
| `--line` | `#dae3de` | `#33544a` | Separadores |
| `--edge` | `#8fa39a` | `#7d978c` | Borde de controles |
| `--campo` | `#0b4a39` | `#0d5a45` | Cabecera |
| `--campo2` | `#145c48` | `#14644d` | Botón sobre la cabecera |
| `--campo-ink` / `--campo-soft` | `#ffffff` / `#bfdacf` | igual | Texto sobre la cabecera |
| `--rojo` / `--rojo-f` | `#c2311a` / `#fdece8` | `#ffa08c` / `#4a2a24` | Texto y fondo de «te toca» |
| `--marca` | `#d2371b` | igual | Número, estación en rojo |
| `--btn` / `--btn-ink` | `#0b4a39` / `#ffffff` | `#eaf1ed` / `#0c1310` | Botón principal |
| `--on` / `--on-k` | `#0f7a58` / `#ffffff` | `#6fdcab` / `#0c1310` | Encendido, foco |
| `--c` `--m` `--t` `--x` | `#ffb930` `#6fdcab` `#93c5ff` `#c9d3ce` | igual | Cerveza, MONEYS, Transcribir, otros |
| `--k` | `#ee9400` | `#ffb930` | Acento de los iconos |

**Reglas:** el rojo solo dice «te toca». Los colores de proyecto solo nombran proyectos, y sobre blanco no llevan texto
(no tienen contraste): ahí van el emblema y el nombre. El oscuro es verde, nunca negro.

### 12.2 Letra, medidas

- Rótulos, horas y números: **Sofia Sans Semi Condensed** 600, 700 y 800. Texto: **Sofia Sans** 400 a 700.
- Cuerpo 17 px / 1,45 (18 desde 1700 px). Titular 34 a 48 px (58). Apartado 24 (26). Secundario 15. **Nunca menos de 14.**
- Horas y cuentas, con cifras de ancho fijo.
- Margen lateral `--g`: de 20 a 64 px. Radios: 8, 10, 12, 14 y 20. Botón 44 px; grande 54; interruptor 58×34; barra de pulgar 66.

### 12.3 Componentes y sus estados

| Componente | Clase | Estados |
|---|---|---|
| Fila del día | `.t` dentro de `.via` | Hecha, en curso (`.girando`), futura |
| Tarjeta «te toca» | `.toca .tj .t` | Sin señal, falló, por revisar; botón desactivado sin conexión |
| Fila de mando | `.m` | Encendida, apagada (`.off`), candado, tarea de Claude, en curso; **por dibujar**: cambios sin publicar, excluido de «todos» |
| Interruptor | `.sw` (`role=switch`) | Sí, no, `mixed`, desactivado; **por dibujar**: cambiando |
| Lanzar | `.play` | Normal, al pasar, desactivado |
| Botón | `.btn` + `.sec` `.blanco` `.linea` `.gr` | Normal, al pasar, pulsado, desactivado; **por dibujar**: enviando |
| Ruta por pasos | `.ruta li` + `.rev` | `.ok`, `.ya`, `.te`, vacío; **por dibujar**: fallo (círculo rojo con aspa) y con avisos |
| Ruta corta | `.ruta.corta` | La de Mandos: horizontal también en el móvil. La de MONEYS pasa a vertical |
| Selector | `.segm`, `.elige` | Pulsado o no (`aria-pressed`) |
| Número | `.num` | Solo si es mayor que cero |
| Aviso en hoja | `.avi` | Causa o riesgo, en rojo suave |
| Vacío, franja, flotante | `.vacio`, `.red`, `.avisa` | Añadir franja gris y flotante de error |
| Últimos días | `.sem` | Bien, fallo, no tocaba |
| Hoja | `dialog` | Lateral o desde abajo |

### 12.4 Movimiento

Cuatro, y ninguno más: el latido de lo que corre, el giro de «en curso», la entrada de la hoja y el mando al entrar. Con
«menos movimiento» en el sistema, ninguno.

### 12.5 Si el diseño no cubre algo

Se compone con lo que hay. Un componente nuevo, solo si no existe ninguno parecido; y se enseña a Nieto antes.

---

## 13. Lo que queda fuera, pero con sitio

Tramo 4 o sin fecha. La v3 no lo enseña; cuando llegue, va aquí:

| Qué | Su sitio |
|---|---|
| Avisos con la app cerrada | Interruptor en «Qué suena» |
| «Compartir» desde otra app | Abre Transcribir con el link puesto |
| El portátil como motor | Hoy, «Motores»; sus tareas recuperan el botón |
| Cifras de MONEYS y de Transcripciones | Una franja bajo el titular del proyecto, respetando P15 |
| Avance de los links y cola de Notion | Transcribir, como en la maqueta |
| Formularios de Cerveza | Cerveza, una pestaña más |
| Salud de CPU, memoria, disco y certificados | Ajustes, «Motores» |
| «Preguntar a Splitwise» | MONEYS, pestaña propia; solo en pantalla, sin guardar |
| Fase IV; que la guía mire Splitwise o el Sheet | **Fuera del alcance** |

---

# Anexos: el diseño literal

Sacados tal cual de la maqueta final. Son el **origen**, no archivos listos: se adaptan según el § 6, C-3.

## Anexo A · Hoja de estilo

Al pasarla a `v3.css`: añadir `@font-face`, quitar lo que solo usa la maqueta (`.baldosa`), y los estados «por dibujar»
del § 12.3. Las `@container` y `light-dark()` piden un Chrome reciente.

```css
/* VOICE   herramienta de trabajo, de uso diario y con el pulgar
   IDEA    el plano de líneas de una sala de control: cada proyecto es una línea, cada ejecución una estación
   PICTURE las 24 horas de hoy dibujadas como líneas, con la raya de «ahora»; en cada vista, su propia línea
   COLOUR  un campo verde botella arriba y blanco debajo; ámbar, menta y cielo nombran proyectos; el rojo solo dice «te toca»
   TYPE    Sofia Sans Semi Condensed (rótulos y horas) + Sofia Sans (texto)
   LAYOUT  a todo el ancho, sin márgenes muertos: en escritorio, campo con el día y, debajo, tantas columnas como quepan; móvil: campo, lista, barra de pulgar */
:root{
  color-scheme:light;
  --bg:light-dark(#ffffff,#15302a);
  --tint:light-dark(#f0f5f2,#1f3f37);
  --ink:light-dark(#10201a,#eaf1ed);
  --soft:light-dark(#54665e,#b3c7be);
  --line:light-dark(#dae3de,#33544a);
  --edge:light-dark(#8fa39a,#7d978c);
  --campo:light-dark(#0b4a39,#0d5a45);
  --campo2:light-dark(#145c48,#14644d);
  --campo-ink:#ffffff;
  --campo-soft:#bfdacf;
  --rojo:light-dark(#c2311a,#ffa08c);
  --rojo-f:light-dark(#fdece8,#4a2a24);
  --marca:#d2371b;
  --btn:light-dark(#0b4a39,#eaf1ed);
  --btn-ink:light-dark(#ffffff,#0c1310);
  --on:light-dark(#0f7a58,#6fdcab);
  --on-k:light-dark(#ffffff,#0c1310);
  --c:#ffb930;--m:#6fdcab;--t:#93c5ff;--x:#c9d3ce;
  --k:light-dark(#ee9400,#ffb930);
  --rot:"Sofia Sans Semi Condensed","Sofia Sans","Arial Narrow",sans-serif;
  --txt:"Sofia Sans",system-ui,"Segoe UI",Roboto,sans-serif;
  --g:clamp(20px,2.4vw,64px);
}
:root[data-tema=dark]{color-scheme:dark}
:root[data-tema=sistema]{color-scheme:light dark}
*{box-sizing:border-box;min-width:0}
html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.45 var(--txt);overflow-x:clip;-webkit-font-smoothing:antialiased}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer;background:none;border:0;padding:0;text-align:left}
h1,h2,h3,p,ol,ul{margin:0;padding:0}
ol,ul{list-style:none}
[hidden]{display:none!important}
svg.i{width:26px;height:26px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
svg.i .f{fill:currentColor;stroke:none}
svg.i .s{fill:currentColor;stroke:none;opacity:.2}
svg.i .k{fill:var(--k);stroke:none}
:focus-visible{outline:3px solid var(--on);outline-offset:2px;border-radius:8px}
.campo :focus-visible,.llave :focus-visible{outline-color:#fff}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.caja{padding-inline:var(--g)}

/* Campo */
.campo{background:var(--campo);color:var(--campo-ink);--k:#ffb930}
.barra{box-shadow:inset 0 -1px rgb(255 255 255/.16)}
.top{display:flex;align-items:center;gap:28px;min-height:62px}
.logo{display:flex;align-items:center;gap:10px;font:700 19px/1 var(--rot);white-space:nowrap}
.logo{min-height:44px}.marca{width:42px;height:42px;flex:none}
.baldosa{width:76px;height:76px;border-radius:20px;background:#0b4a39;display:grid;place-items:center;flex:none}.baldosa .marca{width:56px;height:56px}.baldosa+p{flex:1}
.menu{display:flex;gap:4px;flex:1}
.menu button{min-height:44px;padding:0 12px;border-radius:8px;font-weight:500;color:var(--campo-soft);display:flex;align-items:center;gap:7px;white-space:nowrap}
.menu button:hover{color:#fff;background:var(--campo2)}
.menu button[aria-current=page]{color:#fff;font-weight:700;box-shadow:inset 0 -4px 0 #fff;border-radius:8px 8px 0 0}
.herr{display:flex;gap:4px;margin-left:auto}
.herr button{width:44px;height:44px;display:grid;place-items:center;border-radius:8px}
.herr button:hover{background:var(--campo2)}
.num{background:var(--marca);color:#fff;font:700 14px/20px var(--rot);min-width:20px;height:20px;border-radius:10px;text-align:center;padding:0 5px;font-variant-numeric:tabular-nums}
.cab{display:flex;justify-content:space-between;align-items:flex-end;gap:16px 40px;flex-wrap:wrap;padding-block:20px 0}
.cab>div:first-child{flex:1 1 420px;max-width:1100px}
h1{font:800 clamp(34px,4.2vw,48px)/1.02 var(--rot);letter-spacing:-.015em;text-wrap:balance}
.cab p{margin-top:10px;color:var(--campo-soft);max-width:90ch}
.proys{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding-top:14px}
.proys button{display:flex;align-items:center;gap:14px;min-height:66px;padding:8px 16px 12px;border-radius:12px;background:var(--campo2);position:relative;overflow:hidden}
.proys button::after{content:"";position:absolute;inset:auto 0 0;height:5px;background:var(--l)}
.proys .b{width:44px;height:44px}
.proys b{display:block;font:700 21px/1.1 var(--rot)}
.proys span span{display:block;color:var(--campo-soft);font-size:15px;line-height:1.25;margin-top:2px}
.proys .num{margin-left:auto}
.proys button:hover{background:light-dark(#1b6b55,#1d7a60)}
.proys button[aria-current=page]{background:#fff;color:#10201a}
.proys button[aria-current=page] span span{color:#4a5c54}
.fig{position:relative;height:274px;margin-top:6px}
.fig.una{height:158px}
.fig svg{position:absolute;inset:0;width:100%;height:100%;font-family:var(--txt)}
.fig text{fill:#fff;font-size:15px}
.fig .eje{fill:var(--campo-soft);font-size:14px}
.fig .est{cursor:pointer}
.fig .est:hover circle.o{stroke-width:6}
.late{animation:late 1.5s ease-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes late{0%{transform:scale(.7);opacity:.9}100%{transform:scale(1.7);opacity:0}}
.pad{padding-bottom:28px}

/* Distintivo de línea */
.b{width:36px;height:36px;flex:none;display:block;overflow:visible}
.b.s{width:27px;height:27px}

/* Cuerpo */
main{padding-block:30px 60px}
.dos{display:grid;grid-template-columns:minmax(0,1fr) clamp(300px,22vw,480px);gap:40px 56px;align-items:start}
h2{font:700 24px/1.15 var(--rot);margin-bottom:8px}
section.sec+section.sec{margin-top:38px}
.nota{color:var(--soft);font-size:15px;max-width:64ch}
.h2l{display:flex;align-items:baseline;justify-content:space-between;gap:16px}

/* Filas con su línea vertical */
.t{display:grid;grid-template-columns:62px 36px minmax(0,1fr) auto;gap:0 14px;align-items:center;min-height:68px;padding-block:10px;position:relative}
.t time{font:700 22px/1 var(--rot);font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
.t time small{display:block;font:500 14px/1.2 var(--txt);color:var(--soft);margin-top:3px}
.via .t::before{content:"";position:absolute;left:90px;top:0;bottom:0;width:8px;background:var(--line)}
.via .t:first-child::before{top:50%}
.via .t:last-child::before{bottom:50%}
.via .t:only-child::before{display:none}
.via .t .b{position:relative;background:var(--bg);box-shadow:0 0 0 4px var(--bg);border-radius:12px}
.q{display:block;width:100%}
.q b{display:block;font-weight:700;overflow-wrap:anywhere;line-height:1.25}
.q span{display:block;color:var(--soft);font-size:15px;line-height:1.35;margin-top:2px}
button.q:hover b{text-decoration:underline;text-underline-offset:3px}
.mal{color:var(--rojo)!important;font-weight:600}
.toca .t{background:var(--rojo-f);border-radius:12px;padding:14px 16px 14px 6px;min-height:78px}
/* Rejas: las listas se reparten en tantas columnas como quepan */
.rej{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,370px),1fr));column-gap:48px}
.rej.tar{grid-template-columns:repeat(auto-fill,minmax(min(100%,400px),1fr));gap:8px 12px}
.tj{container-type:inline-size}.toca .t{height:100%}
.cro{columns:460px;column-gap:56px}.cro .lg{break-inside:avoid}
.toca time{color:var(--rojo)}
.girando{position:relative}
.girando::after{content:"";position:absolute;inset:-7px;border-radius:50%;border:3px solid var(--on);border-right-color:transparent;animation:gira 1.1s linear infinite}
@keyframes gira{to{transform:rotate(1turn)}}

/* Botones */
.btn{flex:none;min-height:44px;padding:0 18px;border-radius:10px;font-weight:700;display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--btn);color:var(--btn-ink);white-space:nowrap}
.btn:hover{filter:brightness(1.18)}
:root[data-tema=dark] .btn:hover{filter:brightness(.88)}
.btn:active{transform:translateY(1px)}
.btn.sec{background:transparent;color:var(--ink);box-shadow:inset 0 0 0 1.5px var(--edge)}
.btn.sec:hover{filter:none;background:var(--tint)}
.btn.blanco{background:#fff;color:#10201a}
.btn.linea{background:transparent;color:#fff;box-shadow:inset 0 0 0 1.5px var(--campo-soft)}
.btn.linea:hover{filter:none;background:var(--campo2)}
.btn.gr{min-height:54px;font-size:18px;padding:0 24px}
.btn:disabled{opacity:.5;cursor:not-allowed;filter:none}
.btn svg.i{width:23px;height:23px}.btn{--k:currentColor}
.fila{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.play{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;box-shadow:inset 0 0 0 1.5px var(--edge)}
.play:hover{background:var(--btn);color:var(--btn-ink);box-shadow:none}
.play:disabled{opacity:.35;cursor:default;background:none;color:inherit;box-shadow:inset 0 0 0 1.5px var(--edge)}
.play svg.i{margin-left:2px}

/* Interruptor: el del símbolo */
.sw{width:58px;height:34px;border-radius:10px;border:2px solid var(--edge);position:relative;flex:none;transition:background .16s,border-color .16s}
.sw::after{content:"";position:absolute;top:4px;left:4px;width:22px;height:22px;border-radius:5px;background:var(--edge);transition:transform .16s,background .16s}
.sw[aria-checked=true]{background:var(--on);border-color:var(--on)}
.sw[aria-checked=true]::after{transform:translateX(24px);background:var(--on-k)}
.sw[aria-checked=mixed]{border-color:var(--on)}
.sw[aria-checked=mixed]::after{transform:translateX(12px);background:var(--on)}
.sw::before{content:"";position:absolute;inset:-8px}
.sw:disabled{opacity:.55;cursor:default}

/* Mandos */
.gr-h{display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:14px;align-items:center;padding-bottom:14px;border-bottom:3px solid var(--ink)}
.gr-h h2{margin:0}.gr-h .b{width:44px;height:44px}
.gr-h span.nota{display:block}
.m{display:grid;grid-template-columns:58px minmax(0,1fr) 44px;gap:16px;align-items:center;min-height:72px;padding-block:10px;border-bottom:1px solid var(--line)}
.m.off .q b{color:var(--soft)}
.m .hueco{display:grid;place-items:center;color:var(--soft)}
.cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:44px 64px;align-items:start}

/* Ruta por pasos. Redonda: lo hace la máquina. Rombo: lo miras tú */
.ruta{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));margin-top:26px;--k:currentColor}
.ruta li{position:relative;padding:64px 12px 0 0}
.ruta li::after{content:"";position:absolute;left:25px;right:-25px;top:21px;height:8px;background:var(--l);opacity:.32}
.ruta li:last-child::after{display:none}
.ruta li.ok::after{opacity:1}
.ruta .e{position:absolute;z-index:1;left:0;top:0;width:50px;height:50px;border-radius:50%;background:var(--campo);box-shadow:inset 0 0 0 4px var(--l);display:grid;place-items:center;color:var(--l)}
.ruta .e svg.i{width:27px;height:27px}
.ruta .rev .e{width:42px;height:42px;left:4px;top:4px;border-radius:11px;transform:rotate(45deg)}
.ruta .rev .e svg{transform:rotate(-45deg)}
.ruta .ok .e{background:var(--l);color:#10201a}
.ruta .ya .e{background:#fff;color:#10201a;box-shadow:none}
.ruta .ya .e::before{content:"";position:absolute;inset:-9px;border-radius:50%;border:3px solid #fff;animation:late 1.5s ease-out infinite}
.ruta .te .e{background:var(--marca);color:#fff;box-shadow:0 0 0 4px #fff}
.ruta b{display:block;line-height:1.2}
.ruta span.d{display:block;color:var(--campo-soft);font-size:15px;line-height:1.3;margin-top:3px}
.mini{display:flex;align-items:center;margin-top:8px;--l:var(--t)}
.mini i{width:12px;height:12px;border-radius:50%;border:3px solid var(--edge);background:var(--bg);flex:none}
.mini i+i{margin-left:26px;position:relative}
.mini i+i::before{content:"";position:absolute;right:9px;top:1px;width:26px;height:4px;background:var(--line)}
.mini i.ok{background:var(--l);border-color:var(--l)}
.mini i+i.ok::before{background:var(--l)}
.mini i.ko{background:var(--marca);border-color:var(--marca)}

/* Resumen lateral */
.vias>*{display:grid;grid-template-columns:30px minmax(0,1fr) 24px;gap:14px;align-items:center;width:100%;padding-block:14px;border-bottom:1px solid var(--line)}
.vias>*:first-child{border-top:3px solid var(--ink)}

.lis+.par.bl{margin-top:10px}
.acc{display:flex;flex-wrap:wrap;gap:12px}
.pest{margin-bottom:28px}
.segm .cu{margin-left:7px;font-variant-numeric:tabular-nums;opacity:.8}
.mt{margin-top:16px}.mb{margin-bottom:16px}.pie{margin-top:44px;max-width:none}
.mal.en{display:inline}
.enl{font-weight:700;color:var(--ink);text-decoration:underline;text-underline-offset:3px;min-height:34px}
.todosf{align-items:center;margin-bottom:26px}.todosf h2{margin:0}
.tag{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600;color:var(--soft);white-space:nowrap}
.tag.r{color:var(--ink)}.tag svg.i{width:22px;height:22px}
.cau{padding-block:12px;border-bottom:1px solid var(--line)}.cau p{color:var(--soft);font-size:15px;margin-top:3px}
button.p{width:100%}button.p:hover b{text-decoration:underline;text-underline-offset:3px}
.p.li{grid-template-columns:minmax(0,1fr) auto}
.par.bl{justify-content:flex-start}.bl .q{flex:1}.bl .hueco{color:var(--soft);flex:none;display:grid}
.kv.nu{grid-template-columns:1fr auto}
.vacio svg.i{width:40px;height:40px;color:var(--on)}
.m .hueco svg.i{width:28px;height:28px}

/* Enviar, filtros, campos */
.envio{display:flex;gap:10px;margin-top:22px}
.envio input{flex:1;min-height:58px;border:0;border-radius:12px;background:#fff;color:#10201a;padding:0 18px;font-size:18px}
.envio input::placeholder{color:#5b6d65}
.segm{display:inline-flex;border-radius:10px;background:var(--tint);padding:4px;flex-wrap:wrap}
.segm button{min-height:44px;padding:0 14px;border-radius:7px;font-weight:600;color:var(--soft);white-space:nowrap}
.segm button[aria-pressed=true]{background:var(--btn);color:var(--btn-ink)}
.elige{display:flex;gap:8px;flex-wrap:wrap;margin-top:22px}
.elige button{min-height:44px;padding:0 16px;border-radius:10px;font-weight:600;color:#fff;box-shadow:inset 0 0 0 1.5px var(--campo-soft)}
.elige button[aria-pressed=true]{background:#fff;color:#10201a;box-shadow:none}
.dias{font:800 26px/1 var(--rot);text-align:right;font-variant-numeric:tabular-nums}
.dias small{display:block;font:500 14px/1.2 var(--txt);color:var(--soft);margin-top:2px}
.p{display:grid;grid-template-columns:54px minmax(0,1fr) auto;gap:18px;align-items:center;min-height:68px;padding-block:10px;border-bottom:1px solid var(--line)}
.lg{display:grid;grid-template-columns:54px 27px minmax(0,1fr);gap:14px;padding-block:11px;border-bottom:1px solid var(--line);align-items:center}
.lg time{font:700 18px/1 var(--rot);font-variant-numeric:tabular-nums;text-align:right}
.vacio{border-radius:14px;background:var(--tint);padding:34px 28px}
.vacio b{font:700 24px/1.15 var(--rot);display:block;margin-bottom:6px}
.red{background:var(--marca);color:#fff;font-weight:600;padding-block:12px}

/* Barra de pulgar */
.pulgar{display:none}

/* Hojas */
dialog{border:0;padding:0;background:var(--bg);color:var(--ink);width:min(480px,100vw);max-width:none;height:100dvh;max-height:none;margin:0 0 0 auto;overflow-y:auto}
dialog::backdrop{background:rgb(4 22 16/.6)}
dialog[open]{animation:entra .2s ease-out}
@keyframes entra{from{transform:translateX(40px);opacity:0}}
.h-c{background:var(--campo);color:#fff;padding:18px 24px 24px;display:grid;grid-template-columns:minmax(0,1fr) 44px;gap:6px 12px}
.h-c h2{margin:0;font-size:30px;font-weight:800;grid-column:1/-1;text-wrap:balance}
.h-c button{width:44px;height:44px;display:grid;place-items:center;border-radius:8px}
.h-c button:hover{background:var(--campo2)}
.h-c div{display:flex;align-items:center;gap:10px;font-weight:600}
.h-b{padding:24px;display:grid;gap:22px}
.h-b h3{font:700 18px/1.2 var(--rot);margin-bottom:6px}
.kv{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 20px}
.kv dt{color:var(--soft)}.kv dd{margin:0;font-weight:600}
dl{margin:0}
.lis li{padding-left:20px;position:relative}
.lis li+li{margin-top:7px}
.lis li::before{content:"";position:absolute;left:0;top:.5em;width:8px;height:8px;border-radius:50%;background:var(--edge)}
.avi{background:var(--rojo-f);border-radius:12px;padding:14px 16px}
.avi b{color:var(--rojo)}
.sem{display:flex;align-items:flex-end;gap:0;position:relative;margin-top:10px}
.sem li{flex:1;text-align:center;font-size:14px;color:var(--soft);position:relative}
.sem li i{display:block;width:16px;height:16px;border-radius:50%;margin:0 auto 6px;background:var(--on);position:relative;z-index:1}
.sem li.ko i{background:var(--marca)}
.sem li.no i{background:var(--bg);border:3px solid var(--edge)}
.sem li+li::before{content:"";position:absolute;right:50%;width:100%;top:6px;height:4px;background:var(--line)}
.bus{width:100%;min-height:54px;border:2px solid var(--edge);border-radius:12px;background:var(--bg);padding:0 16px;font-size:18px}
.par{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:60px;padding-block:8px;border-bottom:1px solid var(--line)}
.avisa{position:fixed;z-index:9;left:50%;bottom:28px;transform:translateX(-50%);background:var(--ink);color:var(--bg);border-radius:12px;padding:14px 20px;font-weight:600;max-width:min(92vw,520px);width:max-content}

/* Entrada */
.llave{position:fixed;inset:0;z-index:20;background:#0b4a39;color:#fff;display:grid;place-content:center;justify-items:center;gap:30px;padding:24px;text-align:center}
.gran{width:min(220px,56vw);overflow:visible}
.gran .ar{opacity:.28;transition:opacity .2s}.gran .kn{transform-origin:24px 24px;transform:rotate(-150deg);transition:transform .7s cubic-bezier(.5,0,.2,1)}
.gran.si .ar{opacity:1}.gran.si .ar:nth-of-type(1){transition-delay:.15s}.gran.si .ar:nth-of-type(2){transition-delay:.35s}.gran.si .ar:nth-of-type(3){transition-delay:.55s}.gran.si .kn{transform:rotate(30deg)}
.llave p{color:var(--campo-soft);max-width:34ch}

@container(max-width:560px){.toca .t{grid-template-columns:62px 36px minmax(0,1fr);row-gap:12px;align-content:center}.toca .t>.btn{grid-column:3;justify-self:start}}
@media(min-width:621px){.ruta{display:flex}.ruta li{flex:1 1 0}.ruta li:last-child{flex:0 0 auto;padding-right:0}}
/* Pantalla ancha: las secciones se ponen una al lado de otra */
@media(min-width:1240px){
  .dos>div:has(>.sec+.sec),.uno:has(>.sec+.sec){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:38px 56px;align-items:start}
  .dos>div:has(>.sec+.sec)>.sec,.uno:has(>.sec+.sec)>.sec{margin-top:0}
  .dos>div:has(>.sec:nth-child(3)){grid-template-rows:auto 1fr}
  .dos>div:has(>.sec:nth-child(3))>.toca{grid-row:1/3}
  .cols{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}
}
@media(min-width:1700px){
  body{font-size:18px}
  h1{font-size:58px}h2{font-size:26px}
  .fig{height:320px}.fig.una{height:176px}
  .dos>div:has(>.sec:nth-child(3)){grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:auto}
  .dos>div:has(>.sec:nth-child(3))>.toca{grid-row:auto}
}
@media(max-width:1080px){.dos{grid-template-columns:minmax(0,1fr)}.cols{grid-template-columns:minmax(0,1fr)}.top{gap:16px}.proys button{padding:8px 12px 12px;gap:10px}}
@media(max-width:900px){
  body{padding-bottom:calc(70px + env(safe-area-inset-bottom,0px))}
  .menu{display:none}
  .top{min-height:60px}
  .pulgar{position:fixed;z-index:8;inset:auto 0 0;display:grid;grid-template-columns:repeat(4,1fr);background:var(--bg);border-top:1px solid var(--line);padding-bottom:env(safe-area-inset-bottom,0px)}
  .pulgar button{min-height:66px;display:grid;place-content:center;justify-items:center;gap:3px;font-size:14px;font-weight:600;color:var(--soft);position:relative}
  .pulgar button[aria-current=page]{color:var(--ink)}
  .pulgar button[aria-current=page]::before{content:"";position:absolute;top:-1px;left:22%;right:22%;height:5px;background:var(--on);border-radius:0 0 4px 4px}
  .pulgar .num{position:absolute;top:7px;left:calc(50% + 6px)}
  .avisa{bottom:calc(84px + env(safe-area-inset-bottom,0px))}
}
@media(max-width:620px){
  dialog{width:100vw;height:auto;max-height:88dvh;margin:auto 0 0;border-radius:18px 18px 0 0}
  @keyframes entra{from{transform:translateY(50px);opacity:0}}
  .cab{padding-top:8px}
  .cab>div:first-child{flex-basis:100%}
  .acc{width:100%;flex-wrap:nowrap;gap:10px}.acc .btn{flex:1 1 auto;padding-inline:12px;white-space:nowrap}
  .cab{padding-top:30px}.pulgar .num{translate:8px 0}
  .proys{gap:8px;padding-top:10px}
  .proys button{flex-direction:column;gap:3px;min-height:80px;padding:8px 4px 11px;justify-content:center;text-align:center}
  .proys b{font-size:17px}.proys span span{display:none}.proys .b{width:38px;height:38px}
  .proys .num{position:absolute;top:6px;right:6px}
  .segm{display:flex}.segm button{flex:1 1 auto;text-align:center;padding:0 6px}
  .tag span{display:none}
  .par.bl{flex-wrap:wrap}.bl .q{flex:1 1 70%}.bl .btn{margin-left:42px}
  .fig{height:164px;margin-top:10px}.fig.una{height:104px}
  .pad{padding-bottom:18px}
  main{padding-top:22px}
  .t{grid-template-columns:50px 36px minmax(0,1fr) auto;gap:0 12px}
  .via .t::before{left:76px}
  .t time{font-size:20px}
  .toca .t{grid-template-columns:50px 36px minmax(0,1fr);row-gap:12px;padding-left:10px}
  .toca .t>.btn{grid-column:3;justify-self:start}
  .ruta{grid-template-columns:minmax(0,1fr)}
  .ruta li{padding:3px 0 14px 66px;min-height:64px}
  .ruta li:last-child{padding-bottom:0;min-height:50px}
  .ruta li::after{left:21px;right:auto;top:25px;bottom:-25px;width:8px;height:auto}
  .ruta.corta{grid-template-columns:repeat(5,minmax(0,1fr));margin-top:20px}
  .ruta.corta li{padding:50px 2px 0 0;min-height:0}
  .ruta.corta .e{width:44px;height:44px}
  .ruta.corta li::after{left:22px;right:-22px;top:18px;bottom:auto;width:auto;height:8px}
  .ruta.corta b{font-size:14px;font-weight:600}
  .ruta.corta .d{display:none}
  .elige{gap:6px;margin-top:16px}.elige button{padding:0 10px}
  .envio{flex-direction:column}
  .envio input{flex:none}
  .m{gap:12px}
}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
```

## Anexo B · Iconos

Rejilla de 28. Trazo de 2 px redondeado y `currentColor`. `.s` es la sombra (relleno al 20 %), `.f` un relleno y `.k` el
acento (`--k`). Los iconos del Centro no se sustituyen por los de una librería.

```js
const I={
 hoy:'<path d="M8 3h12M14 3v3"/><circle class="s" cx="14" cy="15.500" r="9.500"/><circle cx="14" cy="15.500" r="9.500"/><path d="M14 9.500v6l4 2.500"/><circle class="k" cx="14" cy="15.500" r="2"/>',
 mandos:'<rect class="s" x="3" y="4" width="22" height="20" rx="5"/><rect x="3" y="4" width="22" height="20" rx="5"/><path d="M9.500 9v10M18.500 9v10"/><rect class="f" x="6" y="15" width="7" height="5" rx="1.600"/><rect class="k" x="15" y="8" width="7" height="5" rx="1.600"/>',
 avisos:'<path class="s" d="M14 4.500a7 7 0 0 0-7 7V17l-2.500 4h19L21 17v-5.500a7 7 0 0 0-7-7z"/><path d="M14 4.500a7 7 0 0 0-7 7V17l-2.500 4h19L21 17v-5.500a7 7 0 0 0-7-7zM14 4.500V2.500M2.500 10.500a11 11 0 0 1 2.500-6M25.500 10.500a11 11 0 0 0-2.500-6"/><path class="k" d="M10.500 22.500h7a3.500 3.500 0 0 1-7 0z"/>',
 registro:'<path class="s" d="M6 4h13a3 3 0 0 1 3 3v17H9a3 3 0 0 1-3-3z"/><path d="M6 21V6a3 3 0 0 1 3-3h13v21H9a3 3 0 0 1 0-6h13"/><path d="M13.500 8h4.500M13.500 12.500h4.500"/><circle class="k" cx="10.300" cy="8" r="1.500"/><circle class="k" cx="10.300" cy="12.500" r="1.500"/>',
 busca:'<circle class="s" cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="8"/><path d="M8 12a4 4 0 0 1 4-4"/><path d="m18.500 18.500 6 6" stroke-width="3.600"/>',
 ajustes:'<path class="s" d="@G"/><path d="@G"/><circle class="k" cx="14" cy="14" r="3.200"/>',
 play:'<path class="f" d="M8 6.200c0-1.900 2-3 3.600-2l11.200 7.700c1.400 1 1.400 3.200 0 4.200l-11.200 7.700c-1.600 1-3.600-.1-3.600-2z"/>',
 cierra:'<path d="m7 7 14 14M21 7 7 21"/>',
 va:'<path d="m10.500 6 8 8-8 8"/>',
 fuera:'<path d="M12 6H7a3 3 0 0 0-3 3v12a3 3 0 0 0 3 3h12a3 3 0 0 0 3-3v-5M16 4h8v8M24 4 13 15"/>',
 candado:'<rect class="s" x="5" y="12.500" width="18" height="12" rx="3.500"/><rect x="5" y="12.500" width="18" height="12" rx="3.500"/><path d="M9 12.500V9a5 5 0 0 1 10 0v3.500"/><path class="k" d="M14 16a1.900 1.900 0 0 1 1 3.500V22h-2v-2.500a1.900 1.900 0 0 1 1-3.500z"/>',
 dedo:'<path d="M6.500 21c1.200-2.600 1.500-5 1.500-7.500a6 6 0 0 1 12 0c0 1.500 0 3-.2 4.500M11.200 23.500c1.300-3 1.800-6.200 1.800-9.500a1.500 1.500 0 0 1 3 0c0 4-.6 7.300-1.800 10.500M4 15.500c.2-.8.200-1.500.2-2.500A9.800 9.800 0 0 1 19 4.600M22.700 8.500c.8 1.400 1.100 3 1.100 4.500 0 3-.3 5.800-1 8.500"/>',
 importar:'<path class="s" d="M3.500 15.500h6l1.500 3.500h6l1.500-3.500h6V22a2.500 2.500 0 0 1-2.500 2.500H6A2.500 2.500 0 0 1 3.500 22z"/><path d="M3.500 15.500h6l1.500 3.500h6l1.500-3.500h6V22a2.500 2.500 0 0 1-2.500 2.500H6A2.500 2.500 0 0 1 3.500 22z"/><path d="M14 3v9.500M9.800 8.700 14 13l4.200-4.300"/>',
 identificar:'<path d="M4 9.500V6.500A2.500 2.500 0 0 1 6.500 4h3M18.500 4h3A2.500 2.500 0 0 1 24 6.500v3M24 18.500v3a2.500 2.500 0 0 1-2.500 2.500h-3M9.500 24h-3A2.500 2.500 0 0 1 4 21.500v-3"/><path class="f" d="M10.500 9h7v3c0 2.300-1 3.700-2.500 4.200V18h2v1.800h-6V18h2v-1.800c-1.500-.5-2.500-1.900-2.500-4.200z"/>',
 alta:'<path class="s" d="M4 5.500h9L24 16.300 16.300 24 4 12.500z"/><path d="M4 4.500h8.600a2 2 0 0 1 1.400.6l9.800 9.700a2 2 0 0 1 0 2.800l-6.200 6.200a2 2 0 0 1-2.800 0L5 14a2 2 0 0 1-.6-1.400z"/><circle class="f" cx="9.200" cy="9.500" r="1.900"/><path d="m13.500 15.500 4 4M17.500 15.500l-4 4" transform="rotate(45 15.500 17.500)"/>',
 enriquecer:'<path class="s" d="m5 18.500 12.500-12.500 5 5L10 23.500l-6 1z"/><path d="m5 18.500 12-12a2.500 2.500 0 0 1 3.500 0l1.500 1.500a2.500 2.500 0 0 1 0 3.500l-12 12-6.200 1.200zM15 8.500l5 5"/><path class="f" d="M8 2.500l1 2.700 2.700 1-2.700 1-1 2.700-1-2.700-2.700-1 2.700-1z"/>',
 publicar:'<circle class="s" cx="14" cy="14" r="10"/><circle cx="14" cy="14" r="10"/><path d="M4.500 14h19M14 4c3.300 3 4.500 6.400 4.500 10S17.300 21 14 24c-3.300-3-4.500-6.400-4.500-10S10.700 7 14 4z"/>',
 csv:'<path class="s" d="M6 3.500h10.500L22 9v15.500H6z"/><path d="M16.500 3.500H8A2.500 2.500 0 0 0 5.500 6v16A2.500 2.500 0 0 0 8 24.500h12a2.500 2.500 0 0 0 2.500-2.500V9.500zM16.500 3.500v6h6"/><path d="M14 21v-8M10.500 16 14 12.500l3.500 3.500"/>',
 revisar:'<path class="s" d="M2.500 14S6.500 6.500 14 6.500 25.500 14 25.500 14 21.500 21.500 14 21.500 2.500 14 2.500 14z"/><path d="M2.500 14S6.500 6.500 14 6.500 25.500 14 25.500 14 21.500 21.500 14 21.500 2.500 14 2.500 14z"/><circle class="f" cx="14" cy="14" r="3.800"/>',
 consolidar:'<path d="M3.500 5.500h3c5 0 5 8.500 10 8.500h6M3.500 14h13M3.500 22.500h3c5 0 5-8.500 10-8.500"/><path d="m19.500 9.500 5 4.500-5 4.500"/>',
 exportar:'<rect class="s" x="3.500" y="4.500" width="21" height="19" rx="3"/><rect x="3.500" y="4.500" width="21" height="19" rx="3"/><path d="M3.500 11h21M11 11v12.500M3.500 17.200h21"/>',
 actualizar:'<circle class="s" cx="14" cy="14" r="9.500"/><path d="M4.500 13a9.600 9.600 0 0 1 16.800-5.300L24 10.500M24 4.500v6h-6M23.500 15a9.600 9.600 0 0 1-16.800 5.300L4 17.500M4 23.500v-6h6"/><circle class="k" cx="14" cy="14" r="2.600"/>',
 ok:'<path d="m6 14.800 5.200 5.200L22 8.500" stroke-width="3.400"/>',
 falla:'<path class="s" d="M14 4 25.500 23.500h-23z"/><path d="M12.300 4.800 2.900 21a2 2 0 0 0 1.700 3h18.800a2 2 0 0 0 1.700-3L15.700 4.800a2 2 0 0 0-3.400 0zM14 11v5.500"/><circle class="f" cx="14" cy="20" r="1.500"/>',
 pieza:'<path class="s" d="M8 4h12v5c0 5-2 8-6 8s-6-3-6-8z"/><path d="M8 4h12v5c0 5-2 8-6 8s-6-3-6-8zM14 17v7M9 24h10M8 8.500h12"/>',
 enviar:'<path class="s" d="M3.500 13 24.500 4l-6 20.500-5.500-8z"/><path d="M3.500 13 24.500 4l-6 20.500-5.500-8zM13 16.500 24.500 4"/>'};
{let g='';const n=8;for(let k=0;k<n;k++){const p=(r,a)=>{const t=(k+a)/n*2*Math.PI-Math.PI/2;return (14+r*Math.cos(t)).toFixed(2)+' '+(14+r*Math.sin(t)).toFixed(2)};g+=(k?'L':'M')+p(11.3,-.17)+'L'+p(11.3,.17)+'L'+p(8.3,.3)+'L'+p(8.3,.7)}I.ajustes=I.ajustes.replaceAll('@G',g+'z')}
```

## Anexo C · Emblemas y símbolo

Cada `<symbol>` es un emblema: `e-c` Cerveza, `e-m` MONEYS, `e-t` Transcribir, `marca` el Centro. Colores fijos en los dos temas. En la entrada, el símbolo va en grande, con los arcos al 28 % y el mando a −150°; al entrar, gira
a 30° y se encienden los tres arcos, uno detrás de otro.

```svg
<symbol id="e-c" viewBox="0 0 40 40"><path d="M37.60 20.00Q41.27 23.75 36.54 26.02Q38.71 30.80 33.48 31.31Q33.88 36.55 28.80 35.24Q27.39 40.30 23.06 37.33Q20.00 41.60 16.94 37.33Q12.61 40.30 11.20 35.24Q6.12 36.55 6.52 31.31Q1.29 30.80 3.46 26.02Q-1.27 23.75 2.40 20.00Q-1.27 16.25 3.46 13.98Q1.29 9.20 6.52 8.69Q6.12 3.45 11.20 4.76Q12.61 -0.30 16.94 2.67Q20.00 -1.60 23.06 2.67Q27.39 -0.30 28.80 4.76Q33.88 3.45 33.48 8.69Q38.71 9.20 36.54 13.98Q41.27 16.25 37.60 20.00z" fill="#ffb930"/><circle cx="20" cy="20" r="15" fill="#ffd36f"/><circle cx="20" cy="20" r="15" fill="none" stroke="#b56a00" stroke-width="1.300"/>
 <path d="M13.200 13.500h13.600c.3 6.700-1.300 10.800-5.100 12v3.300h3.800v2.400h-11v-2.400h3.800v-3.300c-3.800-1.200-5.400-5.300-5.100-12z" fill="#3a1d00"/><path d="M15.300 16.500h9.400c-.1 4.200-1.500 6.700-4.700 7.200-3.200-.5-4.600-3-4.700-7.200z" fill="#f08c00"/>
 <path d="M12.200 14.200a3 3 0 0 1 2.300-5 4 4 0 0 1 6.400-1.500 3.600 3.600 0 0 1 5 1.700 2.900 2.900 0 0 1 1.700 5c-1 .9-2.400.9-3.200.2v2.200a1.200 1.200 0 0 1-2.400 0v-1.600h-6.800c-1 .7-2.200.0-3-1z" fill="#fff"/></symbol>
<symbol id="e-m" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19.500" fill="#6fdcab"/><circle cx="20" cy="20" r="16.600" fill="none" stroke="#0d6b4b" stroke-width="1.300" stroke-dasharray="1.700 2.650"/>
 <path d="M20 14.600c-6.600 0-10.700 6.500-10.700 11.200 0 5.100 4.100 7.400 10.700 7.400s10.700-2.300 10.700-7.400c0-4.700-4.100-11.200-10.700-11.200z" fill="#ffeb9c" stroke="#0d3d2e" stroke-width="1.300"/><path d="M14.500 6.800q5.500 2.200 11 0l-2.600 7.200h-5.800z" fill="#ffeb9c" stroke="#0d3d2e" stroke-width="1.300" stroke-linejoin="round"/><rect x="15.300" y="13" width="9.400" height="2.900" rx="1.450" fill="#a87a00"/>
 <path d="M23.300 21.700a4.100 4.100 0 1 0 0 5.900M16 23.700h5.400M16 25.700h5.400" fill="none" stroke="#0d3d2e" stroke-width="1.700" stroke-linecap="round"/></symbol>
<symbol id="e-t" viewBox="0 0 40 40"><rect x="1" y="5.500" width="38" height="29" rx="5.500" fill="#93c5ff"/><path d="m10.500 34.500 2.200-6.300h14.600l2.200 6.300z" fill="#4c8fdc"/><rect x="5" y="9" width="30" height="17" rx="3" fill="#fff"/><path d="M9 12.200h15M27 12.200h4" stroke="#1d4a80" stroke-width="1.500" stroke-linecap="round"/>
 <rect x="8.500" y="15" width="23" height="8.600" rx="4.300" fill="#12335c"/><circle cx="13.300" cy="19.300" r="2.700" fill="#fff"/><circle cx="26.700" cy="19.300" r="2.700" fill="#fff"/><path d="M13.300 18.100v2.400M12.100 19.300h2.400M26.700 18.100v2.400M25.500 19.300h2.400" stroke="#12335c" stroke-width=".9"/><path d="M18 17.600h4v3.400h-4z" fill="#ffb930"/><circle cx="17.500" cy="31.500" r="1" fill="#12335c"/><circle cx="22.500" cy="31.500" r="1" fill="#12335c"/></symbol>
<symbol id="marca" viewBox="0 0 48 48"><path class="ar" d="M7.59 35.07A19.8 19.8 0 0 1 6.20 15.32" fill="none" stroke="#ffb930" stroke-width="6.4" stroke-linecap="round"/><path class="ar" d="M14.10 6.85A19.8 19.8 0 0 1 33.90 6.85" fill="none" stroke="#6fdcab" stroke-width="6.4" stroke-linecap="round"/><path class="ar" d="M41.80 15.32A19.8 19.8 0 0 1 40.41 35.07" fill="none" stroke="#93c5ff" stroke-width="6.4" stroke-linecap="round"/><g transform="rotate(30 24 24)"><circle cx="24" cy="24" r="12" fill="#fff"/><path d="M19.6 14.5 22.700 9.300a1.500 1.500 0 0 1 2.600 0L28.400 14.500z" fill="#fff"/><path d="M24 15v6.500" stroke="#0b4a39" stroke-width="3.400" stroke-linecap="round"/></g></symbol>
```

## Anexo D · Cómo se dibuja el día

Un SVG del ancho que haya (se redibuja al cambiar de tamaño), 24 horas de izquierda a derecha.

- Alto 274 px con tres líneas y 158 con una (164 y 104 en el móvil; 320 y 176 desde 1700 px). Margen izquierdo 194 px para emblema y
  nombre (44 en el móvil, solo emblema). Líneas de 9 px de grueso (7), llenas hasta «ahora» y al 34 % después.
- Horas rotuladas cada 3 (cada 6 en el móvil). «Ahora», una raya blanca con la hora arriba, en una pastilla.
- Orden de dibujo, de abajo arriba: hechas, futuras, en curso, fallos y revisión, sin señal. Lo grave nunca queda tapado.
- **Dos a la misma hora:** la que va mal (o la segunda, si las dos fueron bien) sube 20 px con un tallo.
- **Rótulos** solo en escritorio y solo para lo que importa: fallos, sin señal, revisión, en curso y la próxima de cada línea.
  Se colocan arriba o abajo donde no pisen a otro; si no caben, no salen.
- Cada estación es un botón (toca y abre su ficha): darle nombre para el lector y foco con el teclado, que la maqueta **no tiene**.

El código de la maqueta, como referencia del algoritmo. Monta texto: en el Centro se hace con `createElementNS`.

```js
function dibuja(){
 const s=$('dia');if(!s)return;
 const W=s.clientWidth,A=s.clientHeight;if(!W)return;
 const ch=W<600,ls=E.p==='todo'?['c','m','t']:[E.p];
 const L=ch?44:194,R=ch?10:22,T=ch?36:50,B=28,g=(A-T-B)/ls.length,n=ahora();
 const x=m=>L+(W-L-R)*m/1440;
 let o='';
 for(let h=0;h<=24;h+=ch?6:3){const a=h===0?'start':h===24?'end':'middle';o+=`<path d="M${x(h*60)} ${T-6}V${A-B+2}" stroke="#fff" stroke-opacity=".1"/><text class="eje" x="${x(h*60)}" y="${A-6}" text-anchor="${a}">${String(h).padStart(2,'0')}</text>`}
 o+=`<path d="M${x(n)} 26V${A-B+2}" stroke="#fff" stroke-width="2"/>`;
 ls.forEach((p,i)=>{
  const y=T+g*(i+.5)+(p==='c'&&!ch?5:0),col=`var(--${p})`,gr=ch?7:9;
  o+=`<path d="M${x(0)} ${y}H${x(n)}" stroke="${col}" stroke-width="${gr}" stroke-linecap="round"/><path d="M${x(n)} ${y}H${x(1440)}" stroke="${col}" stroke-opacity=".34" stroke-width="${gr}" stroke-linecap="round"/>`;
  const eb=ch?30:36;o+=`<g class="est" data-v="${Object.keys(PV).find(k=>PV[k]===p)}"><use href="#e-${p}" x="0" y="${y-eb/2}" width="${eb}" height="${eb}"/>${ch?'':`<text x="46" y="${y+5.5}" style="font-weight:700;font-size:17px">${P[p].n}</text>`}</g>`;
  const est=E.runs.filter(r=>f(r.f).p===p).map(r=>({...r}));if(p==='m'&&enRev()&&est.length)est.at(-1).s='rv';
  const fut=prox().filter(r=>f(r.f).p===p&&r.at<1440).map((r,j)=>({...r,s:'fu',pr:j===0}));
  const ocu={u:[],d:[]};
  const cabe=(l,a,b)=>ocu[l].every(([c,d])=>b<c-12||a>d+12);
  const pesos={sin:0,ko:1,rv:1,ya:2,fu:3,ok:4};
  const todas=est.concat(fut),vistos={};
  todas.forEach(e=>{const dup=todas.filter(z=>z.at===e.at);e.up=dup.length>1&&(e.s==='sin'||e.s==='ko'||(dup.every(z=>z.s==='ok')&&dup[0]!==e))});
  let circ='',et='';
  todas.sort((a,b)=>pesos[b.s]-pesos[a.s]).forEach(e=>{
   const X=x(e.at),Y=e.up?y-(ch?15:20):y,q=ch?.8:1,mal=(e.s==='sin'||e.s==='ko')&&!e.res;
   let c='';
   if(e.up)c+=`<path d="M${X} ${y}V${Y}" stroke="${col}" stroke-width="5"/>`;
   if(e.s==='rv'){const z=10*q;c+=`<rect class="o" x="${X-z}" y="${Y-z}" width="${2*z}" height="${2*z}" rx="5" transform="rotate(45 ${X} ${Y})" fill="var(--marca)" stroke="#fff" stroke-width="3"/><circle cx="${X}" cy="${Y}" r="${3.2*q}" fill="#fff"/>`}
   else if(mal)c+=`<circle class="o" cx="${X}" cy="${Y}" r="${11*q}" fill="var(--marca)" stroke="#fff" stroke-width="3"/>`+(e.s==='ko'?`<path d="M${X-4*q} ${Y-4*q}l${8*q} ${8*q}M${X+4*q} ${Y-4*q}l${-8*q} ${8*q}" stroke="#fff" stroke-width="2.500" stroke-linecap="round"/>`:`<path d="M${X} ${Y-5*q}v${5.500*q}M${X} ${Y+4.500*q}v.1" stroke="#fff" stroke-width="3" stroke-linecap="round"/>`);
   else if(e.s==='ya')c+=`<circle class="late" cx="${X}" cy="${Y}" r="${12*q}" fill="none" stroke="#fff" stroke-width="3"/><circle class="o" cx="${X}" cy="${Y}" r="${9*q}" fill="#fff" stroke="var(--campo)" stroke-width="3"/>`;
   else if(e.s==='fu')c+=`<circle class="o" cx="${X}" cy="${Y}" r="${7*q}" fill="var(--campo)" stroke="${col}" stroke-width="${4*q}"/>`;
   else c+=`<circle class="o" cx="${X}" cy="${Y}" r="${7*q}" fill="#fff" stroke="var(--campo)" stroke-width="${3*q}"/>`;
   circ+=`<g class="est" data-ver="${e.f}"><title>${esc(f(e.f).n)}, ${hh(e.at)}</title>${c}</g>`});
  if(!ch)todas.slice().sort((a,b)=>pesos[a.s]-pesos[b.s]).forEach(e=>{
   const mal=(e.s==='sin'||e.s==='ko')&&!e.res;
   if(!(mal||e.s==='ya'||e.s==='rv'||e.pr))return;
   const X=x(e.at),t=e.s==='rv'?{rev1:'CSV importado',rev2:'Mes consolidado',rev3:'Mes exportado'}[E.cy]+', te toca revisar':f(e.f).n+(e.s==='sin'?', sin señal':e.s==='ko'?', falló':e.s==='ya'?', en curso':' '+hh(e.at)),w=t.length*7.6;
   const ops=e.s==='rv'?[['d',X+12-w,X+12,'end',y+33],['d',X-10,X+w,'start',y+33]]:e.up?[['u',X-18-w,X-18,'end',y-15],['u',X+18,X+18+w,'start',y-15]]:e.s==='fu'?[['u',X-6,X-6+w,'start',y-17],['d',X-6,X-6+w,'start',y+29]]:[['d',X+(e.s==='ya'?10:-10),X+w+10,'start',y+29],['u',X-10,X+w,'start',y-17]];
   for(const [l,a,b,an,yy] of ops)if(a>L-10&&b<W&&cabe(l,a,b)){ocu[l].push([a,b]);et+=`<text x="${an==='end'?b:a}" y="${yy}" text-anchor="${an}" style="font-weight:${mal||e.s==='rv'?700:500}">${esc(t)}</text>`;break}});
  o+=circ+et});
 const nx=Math.max(26,Math.min(W-26,x(n)));
 o+=`<rect x="${nx-26}" y="4" width="52" height="24" rx="12" fill="#fff"/><text x="${nx}" y="21.500" text-anchor="middle" style="fill:#10201a;font:800 16px var(--rot)">${hh(n)}</text>`;
 s.innerHTML=o;
}
```
