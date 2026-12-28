"""centro-web: la app Flask (§ A1). En el servidor: gunicorn -w 1 --threads 16 'centro.web:crear_app()'."""
from __future__ import annotations

import os
import re
from datetime import timedelta

from flask import Flask, jsonify, redirect, render_template

from . import db, registro as reg
from .config import Config, cargar_tokens_emisores


# Lo que cambia algo fuera del Centro: interruptores, lanzar, rutinas y enviar a la cola.
RUTAS_QUE_ACTUAN = ("/api/flujos/", "/api/todos/", "/api/procesos/", "/api/rutinas/", "/api/enviar",
                    "/api/horarios/", "/api/marcas/responder", "/api/insignias/cambiar")
RUTAS_INTERRUPTORES = ("/api/flujos/", "/api/todos/")
RUTA_LANZAR = re.compile(r"^/api/procesos/[^/]+/lanzar$")
TEXTO_SOLO_LECTURA = ("El Centro está en solo lectura (hito 1): mira n8n, pero no enciende, apaga ni lanza nada. "
                      "Eso llega con el hito 3.")
TEXTO_INTERRUPTORES = ("De momento el Centro enciende y apaga flujos, pero todavía no lanza procesos ni envía a la "
                       "cola: eso llega con el puente (hito 3b).")


def bloqueo_por_modo(modo: str, metodo: str, ruta: str) -> str | None:
    """El texto del rechazo, o None si el modo deja pasar esa petición."""
    if metodo == "GET" or not ruta.startswith(RUTAS_QUE_ACTUAN) or modo == "completo":
        return None
    if modo == "interruptores" and ruta.startswith(RUTAS_INTERRUPTORES):
        return None
    return TEXTO_SOLO_LECTURA if modo == "lectura" else TEXTO_INTERRUPTORES


def version_estaticos() -> str:
    """Cambia con cada archivo estático nuevo: el navegador no se queda con un app.js viejo."""
    from pathlib import Path
    carpeta = Path(__file__).parent / "static"
    return str(int(max(f.stat().st_mtime for f in carpeta.iterdir())))


def cargar_enlaces(ruta) -> dict[str, str | None]:
    """Las direcciones de fuera que enseña la pantalla. Una vacía: su botón no sale."""
    from pathlib import Path

    import yaml
    d = yaml.safe_load(Path(ruta).read_text(encoding="utf-8")) or {}
    for k, v in d.items():
        if v is not None and not str(v).startswith("https://"):
            raise ValueError(f"enlaces: {k} tiene que empezar por https://")
    return d


def crear_app(config: Config | None = None, reloj=db.ahora, tokens: dict[str, str] | None = None,
              clave_hash: str | None = None) -> Flask:
    config = config or Config()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # § A20.5: 16 KB por petición; la de lanzar, 4 MB (el CSV)
    app.config["CENTRO"] = config
    app.config["RELOJ"] = reloj
    app.config["REGISTRO"] = reg.cargar(config.procesos)  # si el registro está mal, no arranca
    app.config["TOKENS"] = cargar_tokens_emisores() if tokens is None else tokens
    app.config["CLAVE_HASH"] = os.environ.get("CENTRO_CLAVE_HASH", "") if clave_hash is None else clave_hash
    app.config["DETRAS_DE_NGINX"] = os.environ.get("CENTRO_DETRAS_DE_NGINX") == "1"
    # Solo en local: carga en la página un autenticador WebAuthn de prueba (no es una llave de verdad)
    app.config["AUTENTICADOR_PRUEBA"] = os.environ.get("CENTRO_AUTENTICADOR_PRUEBA") == "1"
    app.config["MODO_LOCAL"] = os.environ.get("CENTRO_MODO_LOCAL") == "1"  # enseña «datos de ejemplo»
    # Hito 1 (03_HOJA_DE_RUTA): el Centro mira y no toca. Se rechaza en el servidor, no solo en la pantalla.
    from .config import modo_desde_entorno
    app.config["MODO"] = modo_desde_entorno()
    app.config["SOLO_LECTURA"] = app.config["MODO"] == "lectura"
    db.iniciar(config.db)

    from . import (acceso, avisos, ciclo, dia, enviar, estados, eventos, insignias, interruptores, lanzar, llaves, mandos, marcas, programador, protocolo, revisiones,
                   rutinas,
                   salud as salud_motores)
    from .n8n_cliente import ClienteN8n
    app.config["EMISORES"] = eventos.cargar_emisores(config.emisores, app.config["REGISTRO"])
    app.config["N8N"] = ClienteN8n(config.n8n_servicio_url, config.n8n_servicio_token)
    app.config["PUENTE"] = lanzar.puente_por_defecto()
    app.config["CLAUDE_NUBE"] = lanzar.nube_por_defecto(app.config["REGISTRO"])
    app.config["PUENTE_TOKEN_SHA256"] = os.environ.get("CENTRO_TOKEN_PUENTE_SHA256", "").lower()
    app.config["COLA"] = enviar.cola_por_defecto()
    app.config["SONDAS"] = salud_motores.cargar_config(config.salud)
    app.config["PROTOCOLO"] = protocolo.cargar(config.protocolo)
    app.config["MARCAS"] = marcas.cargar(config.marcas, app.config["REGISTRO"])
    app.config["INSIGNIAS"] = insignias.cargar(app.config["MARCAS"])
    app.config["CICLO"] = ciclo.cargar(config.ciclo, app.config["REGISTRO"])
    app.config["ENLACES"] = cargar_enlaces(config.enlaces)
    app.config["RUTINAS"] = rutinas.cargar(config.rutinas, app.config["REGISTRO"])
    for m in (acceso, llaves, eventos, estados, interruptores, lanzar, salud_motores, avisos, rutinas, enviar, mandos, revisiones,
              protocolo, marcas, insignias, ciclo, programador, dia):
        app.register_blueprint(m.bp)

    @app.before_request
    def solo_lectura():
        from flask import request
        if request.method == "POST" and RUTA_LANZAR.match(request.path):
            request.max_content_length = 4 * 1024 * 1024  # § A25.4: el CSV (2 MB en base64), solo aquí
        texto = bloqueo_por_modo(app.config["MODO"], request.method, request.path)
        if texto:
            return jsonify(error="solo_lectura" if app.config["MODO"] == "lectura" else "aun_no",
                           detalle=texto), 403

    @app.after_request
    def cabeceras(r):
        # § A20.10
        r.headers["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; "
                                                "img-src 'self' data:; frame-ancestors 'none'")
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "same-origin"
        if r.mimetype == "application/json":
            r.headers["Cache-Control"] = "no-store"
        elif r.mimetype == "text/html":
            r.headers["Cache-Control"] = "no-cache"  # la página lleva la versión de los estáticos
        return r

    @app.get("/salud")
    def salud():
        """§ A20.9: 200 solo si responde la web, el latido tiene < 3 min y la base escribe. Sin detalles."""
        try:
            c = db.conectar(config.db)
            try:
                c.execute("BEGIN IMMEDIATE")
                c.execute("ROLLBACK")
                ultimo = db.ultimo_latido(c, "centro-tareas")
            finally:
                c.close()
        except Exception:
            return jsonify(ok=False), 503
        if ultimo is None or reloj() - ultimo > timedelta(seconds=config.latido_max_s):
            return jsonify(ok=False), 503
        return jsonify(ok=True), 200

    def pagina(plantilla):
        return render_template(plantilla, autenticador_prueba=app.config["AUTENTICADOR_PRUEBA"],
                               modo_local=app.config["MODO_LOCAL"], solo_lectura=app.config["SOLO_LECTURA"],
                               modo=app.config["MODO"], version=version_estaticos(),
                               enlaces=app.config["ENLACES"])

    @app.get("/")
    def inicio():
        """La interfaz v3, en la portada desde el 11/12/2026 (INTERFAZ_V3.md § 7, trozo 9)."""
        return pagina("v3.html")

    @app.get("/clasica")
    def inicio_clasica():
        """La de antes, para poder volver. Se retira cuando Nieto lo diga (trozo 11)."""
        return pagina("index.html")

    @app.get("/v3")
    def inicio_v3():
        return redirect("/")

    # Identidad (identidad/ en main): los navegadores piden estos tres en la raíz, sin sesión.
    from flask import send_from_directory
    iconos = os.path.join(app.static_folder, "iconos")

    @app.get("/favicon.ico")
    def favicon():
        return send_from_directory(iconos, "favicon.ico", mimetype="image/x-icon", max_age=86400)

    @app.get("/apple-touch-icon.png")
    def apple_touch_icon():
        return send_from_directory(iconos, "apple-touch-icon.png", max_age=86400)

    @app.get("/manifest.webmanifest")
    def manifiesto():
        return send_from_directory(iconos, "manifest.webmanifest", mimetype="application/manifest+json",
                                   max_age=3600)

    @app.get("/api/registro")
    @acceso.requiere_sesion
    def ver_registro():
        r = app.config["REGISTRO"]
        return jsonify(datos=[{"id": p.id, "proyecto": p.proyecto, "nombre": p["nombre"], "motor": p.motor,
                               "interruptor": p.interruptor, "pide_huella": p.pide_huella}
                              for p in r],
                       leido_en=db.iso(reloj()), fuente_estado="fresco")

    return app


if __name__ == "__main__":  # arranque local (en el servidor, gunicorn)
    crear_app().run(host="127.0.0.1", port=int(os.environ.get("CENTRO_PUERTO", "8020")), threaded=True)
