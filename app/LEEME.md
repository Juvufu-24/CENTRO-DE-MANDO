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

Abre **http://localhost:8020**, no `127.0.0.1`: WebAuthn no acepta una IP como dominio.

El arranque imprime la **contraseña de la sesión** (se genera al vuelo y no se guarda en ningún archivo).

1. Entra con «Usar contraseña» y esa contraseña.
2. La app te pide **registrar la llave de este aparato**: con Windows Hello, pon el dedo o el PIN de
   Windows. Sin llave no se puede encender, apagar ni lanzar nada (§ A2, § A20.7).
3. Desde ahí entras con «Entrar con huella», y cada interruptor, cada lanzamiento y la rutina vuelven a
   pedir la huella: el permiso vale 5 minutos y solo para esa acción con esos datos (§ A19.1).

Opciones:

| Opción | Para qué |
|---|---|
| `--autenticador-prueba` | Carga en la página un **autenticador WebAuthn de prueba**: una llave ES256 de verdad, hecha con WebCrypto y guardada en el `localStorage` del navegador, que el servidor verifica igual que una real. Es la alternativa cuando el navegador no ofrece Windows Hello (por ejemplo, el navegador de la app de escritorio). La «huella» la pone el navegador sin preguntar: **no protege nada**, y nunca se sirve en el servidor |
| `--desplazar 100` | Puertos 8120, 8121, 5779 y 5780. El arranque se niega a empezar si los suyos están ocupados (en Windows dos servidores pueden enlazar el mismo puerto sin error) |
| `--base app/local/otra.db` | Otra base. Por defecto, `app/local/centro.db` (fuera de git), que conserva las llaves entre arranques |

Otra alternativa de prueba, sin tocar el código: en Chrome, **DevTools → More tools → WebAuthn → Enable
virtual authenticator environment**, con un autenticador `internal` con verificación de usuario.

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
  mira la comprobación previa, confirma con la huella y sigue los cinco pasos (tarda un par de minutos
  contra el simulado; si el BARRIDO de ejemplo sigue en curso, el paso 4 espera a que termine).
- **Avisos:** sin resolver o todos, por tipo; al abrir uno pasa a «visto»; se resuelve a mano o solo.
- **Enviar:** un link de YouTube o X va a la cola (simulada) con los dos campos del formulario.
- **Registro:** lo que ha pasado y lo que has hecho.
- **Preferencias:** vista, tema, qué suena, llaves (registrar otra, revocar) y cerrar la sesión.
- **Guía de MONEYS** y **Protocolo de Cerveza:** «próximamente».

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
| `centro/acceso.py`, `centro/llaves.py` | Contraseña, sesión, permisos de un solo uso y llaves WebAuthn | A2, A19.1, A20.6 |
| `centro/interruptores.py` | Interruptor de un flujo y de «todos» | C-SW-FLUJO, C-SW-TODOS, A6.3 |
| `centro/lanzar.py` | Lanzar por el puente, la nube o la cola del portátil | A6.1, A19.9, A20.4, A20.14 |
| `centro/rutinas.py` | La rutina de «la playa» | C-RUT, C-RUT-PLAYA |
| `centro/avisos.py` | Avisos y qué suena | C-AV-PEST, C-AV-N8N, A9 |
| `centro/enviar.py` | Enviar a la cola de Transcripciones | C-TRA-ENVIO |
| `centro/mandos.py` | Lo que pintan Mandos y Registro | interfaz v2 |
| `centro/salud.py`, `../config/salud.yaml` | Sondas y pie de salud | C-ARM-PIE, A12 |
| `centro/mantenimiento.py` | Retención y copias | A4, A20.12 |
| `centro/static/`, `centro/templates/` | La interfaz v2 | `INTERFAZ_V2.md` |
| `centro_n8n/servicio.py`, `centro/n8n_cliente.py` | La clave de n8n, aparte; su cliente | A6.2, A6.4, A20.2 |
| `simulados/n8n_falso.py`, `simulados/puente_falso.py` | Los simulados | M-17 a M-20 |
