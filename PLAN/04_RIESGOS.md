# 04 · Riesgos — Centro de mando

20/11/2026. Qué puede salir mal, cómo se notaría y qué lo evita. Ordenados por gravedad. Los que
vienen de la validación citan su hallazgo (`S-…`, `F-…`, en `05_VALIDACION.md`).

## Altos

| # | Riesgo | Cómo se notaría | Qué lo evita |
|---|---|---|---|
| R-01 | **Una brecha en el Centro da la máquina entera**: si corriera como `ubuntu`, que **tiene** `sudo` sin contraseña y está en el grupo `docker` (S-01; **confirmado**, M-01) | Un proceso del Centro lee `/opt/moneys/servicio/.env` o habla con Docker | Usuario `centro` sin privilegios y unidades endurecidas (§ A20.1); prueba de *Permission denied* en el despliegue |
| R-02 | **La clave de n8n equivale a ser su administrador** (S-02): quien la tenga crea un flujo con código y usa todas las credenciales (Splitwise, Sheets, Gmail, Anthropic) | `POST /api/v1/workflows` con esa clave responde 200 (H0-g) | La guarda `centro-n8n`, con su usuario y una lista cerrada de operaciones (§ A20.2) |
| R-03 | **El puerto 5678 abierto a internet** sin HTTPS, con la API y el puente detrás. Y borrar la regla de `INPUT` **no lo cierra**: Docker usa DNAT y `FORWARD` (S-03; **confirmado**, M-02) | `curl http://<IP pública>:5678/healthz` desde fuera responde 200 | Regla `DROP` en `DOCKER-USER`, con copia y aprobación, **antes** de crear la clave y el puente (§ A20.3) |
| R-04 | **Encender un flujo publica su borrador** (n8n 2.x): cambios guardados a medias pasan a producción | Un flujo se comporta distinto después de encenderlo desde el Centro | Comparar versión publicada y borrador antes de encender; excluir del encendido en bloque y avisar (§ A6.2, H0-b, Q-N1) |
| R-05 | **Duplicados en MONEYS** (**resuelto en MONEYS el 01/12/2026**: las fases I, II y III apuntan lo ya hecho en su tabla `Fase …_Procesados` y no lo repiten; queda lo apuntado a mano en Splitwise, que la I solo avisa. Lo que sigue es del 20/11): la fase I no comprueba duplicados en Splitwise y la III tampoco en el Sheet [INV]. Octubre puede tener ya ≈35 parejas (Q-M3) | Gastos repetidos en el grupo destino o en la hoja `MONEYS` | La regla `ya_hecha` con su riesgo, la huella, el desbloqueo de un solo uso (§ A11.4) y el aviso `posibles_duplicados` (§ A19.7). **No arregla** los lanzamientos desde Telegram (§ A11.7, solo estudiado) |
| R-06 | **El webhook del puente es público** (`juvufu.duckdns.org/webhook/…`): con su token se lanzaría una fase de MONEYS saltándose la huella y la guía (S-05) | Una ejecución del puente sin lanzamiento correspondiente en el Centro | El puente verifica cada `lanzamiento_id` con el Centro, de un solo uso (§ A20.4) |
| R-07 | **«La playa» no cumple su promesa de tiempo**: los propios flujos frenan (sondeo de 60 min, lotes, límites) y la IA tarda lo que tarde (§ A15) | La rutina tarda más de dos horas | Q-C1 (entradas invocables), medir en H0 (c) y H2, y prometer «esta tarde», no «cinco minutos» |

## Medios

| # | Riesgo | Cómo se notaría | Qué lo evita |
|---|---|---|---|
| R-08 | **Un dato de Splitwise o del CSV bancario toca disco** (P15): búfer de nginx, temporales de Werkzeug, «Compartir», un log de excepción (S-04, S-13) | El `grep` o el `inotifywait` del caso de control encuentran la cadena | Rutas propias con búfer en memoria (§ A20.8), detectores por n8n (§ A20.11), nunca registrar cuerpos de respuesta |
| R-09 | **Eventos falsos o tapados**: un token de emisor declara el `completado` de otro proceso y desbloquea la fase III (S-06) | La guía avanza sin ejecución real en n8n | Token atado a su emisor y procesos; la guía solo se mueve con la ejecución confirmada por la API (§ A20.5) |
| R-10 | **Contraseña robada → llave nueva → todas las reconfirmaciones** (S-07) | Un aparato nuevo en la lista de llaves | La llave nueva exige una llave existente o el código del vigía y 24 h; aviso en cada entrada con contraseña (§ A20.6) |
| R-11 | **Centro caído con Telegram silenciado**: nada suena (S-10) | Un error real que nadie ve | `/salud` completo, vigía de n8n en el registro y vigía externo (§ A20.9, Q-A9) |
| R-12 | **Sub-flujos sin publicar no ejecutables en 2.30.8** (H0-a desfavorable) | El puente devuelve error al llamar a un núcleo | La comprobación previa de la rutina enseña qué encender; Nieto decide (P10) |
| R-13 | **Carrera en RAMA LOTE**: su sondeo lee un `_listado.txt` viejo entre importar e identificar | Piezas dadas de alta con nombres equivocados | RAMA LOTE apagado durante la rutina, o sin sondeo tras Q-C1 (§ A19.11, § A20.14) |
| R-14 | **Las rutinas de Claude no tienen el conector de Drive**, o tienen un tope diario bajo (H2) | La rutina de prueba falla o se queda sin cupo | La identificación pasa a la cola del portátil (§ A18) |
| R-15 | ~~Doble base de Notion en Transcripciones~~ | — | **Descartado** el 21/11/2026: es la misma base (M-07) |
| R-16 | **XSS desde formularios públicos** (9A, 9C, `/entrada/`) hasta la pantalla de Nieto (S-11) | Un `resumen` con HTML se ejecuta en la app | Texto siempre como texto, CSP estricta, `execution_url` con prefijo fijo (§ A20.10) |
| R-17 | **Órdenes colgadas en los parámetros hacia Claude** (S-12) | El agente del portátil o una rutina hacen algo fuera de su tarea | JSON con tipos y listas cerradas, validado también en el destino; lista local en el portátil (§ A19.9, § A20.10) |
| R-18 | **El `X-Auth-Token` literal** de `0.3` está en el repositorio de Cerveza en GitHub (encargo, § 1) | — (ya existe) | Lo resuelve Nieto aparte. Mientras tanto, **ninguna rutina recibe acceso a ese repositorio** (§ A20.12) |
| R-19 | **La API de pago de Anthropic** sigue en `0.2`, `8.` y la fase I: «la playa» la usa (Q-C6) | Gasto en la cuenta de Anthropic; si se queda sin saldo, fallan a la vez enriquecer y marcas [Cerveza § 9 bis] | Aceptado como existente; migrarlo es trabajo de Cerveza y de MONEYS |
| R-20 | **El `python3` colgado** se come una CPU y 3,9 GB (Q-A5) | Carga de 1,00 y memoria baja | Pararlo con aprobación de Nieto antes de desplegar |
| R-21 | **Rutas sin sesión usadas para llenar el disco** compartido por las cinco apps (S-09) | `/` se llena y caen todas las apps | Límites de nginx y de la app, almacén con tope (§ A20.8) |

## Bajos

| # | Riesgo | Cómo se notaría | Qué lo evita |
|---|---|---|---|
| R-22 | Regla de `iptables` puesta en vivo y perdida al reiniciar (S-16) | Eventos de n8n que dejan de entrar tras un reinicio | Persistencia en `rules.v4` sin cadenas de Docker (§ A20.12) |
| R-23 | `certbot --nginx` toca otro bloque, o un certificado caduca sin aviso (S-17) | `diff` de `/etc/nginx` con más cambios de los esperados; app sin HTTPS | `certonly --webroot`, copia previa y sonda de caducidad (§ A20.9, § A20.12) |
| R-24 | Se pierde `centro.db` (revisiones, confirmaciones) (S-18) | Guía sin historial | Copia diaria y semanal fuera de la VM (§ A20.12) |
| R-25 | El token de Notion caduca y la vigilancia de la cola se para en silencio (S-19) | No llegan los avisos de «atascada» | Sonda de Notion (§ A20.9) |
| R-26 | n8n borra las ejecuciones de más de 14 días (**medido**, M-14) y la guía no puede deducir una fase hecha | Una fase hecha que sale «sin deducir» | `cualquiera_de` con un detector de datos (§ A19.7); la confirmación de Nieto manda |
| R-27 | Una actualización de n8n cambia la API pública | El adaptador recibe errores tras una actualización | La regla 1 del servidor ya prohíbe actualizar n8n de paso; si se actualiza, se repite H0 |
| R-28 | El historial de rutinas de claude.ai guarda consultas de Splitwise (Q-M10) | — (es una copia fuera del servidor) | Decisión de Nieto |
| R-29 | Cambiar el dominio después de registrar llaves y suscripciones de push | Hay que registrar las llaves otra vez y reactivar los avisos | Fijar el dominio (Q-A1) antes de la primera llave (§ A19.1) |
