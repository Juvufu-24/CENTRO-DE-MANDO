# 05 · Validación — Centro de mando

20/11/2026. Dos validadores **nuevos**, sin el contexto de quien escribió el plan, cada uno con su
enfoque (fase 4 del encargo). Después, **una** ronda de corrección y una revisión solo de lo
corregido.

| Validador | Enfoque | Hallazgos |
|---|---|---|
| Fidelidad | Cada afirmación contra el inventario y sus fuentes; plantilla; ningún elemento sin ficha; «la playa» y octubre; las cinco funciones con diseño explícito | 17: 7 medios, 10 bajos, ninguno alto |
| Seguridad y servidor | Reglas duras, secretos, superficie expuesta (incluido el 5678), acciones de riesgo, qué pasa si cae cada pieza | 19: 4 altos, 11 medios, 4 bajos |

**Lo que los dos dieron por bueno:** las 39 fichas cumplen la plantilla; los 69 IDs del catálogo tienen
ficha; el caso de octubre sale como pide el requisito; P10 se cumple en todo el diseño; P15 se cumple
en el canal de consultas; las reglas duras 2, 3 y 5 y el CSRF están cubiertos; ningún documento lleva
un token, un chat ID, un IBAN ni un importe real.

## Seguridad y servidor

| ID | Grav. | Hallazgo | Resolución | Dónde |
|---|---|---|---|---|
| S-01 | Alta | El Centro correría como `ubuntu` (¿`sudo` sin contraseña, grupo `docker`?) | Usuario `centro` sin privilegios, unidades endurecidas | § A20.1; C-ARM-ACCESO |
| S-02 | Alta | La clave de n8n probablemente no tiene ámbitos | La guarda `centro-n8n`, aparte, con lista cerrada; H0-g lo comprueba | § A20.2; Q-N4; C-SW-TODOS |
| S-03 | Alta | El 5678 abierto, y borrar la regla de `INPUT` no lo cierra | Requisito previo de H0: `DROP` en `DOCKER-USER`, con copia y aprobación | § A20.3; Q-A7 |
| S-04 | Alta | El CSV de Trade Republic tocaría disco | Ruta propia con búfer en memoria; fuera de «Compartir» | § A20.8; C-LAN-MON |
| S-05 | Media | El webhook del puente es público y salta la huella y la guía | El puente verifica cada lanzamiento con el Centro, de un solo uso | § A20.4; C-LAN-N8N |
| S-06 | Media | Un token de emisor falsea eventos o tapa los reales | Token atado a emisor y procesos; la guía solo con ejecución confirmada | § A20.5; C-MON-GUIA |
| S-07 | Media | Contraseña robada → llave nueva → todo | Llave nueva exige otra llave o código y 24 h; avisos de entrada | § A20.6; C-ARM-ACCESO |
| S-08 | Media | Piden huella menos acciones de las que exige el encargo | Regla en el validador del registro: interruptores, escrituras, pago | § A20.7; Q-A8; C-LAN-N8N, C-SW-FLUJO, C-CMD-FOTO |
| S-09 | Media | Rutas sin sesión sin límites (disco, inundación) | `limit_req`, tamaños, tope del almacén, SSE con tiempo máximo | § A20.8; C-ARM-PWA, C-TRA-ENVIO |
| S-10 | Media | No suenan la caída de la VM, de `centro-tareas` ni del vigía | `/salud` completo, vigía en el registro, vigía externo | § A20.9; Q-A9; C-ARM-PIE |
| S-11 | Media | XSS desde formularios públicos | Texto como texto, CSP, prefijo fijo para `execution_url` | § A20.10; C-AV-PEST, C-REG |
| S-12 | Media | Parámetros hacia Claude como canal de órdenes | JSON con tipos y listas cerradas, validado en el destino | § A20.10; C-CMD, C-CON-CANAL |
| S-13 | Media | La clave de Splitwise del Centro también escribe | Detectores por n8n, sin clave en el Centro (recomendado) | § A20.11; Q-M12; C-MON-GUIA |
| S-14 | Media | Faltaban secretos en § A16 | Filas nuevas | § A20.12 |
| S-15 | Media | Prefijos de ids de Splitwise y nombres de terceros en el inventario | Quitados antes del primer commit | `00_INVENTARIO.md` |
| S-16 | Baja | La regla de `iptables` se perdería al reiniciar | Persistencia en `rules.v4` sin cadenas de Docker | § A20.12 |
| S-17 | Baja | `certbot --nginx` puede tocar otros bloques; sin sonda de caducidad | `certonly --webroot`, copia previa, sonda | § A20.9, § A20.12 |
| S-18 | Baja | `centro.db` solo se copia al desplegar | Copia diaria y semanal fuera de la VM | § A20.12 |
| S-19 | Baja | Silencios menores (Notion, tareas caducadas, evento final de rutina) | Sonda de Notion, aviso de caducidad, reintentos | § A20.9 |

## Fidelidad

| ID | Grav. | Hallazgo | Resolución | Dónde |
|---|---|---|---|---|
| F-01 | Media | El «lote de 10» del BARRIDO no está en el inventario (sale de `00. BASURA`) | Marcado hipótesis; se lee en H0 (c) | § A20.13; § A8, § A15; C-RUT-PLAYA, C-LAN-N8N |
| F-02 | Media | «La API no ejecuta» y «activate publica» como hechos | Marcados hipótesis; H0-d | § A6.1, § A6.2, § A20.13 |
| F-03 | Media | P2 y P4 de «la playa» sin base de su duración | Base explícita, o «sin base hasta H0/H2»; total por confirmar | C-RUT-PLAYA |
| F-04 | Media | El canal de consultas no dice por qué `actualizar-foto-drive` no lo usa | Dicho; el contrato v1 solo admite texto | § A20.15; C-CON-CANAL |
| F-05 | Media | Los avisos de Claude no cubren lo lanzado a mano, sin decirlo | Límite dicho; propuesta en Q-C9 | § A20.15; C-AV-N8N |
| F-06 | Media | Regla distinta para un paso con su proceso en curso | Una sola regla | § A20.14; C-RUT, C-RUT-PLAYA-FALLOS |
| F-07 | Media | Umbral de salud distinto (2 o 3 fallos) | Único: 2 fallos, configurable | § A20.9; C-ARM-PIE, C-AV-N8N |
| F-08 | Baja | Valores de `fuente_estado` distintos | Los de § A19.2 | C-ARM-PANT |
| F-09 | Baja | Criterio de huella distinto entre 9D y enriquecer | Regla única | § A20.7 |
| F-10 | Baja | Dos rutas para lanzar | Una: `POST /api/procesos/<id>/lanzar` | § A20.14; C-PROC-ACC, C-LAN-N8N, C-LAN-MON |
| F-11 | Baja | Lo compartido sin sesión, en dos sitios distintos | El almacén de § A19.1 | C-TRA-ENVIO |
| F-12 | Baja | Fichas sin poner al día con § A19 | Puestas al día | Varias (lista en la revisión) |
| F-13 | Baja | Citas `[INV]` de datos que el inventario no tenía | Las sondas de `/salud` del 20/11 se añadieron al inventario (las dio `comprobar_servidor.sh`); el resto, citado a su fuente o como hipótesis | `00_INVENTARIO.md`; § A20.13 |
| F-14 | Baja | Un repositorio de GitHub dado por existente | Hipótesis; el prompt va dentro de la rutina | § A7.1, § A20.13; C-CMD-ARMON, C-CMD-IDENT |
| F-15 | Baja | La fila I-TR de octubre no la produce ningún detector | «Sin deducir; revisada por la regla de arranque». La frase no cambia | § A11.8, § A20.13; C-MON-GUIA |
| F-16 | Baja | Sub-flujos en «todos»: encender sí, apagar no | Se apagan después de las entradas | § A20.14; C-SW-TODOS |
| F-17 | Baja | «Encender todos» crea la carrera de RAMA LOTE sin avisar | Aviso en la confirmación; RAMA LOTE sale de «todos» tras Q-C1 | § A20.14; C-SW-TODOS |

## Revisión de lo corregido

Un tercer agente, nuevo, revisó solo los 36 hallazgos y sus resoluciones: **30 resueltos, 6 a medias,
ninguno sin resolver**, más cinco contradicciones que habían introducido las propias correcciones. Se
cerraron todos en una segunda pasada, sin abrir hallazgos nuevos:

| Qué quedaba | Cómo se cerró |
|---|---|
| S-02: tres sitios seguían poniendo la clave de n8n en `/opt/centro/.env` | § A1, § A6.2, § A16, C-PROC-LISTA y C-SW-FLUJO: solo la guarda `centro-n8n` |
| S-05: la verificación del puente iba «por `127.0.0.1`», que desde el contenedor es el propio contenedor | § A20.4: por el mismo camino que los eventos (dominio si H1 sale bien; si no, `172.18.0.1`), con token y `limit_req` |
| S-13: la clave de Splitwise seguía en el `.env` del Centro en § A16, Q-M6 y C-CON-SPLIT | Solo en la rutina de consultas; la guía deduce por n8n |
| F-07: Notion seguía con «3 fallos» y con un segundo criterio | C-TRA-COLA y C-TRA-AVISOS: sin lectura correcta en 15 minutos (§ A20.9); C-CER-PROT: 2 fallos |
| F-12: C-TG seguía con «pieza común que falta» | Remite a § A19.6, § A20.9 y Q-A9 |
| F-13: citas de nombres de campo y de `/api/stats` a un inventario que no los tiene | Citadas a `CERVEZAS CODE\ARQUITECTURA.md` §§ 10 y 13, como hipótesis hasta H0 |
| Texto antiguo de § A1, § A2.3 y § A19.11 que contradecía § A20 | Puesto al día: tres servicios, dueño `centro`, la regla de huella de § A20.7 y la regla del paso en curso |
| § A20.11 (b) no se podía hacer cumplir con un solo usuario | Dicho: la opción (b) exige un usuario propio para `centro-tareas` |
| La regla `DROP` de `DOCKER-USER` no cabe en `rules.v4` | § A20.12: unidad de systemd de una sola ejecución tras `docker.service`, con su caso de control |
| El Centro no tenía cómo escribir al chat del vigía | § A20.6: acción `centro.aviso_vigia` del puente, con textos de una lista cerrada; solo push si n8n cae |
| C-ARM-ACCESO: «única vía para registrar la primera llave» chocaba con § A20.6 | Corregido: la contraseña sola registra solo la primera llave |

Control de S-15 tras las correcciones: `git grep` de los patrones de identificadores sobre `PLAN/` da
**cero**. Los dos informes originales de los validadores se guardan fuera del repositorio, porque
citan textualmente esos identificadores para señalarlos; este documento recoge todos sus hallazgos.
