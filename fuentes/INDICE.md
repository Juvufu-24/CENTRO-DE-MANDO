# Índice de fuentes del Centro de mando

Dónde está el contexto de cada proyecto que vigila el Centro de mando. Creado el 20/11/2026.

## La regla: se leen los originales, no se copian

Este índice apunta a los documentos **en su sitio**. No se copian aquí porque una copia envejece sin
avisar, y la siguiente sesión trabajaría con datos falsos. Es la misma regla que ya siguen
`SERVIDOR ORACLE\` y el glosario de MONEYS: lo que cambie se corrige en el original.

Hay una excepción: los workflows de n8n, que solo existen dentro de n8n. Nieto los exportó el
20/11/2026 a la raíz del proyecto, en `JSON N8N MONEYS\` y `JSON N8N CERVEZAS (COPIA 20 nov )\`.
**Las dos carpetas están fuera de git** (`.gitignore`) porque una exportación puede llevar secretos
en claro: `0.3 Núcleo Generar Ficha` lleva una cabecera `X-Auth-Token` escrita a mano. Nada que
salga de ellas entra en un documento con su valor.

**Si Nieto dice algo que no está en estos documentos, se escribe en el original del proyecto**, no
solo en el plan. Ejemplo del 20/11/2026: «Revolut llega solo a Splitwise; Trade Republic necesita el
workflow de la fase I». El glosario de MONEYS decía «Trade Republic / Revolut → Splitwise» con el
mismo workflow para los dos, y se corrigió allí.

**No se abre nunca** un archivo de claves o de tokens: `*.key`, `*.pem`, `.env` ni archivos como
`token n8n.txt`. Para saber dónde vive un secreto se lee `CLAVES-Y-SECRETOS.md`.

## Servidor (común a todos los proyectos)

`C:\Users\aleja\Claude\Projects\SERVIDOR ORACLE\`

| Documento | Para qué |
|---|---|
| `LEEME.md` | Inventario de la máquina: qué corre, con qué dominio, puerto y ruta. Reglas duras. **Primero de todo** |
| `AUDITORIA-2026-11-08.md` | Hallazgos que los documentos no tenían (el puerto 5678 expuesto, la trampa del cortafuegos…) |
| `CLAVES-Y-SECRETOS.md` | Dónde vive cada secreto, sin sus valores |
| `comprobar_servidor.sh` | La única orden que se ejecuta contra el servidor durante el plan. Es de solo lectura |

## MONEYS

`C:\Users\aleja\Claude\Projects\MONEYS CODE\`

| Documento | Para qué |
|---|---|
| `README.md` | Por dónde empezar y lo que no se toca |
| `GLOSARIO_MONEYS.md` | **Manda sobre cualquier otro documento.** § 2 tiene las fases I a V y sus workflows |
| `ARQUITECTURA.md` | Sheet, servicio, nginx y panel. **§ 3, el reparto de cálculos**, decide de dónde salen las cifras |
| `ALCANCE.md` | Qué entra y qué no en el panel |
| `INSTRUCCIONES_PROYECTO_MONEYS.md` | Reglas de trabajo y riesgos de los workflows, como el de la fase I, que duplica gastos si el archivo se vuelve a dejar |
| `DECISIONES_PENDIENTES.md` | Lo que MONEYS tiene abierto; el Centro de mando no lo decide por su cuenta |
| `despliegue\DESPLIEGUE.md` | Cómo está montado el panel en el servidor |
| `REDISENO_CALCULOS.md`, `AUDITORIA_FILTROS.md` | Solo si una cifra del Centro de mando lo exige. Son largos |
| Workflows | `CENTRO DE MANDO\JSON N8N MONEYS\` (20/11/2026): lanzador, fases I a III y `ERRORES MONEYS`. **Anticuado en parte:** desde el 01/12 está el Lanzador v2 y ACTUALIZAR (`02` § A24). La fase IV queda fuera |
| Traslado de MONEYS al cerrar (01/12/2026) | Notion, Agenda de Proyectos: «MONEYS- RESUMEN PARA CENTRO DE MANDO». Lo que cambia para el Centro, en `02` § A24 |

## Cerveza

`C:\Users\aleja\Claude\Projects\CERVEZA\CERVEZAS CODE\`

| Documento | Para qué |
|---|---|
| `CLAUDE.md` | Reglas del proyecto |
| `ARQUITECTURA.md` | §§ 1, 2 y 13: piezas, flujos y estados (`ESTADO` del Sheet maestro) |
| `README.md` | Mapa de la carpeta |
| `SERVIDOR.md` | La web en el servidor: despliegue, nginx, systemd y copias |
| Workflows | **Usar `CENTRO DE MANDO\JSON N8N CERVEZAS (COPIA 20 nov )\`**, más reciente que `0. N8N\` (27/10). Comparten ID los tres `3. A …` (uno de ellos inactivo) y también `3. B` con `3. IMPORTADOR DE COLECCIONES`. Junto a los JSON hay una auditoría en `.docx` |
| No leer | `00. BASURA\`, `_to_delete\` (material retirado) |

## Transcripciones

`C:\Users\aleja\Desktop\CLAUDE CODE\`

| Documento | Para qué |
|---|---|
| `CLAUDE.md` | Arquitectura y decisiones: modelo de recogida, el portátil pregunta, la cola en Notion |
| `README.md` | Cómo se usa |
| `BITACORA.md` | Historia, solo si hace falta el porqué de una decisión |
| `COWORK_TAREA.md`, `COWORK_TAREA_FORMATO.md` | Las tareas de Cowork que procesan la cola y dan formato al resultado |
| `cola-transcripcion-entrada.json` | El workflow de n8n de entrada (formulario → cola de Notion) |
| Formulario | `SERVIDOR ORACLE\transcripcion\_ORIGEN.md`: el `entrada.html` y su webhook |

## Claude: tareas programadas y skills

| Dónde | Qué |
|---|---|
| `C:\Users\aleja\.claude\scheduled-tasks\` | Las tareas programadas locales del portátil |
| `C:\Users\aleja\.claude\skills\` | Skills de usuario, como `servidor-oracle` |
| Plugin de skills de la app | `actualizar-foto-drive`, `trabajar-con-code` y el resto. Se localizan, no se suponen |

## Centro de mando (este proyecto)

| Documento | Para qué |
|---|---|
| `REQUISITOS_NIETO.md` | Qué quiere Nieto. Manda sobre la maqueta |
| `PROMPT_PLAN_CENTRO_DE_MANDO.md` | El encargo del plan y las decisiones P1 a P16 |
| Maqueta C | https://claude.ai/artifact/6asrcnpsfN3AUvXPMp8MAC (la elegida) |
| Maqueta D | https://claude.ai/artifact/9JawkSMHDcAgH32eJUJqJK (los elementos que entran, en los requisitos) |
