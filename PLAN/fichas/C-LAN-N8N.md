# C-LAN-N8N — El «play» de cada flujo de n8n

**Cubre:** C-LAN-N8N, C-LAN-CER-SYNC, C-LAN-CER-SQL, C-LAN-CER-ENRIQ, C-LAN-CER-IMPORT,
C-LAN-CER-LOTE, C-LAN-CER-MARCAS, C-LAN-CER-9D, C-LAN-CER-9B y C-LAN-TRA. Las fases de MONEYS
tienen ficha propia (C-LAN-MON).

**Qué ve y qué hace Nieto.** En la fila de cada flujo lanzable hay un «play»: lo toca, confirma, y
la fila pasa a «En curso» hasta que el propio flujo dice cómo ha terminado.

**Estados que muestra.**
- **Reposo:** «Última: hoy 14:00 · Confirmado» (del almacén de eventos, § A4).
- **Confirmación:** «¿Lanzar Subir fotos y sincronizar la web?» con un segundo toque. Piden huella los
  que escriben o gastan API: enriquecer, importar, marcas, sincronizar, 9D… (§ A20.7, Q-A8).
- **Enviando → Aceptado:** el puente responde `202` en menos de un segundo (hipótesis, se mide en H0).
- **En curso desde HH:MM**, sin barra de avance (C-PROC-PROG): al terminar, «N procesados» si el
  flujo lo emite.
- **Confirmado / Sin pendientes / Revisión (parcial) / Error**, con «Ver ejecución».
- **No disponible**, gris y con motivo: «Ya está en curso (empezó 13:00 por su horario)», «Apagado:
  enciéndelo para lanzarlo» (solo si H0 lo exige), o «Sin entrada invocable (Q-C1)».
- **Error de lanzamiento:** sin acuse del puente en 60 s (§ A5, punto 5).

**De dónde sale el dato.** Qué flujos hay, su acción y sus parámetros: el registro (§ A3). Los
destinos y sus entradas: [INV § 3, 4, 5, 6, 8, 11, comprobación 3]. El estado: eventos (§ A4) y
lectura de ejecuciones (§ A6.4), que también ve lo lanzado por horario o por Telegram.

**Qué pasa al tocarlo, paso a paso.**
1. La pantalla pide `POST /api/procesos/<id>/lanzar {parametros}` (ruta única, § A20.14).
2. El servidor comprueba: el proceso existe en el registro, no hay otra ejecución en curso del mismo
   flujo (§ A6.1, concurrencia; 11 no tiene ese freno [INV § 11]) y, si H0 lo exige, que esté
   publicado. Crea `lanzamiento_id` y un evento `iniciado`.
3. Llama al puente `CM · PUENTE` (§ A6.1) por `127.0.0.1:5678`, con la acción del registro.
4. El puente verifica el lanzamiento con el Centro (`GET /api/lanzamientos/<id>/verificar`, § A20.4),
   valida la acción contra su catálogo cerrado, responde `202` y ejecuta el destino con
   Execute Workflow **esperando**, con la misma entrada que le pasa 11.
5. Al terminar o fallar, el puente hace `POST /api/eventos` con `lanzamiento_id` y el estado. Los
   avisos propios del flujo a `10.` siguen yendo a Telegram, como hoy.
6. La pantalla recibe el cambio por SSE (§ A1). Si en `tiempo_max_min` no hay evento, el vigilante
   lo marca «Sin señal» (§ A5, punto 3).

**Miembros de la familia.**

| ID | Botón | Acción del puente · destino | Parámetros | Hoy | Falta |
|---|---|---|---|---|---|
| C-LAN-CER-SYNC | Subir fotos y sincronizar la web | `cerveza.sync` → 5 `L0ngfO6gTBYdwLZU` (llama a 6) | — | `executeWorkflowTrigger`; 11 `/sync` [INV § 5, 11] | Puente |
| C-LAN-CER-SQL | Solo sincronizar datos | `cerveza.sql` → 6 `Q0eDeja1cyYI1TJO` | `origen: centro` (6 responde por Telegram si `origen=telegram` [INV § 6]) | `executeWorkflowTrigger`; no está en 11 | Puente |
| C-LAN-CER-ENRIQ | Enriquecer borradores | `cerveza.enriquecer` → 4 `Rr874Wzu2UA2v67U` | — (10 por tanda: **hipótesis**, sin base medida, § A20.13; se lee en H0 (c)) | Sí; 11 `/enriquecer` | Puente |
| C-LAN-CER-IMPORT | Importar colección | `cerveza.importar` → `OzAw7HA2ytBfOq2d` | `coleccion` ∈ EDU, NACHO TALONA, JORGE, A.NIETO (`accion` `importar_*`) | Sí; 11 `/importar_*`; límite 17/20 [INV § 3] | Puente |
| C-LAN-CER-MARCAS | Publicar artículos de marca | `cerveza.marcas` → 8 `aPhtRSZh4gFpfoSa` | El mismo límite que manda 11 (hasta 2) | Sí; 11 `/marcas` [INV § 8] | Puente |
| C-LAN-CER-LOTE | Dar de alta lo de PDT LISTAR | `cerveza.lote` → 1 `qLh2HjUqGozf39Oq` | — | **No**: solo Drive Trigger cada 60 min [INV § 1] | `executeWorkflowTrigger` en 1 (Q-C1) |
| C-LAN-CER-9D | Aplicar fotos nuevas | `cerveza.9d` → 9D `JKrTgteWNroNvfDM` | — | **No**: horario 12 h + manual | Ídem (Q-C1) |
| C-LAN-CER-9B | Aplicar ediciones del formulario | `cerveza.9b` → 9B `l2pzmdtg8WE4RtIP` | — | **No**: horario + manual | Ídem (Q-C1) |
| C-LAN-TRA | Enviar un link | No pasa por el puente: es la pestaña C-TRA-ENVIO (§ A14) | link y opciones | Webhook `cola-transcripcion` | Ver C-TRA-ENVIO |

**Sin «play», a propósito:** 0.1, 0.2, 0.3 y 2 (sub-flujos que necesitan datos de quien los llama),
0.4 (lo dispara un correo), 7, 9A y 9C (responden a una consulta o a un formulario: sin entrada no
hacen nada), `10.`, `ERRORES MONEYS` y 11 (receptores y lanzador de Telegram). Tienen interruptor
(C-SW-FLUJO), no botón. 3.A no figura en el registro (§ A6.3).

**Piezas que necesita.** Puente (§ A6.1), registro (§ A3), eventos (§ A4), lectura de ejecuciones
(§ A6.4), vigilante (§ A5), avisos de acuse y resultado (§ A9, C-AV-LANZ).

**Lo que existe hoy y se reutiliza.** Los cinco destinos con `executeWorkflowTrigger` y sus avisos a
`10.` [INV § 3–6, 8, 10]; el catálogo cerrado de 11 como modelo del del puente; el patrón
`execution_url` de `10.` para «Ver ejecución».

**Lo que hay que construir.**
- `CM · PUENTE` con las acciones de la tabla. *Hecho:* con un flujo de prueba como destino, `202` en
  < 2 s y evento final con el mismo `lanzamiento_id`; una acción fuera de catálogo responde `400`; un `lanzamiento_id` inventado no ejecuta nada (§ A20.4).
- `POST /api/procesos/<id>/lanzar` con huella y concurrencia. *Hecho:* dos toques seguidos dan un
  lanzamiento y un «Ya está en curso».
- Botones y estados en la fila. *Hecho:* cada estado de la lista se ve con un evento simulado.
- Una declaración del registro por miembro, con `tiempo_max_min` medido en H0.

**Seguridad y riesgo.** El token del puente vive en el `.env` del Centro y en una credencial Header
Auth de n8n (§ A16), nunca en un nodo. El catálogo cerrado impide que el puente lance algo no
declarado. *Caso de control:* una llamada sin cabecera debe dar `401` y no dejar ejecución del
destino en el historial. Si el puente falla, nada se lanza y la fila dice «Error de lanzamiento».
Enriquecer y marcas usan la API de pago que ya usaban (Q-C6): lo dice la confirmación.

**Cómo se prueba sin tocar producción.** Puente de prueba con una acción `prueba.eco` hacia un flujo
nuevo `CM · PRUEBA` (espera N segundos y termina en ok, parcial o fallo según el parámetro). Con él
se prueban todos los estados. Los destinos reales solo se lanzan, la primera vez, con Nieto delante.

**Depende de / bloquea a.** Depende de H0 (§ A18), Q-N4, Q-C1 (tres miembros). Bloquea a C-RUT,
C-RUT-PLAYA, C-PROC-ACC, C-AV-LANZ.

**Preguntas abiertas.** Q-C1 (se asume (a): LOTE, 9D y 9B entran cuando Cerveza añada la entrada),
Q-C6 (se asume (a)), Q-N4. *Falta en el inventario:* qué campos exactos pasa 11 a cada destino y si
sus `executeWorkflowTrigger` aceptan campos de más (`lanzamiento_id`, `origen`).

**Coste.** Puente y endpoint: 1,5 días. Botones y estados: 1 día. Recurrente: ninguno nuevo (el
puente corre en el n8n que ya existe).
