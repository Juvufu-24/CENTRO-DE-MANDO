# CLAUDE.md — Centro de mando de Nieto

Lo leen solas las sesiones que construyan el Centro de mando. Son decisiones **firmes**: no se
vuelven a preguntar. Si algo de aquí choca con un documento del plan, manda esto; si choca con
`REQUISITOS_NIETO.md`, mandan los requisitos.

## Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Lo que Nieto quiere (manda sobre la maqueta) | `REQUISITOS_NIETO.md` |
| Si trabajas en la nube: lo que no viaja con el repositorio y el mapa de Notion | `TRABAJAR_DESDE_LA_NUBE.md` |
| Mapa de las fuentes de cada proyecto | `fuentes/INDICE.md` (los originales en su sitio: no se copian) |
| El plan | `PLAN/`: `RESUMEN.md` primero; arquitectura en `02_ARQUITECTURA.md` (§ A19 y § A20 mandan sobre lo anterior); una ficha por elemento en `fichas/` |
| Preguntas abiertas | `PLAN/PREGUNTAS.md`. Mientras Nieto no conteste, vale la recomendación, y se dice |
| La máquina | `C:\Users\aleja\Claude\Projects\SERVIDOR ORACLE\LEEME.md` y `comprobar_servidor.sh` |
| Exportaciones de n8n | `JSON N8N MONEYS/`, `JSON N8N CERVEZAS (COPIA 20 nov )/`: **fuera de git, con secretos dentro**. Se consultan por `PLAN/00_INVENTARIO.md`; nada de un nodo se copia a un documento |

## Decisiones de Nieto (20/11/2026)

- **P1** Lo que necesita el portátil queda **en cola** y el portátil lo recoge; objetivo a largo plazo: no depender de él.
- **P2** **Solo la suscripción** de Claude. Nada nuevo con API de pago.
- **P3** App propia en Oracle, la quinta: dominio, puerto, servicio y bloque de nginx propios. El formulario de Transcripciones es una pestaña que envía al mismo webhook.
- **P4** Nadie toca n8n para conocerlo: Nieto exporta los JSON.
- **P5** Solo entra Nieto, con el acceso preparado para más usuarios.
- **P6** Los avisos suenan **desde la app** (push); Telegram se puede silenciar sin perder nada.
- **P7** Este repositorio, con su git. **P8** Cerveza, MONEYS y Transcripciones; la maqueta D, más adelante. **P9** Esta fase fue solo plan.
- **P10** **Los interruptores se quedan como Nieto los deje.** Ninguna rutina ni ningún botón los cambia por su cuenta, salvo P17.
- **P11** Android con Chrome.
- **P12–P14** Guía de MONEYS: los bloqueos viven en el Centro; la fase se deduce, se corrige con los avisos y la confirma Nieto; desbloqueo confirmado, con su riesgo y en el registro.
- **P15** **Ningún dato de Splitwise se guarda en el servidor**: ni base, ni logs, ni caché, ni disco temporal.
- **P16** Cada ejecución de una fase abre una «Revisión fase X» que hay que cerrar antes de la siguiente.
- **P17** (11/12/2026) **El protocolo manda sobre el interruptor, sin excepciones**: «Publicar las fotos de una colección»
  y «RAMA LOTE completa» encienden lo apagado que necesiten y después lo dejan apagado como estaba (`02` § A29).
- **Arquitectura aprobada en la parada 1** (20/11/2026): `PLAN/02_ARQUITECTURA.md`.
- **Huella solo en el Android** (25/11/2026): en el ordenador no hay Windows Hello; se entra y se reconfirma con la contraseña. En el Android, la llave de acceso con la huella (`PLAN/02_ARQUITECTURA.md` § A22).
- **Respuestas a las 39 preguntas** (25/11/2026): `PLAN/PREGUNTAS.md`, «Respuestas de Nieto», y lo que
  cambian, en `PLAN/02_ARQUITECTURA.md` § A23. Lo más firme: dominio `central-juvufu.duckdns.org`; el
  **5678 sigue abierto por ahora** y ya no bloquea H0 (se vuelve a preguntar antes de publicar el
  puente); **clave de n8n propia, «CENTRO DE MANDO», con ámbitos** (26/11; no es el token MCP de MONEYS); **la fase IV queda fuera**; **MONEYS se lanza a través de su Lanzador v2**, nunca llamando a sus fases directamente (`02` § A24); **el Centro no se ocupa de nada anterior al
  01/11/2026**; los Sheets se leen con las cuentas de servicio existentes; sin vigía externo.

- **El Centro asume el mando de todos los proyectos** (02/12/2026). MONEYS y Cerveza quedan «en pausa»
  y sus cambios se hacen desde aquí hasta la primera versión funcional del Centro. Eso incluye las
  entradas invocables del Lanzador v2, de RAMA LOTE, de 9D y de 9B, y el flujo `CM · PUENTE`. Nieto
  lo aprobó en bloque; con eso queda cumplida la aprobación expresa de la regla 2. Siguen en pie:
  - **Copia antes de cambiar un flujo de producción**: su JSON en `n8n/copias/<fecha>/`, fuera de git
    si lleva identificadores sensibles.
  - Las reglas de MONEYS de § A24.9.
  - P10.
  - La guardia del MCP: **desde el 09/12/2026, autonomía total en n8n** (Nieto levantó el permiso por
    llamada; `.claude/hooks/n8n-guard.js` deja pasar todo). Siguen en pie la copia antes de cambiar un
    flujo de producción, § A24.9 (ninguna ejecución real de MONEYS sin orden de Nieto ni meses cerrados),
    P10 y la regla 6 (pruebas con flujos de prueba o en modo prueba con datos fijados).
- **MCP de n8n en este proyecto** (02/12/2026): `https://juvufu.duckdns.org/mcp-server/http`, con
  OAuth; desde el 16/12/2026 en ámbito de usuario, compartido con todos los proyectos (skill `n8n`; la guardia general se aparta donde hay una propia). La guardia está en `.claude/hooks/n8n-guard.js`, copiada
  de MONEYS. Solo se ven los flujos que Nieto marca como «Available in MCP».

- **Orden y alcance** (10/12/2026): cuatro tramos, en `PLAN/03_HOJA_DE_RUTA.md`, «Orden vigente»:
  **hasta la nueva interfaz** (probar de verdad «Publicar las fotos de una colección») → **nueva interfaz en
  producción** (Nieto trae el diseño de otro chat) → **mover este proyecto a la nueva versión de Claude
  para proyectos** → **al final** (resto de Claude, formularios de Cerveza,
  Transcripciones, avisos del móvil con «Compartir», independencia del portátil). Mientras tanto, la
  interfaz actual solo se arregla.
  - La guía de MONEYS **no mira Splitwise ni el Sheet**: fuera del alcance (`02` § A27).
  - «La playa» (esa rutina) es nombre de trabajo: **nunca sale en el producto**, ni en pantallas ni en avisos.

- **Claude despliega el Centro** (10/12/2026): Nieto no quiere lanzar comandos de terminal. Claude hace el push de
  la rama y lanza `despliegue/desplegar.sh`, sin pedir permiso cada vez, con las pruebas en verde, la copia previa,
  mirando antes que no haya nada en marcha y comprobándolo después. No cambia el modo del Centro por su cuenta.
  Sigue siendo de Nieto lo que pide escribir un secreto (`despliegue/poner_*.sh`).

## Reglas duras (servidor y plan)

1. **n8n no se rompe**: aloja producción de MONEYS. Nada de reinstalar, actualizar ni recrear el contenedor de paso.
2. **Una app no toca la configuración de otra.** Cambiar un flujo de producción, el bloque de nginx de n8n o el cortafuegos es trabajo de su proyecto, con copia y aprobación expresa de Nieto (`02` § A17).
3. **No hay git en el servidor**: se despliega un commit ya subido. **Copia antes de desplegar** (`/opt/centro.bak-<fecha>`, `/data/centro.db.bak-<fecha>`).
4. **Los secretos no entran en ningún repo ni documento.** Se dice dónde viven (`02` § A16 y § A20.12), nunca su valor. No se abre ningún `*.key`, `*.pem`, `.env` ni `token*`.
5. **Mide, no estimes**: lo que no se ha comprobado se escribe como hipótesis, y cada «funciona» lleva su caso de control.
6. **Las pruebas usan flujos de prueba** (`CM · PRUEBA`), nunca una ejecución de producción.
7. **Reutiliza antes de inventar**: un botón llama a la misma entrada que Telegram; un aviso se bifurca en origen.

## Lo primero al construir

1. Lo que solo puede hacer Nieto: `PLAN/03_HOJA_DE_RUTA.md`, «Antes de empezar» (dominio, cierre del 5678, clave de n8n, el `python3` colgado).
2. **H0, H1 y H2** antes de ninguna pieza: sus resultados van a `MEDICIONES.md` y corrigen `02`.
3. El Centro corre con el usuario **`centro`**, sin `sudo` ni Docker; la clave de n8n solo la toca **`centro-n8n`** (`02` § A20.1 y § A20.2).
