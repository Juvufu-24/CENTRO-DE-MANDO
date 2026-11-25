"""Llaves de acceso WebAuthn (§ A2, § A19.1, § A20.6, C-ARM-ACCESO).

- **La primera llave** se registra con una sesión abierta por contraseña, desde el propio aparato.
- **Con una llave ya registrada**, registrar otra exige la huella de una que exista (un permiso
  `llave.registrar`). La otra vía de § A20.6 (código al chat del vigía y 24 h) no está: no hay vigía.
- **Entrar con la llave** abre la sesión de 30 días (`via = llave`).
- **Reconfirmar con la llave**: la verificación lleva dentro la acción y sus parámetros, y el permiso sale
  atado a ellos (§ A19.1). Decisión de Nieto (25/11/2026): la huella se queda en el Android; el ordenador
  reconfirma con la contraseña (`acceso.reconfirmar_con_contrasena`). Qué usa cada aparato lo dice su
  sesión: con llave registrada en ella, la huella; sin llave, la contraseña.
- **Revocar** una llave pide la huella. Una llave revocada no entra ni reconfirma.
- Cada llave nueva avisa (aviso «Acceso», que no se puede silenciar).
El servidor solo guarda la parte pública de la llave. El RP ID es el dominio del Centro (Q-A1); en
local, `localhost` (una IP no vale como RP ID: hay que abrir http://localhost:8020).
"""
from __future__ import annotations

import json
import os
import secrets
from datetime import timedelta

from flask import Blueprint, current_app, g, jsonify, make_response, request
from webauthn import (generate_authentication_options, generate_registration_options, options_to_json,
                      verify_authentication_response, verify_registration_response)
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url
from webauthn.helpers.exceptions import InvalidAuthenticationResponse, InvalidRegistrationResponse
from webauthn.helpers.structs import (AuthenticatorSelectionCriteria, PublicKeyCredentialDescriptor,
                                      ResidentKeyRequirement, UserVerificationRequirement)

from . import acceso, db

bp = Blueprint("llaves", __name__)
RETO_DURA = timedelta(minutes=3)
MAX_NOMBRE = 60

ESQUEMA = """
CREATE TABLE IF NOT EXISTS llaves (
    id TEXT PRIMARY KEY, usuario TEXT NOT NULL, clave_publica BLOB NOT NULL, contador INTEGER NOT NULL,
    nombre TEXT NOT NULL, creada TEXT NOT NULL, ultima_vez TEXT, revocada INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS retos_webauthn (
    id TEXT PRIMARY KEY, usuario TEXT, tipo TEXT NOT NULL, reto BLOB NOT NULL, accion TEXT,
    parametros TEXT, caduca TEXT NOT NULL, usado INTEGER NOT NULL DEFAULT 0
);
"""


def rp_id() -> str:
    return current_app.config.get("RP_ID") or os.environ.get("CENTRO_RP_ID", "localhost")


def origenes() -> list[str]:
    o = current_app.config.get("ORIGENES") or os.environ.get("CENTRO_ORIGEN", "http://localhost:8020")
    return o if isinstance(o, list) else [x.strip() for x in o.split(",") if x.strip()]


def _ahora():
    return current_app.config["RELOJ"]()


def _con():
    return db.conectar(current_app.config["CENTRO"].db)


def activas(c, usuario: str | None = None):
    q, a = "SELECT * FROM llaves WHERE revocada = 0", ()
    if usuario:
        q, a = q + " AND usuario = ?", (usuario,)
    return c.execute(q, a).fetchall()


def _guardar_reto(c, tipo, reto, usuario=None, accion=None, parametros=None) -> str:
    rid = secrets.token_urlsafe(16)
    c.execute("INSERT INTO retos_webauthn (id, usuario, tipo, reto, accion, parametros, caduca) VALUES (?,?,?,?,?,?,?)",
              (rid, usuario, tipo, reto, accion, None if parametros is None else acceso._canon(parametros),
               db.iso(_ahora() + RETO_DURA)))
    return rid


def _gastar_reto(c, rid, tipo):
    """Un reto vale una vez y 3 minutos."""
    f = c.execute("SELECT * FROM retos_webauthn WHERE id = ? AND tipo = ? AND usado = 0 AND caduca > ?",
                  (rid or "", tipo, db.iso(_ahora()))).fetchone()
    if f is None:
        return None
    c.execute("UPDATE retos_webauthn SET usado = 1 WHERE id = ?", (rid,))
    return f


def _opciones(o) -> dict:
    return json.loads(options_to_json(o))


# --- registro ---

@bp.post("/api/acceso/llaves/registro/opciones")
@acceso.requiere_sesion
def registro_opciones():
    c = _con()
    try:
        existentes = activas(c, g.usuario)
        if existentes:
            # § A20.6: con una llave registrada, la nueva pide la huella de una que exista
            if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, "llave.registrar", {}, _ahora()):
                return jsonify(error="hace falta la huella de una llave registrada", accion="llave.registrar",
                               parametros={}), 403
        elif acceso.via_de_la_sesion() != "contrasena":
            return jsonify(error="la primera llave se registra entrando con la contraseña"), 403
        o = generate_registration_options(
            rp_id=rp_id(), rp_name="Centro de mando", user_name=g.usuario,
            user_id=g.usuario.encode(), user_display_name=g.usuario.capitalize(),
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.PREFERRED, user_verification=UserVerificationRequirement.REQUIRED),
            exclude_credentials=[PublicKeyCredentialDescriptor(id=base64url_to_bytes(f["id"])) for f in existentes])
        rid = _guardar_reto(c, "registro", o.challenge, usuario=g.usuario)
    finally:
        c.close()
    return jsonify(reto_id=rid, opciones=_opciones(o))


@bp.post("/api/acceso/llaves/registro/verificar")
@acceso.requiere_sesion
def registro_verificar():
    cuerpo = request.get_json(silent=True) or {}
    nombre = str(cuerpo.get("nombre") or "Este aparato")[:MAX_NOMBRE]
    c = _con()
    try:
        reto = _gastar_reto(c, cuerpo.get("reto_id"), "registro")
        if reto is None or reto["usuario"] != g.usuario:
            return jsonify(error="reto caducado o desconocido"), 400
        try:
            v = verify_registration_response(credential=cuerpo.get("credencial"), expected_challenge=reto["reto"],
                                             expected_rp_id=rp_id(), expected_origin=origenes(),
                                             require_user_verification=True)
        except (InvalidRegistrationResponse, ValueError, TypeError, KeyError) as ex:
            return jsonify(error="la llave no es válida", detalle=str(ex)[:200]), 400
        lid = bytes_to_base64url(v.credential_id)
        ahora = _ahora()
        c.execute("INSERT INTO llaves (id, usuario, clave_publica, contador, nombre, creada) VALUES (?,?,?,?,?,?)",
                  (lid, g.usuario, v.credential_public_key, v.sign_count, nombre, db.iso(ahora)))
        # Desde ahora este aparato confirma con la huella, también en esta sesión
        c.execute("UPDATE sesiones SET llave_id = ? WHERE hash = ?", (lid, acceso.hash_sesion()))
        from .avisos import crear
        crear(c, tipo="Acceso", regla="acceso", titulo=f"Llave nueva registrada: {nombre}", ahora=ahora, grave=True,
              detalle="Si no has sido tú, revócala en Preferencias y cambia la contraseña.")
        from .interruptores import anotar
        anotar(c, g.usuario, "llave.registrada", {"nombre": nombre}, {"ok": True}, ahora)
    finally:
        c.close()
    return jsonify(ok=True, id=lid, nombre=nombre)


# --- entrar ---

@bp.post("/api/acceso/llave/opciones")
def entrar_opciones():
    c = _con()
    try:
        ll = activas(c)
        if not ll:
            return jsonify(error="no hay ninguna llave registrada: entra con la contraseña"), 404
        o = generate_authentication_options(
            rp_id=rp_id(), user_verification=UserVerificationRequirement.REQUIRED,
            allow_credentials=[PublicKeyCredentialDescriptor(id=base64url_to_bytes(f["id"])) for f in ll])
        rid = _guardar_reto(c, "entrada", o.challenge)
    finally:
        c.close()
    return jsonify(reto_id=rid, opciones=_opciones(o))


def _verificar_firma(c, credencial, reto):
    """Devuelve la fila de la llave si la firma es buena; None si no."""
    if not isinstance(credencial, dict) or not isinstance(credencial.get("id"), str):
        return None
    ll = c.execute("SELECT * FROM llaves WHERE id = ? AND revocada = 0", (credencial["id"],)).fetchone()
    if ll is None:
        return None
    try:
        v = verify_authentication_response(credential=credencial, expected_challenge=reto["reto"],
                                           expected_rp_id=rp_id(), expected_origin=origenes(),
                                           credential_public_key=ll["clave_publica"],
                                           credential_current_sign_count=ll["contador"],
                                           require_user_verification=True)
    except (InvalidAuthenticationResponse, ValueError, TypeError, KeyError):
        return None
    c.execute("UPDATE llaves SET contador = ?, ultima_vez = ? WHERE id = ?",
              (v.new_sign_count, db.iso(_ahora()), ll["id"]))
    return ll


@bp.post("/api/acceso/llave/verificar")
def entrar_verificar():
    cuerpo = request.get_json(silent=True) or {}
    c = _con()
    try:
        reto = _gastar_reto(c, cuerpo.get("reto_id"), "entrada")
        if reto is None:
            return jsonify(error="reto caducado o desconocido"), 400
        ll = _verificar_firma(c, cuerpo.get("credencial"), reto)
        if ll is None:
            return jsonify(error="la llave no es válida o está revocada"), 401
        token = acceso.abrir_sesion(c, ll["usuario"], "llave", _ahora(), llave_id=ll["id"])
    finally:
        c.close()
    r = make_response(jsonify(ok=True))
    acceso.poner_cookie(r, token)
    return r


# --- reconfirmar ---

@bp.post("/api/acceso/reconfirmar/opciones")
@acceso.requiere_sesion
def reconfirmar_opciones():
    cuerpo = request.get_json(silent=True) or {}
    accion, parametros = cuerpo.get("accion"), cuerpo.get("parametros") or {}
    if not isinstance(accion, str) or not accion or len(accion) > 80 or not isinstance(parametros, dict):
        return jsonify(error="falta la acción"), 400
    c = _con()
    try:
        ll = activas(c, g.usuario)
        if not ll:
            return jsonify(error="no hay ninguna llave: registra una en Preferencias"), 409
        o = generate_authentication_options(
            rp_id=rp_id(), user_verification=UserVerificationRequirement.REQUIRED,
            allow_credentials=[PublicKeyCredentialDescriptor(id=base64url_to_bytes(f["id"])) for f in ll])
        rid = _guardar_reto(c, "reauth", o.challenge, usuario=g.usuario, accion=accion, parametros=parametros)
    finally:
        c.close()
    return jsonify(reto_id=rid, opciones=_opciones(o))


@bp.post("/api/acceso/reconfirmar/verificar")
@acceso.requiere_sesion
def reconfirmar_verificar():
    cuerpo = request.get_json(silent=True) or {}
    c = _con()
    try:
        reto = _gastar_reto(c, cuerpo.get("reto_id"), "reauth")
        if reto is None or reto["usuario"] != g.usuario:
            return jsonify(error="reto caducado o desconocido"), 400
        ll = _verificar_firma(c, cuerpo.get("credencial"), reto)
        if ll is None or ll["usuario"] != g.usuario:
            return jsonify(error="la llave no es válida o está revocada"), 401
        permiso = acceso.emitir_permiso(c, g.usuario, reto["accion"], json.loads(reto["parametros"]), _ahora())
    finally:
        c.close()
    return jsonify(ok=True, permiso=permiso, accion=reto["accion"])


# --- aparatos ---

@bp.get("/api/acceso/llaves")
@acceso.requiere_sesion
def listar():
    c = _con()
    try:
        filas = [{"id": f["id"], "nombre": f["nombre"], "creada": f["creada"], "ultima_vez": f["ultima_vez"]}
                 for f in activas(c, g.usuario)]
    finally:
        c.close()
    return jsonify(datos={"llaves": filas, "sesion_via": acceso.via_de_la_sesion(), "confirma_con": acceso.confirma_con()})


@bp.post("/api/acceso/llaves/<lid>/revocar")
@acceso.requiere_sesion
def revocar(lid):
    c = _con()
    try:
        if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, "llave.revocar", {"id": lid}, _ahora()):
            return jsonify(error="hace falta la huella", accion="llave.revocar", parametros={"id": lid}), 403
        cur = c.execute("UPDATE llaves SET revocada = 1 WHERE id = ? AND usuario = ? AND revocada = 0", (lid, g.usuario))
        if not cur.rowcount:
            return jsonify(error="llave desconocida"), 404
        c.execute("UPDATE sesiones SET revocada = 1 WHERE llave_id = ?", (lid,))  # sus sesiones se cierran
        from .interruptores import anotar
        anotar(c, g.usuario, "llave.revocada", {"id": lid}, {"ok": True}, _ahora())
    finally:
        c.close()
    return jsonify(ok=True)
