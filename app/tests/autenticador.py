"""Autenticador WebAuthn de software para las pruebas: genera una llave ES256 de verdad y produce las
mismas respuestas que un navegador (atestación «none»), para que el servidor las verifique sin trampas."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import struct

import cbor2
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def deb64u(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class Autenticador:
    def __init__(self, origen="http://localhost:8020", rp_id="localhost", uv=True):
        self.origen, self.rp_id, self.uv = origen, rp_id, uv
        self.clave = ec.generate_private_key(ec.SECP256R1())
        self.id = os.urandom(32)
        self.contador = 0

    def _flags(self, at=False):
        f = 0x01 | (0x04 if self.uv else 0)  # UP, UV
        return f | (0x40 if at else 0)

    def _cose(self) -> bytes:
        n = self.clave.public_key().public_numbers()
        return cbor2.dumps({1: 2, 3: -7, -1: 1, -2: n.x.to_bytes(32, "big"), -3: n.y.to_bytes(32, "big")})

    def _client_data(self, tipo, reto_b64, origen=None) -> bytes:
        return json.dumps({"type": tipo, "challenge": reto_b64, "origin": origen or self.origen,
                           "crossOrigin": False}).encode()

    def crear(self, opciones: dict, origen=None) -> dict:
        rp_hash = hashlib.sha256(self.rp_id.encode()).digest()
        datos = (rp_hash + bytes([self._flags(at=True)]) + struct.pack(">I", self.contador) + bytes(16)
                 + struct.pack(">H", len(self.id)) + self.id + self._cose())
        att = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": datos})
        cd = self._client_data("webauthn.create", opciones["challenge"], origen)
        return {"id": b64u(self.id), "rawId": b64u(self.id), "type": "public-key",
                "response": {"clientDataJSON": b64u(cd), "attestationObject": b64u(att)},
                "clientExtensionResults": {}}

    def firmar(self, opciones: dict, origen=None, rp_id=None, estropear=False) -> dict:
        self.contador += 1
        rp_hash = hashlib.sha256((rp_id or self.rp_id).encode()).digest()
        datos = rp_hash + bytes([self._flags()]) + struct.pack(">I", self.contador)
        cd = self._client_data("webauthn.get", opciones["challenge"], origen)
        firma = self.clave.sign(datos + hashlib.sha256(cd).digest(), ec.ECDSA(hashes.SHA256()))
        if estropear:
            firma = firma[:-1] + bytes([firma[-1] ^ 1])
        return {"id": b64u(self.id), "rawId": b64u(self.id), "type": "public-key",
                "response": {"clientDataJSON": b64u(cd), "authenticatorData": b64u(datos),
                             "signature": b64u(firma), "userHandle": b64u(b"nieto")},
                "clientExtensionResults": {}}
