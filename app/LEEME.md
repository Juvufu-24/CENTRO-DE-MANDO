# app/ — Centro de mando (solo en local)

Python 3 + Flask, SQLite en modo WAL (§ A1), interfaz v2 (`INTERFAZ_V2.md`). Nada de aquí habla con un
sistema real: n8n, el puente `CM · PUENTE`, las rutinas de Claude y el webhook de la cola de
Transcripciones son **simulados**, con datos de ejemplo.

## Arrancar

Desde la raíz del repositorio:

```powershell
python -m pip install -r app/requirements.txt
```

```powershell
python app/arrancar_local.py
```

Abre **http://localhost:8020**. Para el flujo con llave hace falta `localhost`, no `127.0.0.1`: WebAuthn no acepta una IP como dominio.

El arranque imprime la **contraseña de la sesión** (se genera al vuelo y no se guarda en ningún archivo).

**En el ordenador** (decisión de Nieto del 25/11/2026: sin Windows Hello):

1. Entra con la contraseña. En el ordenador no se registra ninguna llave.
2. Cada interruptor, cada lanzamiento y la rutina **vuelven a pedir la contraseña**. El permiso vale
   5 minutos y solo para esa acción con esos datos (§ A19.1). Contrapesos (S-07): cuenta en el mismo
   freno que la entrada (10 fallos por IP cada 15 min), cada intento queda en el Registro y **tres
   contraseñas mal seguidas cierran la sesión**.

**En el Android**, la llave con la huella: se entra con la contraseña una vez, la app ofrece registrar la
llave de ese móvil, y desde ahí se entra y se confirma con la huella. Qué usa cada aparato lo decide su
**sesión**, no el navegador: una sesión abierta con la llave (o en la que se registró una) confirma con la
huella; cualquier otra, con la contraseña. El navegador solo decide si se *ofrece* registrar una llave
(en un móvil, o con `--autenticador-prueba`). Dar de alta una segunda llave pide siempre la huella de una
que exista: la contraseña no basta (§ A20.6). Revocar la llave de un móvil perdido sí se puede desde el
ordenador, con la contraseña (§ A19.1), y cierra las sesiones de esa llave.

Opciones:

| Opción | Para qué |
|---|---|
| `--autenticador-prueba` | **Apagada por defecto.** Solo para probar desde el ordenador el flujo del Android: carga en la página un autenticador WebAuthn de prueba (una llave ES256 de verdad, hecha con WebCrypto y guardada en el `localStorage` del navegador, que el servidor verifica igual que una real) y hace que la pantalla ofrezca registrar la llave como en el móvil. La «huella» la pone el navegador sin preguntar: **no protege nada**, y nunca se sirve en el servidor |
| `--desplazar 100` | Puertos 8120, 8121, 5779 y 5780. El arranque se niega a empezar si los suyos están ocupados (en Windows dos servidores pueden enlazar el mismo puerto sin error) |
| `--base app/local/otra.db` | Otra base. Por defecto, `app/local/centro.db` (fuera de git), que conserva las llaves entre arranques |

Para parar: **Ctrl+C** en la terminal del arranque. Si se mata el proceso de otra forma, en Windows sus
cinco hijos siguen vivos y hay que pararlos a mano.

## Qué levanta

| Proceso | Puerto | Qué es |
|---|---|---|
| n8n simulado | 5679 | La API pública de n8n (M-17 a M-20), con datos de ejemplo: todo publicado salvo RAMA LOTE y 9B, un borrador en 6. SQL, un error en FOTOS WEB, MARCAS sin señal y el BARRIDO en curso |
| puente falso | 5680 | Hace de `CM · PUENTE` (verifica cada lanzamiento con el Centro antes de ejecutar, § A20.4), de rutina de Claude en la nube y de webhook de la cola |
| `centro-n8n` | 8021 | El único que tiene la clave de n8n; lista cerrada (§ A20.2) |
| `centro-web` | 8020 | La app y su API |
| `centro-tareas` | — | Cada 5 s en local (60 s en el servidor): latido, lectura de n8n, vigilante, avisos y rutinas |

## Un recorrido

- **Procesos:** toca una fila para ver su detalle: «Lanzar ahora» o «Reintentar», «Ver log» e «Ir al
  interruptor». Los contadores filtran; la franja «Requiere tu atención» lleva a lo grave.
- **Mandos:** el interruptor de cada flujo, el de «todos» (por proyecto y global), el «play» de cada
  flujo, los comandos de Claude y la rutina **«Publicar las fotos de una colección»**: elige colección,
  mira la comprobación previa, confirma (contraseña en el ordenador, huella en el móvil) y sigue los cinco pasos (tarda un par de minutos
  contra el simulado; si el BARRIDO de ejemplo sigue en curso, el paso 4 espera a que termine).
- **Avisos:** sin resolver o todos, por tipo; al abrir uno pasa a «visto»; se resuelve a mano o solo.
- **Enviar:** un link de YouTube o X va a la cola (simulada) con los dos campos del formulario.
- **Registro:** lo que ha pasado y lo que has hecho.
- **Preferencias:** vista, tema, qué suena, llaves (revocar; registrar, solo en el móvil) y cerrar la sesión.
- **Guía** (pestaña MONEYS): el siguiente paso del ciclo, las fases de cada mes abierto, por qué está
  bloqueada una y cómo saltarlo, y el cierre del mes.
- **Protocolo** (pestaña Cerveza): los códigos pendientes de identificar o revisar, con su historia. En
  local lee `simulados/hoja_cerveza.json`.
- **Marcas** (pestaña Cerveza): la semana por fases, los candidatos y contestarlos. En local usa una copia de
  `simulados/notion_marcas.json`, que el puente falso cambia al contestar.

## Pruebas

```powershell
python -m pytest app -q -p no:anyio
```

(`-p no:anyio` solo silencia un aviso de un complemento ajeno instalado en el portátil.)

## En el servidor (cuando Nieto haya hecho lo suyo; no se ha desplegado nada)

- `centro-web`: `gunicorn -w 1 --threads 16 -k gthread -b 127.0.0.1:8020 'centro.web:crear_app()'`
- `centro-tareas`: `python -m centro.tareas`
- `centro-n8n`: `python -m centro_n8n`, con su propio usuario y su propio `.env` (`N8N_API_KEY`,
  `N8N_URL=http://127.0.0.1:5678`)

Las variables, sin valores, están en `.env.example` (raíz del repositorio). `CENTRO_RP_ID` y
`CENTRO_ORIGEN` tienen que ser el dominio definitivo (Q-A1) antes de registrar la primera llave.

## Mapa

| Archivo | Pieza | § / ficha |
|---|---|---|
| `../config/procesos/<proyecto>/<id>.yaml` | Registro de procesos | A3, A20.7 |
| `../config/rutinas/<id>.yaml` | Rutinas | A8, A19.11 |
| `centro/registro.py`, `centro/cron.py` | Carga y validador del registro; cron en hora de Madrid y en palabras | A3, A5, C-SW-FLUJO |
| `centro/eventos.py`, `../config/emisores.yaml` | `POST /api/eventos` | A4, A20.5 |
| `centro/vigilante.py`, `centro/tareas.py` | «Sin señal», acuse del puente, cola caducada, latido | A5, A19.6 |
| `centro/estados.py` | Los siete estados y `/api/procesos` | C-PROC-LISTA, A19.5 |
| `centro/acceso.py`, `centro/llaves.py` | Contraseña, sesión, reconfirmación con contraseña (ordenador) o llave (Android), permisos de un solo uso | A2, A19.1, A20.6 |
| `centro/interruptores.py` | Interruptor de un flujo y de «todos» | C-SW-FLUJO, C-SW-TODOS, A6.3 |
| `centro/lanzar.py` | Lanzar por el puente, la nube o la cola del portátil | A6.1, A19.9, A20.4, A20.14 |
| `centro/rutinas.py` | La rutina de «la playa» | C-RUT, C-RUT-PLAYA |
| `centro/avisos.py` | Avisos y qué suena | C-AV-PEST, C-AV-N8N, A9 |
| `centro/enviar.py` | Enviar a la cola de Transcripciones | C-TRA-ENVIO |
| `centro/ciclo.py`, `../config/ciclos/moneys-mensual.yaml` | La guía del ciclo: estado, bloqueos, desbloqueo y cierre | C-MON-GUIA, C-MON-BLOQ, C-MON-DESBLOQ, A26 |
| `centro/revisiones.py` | Revisiones de Nieto | C-REV, A11.5 |
| `centro/protocolo.py`, `centro/sheets.py`, `../config/protocolo.yaml` | Protocolo de Cerveza y la lectura del Sheet | C-CER-PROT, C-CAB-CER, A26 |
| `centro/marcas.py`, `centro/notion.py`, `../config/marcas.yaml` | Marcas: la lectura de Notion y la respuesta única | `PLAN/06` |
| `centro/mandos.py` | Lo que pintan Mandos y Registro | interfaz v2 |
| `centro/salud.py`, `../config/salud.yaml` | Sondas y pie de salud | C-ARM-PIE, A12 |
| `centro/mantenimiento.py` | Retención y copias | A4, A20.12 |
| `centro/static/`, `centro/templates/` | La interfaz v2 | `INTERFAZ_V2.md` |
| `centro_n8n/servicio.py`, `centro/n8n_cliente.py` | La clave de n8n, aparte; su cliente | A6.2, A6.4, A20.2 |
| `simulados/n8n_falso.py`, `simulados/puente_falso.py` | Los simulados | M-17 a M-20 |
