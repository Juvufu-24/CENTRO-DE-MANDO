# C-RUT-PLAYA — «Publicar las fotos de una colección» (parte 1 de 2: el recorrido)

**Cubre:** C-RUT-PLAYA (recorrido toque a toque). Los fallos a mitad están en
`C-RUT-PLAYA-FALLOS.md`. Desarrolla § A15 sin repetir su tabla; el motor es C-RUT.

**Qué ve y qué hace Nieto.** Desde la playa abre la app, toca «Publicar las fotos de una colección»,
elige la del hermano, pone la huella y guarda el móvil; un aviso le dice cuándo están en la web y
cuántas no han entrado.

**Estados que muestra.** Los de C-RUT, con estos textos por paso: «Importando · tanda 2 · 34
movidas» → «Identificando con Claude · desde 16:06» → «Dando de alta» → «Enriqueciendo · tanda 3 ·
30 hechas» → «Publicando en la web» → «Listo: 31 piezas en la web · 9 en protocolo».

**De dónde sale el dato.** Los pasos: la rutina `cerveza.publicar-coleccion` (§ A8). Los recuentos
(«34 movidas», «30 hechas»): el campo `procesados` de los avisos de `10.` [INV § 10], que llegan
al Centro **solo si Cerveza añade la bifurcación** (§ A10, § A17); sin ella, «tanda 2 terminada».
**Nadie cuenta las fotos de la carpeta de origen**: «17 de 40», como pone § A15, no se puede dar.

**Qué pasa al tocarlo, paso a paso.** Supuesto base: Q-C1 (a) hecho y H0 (a) favorable (un flujo
publicado ejecuta sub-flujos sin publicar). Las otras dos variantes, al final.

| # | Toque o paso | Sistema que actúa | Duración: base · estado | Qué ve Nieto |
|---|---|---|---|---|
| T1 | Abrir la app | Móvil; sesión de 30 días (§ A2) | 1–2 s. Si la sesión caducó, huella | Pestaña Cerveza |
| T2 | Tocar la rutina y elegir la colección | Pantalla (lista cerrada) | 2 toques de navegación | «Publicar las fotos de: EDU» |
| — | Comprobación previa (C-RUT) | `centro-tareas` lee n8n por `127.0.0.1` | < 3 s (llamadas locales) · **hipótesis** | «Todo listo» o lo que falta |
| T3 | **Confirmar con la huella** | Móvil (WebAuthn) → servidor | 1–2 s | «En curso · paso 1 de 5». Puede bloquear el móvil |
| P1 | Importar (3 tandas de 17 + 1 que dice `sin_pendientes`) | Puente → importador `OzAw7HA2ytBfOq2d` (renombra y mueve a PDT LISTAR) | 2–4 min: ≈2 llamadas a Drive por foto, ≤17 por tanda · **sin medir** | «Importando · tanda 2 · 34 movidas» |
| P2 | Identificar PDT LISTAR | Rutina de Claude en la nube (C-CMD-IDENT) → `_listado.txt` | 10–20 min: sin base medida, orden de magnitud hasta H0 (c) / H2 | «Identificando con Claude · desde 16:06» |
| P3 | Dar de alta | Puente → 1 RAMA LOTE (código, fila en el Sheet, renombrar, mover a ITEMS LISTADOS) | 3–7 min: ≈4–6 llamadas por pieza · **sin medir** | «Dando de alta» (1 no emite recuentos [INV § 1]) |
| P4 | Enriquecer (lote de 10: **hipótesis**, § A20.13; ≈4 tandas + 1) | Puente → 4 BARRIDO → 0.2 (2 llamadas a la IA) y 0.3 (PDF) | 20–50 min: sin base medida, orden de magnitud hasta H0 (c) / H2. Es el paso largo | «Enriqueciendo · tanda 3 · 30 hechas» |
| P5 | Subir y sincronizar | Puente → 5 FOTOS WEB (3 subidas por pieza) → 6 SQL (`/internal/sync`) | 5–8 min · **sin medir** | «Publicando en la web» |
| — | Fin | Aviso push que **suena** (C-RUT) | segundos | «Listo: 31 en la web · 9 en protocolo» y el enlace a la web para mandárselo al hermano |

**Total: de 40 a 90 minutos, estimación por confirmar** (coherente con los 30–90 de § A15). Ninguna
cifra está medida: el requisito pide «medido o justificado» (hallazgo F-03) y se cierra en H0 (c) / H2. **«Cinco minutos» no; «esta tarde», sí**, si lo
pide antes de media tarde.

**Cómo se miden en H0 y H2 (lo que pide § A18):**
- **P1, P3, P4, P5:** `GET /api/v1/executions` del importador, de 1, 4, 5 y 6: inicio y fin de las
  últimas ejecuciones, en solo lectura. Para pasar a «segundos por pieza», una lectura única con
  datos de nodo de esas ejecuciones de **Cerveza** (no hay Splitwise: P15 no aplica), para saber
  cuántas piezas llevó cada una. (1 RAMA LOTE ya está en H0 (c), § A19.13.)
- **P2:** en H2, la rutina de prueba sobre una **copia** de 40 fotos en una carpeta de prueba (nunca
  sobre PDT LISTAR: escribiría su `_listado.txt` real). Se mide arranque y duración.
- *Caso de control:* si la suma medida pasa de 120 minutos, la promesa «esta tarde» se revisa y el
  paso que más pesa (previsto: P4) se propone a Cerveza para trabajar en paralelo.

**¿Es un solo toque?** Con el supuesto base, **sí: un toque de verdad (T2) y su huella (T3)**. Las
otras variantes:

| Variante | Toques | Por qué |
|---|---|---|
| H0 (a) desfavorable: los sub-flujos deben estar publicados | +1 o 2 toques y huella antes de T3 | La comprobación previa enseña qué encender (importador, 1, 4, 5, 6 y los núcleos). Nieto los enciende (C-SW-FLUJO); **siguen encendidos después** (P10), con sus horarios |
| Q-C1 (b): RAMA LOTE sin entrada invocable | 1 toque, pero P3 espera **hasta 60 min** el sondeo de 1, que tiene que estar encendido | Y con riesgo de carrera (parte 2) |

**Por qué no bastan los «tres toques» de los requisitos.** Mover, identificar y sincronizar dejan
las piezas sin fila en el Sheet (falta P3) o en `borrador` (falta P4), y 5 solo publica `completo`,
`pdt_regeneración` o `provisional` [INV § 5]: **la web no recibiría ninguna**. Los cinco pasos son
necesarios; la rutina los convierte en uno.

**Lo que verá el hermano.** **40 fotos no son 40 piezas:** la identificación agrupa los ángulos de
un mismo objeto [INV § Identificación]. Las dudosas quedan en `pdt_identificación` y no llegan a la
web (§ A15, punto 2); las que fallen al enriquecer o subir, en `pendiente_revision`. Las dos van a
la pestaña de protocolo (C-CER-PROT). El aviso final da las dos cifras.

**Piezas que necesita.** Rutinas (§ A8, C-RUT), puente (§ A6.1, C-LAN-N8N), rutina de Claude en la
nube (§ A7.2, C-CMD-IDENT), eventos y bifurcación de `10.` (§ A4, § A10), push (§ A9, § A13),
lectura de ejecuciones (§ A6.4).

**Lo que existe hoy y se reutiliza.** Los cinco flujos y sus avisos a `10.` [INV § 1, 3, 4, 5, 6];
el prompt `tarea_listado_pdt_lote.md` y la skill `inventario-visual-drive` para P2.

**Lo que hay que construir.** El archivo `config/rutinas/cerveza.publicar-coleccion.yaml` de § A8,
con `max_repeticiones` calculado para el peor caso (40 fotos: 4 importaciones; 40 piezas: 5 tandas).
*Hecho:* la rutina completa sobre `CM · PRUEBA` con las duraciones medidas en H0 termina y avisa.
El resto lo construyen C-RUT, C-LAN-N8N y C-CMD-IDENT.

**Seguridad y riesgo.** Huella una vez para toda la rutina (§ A2). No toca interruptores (P10). P4
gasta la API de pago que ya gastaba 0.2 (Q-C6). Los fallos, en la parte 2.

**Cómo se prueba sin tocar producción.** Ensayo completo con `CM · PRUEBA` y la rutina de Claude de
prueba (C-RUT). **El primer uso real no es una prueba**: se hace con Nieto delante y con pocas fotos
(p. ej. 3) que el hermano suba a propósito; la aprobación es de Nieto.

**Depende de / bloquea a.** Depende de C-RUT, C-LAN-N8N, C-CMD-IDENT, C-SW-FLUJO, H0, H2, Q-C1.
No bloquea a nadie: es el escenario de aceptación.

**Preguntas abiertas.** Q-C1 (se asume (a)), Q-C2 (se asume dejar el límite y repetir), Q-C6 (se
asume (a)), Q-C8 (la colección del hermano; EDU en el ejemplo, y si es JORGE el límite es 20 y son
2 tandas).

**Coste.** Configuración y ensayo: 0,5 días, sobre C-RUT. Recurrente: una ejecución de rutina de
Claude (cuota de la suscripción) y ≈80 llamadas a la API de pago en 0.2, que ya existían.
