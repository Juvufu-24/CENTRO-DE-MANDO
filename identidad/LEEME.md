# Identidad del Centro de mando: logotipo y favicons

Todo sale de `generar.py` (solo necesita Pillow): `python identidad/generar.py` vuelve a crear cada
SVG, PNG e ICO desde la misma geometría. Los PNG y el ICO **ya están generados**; no hay que
exportar nada a mano.

## Las tres direcciones (bocetos en `bocetos/`)

| | Idea | Veredicto |
|---|---|---|
| **A · Fila encendida** (`A-fila-encendida.svg`) | Una fila de la consola reducida a lo esencial: el filete vertical de proyecto y un interruptor de corredera rectangular, encendido (mando dorado a la derecha). | **Elegida** |
| B · Retícula de lanzamiento (`B-reticula.svg`) | Cuatro escuadras de encuadre con el triángulo de «play» dentro: «apuntar y lanzar». | Descartada: las escuadras son el icono genérico de «escanear / QR» y el triángulo, el de cualquier reproductor. En la pantalla de inicio se confunde con una app de cámara o de vídeo. |
| C · Tres canales (`C-tres-canales.svg`) | Tres filetes de alturas distintas, uno por proyecto, sobre una línea base. | Descartada: se lee como un gráfico de barras o de cobertura; además gasta los colores de proyecto, que en la interfaz significan algo, y a 16 px se vuelve tres rayas sin identidad. |

## La idea del símbolo elegido

La pieza más reconocible de la interfaz es **una fila con su filete de color y su interruptor**. El
símbolo es exactamente eso, sin la tabla: el filete dorado a la izquierda (como el que marca cada
fila) y un interruptor encendido. Dice «aquí se enciende y se apaga lo que corre», que es la tarea
del Centro, y no se parece a un engranaje, a un velocímetro ni a una letra en un círculo.

El interruptor es **rectangular, de radio 3 sobre 24** (no una píldora): más de cuadro de mandos de
sala de control que de ajustes de un móvil, y coherente con las esquinas de 4–8 px de la interfaz.
De rebote, el conjunto se lee también como **«I O»**, las marcas de encendido y apagado de los
interruptores eléctricos; es un guiño, no hace falta verlo.

Colores: filete y mando en el **acento dorado**, marco en el **color de texto**. Ningún color de
estado. El logotipo usa el dorado para las letras, como la cabecera actual.

## Por qué funciona a 16 px

- **Tres formas**: una raya, un marco, un cuadrado. Nada más.
- Para 16 y 32 px hay una **versión dibujada a píxel entero** sobre rejilla de 16 (`favicon.svg` y
  las capas de 16 y 32 del `favicon.ico`): filete de 2 px, marco de 1 px, mando de 4×4 px con 1 px de
  aire. A 32 px se dobla exactamente. El maestro de 24 se usa de 48 px en adelante.
- El mando ocupa media caja: aunque el marco se emborrone, la mancha dorada a la derecha del marco
  sigue diciendo «encendido».
- Comprobado en `bocetos/comprobacion-favicon.png` (16, 32 y 48 px ampliados sin suavizar).

## Contraste (WCAG, medido por `generar.py`)

| Fondo | Marco (texto) | Filete y mando (acento) |
|---|---|---|
| Oscuro `#061512` | `#dcf2e8` → **15,9:1** | `#D9AC4C` → **8,9:1** |
| Claro `#f4fdf9` | `#0c2a27` → **14,7:1** | `#9C7A2E` → **3,9:1** |

Todo por encima del mínimo de 3:1.

## Archivos

| Archivo | Qué es |
|---|---|
| `simbolo-oscuro.svg`, `simbolo-claro.svg`, `simbolo-mono.svg` | Símbolo, rejilla 24, trazo 2, extremos redondeados (convive con los iconos de línea). El `mono` va en `currentColor`. |
| `logotipo-oscuro.svg`, `logotipo-claro.svg`, `logotipo-mono.svg` | Símbolo + «CENTRO DE MANDO» en una línea (`viewBox 0 0 252 24`). |
| `favicon.svg` | Rejilla 16 a píxel; cambia de tinta con `prefers-color-scheme` (fondo transparente). |
| `favicon.ico` | 16, 32 y 48 px, sobre baldosa oscura `#061512` con esquinas de 3/16: un ICO no sabe cambiar de tema, y la baldosa oscura se ve igual en pestañas claras y oscuras. |
| `app/apple-touch-icon.png` | 180×180, fondo `#061512` lleno, sin transparencia (iOS redondea él solo). |
| `app/icon-192.png`, `app/icon-512.png` | `purpose: any`. Baldosa oscura con radio 8/48; el motivo ocupa el 60 % del ancho. |
| `app/icon-maskable-512.png` | Fondo lleno a sangre; el motivo cabe en un círculo del 63 % (la zona segura es el 80 %). Sobrevive al recorte en círculo, en gota o en cuadrado redondeado. |
| `app/icon-monochrome.svg` | Una sola tinta (negro sobre transparente, que es lo que Android usa como máscara de los iconos temáticos), con el mismo encuadre que el maskable, `viewBox 0 0 108 108`. |
| `bocetos/` | Las tres direcciones, la lámina de comprobación (`lamina.html`) y la ampliación de los favicons. No se publican. |

Las letras son **dibujo propio**, no una fuente: nueve glifos monoespaciados (C E N T R O D M A) en
celda de 10×14, trazo 2 con extremos redondeados, el mismo lenguaje que los iconos; avance de 15
(espaciado de unos 0,12 em, como la cabecera). Son trazados (`<path>`) sin `<text>`: no dependen de
ninguna fuente instalada ni arrastran licencias de tipografías.

Ningún SVG lleva imágenes incrustadas ni `width`/`height` fijos; el más pesado ocupa 1,3 KB.

## Para el `<head>`

Los archivos van en la raíz del sitio, menos los de `app/`, que pueden ir en `/app/` o en la raíz
(ajusta las rutas).

```html
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/app/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#061512" media="(prefers-color-scheme: dark)">
<meta name="theme-color" content="#f4fdf9" media="(prefers-color-scheme: light)">
```

## Bloque `icons` del `manifest.webmanifest`

```json
"icons": [
  { "src": "/app/icon-192.png",          "sizes": "192x192", "type": "image/png", "purpose": "any" },
  { "src": "/app/icon-512.png",          "sizes": "512x512", "type": "image/png", "purpose": "any" },
  { "src": "/app/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" },
  { "src": "/app/icon-monochrome.svg",   "sizes": "any",     "type": "image/svg+xml", "purpose": "monochrome" }
],
"background_color": "#061512",
"theme_color": "#061512"
```

## Lo que no se ha comprobado

- El cambio de tinta de `favicon.svg` con el tema se ha escrito según la norma, pero no se ha visto
  todavía en el Chrome de Android ni en una pestaña con el sistema en oscuro.
- El recorte real del maskable en el lanzador del Android de Nieto, y que su lanzador use el icono
  monocromo: se ve al instalar la PWA.
