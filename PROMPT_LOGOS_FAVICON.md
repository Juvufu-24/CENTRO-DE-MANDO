# Encargo: logotipo y favicons del «Centro de mando»

> Este documento es autosuficiente: todo lo que necesitas saber está aquí. No tienes acceso a la web,
> al código ni a ninguna conversación anterior, y no hace falta. Si algo no está aquí, decide tú con
> criterio y explica por qué en tu entrega.

## 1. Qué es el producto

El **Centro de mando** es una aplicación web privada, de un solo usuario, para vigilar y manejar desde
el móvil (Android con Chrome) y desde el ordenador los procesos automáticos de tres proyectos
personales:

- **Cerveza**: el archivo de una colección familiar de chapas y etiquetas de cerveza (fotos,
  fichas, una web de consulta).
- **MONEYS**: las finanzas personales (gastos, consolidación mensual, una hoja de cálculo).
- **Transcripciones**: una cola de vídeos y audios que se transcriben y se pasan a notas.

La app enseña, en una tabla densa, el estado de cada proceso («Programado», «En curso», «Error», «Sin
señal», «Apagado»…), tiene interruptores para encenderlos y apagarlos, botones para lanzarlos, una
pestaña de avisos y un registro. Se instala en el móvil como app web (PWA), así que el icono va a
vivir en la pantalla de inicio de Android, junto a apps comerciales, y en la pestaña del navegador.

**El carácter:** una consola de operaciones, sobria y fiable, más cerca del cuadro de mandos de una
sala de control o de una terminal que de una app de consumo. Es una herramienta de trabajo, no un
producto de marketing: nada de mascotas, degradados llamativos ni brillos.

## 2. El sistema de diseño (lo que el logo tiene que respetar)

### Tipografía

- **Toda la interfaz va en monoespaciada:** `ui-monospace, 'Cascadia Mono', 'Cascadia Code',
  Consolas, 'Roboto Mono', monospace`. Las cifras son tabulares.
- Los títulos y las etiquetas van **en mayúsculas, con mucho espaciado entre letras** (0,06–0,12 em)
  y en peso semibold (600). El nombre aparece hoy en la cabecera así, como texto:
  **`C E N T R O   D E   M A N D O`**, en mayúsculas espaciadas y en el color de acento.
- Los textos explicativos van en la sans del sistema (`system-ui`, Segoe UI, Roboto), en tamaño pequeño.
- Si el logotipo lleva texto, que sea una monoespaciada (o una geométrica que case con ella). Entrega
  el texto **convertido a trazos** en el SVG, para que no dependa de fuentes instaladas.

### Colores

La app tiene **tema oscuro (por defecto) y tema claro**. El logo debe funcionar en los dos.

**Oscuro:**

| Papel | Color |
|---|---|
| Fondo | `#061512` (verde casi negro) |
| Panel / filas | `#0b231d` / `#0d2a22` |
| Líneas | `#17453a` |
| Texto | `#dcf2e8` |
| Texto atenuado | `#8fb3a7` |
| **Acento (dorado)** | **`#D9AC4C`**; atenuado `#9C7A2E`; texto sobre acento `#0E241A` |

**Claro:**

| Papel | Color |
|---|---|
| Fondo | `#f4fdf9` (blanco verdoso, menta muy pálido) |
| Panel | `#ffffff` |
| Líneas | `#cfe3dc` |
| Texto | `#0c2a27` (verde muy oscuro) |
| **Acento (dorado)** | **`#9C7A2E`** (más oscuro, para que contraste sobre claro); sobre acento `#FFFDF6` |

**Colores de proyecto** (se usan como un filete vertical de 3 px a la izquierda de cada fila y como
un cuadradito de 8 px junto al nombre de cada pestaña):

| Proyecto | Oscuro | Claro |
|---|---|---|
| Cerveza | `#D9AC4C` (dorado) | `#9C7A2E` |
| MONEYS | `#4ea878` (verde) | `#0d3d2e` |
| Transcripciones | `#5fa3ac` (verde azulado) | `#2d5f66` |

**Colores de estado** (no los uses como color principal del logo; están reservados para significar
algo): pendiente `#d9a21a`, en curso `#5b8ede`, hecho `#4ea878`, error `#e07070`, alarma `#c0392f`.

### Forma y detalle

- **Esquinas pequeñas:** radios de 4 px y 8 px; casi todo es rectangular. Nada de formas blandas o
  muy redondeadas.
- **Iconos de línea:** rejilla de 24×24, trazo de 2 px, extremos redondeados, sin relleno, en el
  color del texto. El símbolo del logo debe poder convivir con estos iconos.
- **Plano:** sin sombras, sin degradados, sin efectos 3D ni brillos.
- Los **elementos más reconocibles** de la interfaz son el **interruptor grande** (una píldora de
  52×30 px con un mando dentro: encendido = dorado), el **botón de «play»** para lanzar un proceso, y
  las **filas de una tabla densa** con su filete de color a la izquierda. Pueden servir de inspiración,
  sin copiarlos tal cual.

## 3. Qué tienes que entregar

1. **Símbolo** (el icono, sin texto), en SVG, sobre una cuadrícula cuadrada.
2. **Logotipo horizontal**: símbolo + «CENTRO DE MANDO» en una línea, en SVG.
3. **Versiones de color** de cada uno: para fondo oscuro, para fondo claro y en un solo color
   (`currentColor`, para usarlo como silueta).
4. **Favicons y app:**
   - `favicon.svg`, que cambie solo con el tema usando `@media (prefers-color-scheme: dark)` dentro
     del SVG;
   - `favicon.ico` con 16, 32 y 48 px;
   - `apple-touch-icon.png` de 180×180 (fondo lleno, sin transparencia);
   - `icon-192.png` e `icon-512.png` para el manifiesto de la PWA;
   - `icon-maskable-512.png`, con el motivo dentro de la **zona segura** (el círculo central del 80 %),
     porque Android lo recorta en círculo, en cuadrado redondeado o en gota;
   - `icon-monochrome.svg` (una sola tinta, para los iconos temáticos de Android).
5. **El fragmento de HTML** para el `<head>` (los `<link rel="icon">`, `apple-touch-icon` y
   `theme-color` para los dos temas: `#061512` en oscuro y `#f4fdf9` en claro) y el bloque `icons` del
   `manifest.webmanifest`.
6. **Una nota breve** (en español) con la idea del símbolo, por qué funciona a 16 px, y las
   alternativas que descartaste.

Si no puedes generar archivos binarios (PNG, ICO), entrega los SVG finales y di exactamente, para cada
PNG e ICO, de qué SVG sale, a qué tamaño y con qué fondo, para exportarlos después.

Propón primero **tres direcciones** distintas (una frase y un boceto en SVG de cada una), recomienda una
y desarrolla esa entera.

## 4. Requisitos que se comprueban

- **Se lee a 16×16 px** en la pestaña del navegador: como mucho dos o tres formas, sin texto ni
  detalles finos. Si el símbolo grande tiene detalle, haz una versión simplificada para 16 y 32 px.
- **Funciona sobre `#061512` y sobre `#f4fdf9`**, con un contraste del motivo contra el fondo de al
  menos 3:1.
- **Distinguible en la pantalla de inicio de Android** junto a otras apps: silueta propia, no un
  engranaje genérico, un velocímetro de plantilla ni una letra sola dentro de un círculo.
- **No representa a ningún proyecto en concreto** (nada de chapas de cerveza, monedas ni micrófonos):
  es el panel que manda sobre los tres. Si quieres aludir a «tres proyectos», hazlo de forma abstracta;
  por ejemplo, tres filetes o tres puntos con los tres colores de proyecto, sin que sea obligatorio.
- **Original:** no imites el logotipo de ninguna marca, producto ni empresa reales.
- **Plano y vectorial:** SVG limpio (sin imágenes incrustadas, sin `<text>`; los trazos, con
  `viewBox` y sin `width`/`height` fijos), y que pese poco.
- **Coherente con la interfaz:** acento dorado, verdes muy oscuros, esquinas de 4–8 px, trazo de 2 px
  en la rejilla de 24 si es un icono de línea.

## 5. Lo que no hace falta

Ni manual de marca, ni papelería, ni animaciones, ni mockups fotorrealistas. Basta con los archivos
del apartado 3 y la nota.
