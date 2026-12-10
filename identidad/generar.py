# Genera los archivos de identidad del Centro de mando desde una sola geometría: el mando de tres posiciones
# (INTERFAZ_V3.md, Anexo C). Uso: python identidad/generar.py   (solo necesita Pillow)
# Escribe en identidad/ y copia lo que publica la app a app/centro/static/iconos/. Los de antes, en anterior/.
import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).parent
APP = OUT.parent / "app/centro/static/iconos"
(OUT / "app").mkdir(exist_ok=True)

VERDE, BLANCO = "#0b4a39", "#ffffff"
ARCOS = (("#ffb930", 146, 206), ("#6fdcab", 240, 300), ("#93c5ff", 334, 394))  # grados, en el sentido del reloj
C, R, G = 24, 19.8, 6.4  # rejilla 48: centro, radio y grueso de los arcos
BAJA = 2.6               # el símbolo no llega abajo: se baja un poco para que se vea centrado
GIRO = 30                # hacia dónde apunta el mando

# ---------------------------------------------------------------- SVG
p = lambda g: f"{C + R * math.cos(math.radians(g)):.2f} {C + R * math.sin(math.radians(g)):.2f}"
arcos = lambda color=None: "".join(
    f'<path d="M{p(a)}A{R} {R} 0 0 1 {p(b)}" fill="none" stroke="{color or c}" stroke-width="{G}" stroke-linecap="round"/>'
    for c, a, b in ARCOS)
MANDO = (f'<g transform="rotate({GIRO} 24 24)"><circle cx="24" cy="24" r="12" fill="#fff"/>'
         '<path d="M19.6 14.5 22.7 9.3a1.5 1.5 0 0 1 2.6 0L28.4 14.5z" fill="#fff"/>'
         f'<path d="M24 15v6.5" stroke="{VERDE}" stroke-width="3.4" stroke-linecap="round"/></g>')
# Una tinta: la raya del mando es un hueco, y la punta acaba donde empieza el hueco
MANDO_MONO = (f'<g transform="rotate({GIRO} 24 24)" fill="#000"><path fill-rule="evenodd" d="M12 24a12 12 0 0 1 24 0a12 12 0 0 1-24 0z'
              'M22.3 15v6.5a1.7 1.7 0 0 0 3.4 0V15a1.7 1.7 0 0 0-3.4 0z"/>'
              '<path d="M20.5 13 22.7 9.3a1.5 1.5 0 0 1 2.6 0L27.5 13z"/></g>')


def svg(nombre, lado, cuerpo):
    (OUT / nombre).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lado} {lado}">'
                              f"<title>Centro de mando</title>{cuerpo}</svg>\n", encoding="utf-8")


def centrado(lado, escala, cuerpo):
    d = lado / 2 - C * escala
    return f'<g transform="translate({d:.3f} {d + BAJA * escala:.3f}) scale({escala:.4f})">{cuerpo}</g>'


svg("simbolo.svg", 48, arcos() + MANDO)  # para fondo verde: el mando es blanco
svg("favicon.svg", 48, f'<rect width="48" height="48" rx="10" fill="{VERDE}"/>' + centrado(48, .86, arcos() + MANDO))
svg("app/icon-monochrome.svg", 108, centrado(108, 108 * .58 / 48, arcos("#000") + MANDO_MONO))


# ---------------------------------------------------------------- PNG e ICO (supermuestreo ×8)
def icono(tam, escala, radio=None, simple=False):
    """`escala`: qué parte del ancho ocupa la rejilla de 48. `simple`: sin punta, para 16 px."""
    n = tam * 8
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n - 1, n - 1], radius=(radio or 0) * n, fill=VERDE)
    k, o = n * escala / 48, n / 2
    oy = o + BAJA * k
    punto = lambda x, y, r, color: d.ellipse([x - r, y - r, x + r, y + r], fill=color)
    for c, a, b in ARCOS:
        e = (R + G / 2) * k
        d.arc([o - e, oy - e, o + e, oy + e], a, b, fill=c, width=round(G * k))
        for g in (a, b):
            punto(o + R * k * math.cos(math.radians(g)), oy + R * k * math.sin(math.radians(g)), G / 2 * k, c)
    s, co = math.sin(math.radians(GIRO)), math.cos(math.radians(GIRO))
    gira = lambda x, y: (o + ((x - C) * co - (y - C) * s) * k, oy + ((x - C) * s + (y - C) * co) * k)
    punto(o, oy, 12 * k, BLANCO)
    if not simple:
        d.polygon([gira(19.6, 14.5), gira(22.7, 9.3), gira(25.3, 9.3), gira(28.4, 14.5)], fill=BLANCO)
        punto(*gira(24, 10.05), 1.5 * k, BLANCO)
    g = (4.4 if simple else 3.4) * k
    y0, y1 = (15.5, 23) if simple else (15, 21.5)
    d.line([gira(24, y0), gira(24, y1)], fill=VERDE, width=round(g))
    for y in (y0, y1):
        punto(*gira(24, y), g / 2, VERDE)
    return im.resize((tam, tam), Image.LANCZOS)


icono(180, .74).convert("RGB").save(OUT / "app/apple-touch-icon.png", optimize=True)
icono(192, .78, 8 / 48).save(OUT / "app/icon-192.png", optimize=True)
icono(512, .78, 8 / 48).save(OUT / "app/icon-512.png", optimize=True)
icono(512, .62).convert("RGB").save(OUT / "app/icon-maskable-512.png", optimize=True)  # dentro de la zona segura
i16, i32, i48 = icono(16, .98, 3 / 16, True), icono(32, .9, 3 / 16), icono(48, .86, 8 / 48)
i48.save(OUT / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)], append_images=[i16, i32])

for f in ("favicon.ico", "favicon.svg", "app/apple-touch-icon.png", "app/icon-192.png", "app/icon-512.png",
          "app/icon-maskable-512.png", "app/icon-monochrome.svg"):
    shutil.copyfile(OUT / f, APP / Path(f).name)
    print(f, (OUT / f).stat().st_size, "B")
