# Despliegue del Centro de mando — hito 1 (noche del 02/12/2026)

**Hecho y comprobado:** `https://central-juvufu.duckdns.org` sirve el Centro en **solo lectura**: entra
con la contraseña de Nieto (la llave con la huella, en el Android) y enseña el estado real de los
procesos, leído de la API de n8n cada 60 s. No enciende, apaga ni lanza nada: lo rechazan la web y,
detrás, `centro-n8n` (`CENTRO_SOLO_LECTURA=1`). Lo autorizó Nieto en el chat el 02/12/2026. El plan de
la noche está en `PLAN_NOCHE.md`.

Commit desplegado: el que dice `/opt/centro/codigo/COMMIT` (la última vez, `9b8b408`, el 02/12 a la 01:31: favicons y manifiesto), etiquetado en
local como `despliegue-hito1-<sha>`. **No está en GitHub todavía**: el `git push` lo paró el
clasificador de permisos de la sesión (ver «Desviaciones»).

## Qué hay en el servidor

| Pieza | Dónde | Detalle |
|---|---|---|
| Usuarios | `centro` (uid 998), `centro-n8n` (uid 997) | De sistema, sin shell, sin home, sin `sudo` ni `docker` (comprobado con `id`) |
| Código | `/opt/centro/codigo` (root, solo lectura para los servicios) | Un `git archive` de `app/`, `config/` y `despliegue/` del commit. Venv en `/opt/centro/.venv` (Python 3.10.12) |
| Base | `/data/centro/centro.db` (dueño `centro`, 750) | Copias diarias en `/data/centro/copias` (14 días, § A20.12) |
| Secretos | `/etc/centro/` (root, 700; cada archivo 600) | `web.env` (hash de la contraseña), `n8n.env` (clave de n8n), `comun.env` (token interno y ajustes). systemd los lee como root; `centro-web` y `centro-tareas` **no** reciben la clave de n8n (comprobado en su entorno, por nombre) |
| Servicios | `centro-web` (gunicorn, `127.0.0.1:8030`), `centro-tareas`, `centro-n8n` (gunicorn, `127.0.0.1:8031`) | Los tres `active` y `enabled` |
| nginx | `/etc/nginx/sites-available/centro` (+ enlace en `sites-enabled`) | Bloque propio. certbot añadió el 443 y la redirección |
| Certificado | `central-juvufu.duckdns.org` | Hasta el 01/03/2027, renovación automática de certbot |
| Copias previas | `/home/ubuntu/backups/pre-centro-<fecha>` (la última, en `ULTIMA-centro.txt`) | `/etc/nginx` entero antes de cada paso; `/opt/centro.bak-<fecha>` y `centro.db.bak-<fecha>` |

## Cómo se actualiza (desde el PC, Git Bash)

```bash
SHA=$(git rev-parse --short HEAD); git archive --format=tar.gz -o /tmp/centro-$SHA.tgz HEAD app config despliegue
cat /tmp/centro-$SHA.tgz | bash "SERVIDOR ORACLE/conectar.sh" "mkdir -p ~/centro-despliegue/$SHA && cat > ~/centro-despliegue/centro-$SHA.tgz && tar -xzf ~/centro-despliegue/centro-$SHA.tgz -C ~/centro-despliegue/$SHA despliegue"
# y en el servidor, con I=~/centro-despliegue/$SHA/despliegue/servidor/instalar.sh:
sudo bash $I copia && sudo bash $I codigo ~/centro-despliegue/centro-$SHA.tgz $SHA && sudo bash $I servicios && sudo bash $I comprobar
```

`codigo` pasa los tests en el propio servidor (copia y base temporales) antes de dar el código por bueno.
Cambiar la contraseña o la clave de n8n: `bash despliegue/poner_secretos.sh` (reinicia el Centro).

## Vuelta atrás

`sudo bash instalar.sh deshacer` para los tres servicios y quita el bloque de nginx (`nginx -t` y
recarga), y comprueba las otras apps. No toca código, base ni secretos. Restaurar nginx entero: copiar
`/home/ubuntu/backups/pre-centro-<fecha>/nginx` sobre `/etc/nginx`, `nginx -t`, recargar.

## Lo comprobado (casos de control)

| Comprobación | Resultado |
|---|---|
| Reconocimiento previo | 8030 y 8031 libres; `nginx -t` correcto; DNS → 130.61.37.251; 31 GB libres; 10 GB de memoria disponible |
| Tests en el servidor | **160 en verde** con Python 3.10 (encontraron que faltaba `webauthn` en `requirements.txt`: corregido) |
| Lectura real de n8n | `centro-n8n` → `GET /api/v1/workflows` y `/executions` **200**. 26 flujos del registro leídos, incluidos el Lanzador v2 y ACTUALIZAR (existen y están publicados); 147 ejecuciones |
| Solo lectura | Encender, apagar, lanzar, rutinas y enviar → **403** en la web y en `centro-n8n` (tests); `comun.env` con `CENTRO_SOLO_LECTURA=1` |
| `centro-n8n` sin token interno | 401 |
| nginx y las otras apps | Tras cada recarga, desde fuera: colección 302, n8n 200, MONEYS `/salud` 200 |
| HTTPS | `https://…/salud` 200 desde fuera; `http` → 301 |
| Acceso | Contraseña equivocada → 401; `/api/procesos` sin sesión → 401 |
| Cabeceras | CSP, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy` |
| Pantalla | Carga en escritorio y en el ancho de un móvil; dice «Solo lectura» |
| **Sin comprobar** | Entrar con la contraseña buena y ver la tabla (Claude no conoce la contraseña); registrar la llave en el Android; el caso de control del hito 1 con `CM · PRUEBA`. Los hace Nieto por la mañana |

## Desviaciones y pendientes

1. **El commit no está en GitHub.** El push a `Juvufu-24/CENTRO-DE-MANDO` lo bloqueó el clasificador de
   permisos de la sesión («posible fuga de información sensible»). Claude no lo saltó. Se desplegó el
   commit local, etiquetado. Antes de nada: revisar el historial y hacer el push (regla 3).
2. **La rama no está fusionada con `main`.** El despliegue lleva `app/`, `config/` y `despliegue/` de la
   rama; los documentos del plan al día están en `main`.
3. **Contraseña de 12 caracteres como mínimo, no 20.** El script copió el mínimo de MONEYS; § A20.6 pide
   20. Ya está corregido; si la contraseña puesta tiene menos de 20, se cambia con `poner_secretos.sh`.
4. **El vigilante marcaba «Sin señal» por una espera de n8n del 06/09/2026** (`04. Núcleo Procesar
   Correo`). Por § A23.4, el Centro ignora lo anterior al 01/11/2026: corregido, con su test, y cerrado
   el aviso falso en la base del Centro. **Hallazgo para Cerveza:** esa ejecución sigue esperando en n8n
   desde septiembre; el Centro no la toca.
5. Cabeceras `nosniff` y `Referrer-Policy` salen dos veces (la app y nginx): inofensivo. Falta HSTS.
6. `centro-n8n` escucha en `127.0.0.1:8031` con token interno, no en un socket (desviación 1 de
   `CONSTRUCCION.md`).
7. El inventario del servidor (`SERVIDOR ORACLE/LEEME.md`) aún dice cuatro apps: es documentación de ese
   proyecto, y se actualiza allí.

## Hito 3b — el puente `CM · PUENTE` (09/12/2026, en marcha)

| Pieza | Estado |
|---|---|
| Flujo `CM · PUENTE` en n8n (`WjcdejeAAMb1pGrT`, webhook `POST /webhook/centro-mando`) | **Publicado** el 09/12 con la aprobación de Nieto. Su código: `n8n/cm-puente.sdk.js` |
| Catálogo cerrado | Una acción: `centro.prueba` → `CM · PRUEBA-SUB` (`bIeL6elxKakGX6ah`), parámetro `falla` ∈ {no, si} |
| Registro | `config/procesos/centro/cm-prueba-sub.yaml` (`accion_puente: centro.prueba`, sin interruptor) |
| Emisor de eventos | `puente` en `config/emisores.yaml` (motores n8n) |
| Secreto | `bash despliegue/poner_puente.sh` → `/etc/centro/puente.env` (root, 600), que leen `centro-web` y `centro-tareas` (no `centro-n8n`); «Bearer T» queda en el portapapeles para la credencial |
| Credencial `CM PUENTE` en n8n (Header Auth, `qsoTaDPivD1i2rgB`) | Creada por Nieto y puesta en los cuatro nodos que la usan. Sustituye a la de Cerveza que n8n había asignado sola al webhook al crear el flujo |

Orden para ponerlo en marcha: desplegar la rama (las unidades leen `puente.env`) → `poner_puente.sh` →
crear la credencial → Claude la pone en los nodos → publicar el puente → modo `completo` → casos de control:

1. Lanzar `CM · PRUEBA-SUB` con falla «no» desde el Centro → 202, evento `iniciado` y `completado`, el lanzamiento termina.
2. Con falla «si» → evento `fallido`.
3. Una orden con `lanzamiento_id` inventado → el Centro responde 403 al verificar y el puente no ejecuta nada.
4. Una acción fuera del catálogo → el puente responde 400.

**Medido al publicar (09/12):** `POST /webhook/centro-mando` sin token → **403** «Authorization data is
wrong!»; la forma larga que enseña el MCP (`/webhook/<webhookId>/centro-mando`) → **404**, igual que una
ruta inventada. Así que la URL buena es la corta, la de `puente.env`. Ninguna de las tres llamadas creó
una ejecución (búsqueda de ejecuciones del puente: 0).

**Casos de control del puente (09/12, Centro en modo `completo`, lanzados por Nieto desde la web):**

| Caso | Ejecución del puente | Resultado medido |
|---|---|---|
| 1. CM · PRUEBA-SUB, falla «no» | 3620 (0,3 s), sub-flujo 3621 | Verificación `valido: true`; eventos `iniciado` y `completado` aceptados (`ok`, no duplicados); `eco: sub-ok` |
| 2. CM · PRUEBA-SUB, falla «si» | 3622 (0,3 s), sub-flujo 3623 | Salida de error del Execute Workflow → evento `fallido` con el mensaje del sub-flujo; el Centro lo enseña como **error**, en «Requiere tu atención», con «Reintentar» y «Ver log» |
| 3. Orden con `lanzamiento_id` inventado | 3626 (prueba con datos fijados) | El puente, si el Centro no contesta `valido: true`, se para en «¿Lo emitió el Centro?»: ni `iniciado` ni sub-flujo. Y el Centro real, sin token o con uno inventado → **401** `{valido:false}` (medido con curl). Con el token bueno y un id inventado → 403: cubierto por `test_verificar_exige_token_del_puente_y_lo_mismo_que_se_creo`, no medido en el servidor (haría falta el token) |
| 4. Acción fuera del catálogo | 3625 (prueba con datos fijados) | `moneys.borrar-todo` → «acción fuera del catálogo», **Responder 400**; no llega a preguntar al Centro aunque la respuesta fijada dijera `valido: true` |

Nota: la ejecución del puente queda en «success» aunque el destino falle (el fallo viaja como evento al
Centro). Es lo buscado: el puente hizo su trabajo.

## Protocolo y la guía de MONEYS (10/12/2026): sin desplegar todavía

1. Desplegar el Centro entero con `desplegar.sh`. Trae una dependencia nueva, `google-auth`.
   La guía funciona desde ese momento. Protocolo dirá «El Centro todavía no lee el Sheet».
2. `bash despliegue/poner_sheets.sh`: abre una ventana para elegir la clave de la cuenta de servicio de
   Cerveza, la deja en `/etc/centro/sheets-cerveza.json` (root, 600) y se la da solo a `centro-tareas`, con
   un añadido (`centro-tareas.service.d/sheets.conf`). Si el servicio no arranca, lo quita y lo deja como estaba.

**Casos de control:** Protocolo debe decir **22 códigos** y **1.857 piezas** si nadie ha tocado el Sheet (M-46).
La guía, hoy: «Diciembre 2026 está en marcha». **Sin medir:** que `centro-web` no vea la clave de
`centro-tareas` (corren con el mismo usuario; el script lo comprueba y lo dice).
