# Genera todos los archivos de identidad del Centro de mando desde una sola geometría.
# Uso: python identidad/generar.py   (solo necesita Pillow)
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
(OUT / "app").mkdir(exist_ok=True)
(OUT / "bocetos").mkdir(exist_ok=True)

# ---------------------------------------------------------------- colores
OSC = dict(fondo="#061512", tinta="#dcf2e8", acento="#D9AC4C")
CLA = dict(fondo="#f4fdf9", tinta="#0c2a27", acento="#9C7A2E")

# ---------------------------------------------------------------- geometría
# Símbolo maestro, rejilla 24, trazo 2: «fila encendida».
#   filete vertical (el de cada fila de la tabla) + interruptor de corredera rectangular, encendido.
FILETE = "M3 6v12"
MARCO = dict(x=7, y=7, w=14, h=10, rx=3)          # trazo 2, centrado
MANDO = dict(x=13, y=9, w=6, h=6, rx=1.5)         # relleno

# Versión simplificada, rejilla 16, a píxel entero (favicon 16 y 32).
F16 = dict(x=1, y=4, w=2, h=8, rx=1)              # filete, relleno
M16 = dict(x=5.5, y=4.5, w=9, h=7, rx=1.5)        # marco, trazo 1
K16 = dict(x=9, y=6, w=4, h=4, rx=0.5)           # mando, relleno

# Letras propias, monoespaciadas, celda 10×14, trazo 2 (mismo lenguaje que los iconos).
GLIFOS = {
    "C": "M9 1H3Q1 1 1 3v8q0 2 2 2h6",
    "E": "M9 1H1v12h8M1 7h6",
    "N": "M1 13V1l8 12V1",
    "T": "M1 1h8M5 1v12",
    "R": "M1 13V1h6q2 0 2 2v2q0 2-2 2H1m4 0 4 6",
    "O": "M3 1h4q2 0 2 2v8q0 2-2 2H3q-2 0-2-2V3q0-2 2-2z",
    "D": "M1 1h5q3 0 3 3v6q0 3-3 3H1z",
    "M": "M1 13V1l4 7 4-7v12",
    "A": "M1 13V4q0-3 3-3h2q3 0 3 3v9M1 8h8",
}
AVANCE = 15  # 10 de celda + 5 de espaciado (≈0,12 em del alto de 14 + aire de consola)


def rect(d, **attrs):
    a = " ".join(f'{k}="{v}"' for k, v in attrs.items())
    return f'<rect x="{d["x"]}" y="{d["y"]}" width="{d["w"]}" height="{d["h"]}" rx="{d["rx"]}" {a}/>'


def simbolo(c_filete, c_marco, c_mando, dx=0, dy=0, s=1):
    g = f'<g transform="translate({dx} {dy}) scale({s})">' if (dx or dy or s != 1) else "<g>"
    return (g + f'<path d="{FILETE}" stroke="{c_filete}" stroke-width="2"/>'
            + rect(MARCO, stroke=c_marco, **{"stroke-width": 2})
            + rect(MANDO, fill=c_mando) + "</g>")


def texto(color, x0, y0):
    partes, x = [], x0
    for ch in "CENTRO DE MANDO":
        if ch != " ":
            partes.append(f'<path transform="translate({x} {y0})" d="{GLIFOS[ch]}"/>')
        x += AVANCE
    return f'<g stroke="{color}" stroke-width="2">' + "".join(partes) + "</g>"


CAB = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" fill="none" '
       'stroke-linecap="round" stroke-linejoin="round">')


def svg(vb, cuerpo, titulo="Centro de mando"):
    return CAB.format(vb=vb) + f"<title>{titulo}</title>" + cuerpo + "</svg>\n"


def escribe(nombre, contenido):
    (OUT / nombre).write_text(contenido, encoding="utf-8")


# ---------------------------------------------------------------- símbolo
escribe("simbolo-oscuro.svg", svg("0 0 24 24", simbolo(OSC["acento"], OSC["tinta"], OSC["acento"])))
escribe("simbolo-claro.svg", svg("0 0 24 24", simbolo(CLA["acento"], CLA["tinta"], CLA["acento"])))
escribe("simbolo-mono.svg", svg("0 0 24 24", simbolo("currentColor", "currentColor", "currentColor")))

# ---------------------------------------------------------------- logotipo horizontal
ANCHO = 30 + 14 * AVANCE + 10 + 2
VB_LOGO = f"0 0 {ANCHO} 24"
for nombre, p in (("oscuro", OSC), ("claro", CLA)):
    escribe(f"logotipo-{nombre}.svg",
            svg(VB_LOGO, simbolo(p["acento"], p["tinta"], p["acento"]) + texto(p["acento"], 30, 5)))
escribe("logotipo-mono.svg",
        svg(VB_LOGO, simbolo("currentColor", "currentColor", "currentColor") + texto("currentColor", 30, 5)))

# ---------------------------------------------------------------- favicon.svg (cambia con el tema)
fav = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><title>Centro de mando</title>'
       f'<style>.a{{fill:{CLA["acento"]}}}.t{{fill:none;stroke:{CLA["tinta"]}}}'
       f'@media (prefers-color-scheme:dark){{.a{{fill:{OSC["acento"]}}}.t{{stroke:{OSC["tinta"]}}}}}</style>'
       + rect(F16, **{"class": "a"}) + rect(M16, **{"class": "t", "stroke-width": 1})
       + rect(K16, **{"class": "a"}) + "</svg>\n")
escribe("favicon.svg", fav)

# ---------------------------------------------------------------- monocromo de Android
# Zona segura del maskable: el mismo encuadre que icon-maskable-512 (escala 0,026·S centrada).
S, ESC = 108, 0.026 * 108  # viewBox 108 como los iconos adaptativos de Android
dx = dy = S / 2 - 12 * ESC
escribe("app/icon-monochrome.svg",
        svg(f"0 0 {S} {S}", simbolo("#000", "#000", "#000", round(dx, 3), round(dy, 3), round(ESC, 4))))

# ---------------------------------------------------------------- PNG e ICO (Pillow, supermuestreo ×8)
def hexa(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def pinta_maestro(d, k, ox, oy, p):
    """Símbolo de rejilla 24 a escala k (px por unidad) con origen en ox, oy."""
    f = lambda x0, y0, x1, y1: [ox + x0 * k, oy + y0 * k, ox + x1 * k, oy + y1 * k]
    d.rounded_rectangle(f(2, 5, 4, 19), radius=1 * k, fill=hexa(p["acento"]))           # filete
    d.rounded_rectangle(f(6, 6, 22, 18), radius=4 * k, fill=hexa(p["tinta"]))           # marco: borde exterior
    d.rounded_rectangle(f(8, 8, 20, 16), radius=2 * k, fill=hexa(p["fondo"]))           # marco: hueco
    d.rounded_rectangle(f(13, 9, 19, 15), radius=1.5 * k, fill=hexa(p["acento"]))        # mando


def pinta_16(d, k, ox, oy, p):
    f = lambda r: [ox + r["x"] * k, oy + r["y"] * k, ox + (r["x"] + r["w"]) * k, oy + (r["y"] + r["h"]) * k]
    d.rounded_rectangle(f(F16), radius=F16["rx"] * k, fill=hexa(p["acento"]))
    d.rounded_rectangle([ox + 5 * k, oy + 4 * k, ox + 15 * k, oy + 12 * k], radius=2 * k, fill=hexa(p["tinta"]))
    d.rounded_rectangle([ox + 6 * k, oy + 5 * k, ox + 14 * k, oy + 11 * k], radius=1 * k, fill=hexa(p["fondo"]))
    d.rounded_rectangle(f(K16), radius=K16["rx"] * k, fill=hexa(p["acento"]))


def lienzo(tam, radio_frac=None, ss=8):
    big = tam * ss
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if radio_frac is None:
        d.rectangle([0, 0, big, big], fill=hexa(OSC["fondo"]))
    else:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=radio_frac * big, fill=hexa(OSC["fondo"]))
    return im, d, big


def baja(im, tam):
    return im.resize((tam, tam), Image.LANCZOS)


def icono_app(tam, escala_frac, radio_frac=None):
    im, d, big = lienzo(tam, radio_frac)
    k = escala_frac * big
    pinta_maestro(d, k, big / 2 - 12 * k, big / 2 - 12 * k, OSC)
    return baja(im, tam)


def icono_16(tam, radio_frac=3 / 16):
    im, d, big = lienzo(tam, radio_frac)
    pinta_16(d, big / 16, 0, 0, OSC)
    return baja(im, tam)


icono_app(180, 0.030).convert("RGB").save(OUT / "app/apple-touch-icon.png", optimize=True)
icono_app(192, 0.030, radio_frac=8 / 48).save(OUT / "app/icon-192.png", optimize=True)
icono_app(512, 0.030, radio_frac=8 / 48).save(OUT / "app/icon-512.png", optimize=True)
icono_app(512, 0.026).convert("RGB").save(OUT / "app/icon-maskable-512.png", optimize=True)

i16, i32 = icono_16(16), icono_16(32)
i48 = icono_app(48, 0.032, radio_frac=8 / 48)
i48.save(OUT / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)],
         append_images=[i16, i32])

# Lámina de comprobación: tamaños reales ampliados sin suavizar.
lam = Image.new("RGBA", (16 * 8 + 32 * 4 + 48 * 3 + 40, 160), hexa(CLA["fondo"]))
x = 10
for im, z in ((i16, 8), (i32, 4), (i48, 3)):
    lam.alpha_composite(im.resize((im.width * z, im.height * z), Image.NEAREST), (x, 10))
    x += im.width * z + 10
lam.save(OUT / "bocetos/comprobacion-favicon.png")


# ---------------------------------------------------------------- contraste (WCAG)
def lum(c):
    r, g, b, _ = hexa(c)
    lin = lambda v: (v / 255) / 12.92 if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


for nom, p in (("oscuro", OSC), ("claro", CLA)):
    print(nom, "tinta/fondo %.1f:1" % ratio(p["tinta"], p["fondo"]),
          "acento/fondo %.1f:1" % ratio(p["acento"], p["fondo"]))
for f in sorted(OUT.rglob("*")):
    if f.is_file() and f.suffix in {".svg", ".png", ".ico"}:
        print(f.relative_to(OUT), f.stat().st_size, "B")
