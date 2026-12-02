"""Favicons y manifiesto de la PWA: se sirven sin sesión y la página los enlaza."""
import json


def test_iconos_en_la_raiz_sin_sesion(anonimo):
    for ruta, tipo in (("/favicon.ico", "image/x-icon"), ("/apple-touch-icon.png", "image/png"),
                       ("/manifest.webmanifest", "application/manifest+json"),
                       ("/static/iconos/favicon.svg", "image/svg+xml")):
        r = anonimo.get(ruta)
        assert r.status_code == 200 and r.mimetype == tipo, ruta


def test_el_manifiesto_apunta_a_iconos_que_existen(anonimo):
    m = json.loads(anonimo.get("/manifest.webmanifest").data)
    assert {i["purpose"] for i in m["icons"]} == {"any", "maskable", "monochrome"}
    for i in m["icons"]:
        assert anonimo.get(i["src"]).status_code == 200, i["src"]


def test_la_pagina_enlaza_los_iconos(anonimo):
    html = anonimo.get("/").get_data(as_text=True)
    for x in ('rel="manifest"', 'rel="apple-touch-icon"', "favicon.svg", 'name="theme-color"'):
        assert x in html
