// Autenticador WebAuthn DE PRUEBA (solo con `arrancar_local.py --autenticador-prueba`).
// Sustituye a Windows Hello cuando el navegador no lo ofrece: crea una llave ES256 de verdad con
// WebCrypto, la guarda en el localStorage de esta página y responde como un autenticador (atestación
// «none», con verificación de usuario). El servidor la verifica igual que una llave real.
// No protege nada: cualquiera con este navegador «pone la huella». Nunca se sirve en el servidor.
"use strict";
(function () {
  const CLAVE = "cm-autenticador-prueba";
  const enc = new TextEncoder();
  const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const deb64u = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0));
  const une = (...partes) => {
    const total = partes.reduce((n, p) => n + p.length, 0);
    const out = new Uint8Array(total);
    let i = 0;
    for (const p of partes) { out.set(p, i); i += p.length; }
    return out;
  };
  const u32 = (n) => new Uint8Array([(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255]);
  const sha256 = async (b) => new Uint8Array(await crypto.subtle.digest("SHA-256", b));

  // CBOR mínimo: enteros, textos, bytes y mapas
  function cabecera(mayor, n) {
    if (n < 24) return new Uint8Array([(mayor << 5) | n]);
    if (n < 256) return new Uint8Array([(mayor << 5) | 24, n]);
    if (n < 65536) return new Uint8Array([(mayor << 5) | 25, n >> 8, n & 255]);
    return une(new Uint8Array([(mayor << 5) | 26]), u32(n));
  }
  function cbor(v) {
    if (typeof v === "number") return v >= 0 ? cabecera(0, v) : cabecera(1, -1 - v);
    if (typeof v === "string") { const b = enc.encode(v); return une(cabecera(3, b.length), b); }
    if (v instanceof Uint8Array) return une(cabecera(2, v.length), v);
    const pares = v instanceof Map ? [...v.entries()] : Object.entries(v);
    return une(cabecera(5, pares.length), ...pares.flatMap(([k, x]) => [cbor(k), cbor(x)]));
  }
  // Firma de WebCrypto (r||s) a DER, que es lo que espera WebAuthn
  function der(raw) {
    const ent = (b) => {
      let i = 0;
      while (i < b.length - 1 && b[i] === 0) i++;
      b = b.slice(i);
      if (b[0] & 0x80) b = une(new Uint8Array([0]), b);
      return une(new Uint8Array([0x02, b.length]), b);
    };
    const r = ent(raw.slice(0, 32)), s = ent(raw.slice(32));
    return une(new Uint8Array([0x30, r.length + s.length]), r, s);
  }
  const lee = () => { try { return JSON.parse(localStorage.getItem(CLAVE)) || []; } catch (e) { return []; } };
  const guarda = (l) => localStorage.setItem(CLAVE, JSON.stringify(l));

  async function crear(opciones) {
    const pk = opciones.publicKey;
    const rpId = (pk.rp && pk.rp.id) || location.hostname;
    const par = await crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
    const pub = await crypto.subtle.exportKey("jwk", par.publicKey);
    const priv = await crypto.subtle.exportKey("jwk", par.privateKey);
    const id = crypto.getRandomValues(new Uint8Array(32));
    const cose = cbor(new Map([[1, 2], [3, -7], [-1, 1], [-2, deb64u(pub.x)], [-3, deb64u(pub.y)]]));
    const datos = une(await sha256(enc.encode(rpId)), new Uint8Array([0x45]), u32(0), new Uint8Array(16),
      new Uint8Array([0, id.length]), id, cose);
    const att = cbor({ fmt: "none", attStmt: {}, authData: datos });
    const cd = enc.encode(JSON.stringify({ type: "webauthn.create", challenge: b64u(pk.challenge), origin: location.origin, crossOrigin: false }));
    const l = lee();
    l.push({ id: b64u(id), priv, contador: 0, rpId });
    guarda(l);
    return {
      id: b64u(id), rawId: id.buffer, type: "public-key", authenticatorAttachment: "platform",
      response: { clientDataJSON: cd.buffer, attestationObject: att.buffer, getTransports: () => ["internal"] },
      getClientExtensionResults: () => ({}),
    };
  }

  async function firmar(opciones) {
    const pk = opciones.publicKey;
    const permitidas = (pk.allowCredentials || []).map((c) => b64u(c.id));
    const l = lee();
    const llave = l.find((x) => !permitidas.length || permitidas.includes(x.id));
    if (!llave) throw new DOMException("No hay ninguna llave de prueba registrada en este navegador", "NotAllowedError");
    llave.contador += 1;
    guarda(l);
    const priv = await crypto.subtle.importKey("jwk", llave.priv, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
    const datos = une(await sha256(enc.encode(pk.rpId || llave.rpId)), new Uint8Array([0x05]), u32(llave.contador));
    const cd = enc.encode(JSON.stringify({ type: "webauthn.get", challenge: b64u(pk.challenge), origin: location.origin, crossOrigin: false }));
    const raw = new Uint8Array(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, priv, une(datos, await sha256(cd))));
    return {
      id: llave.id, rawId: deb64u(llave.id).buffer, type: "public-key", authenticatorAttachment: "platform",
      response: { clientDataJSON: cd.buffer, authenticatorData: datos.buffer, signature: der(raw).buffer, userHandle: enc.encode("nieto").buffer },
      getClientExtensionResults: () => ({}),
    };
  }

  const falso = { create: crear, get: firmar };
  try {
    navigator.credentials.create = crear;
    navigator.credentials.get = firmar;
  } catch (e) {
    Object.defineProperty(navigator, "credentials", { value: falso, configurable: true });
  }
  window.CENTRO_AUTENTICADOR_PRUEBA = { borrar: () => localStorage.removeItem(CLAVE), cuantas: () => lee().length };
})();
