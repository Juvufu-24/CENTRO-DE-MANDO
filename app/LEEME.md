# app/ — Centro de mando (primera versión, solo en local)

Python 3 + Flask, SQLite en modo WAL (§ A1). Nada de aquí habla con un sistema real: n8n es un
simulado (`simulados/n8n_falso.py`) que imita las rutas medidas en `MEDICIONES.md` M-17 a M-20.

## Arrancar

Desde la raíz del repositorio:

```powershell
python -m pip install -r app/requirements.txt
```

```powershell
python app/arrancar_local.py
```

Levanta cuatro procesos en `127.0.0.1`, con claves generadas al vuelo para esa sesión:

| Proceso | Puerto | Qué es |
|---|---|---|
| n8n simulado | 5679 | La API pública de n8n, falsa (`/api/v1/workflows`, `activate`, `deactivate`, `executions`, `stop`) |
| `centro-n8n` | 8021 | El único que tiene la clave de n8n; lista cerrada (§ A20.2) |
| `centro-web` | 8020 | `/salud`, `/api/registro`, `POST /api/eventos` |
| `centro-tareas` | — | Cada minuto: latido, lectura de n8n, red de seguridad y vigilante de «Sin señal» |

Imprime el token de emisor «n8n» de la sesión, para mandar un evento a mano:

```powershell
curl.exe -X POST http://127.0.0.1:8020/api/eventos -H "Authorization: Bearer <token>" -H "Content-Type: application/json" -d '{\"proceso\":\"cerveza.sql\",\"proyecto\":\"cerveza\",\"estado\":\"completado\",\"id_evento\":\"1:completado\",\"ocurrido_en\":\"2026-11-24T04:03:00+01:00\"}'
```

La base local queda en `app/local/centro.db` (fuera de git).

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

Las variables, sin valores, están en `.env.example` (raíz del repositorio).

## Mapa

| Archivo | Pieza | § |
|---|---|---|
| `../config/procesos/<proyecto>/<id>.yaml` | Registro de procesos, uno por flujo o tarea | A3 |
| `centro/registro.py` | Carga y validador (regla de huella de § A20.7) | A3, A20.7 |
| `centro/cron.py` | Cron en hora de Madrid, con cambio de hora | A5 |
| `centro/eventos.py`, `../config/emisores.yaml` | `POST /api/eventos`, tokens por emisor, idempotencia | A4, A20.5 |
| `centro/vigilante.py`, `centro/tareas.py` | «Sin señal», latido | A5, A19.6 |
| `centro_n8n/servicio.py` | Lista cerrada sobre la API de n8n | A6.2, A6.4, A20.2 |
| `centro/n8n_cliente.py` | Cliente de `centro-n8n` y red de seguridad | A4.3, A6.4, A19.4 |
| `simulados/n8n_falso.py` | n8n simulado | M-17 a M-20 |
