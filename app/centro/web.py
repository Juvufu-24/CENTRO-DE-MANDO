"""centro-web: la app Flask (§ A1). En el servidor: gunicorn -w 1 --threads 16 'centro.web:crear_app()'."""
from __future__ import annotations

from datetime import timedelta

from flask import Flask, jsonify

from . import db, registro as reg
from .config import Config, cargar_tokens_emisores


def crear_app(config: Config | None = None, reloj=db.ahora, tokens: dict[str, str] | None = None) -> Flask:
    config = config or Config()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # § A20.5: 16 KB por evento (la ruta del CSV tendrá el suyo)
    app.config["CENTRO"] = config
    app.config["RELOJ"] = reloj
    app.config["REGISTRO"] = reg.cargar(config.procesos)  # si el registro está mal, no arranca
    app.config["TOKENS"] = cargar_tokens_emisores() if tokens is None else tokens
    db.iniciar(config.db)

    from .eventos import bp as eventos_bp, cargar_emisores
    app.config["EMISORES"] = cargar_emisores(config.emisores, app.config["REGISTRO"])
    app.register_blueprint(eventos_bp)
    from .estados import bp as procesos_bp
    app.register_blueprint(procesos_bp)

    @app.after_request
    def cabeceras(r):
        # § A20.10
        r.headers["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; "
                                                "img-src 'self' data:; frame-ancestors 'none'")
        r.headers["X-Content-Type-Options"] = "nosniff"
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

    @app.get("/api/registro")
    def ver_registro():
        # Pendiente: sesión (§ A2). Solo datos de configuración, sin secretos.
        r = app.config["REGISTRO"]
        return jsonify(datos=[{"id": p.id, "proyecto": p.proyecto, "nombre": p["nombre"], "motor": p.motor,
                               "interruptor": p.interruptor, "pide_huella": p.pide_huella}
                              for p in r],
                       leido_en=db.iso(reloj()), fuente_estado="fresco")

    return app


if __name__ == "__main__":  # arranque local (en el servidor, gunicorn)
    import os
    crear_app().run(host="127.0.0.1", port=int(os.environ.get("CENTRO_PUERTO", "8020")))
