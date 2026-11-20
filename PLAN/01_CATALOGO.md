# 01 · Catálogo de elementos — Centro de mando (fase 1)

20/11/2026. Cada cosa que Nieto ve o toca, con su ID, de dónde sale su dato hoy y qué lo mueve. La
fuente es la maqueta C («Consola de procesos», https://claude.ai/artifact/6asrcnpsfN3AUvXPMp8MAC),
más lo que exige `REQUISITOS_NIETO.md` y la C no tiene (marcado **REQ**). Las citas `[INV §…]`
remiten a `00_INVENTARIO.md`.

**Columna «Origen»:** ✅ tiene origen real hoy · 🔧 tiene origen, pero hay que construir la entrada
o la salida · ❌ **sin origen real**: la maqueta lo inventó, y la ficha propone qué hacer con él.

**La maqueta usa datos ficticios.** Sus 16 procesos, 8 flujos y 8 comandos son de ejemplo. Los que
no existen se catalogan aparte (§ 11) para que nadie los construya por error.

**Cómo se añade un elemento** (incluidos los de la D, más adelante): una fila aquí con su ID, una
ficha en `fichas/` y, si es un proceso, una declaración en el registro de procesos
(`02_ARQUITECTURA.md` § A3). Ninguna pieza común cambia.

---

## 1. Armazón y acceso — familia `ARM`

| ID | Elemento | Qué hace | Fuente del dato | Origen |
|---|---|---|---|---|
| C-ARM-ACCESO | Pantalla de acceso («Código de 6 cifras», «Entrar con huella», «Sesión de 8 horas») | Bloquea la app hasta identificarse | Nuevo: § A2 | 🔧 |
| C-ARM-REAUTH | Reconfirmación de acciones de riesgo («lo que gasta cuota vuelve a preguntar») | Pide huella otra vez antes de una acción de riesgo | Nuevo: § A2 | 🔧 |
| C-ARM-CAB | Cabecera: «Centro de mando» y reloj | Título y hora de Madrid | Reloj del servidor (UTC → Madrid) [INV, servidor] | ✅ |
| C-ARM-BUSC | Buscador «/ filtrar procesos, flujos y comandos» (`ctrl K`) | Filtra lo que se ve, en el navegador | El registro de procesos (§ A3) | 🔧 |
| C-ARM-TABS | Pestañas de proyecto: Todos · MONEYS · Cerveza · Transcripciones, con su número | Filtran por proyecto | Registro de procesos | 🔧 |
| C-ARM-VISTAS | Selector de vista: Procesos · Mandos · Registro, **más** Avisos, Protocolo, Guía y Enviar (**REQ**) | Cambia de pantalla | — | 🔧 |
| C-ARM-PIE | Barra del pie: «n8n en línea · Claude en línea · última lectura · N procesos» | Salud de los motores y frescura del dato | § A12 | 🔧 |
| C-ARM-VAR | Botón «Variantes» (tabla/tarjetas/grupos, densidad, tema, estado de pantalla, ver bloqueo) | En la maqueta, enseña variantes de diseño | — | ❌ como está. Se queda solo como **Preferencias** (lista, densidad, tema); «estado de la pantalla» y «ver bloqueo» son de maqueta y desaparecen |
| C-ARM-ATAJOS | Bloque «Atajos» (`ctrl K`, `1 2 3`, `esc`) | Ayuda de teclado | Estático | ✅ (solo escritorio) |
| C-ARM-PANT | Estados de pantalla: cargando (esqueleto), vacío («Nada vivo ahora mismo»), error («n8n no responde… última lectura buena»), aviso flotante (toast) | Lo que se ve cuando no hay datos, o los hay viejos | § A12 y § A4 | 🔧 |
| C-ARM-PWA | Instalación en el móvil (**REQ** P6, P11): icono, pantalla completa, permiso de avisos, aparecer en «Compartir» | App instalada en Android | § A13 | 🔧 |

## 2. Procesos y estados — familia `PROC`

| ID | Elemento | Qué hace | Fuente del dato | Origen |
|---|---|---|---|---|
| C-PROC-LISTA | Tabla de procesos: estado, nombre, «proyecto · motor», cuándo, detalle desplegable | Lo vivo y lo próximo, ordenado por gravedad | Registro (§ A3) + almacén de eventos (§ A4) + ejecuciones de n8n (§ A6) | 🔧 |
| C-PROC-CONT | Contadores-filtro: Todos · Sin señal · Error · Revisión · En curso · Programado · Confirmado | Cuentan y filtran | Ídem | 🔧 |
| C-PROC-EST | Los seis estados de proceso (definición común, colores de la C) | Vocabulario único | § A4 (mapa de estados) | 🔧 |
| C-PROC-PROG | Barra de progreso «38 %» | Avance de un proceso en curso | **Solo** si el proceso emite `procesados`/total: hoy lo da el aviso `completado`/`parcial` de 10, no un avance en vivo [INV § 10] | ❌ como avance en vivo. La ficha propone «en curso desde HH:MM» y, al terminar, «N procesados»; la barra solo para lo que emita avance |
| C-PROC-ACC | Acciones de fila: «Lanzar ahora», «Ver log», «Reintentar», «Abrir» | Atajos a la acción del proceso | El lanzador de su motor (§ A6, § A7) | 🔧 |
| C-PROC-LOG | «Ver log» de un proceso | Abre la ejecución | `execution_url` que manda 10 (`CERVEZAS CODE\ARQUITECTURA.md` § 13; se confirma en H0) | ✅ en Cerveza · 🔧 en MONEYS (ERRORES no lo manda) |
| C-PROC-STOP | «Detener» un proceso en curso | Corta una ejecución | n8n: hipótesis de que la API pública permita parar una ejecución (no confirmado). Claude en la nube o en el portátil: no hay forma confirmada | ❌ hasta probarlo; la ficha lo deja fuera de v1 salvo n8n |

## 3. Lanzar — familia `LAN` (requisito «ejecutar en el momento cada flujo»)

Los nombres de la maqueta (`importar-tr`, `publicar-web`, `vaciar-cola`…) son ficticios. Estos son
los reales. Regla 7: **cada botón llama a la misma entrada que ya usa Telegram**.

| ID | Botón (nombre visible propuesto) | Entrada real que reutiliza | Origen |
|---|---|---|---|
| C-LAN-N8N | Familia: el «play» de cada flujo de n8n, uno a uno | Puente de n8n (§ A6) → `executeWorkflow` al flujo | 🔧 |
| C-LAN-CER-SYNC | Cerveza · Subir fotos y sincronizar la web | `/sync` de 11 → 5 (que llama a 6) [INV § 11] | 🔧 |
| C-LAN-CER-SQL | Cerveza · Solo sincronizar datos de la web | 6 tiene `executeWorkflowTrigger` [INV § 6] | 🔧 |
| C-LAN-CER-ENRIQ | Cerveza · Enriquecer borradores | `/enriquecer` → 4 | 🔧 |
| C-LAN-CER-IMPORT | Cerveza · Importar colección (EDU, NACHO TALONA, JORGE, A.NIETO) | `/importar_*` → importador común `OzAw7HA2ytBfOq2d` | 🔧 |
| C-LAN-CER-LOTE | Cerveza · Dar de alta lo de PDT LISTAR (RAMA LOTE) | **No existe entrada**: 1 solo tiene Drive Trigger cada 60 min; 11 tiene su llamada desactivada [INV § 1, comprobación 3] | ❌ hoy → 🔧 si Cerveza añade un `executeWorkflowTrigger` a 1 (cambio de ese proyecto) |
| C-LAN-CER-MARCAS | Cerveza · Publicar artículos de marca | `/marcas` → 8 | 🔧 |
| C-LAN-CER-9D | Cerveza · Aplicar fotos nuevas | 9D: schedule cada 12 h + manual; **sin** `executeWorkflowTrigger` | ❌ hoy → 🔧 con el mismo cambio que 1 |
| C-LAN-CER-9B | Cerveza · Aplicar ediciones del formulario | 9B: schedule + manual; sin entrada invocable | ❌ hoy → 🔧 ídem |
| C-LAN-MON-F1 | MONEYS · Fase I: importar Trade Republic (con el CSV) | Lanzador: CSV por Telegram → carpeta de Drive → Drive Trigger **semanal** [INV § MON 0 y 1] | 🔧 (ver Q-M1: hoy no arranca «en un momento») |
| C-LAN-MON-F2 | MONEYS · Fase II: consolidar «mes» | Lanzador «consolida mes año» → `A99pEc08Gdw2Hw0h` | 🔧 |
| C-LAN-MON-F3 | MONEYS · Fase III: exportar «mes» al Sheet | Lanzador «exportar» → `MbU7OlFoNgqi6uIH` | 🔧 |
| C-LAN-MON-F4 | MONEYS · Fase IV: report de «mes» | Lanzador «reporte» → `xieYbInrDIQzPPiQ` (**no exportado**) | ❌ hasta ver su JSON (Q-M2) |
| C-LAN-TRA | Transcripciones · Enviar un link | Es la pestaña de envío (C-TRA-ENVIO): el único «lanzar» de ese flujo es mandarle una entrada | 🔧 |

## 4. Interruptores de n8n — familia `SW`

| ID | Elemento | Fuente | Origen |
|---|---|---|---|
| C-SW-TODOS | Interruptor de «todos los flujos» (**REQ** Cerveza 1 y MONEYS 1), uno por proyecto y uno global | API pública de n8n, publicar/despublicar (§ A6) | 🔧 |
| C-SW-FLUJO | Interruptor de cada flujo, con su horario («cron 0 6 * * *») y su aviso de riesgo | Ídem; horario del registro, sacado del inventario | 🔧 |

## 5. Comandos de Claude y rutinas — familias `CMD` y `RUT`

| ID | Botón | Qué es hoy [INV § Tareas] | Origen |
|---|---|---|---|
| C-CMD-IDENT | Cerveza · Identificar fotos de PDT LISTAR | Prompt `tarea_listado_pdt_lote.md` + skill `inventario-visual-drive`; ad hoc, sin tarea programada; deja `_listado.txt` en Drive. Necesita Drive y visión, **no** archivos locales | 🔧 |
| C-CMD-MARCAS | Cerveza · Protocolo de marcas | Tarea `protocolo-marcas-semanal` (martes 10:00, **desactivada**). Necesita archivos locales (prompt, clave de cuenta de servicio, Python) | 🔧 |
| C-CMD-ARMON1 | Cerveza · Armonización, puerta 1 | Tarea `armonizacion-puerta-1-semanal` (desactivada). Prompt local + Sheets + Notion | 🔧 |
| C-CMD-ARMON2 | Cerveza · Armonización, puerta 2 (escribe en el maestro) | Tarea `armonizacion-puerta-2-semanal` (desactivada). Clave local + Drive + Notion | 🔧 |
| C-CMD-FOTO | Cerveza · Cambiar la foto de una pieza (foto + código) | Skill `actualizar-foto-drive`: Drive + **Claude in Chrome**, «no funciona desde móvil». Hay alternativa de servidor ya construida: 9C (formulario) + 9D | 🔧 por 9C/9D (la ficha lo justifica) |
| C-CMD-FORMATO | Transcripciones · Dar formato a lo transcrito | Tarea de Cowork `transcripciones` (desactivada, `migratedToRemote`, lee un archivo local: desalineada) | 🔧 |
| C-CMD-PANEL | MONEYS · Subir el panel (`/subir-panel-moneys`, de la maqueta) | Skill local con SSH al servidor | 🔧 (portátil). Fuera de los requisitos: la ficha decide si entra |
| C-RUT | Rutinas («varios mandos encadenados») | Nuevo: § A8 | 🔧 |
| C-RUT-PLAYA | Rutina «Publicar las fotos de una colección» (= «lote-cerveza» de la maqueta) | Encadena importar → identificar → alta → enriquecer → subir y sincronizar | 🔧 (ver § A15) |

## 6. Consultas con respuesta en pantalla — familia `CON` (**REQ**)

| ID | Elemento | Fuente | Origen |
|---|---|---|---|
| C-CON-CANAL | El canal: pregunta → «esperando…» → respuesta en pantalla, sin guardarla (P15) | Nuevo: § A7.4 | 🔧 |
| C-CON-SPLIT | Consultas de Splitwise de MONEYS | Las skills **no existen**: el plan solo fija su contrato | 🔧 (contrato) |

## 7. Registro, avisos y Telegram — familias `REG`, `AV`, `TG`

| ID | Elemento | Fuente | Origen |
|---|---|---|---|
| C-REG | Registro («hoy y ayer»: hora, proceso, proyecto, resultado) | Almacén de eventos (§ A4) | 🔧 |
| C-AV-PEST | Pestaña de notificaciones, troncal, con estado en cada aviso (**REQ** Cerveza 4) | § A9 | 🔧 |
| C-AV-N8N | Avisos de ejecuciones de n8n, sobre todo errores | Bifurcación en 10, ERRORES MONEYS y el Lanzador (§ A4, § A10) + ejecuciones por API | 🔧 |
| C-AV-CLAUDE | Avisos de tareas y skills de Claude, sobre todo si fallan | Confirmación del adaptador de Claude (§ A7) | 🔧 |
| C-AV-PROX | Próximas ejecuciones («en 8 horas se ejecutará SINCRONIZACIÓN WEB») | Horarios del registro (§ A3), calculados por el Centro de mando | 🔧 |
| C-AV-SINSENAL | Aviso «Sin señal» (el único rojo sólido de la C) | Vigilante (§ A5) | 🔧 |
| C-AV-SALUD | Avisos de salud de los motores (n8n caído, `pdf-endpoint` caído, servidor saturado) | § A12 | 🔧 |
| C-AV-LANZ | Acuse y resultado de lo que se lanza desde el Centro de mando | § A6, § A7 | 🔧 |
| C-AV-REV | Revisiones pendientes (P16) como avisos | § A11 | 🔧 |
| C-AV-REGLAS | Reglas de relevancia: qué suena, qué se agrupa, qué solo se guarda; editables | § A9 | 🔧 |
| C-TG | Bloque «Telegram» («El bot sigue donde estaba» · «Abrir el bot») | Enlace `tg://` al bot; convivencia en § A10 | ✅ el enlace · 🔧 la convivencia |

## 8. Cerveza: protocolo de errores — `CER-PROT` (**REQ** Cerveza 5)

| ID | Elemento | Fuente | Origen |
|---|---|---|---|
| C-CER-PROT | Pestaña «Códigos en protocolo»: los CODE ITEM en `pendiente_revision` o `pdt_identificación`, con seguimiento y lo nuevo marcado | Sheet maestro `CERVEZAS`, columna Q [INV § Sheet maestro]. **`pdt_regeneración` no entra** (es un paso normal, no un error). El valor suelto `pdt_revisión` sí entra, marcado como «fuera de vocabulario» (Q-C3) | 🔧 |

## 9. MONEYS: guía del ciclo y revisiones — `MON-GUIA`, `REV` (**REQ** MONEYS 4)

| ID | Elemento | Fuente | Origen |
|---|---|---|---|
| C-MON-GUIA | Guía del ciclo mensual: «Consolidación pendiente de revisión. Próximo paso: fase III de octubre» | Motor de ciclos (§ A11), con Splitwise y el Sheet | 🔧 |
| C-MON-BLOQ | Botón bloqueado con su motivo («Noviembre no está consolidado») | Ídem; se comprueba otra vez al lanzar | 🔧 |
| C-MON-DESBLOQ | Desbloqueo confirmado (P14): riesgo, confirmación, registro | Ídem | 🔧 |
| C-REV | Revisiones «Revisión fase X» (P16), con qué mirar, y cerrarlas como buenas o rechazadas | § A11; sirve también para Cerveza (§ A11.6) | 🔧 |

## 10. Cifras y accesos de cada proyecto — `CAB`, `TRA`

| ID | Elemento | Fuente | Origen |
|---|---|---|---|
| C-CAB-MON | Cabecera de MONEYS: descripción, cifras («Tesorería», «Sin conciliar», «Último cierre»: **provisionales**), enlace al panel | Las cifras salen del **mismo sitio que el panel** (`/api/moneys`); hoy responde 503 [INV § MONEYS] | 🔧 (depende de MONEYS) |
| C-CAB-CER | Cabecera de Cerveza: «Piezas», «Por revisar», «Último lote», enlace a la web | Web de la colección `GET /api/stats` (hipótesis: `CERVEZAS CODE\ARQUITECTURA.md` § 10; no se ha llamado) y Sheet maestro | 🔧 |
| C-CAB-TRA | Cabecera de Transcripciones: «En cola», «Esta semana», «Minutos» | Cola de Notion (§ A14). «Minutos» no existe en la cola | 🔧 · ❌ «Minutos» (la ficha propone quitarlo o leerlo del worker) |
| C-TRA-COLA | Acceso directo a la cola pendiente: abre la vista de `Pendiente` en Notion, con cuántas hay y la más antigua | Cola de tareas de Notion | 🔧 |
| C-TRA-ENVIO | Pestaña «Enviar» (antes `/entrada/`): link + opciones, lo más rápida posible; y entrada desde «Compartir» de Android | Mismo webhook `/webhook/cola-transcripcion` [INV § TRANS] | 🔧 |
| C-TRA-AVISOS | Avisos de transcripciones terminadas (`Hecho`) y fallidas (`Fallido`, `Rechazado`, atascadas > 6 h) | Vigilancia de la cola desde el servidor (§ A14) | 🔧 |
| C-CUOTA | Medidor «Cuota de Claude 38 %» | No hay API oficial [INV § Claude] | ❌ como cifra viva. La ficha propone «última lectura conocida» o quitarlo |

## 11. Lo que la maqueta inventó (sin origen real)

Se listan para que nadie los construya. Ninguno está en `REQUISITOS_NIETO.md`.

| En la maqueta | Qué es en realidad | Propuesta |
|---|---|---|
| `snapshot-patrimonio` (n8n, 23:00, «Sin señal») | No existe ningún flujo así [INV, tablas] | Fuera. Sirve de **ejemplo del aviso «Sin señal»**, que sí se construye |
| `importar-tr` (cron 06:00) | La fase I real sondea **una vez por semana** y no tiene hora fija | Se sustituye por C-LAN-MON-F1 |
| `conciliar-octubre`, `cierre-mensual` (Claude) | No existen | Fuera. El hueco lo ocupa la guía (C-MON-GUIA) |
| `aviso-recibos` (n8n) | No existe | Fuera |
| `recortar-etiquetas`, `inventario-visual-drive` (Claude) | Son skills del plugin, sin tarea ni disparo. `inventario-visual-drive` es la base de C-CMD-IDENT | Fuera como botones sueltos; dentro de C-CMD-IDENT |
| `inventario-visual · revisión` («12 copas… hasta que las confirmes») | No existe una revisión de copas | Fuera. El concepto vive en C-REV |
| `protocolo-marcas` como **n8n** a las 02:00 | Es una tarea de Claude, martes 10:00 | Se corrige: C-CMD-MARCAS |
| `publicar-web`, `publicar-al-cerrar-lote` | Son 5 → 6, por horario, no al cerrar un lote | C-LAN-CER-SYNC |
| `backup-fotos` (domingo 04:00) | No existe | Fuera |
| `cola-entrada` («cada 10 min», con progreso) | Es un webhook; no tiene horario ni progreso | Se corrige: el flujo es C-LAN-TRA; lo que avanza es la cola (C-TRA-*) |
| `limpieza-audios` («borra audios de más de 30 días») | No existe | Fuera |
| `traducir-reunion`, `resumen-semanal`, `/resumen-del-dia` | No existen | Fuera |
| `vaciar-cola` (y su «error 502») | No existe un «vaciar» en el servidor: la cola la vacía el worker del portátil cuando arranca | Fuera de v1; entra en la línea de independencia del portátil (§ A7.5) |
| `/cierre-diario` | Es una skill de trabajo con Notion, no un proceso de los tres proyectos | Fuera |
| `/transcribir-clases` | Skill de vídeo del plugin; no es el flujo de Transcripciones | Fuera |
| Rutina `cerrar-el-dia` | Encadena tres cosas que no existen | Fuera |
