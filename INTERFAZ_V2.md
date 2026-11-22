# Interfaz v2 del Centro de mando (21/11/2026)

**Maqueta:** https://claude.ai/artifact/JMzN8AiEhchGRTiBmCZg7Y. Es privada, con datos de ejemplo, y no
sustituye a la C ni a la D. Se entra con «Entrar con huella». En **Preferencias → Recorridos de la
maqueta** están los estados que en la app se producen solos: cargando, vacío, n8n caído, sin red,
«Compartir» y un push. «La playa»: Cerveza → Mandos → la rutina, arriba del todo.

## Qué tomé de la D y por qué

| De la D | Qué problema de la C resuelve |
|---|---|
| Interruptor grande (52×30) | El de la C (36×20) no se acierta con el pulgar al sol. Rehecho con las esquinas y el dorado de la C |
| Botones de 44 px como mínimo | Los de la C medían 34 px, por debajo del mínimo táctil (P11) |
| Franja «Requiere tu atención» | En la C había que recorrer toda la tabla para encontrar lo grave. Aquí solo Sin señal, Error y Revisión, cada uno con un toque hasta su fila |
| Cifras en rejilla de dos | A 375 px, las tres cifras de la C en línea se partían sin orden |

**Descartado de la D:** las tarjetas por proyecto en acordeón, el carrusel y el mosaico (rompen la tabla
densa de la C). La piel propia de cada proyecto, con Lora y papel (sería un collage). «Tus atajos» (no
tiene ficha, y «Cambiar» sería configuración nueva). La pantalla de acceso con PIN (§ A2). Sus
procesos inventados.

**Añadido mío, no de la D:** en móvil la navegación baja al pie (Procesos · Mandos · Avisos · Enviar
· Más), porque siete vistas no caben arriba y se manejan con el pulgar. En escritorio se queda el
selector de vistas de la C. Cada flujo ocupa una sola fila, con el interruptor y el «play», así «la
playa» de los requisitos se hace en una fila.

## Dónde está cada ID (§§ 1–10 del catálogo)

| ID | Dónde |
|---|---|
| ARM-ACCESO, ARM-REAUTH | Pantalla de entrada (huella y contraseña, sin PIN). Hoja «Confirmar con huella» en toda acción de § A20.7, con la lista al pie |
| ARM-CAB, BUSC, TABS, VISTAS | Cabecera. Punto rojo en las pestañas con un aviso grave. Número de avisos nuevos en «Avisos». Vistas deshabilitadas si el proyecto no las tiene |
| ARM-PIE | Pie: «n8n en línea · portátil: hace 3 h · última lectura · ● 1». Tocarlo abre la salud de cada motor |
| ARM-VAR → Preferencias, ARM-ATAJOS | Preferencias: lista, densidad, tema. Atajos solo en escritorio (columna lateral) |
| ARM-PANT | Esqueleto, vacío por vista, vacío por filtro, «n8n no responde… última lectura buena», sin red (lanzar desactivado), avisos flotantes |
| ARM-PWA | Preferencias → Este móvil (avisos, prueba, llaves). «Compartir» un link → Enviar; una foto → Cambiar la foto |
| PROC-LISTA, CONT, EST | Procesos: tabla con siete estados (más Apagado, gris), contadores que suman «Todos» |
| PROC-PROG | «En curso desde HH:MM», sin %. La rutina enseña pasos reales |
| PROC-ACC, PROC-LOG | Detalle de la fila: Lanzar ahora / Reintentar / Ver log (gris en Claude) / Ir al interruptor |
| PROC-STOP | No aparece (fuera de v1) |
| LAN-N8N, CER-SYNC, SQL, ENRIQ, IMPORT, MARCAS | Mandos → fila de cada flujo, «play». Importar pide la colección |
| LAN-CER-LOTE, 9D, 9B | Igual, marcados «pendiente: Q-C1» |
| LAN-MON-F1…F3 | Guía: botón de cada fase con su mes y su bloqueo. F1 = subir el CSV |
| LAN-MON-F4 | Guía: fase IV gris, «fuera de v1 · Q-M2» |
| LAN-TRA, TRA-ENVIO | Vista Enviar: pegar, origen, enviar, repetido, rechazado, flujo apagado |
| SW-TODOS | Mandos, arriba: uno global y uno por proyecto. Plan con excluidos (borrador de 4), huella, flujo a flujo, «Mixto: 8 de 10 · Reintentar 1» |
| SW-FLUJO | Mandos: interruptor por flujo, con horario, «⚠ cambios sin publicar», «fuera de todos» y candados |
| CMD-IDENT, MARCAS, ARMON1, ARMON2, FORMATO | Mandos → Claude: corriendo en la nube · en cola en el portátil (hace 3 h) · caducada · error |
| CMD-FOTO | Mandos → «Cambiar la foto de una pieza» (9C + 9D). También desde «Compartir» |
| CMD-PANEL | No aparece (la ficha lo saca de v1) |
| RUT, RUT-PLAYA, RUT-PLAYA-FALLOS | Mandos → Rutina: colección, comprobación previa, huella, 5 pasos, «Listo: 31 en la web · 9 en protocolo». Se puede simular un fallo en el paso 3 |
| CON-CANAL, CON-SPLIT | Mandos (MONEYS) → «Preguntar a Splitwise»: 0:42 con cancelar, respuesta «no se guarda» |
| REG | Vista Registro: hoy y ayer, filas desplegables, sin acciones |
| AV-PEST, AV-N8N, CLAUDE, PROX, SINSENAL, SALUD, LANZ, REV | Vista Avisos: nuevo/visto/resuelto, agrupado («3 errores de FOTOS WEB»), filtros y detalle con botones según el tipo |
| AV-REGLAS | Preferencias → Avisos: suena/silencio/solo registro, horas de silencio, «cambiada por ti» |
| TG | Mandos → Telegram: bots, paridad, bifurcación por flujo |
| CER-PROT | Vista Protocolo: tres grupos, «nuevo», «lleva N días», «salió» |
| MON-GUIA, MON-BLOQ, MON-DESBLOQ, REV | Vista Guía: **«Octubre: consolidación pendiente de revisión. Próximo paso: fase III de octubre»**, bloqueo con «Saltar el bloqueo» y su riesgo, revisiones con «Dar por buena» / «Rechazar» |
| CAB-MON | Cabecera de MONEYS: cifras «ejemplo · provisional», sin «Sin conciliar» (Q-M11) |
| CAB-CER, CAB-TRA, TRA-COLA | Cabeceras de proyecto. En Transcripciones, «Fallidas esta semana» (Q-T5) y la tarjeta de la cola |
| TRA-AVISOS | En Avisos (fallida, lista) |
| CUOTA | No aparece (Q-A6, opción a). Se dice en Preferencias |

Nada del § 11 aparece. «Sin señal» se enseña con `6. SQL` (04:00).

## Lo que no pude representar

El push con el móvil bloqueado: se simula con una tarjeta arriba. La huella de Android: se simula con
un toque. «Pegar»: el visor no deja leer el portapapeles, así que se pega con el teclado. «Compartir»:
se simula desde Preferencias. Las duraciones de verdad: en la maqueta los pasos duran segundos, y lo
dice.

## Para el plan (no he cambiado nada)

1. **§ A6.3 / C-SW-TODOS:** con § A19.13 (fuera 7, 9A y 9C; dentro 11), «todos» son **13** (Cerveza 10,
   MONEYS 2, Transcripciones 1), no 16. La maqueta enseña las cifras que salen de esa lista.
2. **C-CON-CANAL dice «en Preguntar»** y **C-AV-REGLAS y C-ARM-PWA dicen «Ajustes»**, pero ninguna de
   las dos es una vista de C-ARM-VISTAS. Las he puesto en Mandos y en Preferencias.
3. **C-RUT-PLAYA** pone «tanda 2 · 34 movidas», y § A19.13 dice que no se puede contar el origen. Lo
   he dejado como una suma de los `procesados` de cada tanda.
