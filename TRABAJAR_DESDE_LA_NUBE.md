# Trabajar desde la nube

Para las sesiones del proyecto de Claude (en la nube, con una copia de este repositorio). Escrito el 11/12/2026.
Lo firme sigue en `CLAUDE.md`; esto solo dice **qué no viaja con el repositorio** y qué hacer entonces.

## 1. Lo que hay aquí y lo que no

**Está en el repositorio** (léelo por `CLAUDE.md`): requisitos, plan y arquitectura (`PLAN/`), hoja de ruta,
`INTERFAZ_V3.md`, `MEDICIONES.md`, el inventario de n8n (`PLAN/00_INVENTARIO.md`), el código y sus pruebas.

**Solo está en el portátil de Nieto:**

| Qué | Para qué sirve | Desde la nube |
|---|---|---|
| Llave SSH y `SERVIDOR ORACLE/conectar.sh` | Desplegar (`despliegue/desplegar.sh`) y mirar producción | **No se puede.** Deja la rama lista con las pruebas en verde y di que falta desplegar desde el portátil |
| Acceso de Claude a n8n (OAuth, ámbito local) y su guardia | Ver, probar y cambiar flujos | **No se puede.** Prepara el cambio por escrito (nodo, antes y después) y que se aplique desde el portátil, con su copia previa |
| `n8n/copias/` y `JSON N8N */` (fuera de git, con secretos) | Volver a una copia de un flujo | No están. Nunca se suben |
| Fuentes de los otros proyectos (`fuentes/INDICE.md`): `SERVIDOR ORACLE/`, `MONEYS CODE/`, `CERVEZA/CERVEZAS CODE/`, `Desktop/CLAUDE CODE/` | El contexto de Cerveza, MONEYS, Transcripciones y el servidor | El índice dice qué hay en cada uno, pero los archivos no están. Si hace falta uno, pídele a Nieto que lo traiga o hazlo desde el portátil. **No supongas su contenido** |
| Habilidades locales (`~/.claude/skills/`), ver § 3 | Servidor, Splitwise, panel de MONEYS, diseño de Cerveza | No están. Lo que hacen necesita el portátil |
| Memoria de Claude en el portátil | Lo importante ya está en `CLAUDE.md` | No hace falta |

Los secretos no entran nunca: ni en el repositorio, ni en el chat, ni en la nube (`CLAUDE.md`, regla 4).

## 2. Mapa de Notion

Notion es el cuaderno de trabajo de Nieto, no una fuente del Centro: el Centro solo usa la **cola de
Transcripciones**. Si el proyecto tiene el conector de Notion, se lee; **no se escribe sin que Nieto lo pida**.

Todo cuelga de la página **PROYECTOS** (`https://app.notion.com/p/372d220118e980bebc8bc5236c16be3a`):

| Qué | Para qué |
|---|---|
| **🗓️ Agenda de Proyectos** (base, `collection://2effecc2-cab5-429a-9522-efbeb4ff133f`) | Las tareas de todos los proyectos. `Descripción` es el estado actual (se sobrescribe, no se apila). Relaciona con Proyecto, Frente y paso anterior y siguiente. Las tareas «con traslado» llevan en el cuerpo todo lo que necesita un chat nuevo |
| **📁 Proyectos** (base, `collection://c2ea76f0-4851-4d60-9284-bf5f9a427706`) | Una fila por proyecto, con su página |
| **🔀 Frentes** (base, `collection://adbb36b9-ee8e-4618-a656-9b850c1cc50c`) | Líneas de trabajo largas de cada proyecto (p. ej. «7. Control de errores», «10. Control de errores, notificaciones y centro de mando») |
| Página **Centro De Mando** | Desactualizada (17/10/2026, antes del plan). Manda este repositorio |
| **MONEYS- RESUMEN PARA CENTRO DE MANDO** (en la Agenda) | El traslado de MONEYS del 01/12/2026; lo que cambia para el Centro ya está en `02` § A24 |
| **REPOSITORIO DE ACCESOS Y CONECTORES** | Dónde vive cada acceso. Solo para saber dónde está algo; ningún valor sale de ahí |
| **🧠 Lecciones técnicas** | Lecciones reutilizables que guarda el cierre diario |
| Cola de Transcripciones | `https://app.notion.com/p/ea7f2b405fe946f591ad7694528cd12a?v=6c5c967dfbe94d099e6f21ab847b951a` (la enlaza la pestaña Transcribir) |
| Lo archivado: Tareas, la Agenda antigua (09/09) y «Agenda + Calendario + Tareas» | No se usa |

El **cierre diario** y los **traslados** (habilidades `cierre-diario`, `traslado-tarea` y `traspaso-chat` de la
app) escriben en la Agenda, en Frentes y en la página del proyecto. Solo cuando Nieto lo pide.

## 3. Habilidades locales

| Habilidad | Qué hace |
|---|---|
| `servidor-oracle` | Entrada al servidor: SSH, nginx, systemd, certificados y las apps que corren ahí |
| `salud-servidor` | Revisión de salud del servidor, en solo lectura |
| `splitwise` | Leer y deshacer gastos de Splitwise con la clave local. P15: nada de Splitwise se guarda en el servidor |
| `subir-panel-moneys` | Publicar una versión del panel de MONEYS, con copia y vuelta atrás |
| `cerveza-design` | Guía de diseño de la colección de cerveza (colores, tipos, componentes) |

## 4. Reparto propuesto

- **En la nube:** código, pruebas, documentos y planes. Termina en una rama subida con las pruebas en verde.
- **En el portátil:** desplegar, n8n, el servidor y lo que necesite una habilidad local, hasta que la línea L
  (no depender del portátil) lo cambie.
