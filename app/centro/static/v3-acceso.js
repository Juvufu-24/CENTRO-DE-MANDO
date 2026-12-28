// Centro de mando · interfaz v3: entrar, confirmar y las llaves. El protocolo WebAuthn viene de la
// interfaz anterior, probado con la llave real del Android: se usa tal cual.
"use strict";

/* ───────── WebAuthn ───────── */
const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const deb64u = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0)).buffer;
function opcionesCrear(o) {
  return { publicKey: Object.assign({}, o, {
    challenge: deb64u(o.challenge), user: Object.assign({}, o.user, { id: deb64u(o.user.id) }),
    excludeCredentials: (o.excludeCredentials || []).map((c) => Object.assign({}, c, { id: deb64u(c.id) })),
  }) };
}
function opcionesFirmar(o) {
  return { publicKey: Object.assign({}, o, {
    challenge: deb64u(o.challenge),
    allowCredentials: (o.allowCredentials || []).map((c) => Object.assign({}, c, { id: deb64u(c.id) })),
  }) };
}
function aJSON(cred) {
  const r = cred.response, out = { id: cred.id, rawId: b64u(cred.rawId), type: cred.type, response: { clientDataJSON: b64u(r.clientDataJSON) }, clientExtensionResults: {} };
  if (r.attestationObject) {
    out.response.attestationObject = b64u(r.attestationObject);
    if (r.getTransports) out.response.transports = r.getTransports();
  } else {
    out.response.authenticatorData = b64u(r.authenticatorData);
    out.response.signature = b64u(r.signature);
    if (r.userHandle) out.response.userHandle = b64u(r.userHandle);
  }
  if (cred.authenticatorAttachment) out.authenticatorAttachment = cred.authenticatorAttachment;
  return out;
}
const sinWebAuthn = () => !window.PublicKeyCredential && !PRUEBA;
function errorLlave(e) {
  if (e && e.name === "NotAllowedError") return "Cancelada, o el sensor no ha contestado.";
  if (e && e.name === "SecurityError") return "Esta dirección no vale para la huella: entra por la de siempre.";
  if (e && e.name === "InvalidStateError") return "Este aparato ya tiene su llave registrada.";
  return "El sensor no ha respondido: " + ((e && e.message) || e);
}
async function registrarLlave(nombre, permiso) {
  const r = await api("POST", "/api/acceso/llaves/registro/opciones", {}, conPermiso(permiso));
  if (r.status === 403 && r.json.accion === "llave.registrar") return { necesitaHuella: true };
  if (r.status !== 200) return { error: motivoDe(r, "No se pudo empezar el registro") };
  let cred;
  try { cred = await navigator.credentials.create(opcionesCrear(r.json.opciones)); } catch (e) { return { error: errorLlave(e) }; }
  const v = await api("POST", "/api/acceso/llaves/registro/verificar", { reto_id: r.json.reto_id, credencial: aJSON(cred), nombre });
  return v.status === 200 ? { ok: true } : { error: motivoDe(v, "La llave no es válida") };
}

// La huella, solo en el Android (Nieto, 25/11/2026). Con qué confirma este aparato lo dice el servidor
// (S.confirmaCon); el tipo de aparato solo decide si se OFRECE registrar una llave.
const ES_MOVIL = /Android|iPhone|iPad/i.test(navigator.userAgent) || (window.matchMedia && matchMedia("(pointer: coarse)").matches);
const OFRECE_LLAVE = ES_MOVIL || PRUEBA;
async function cargaAcceso() {
  const l = await api("GET", "/api/acceso/llaves");
  if (l.status === 200) { S.confirmaCon = l.json.datos.confirma_con; S.llaves = l.json.datos; }
  return l;
}

/* ───────── Confirmar (§ 3.1): qué hace, su riesgo, sus efectos, y la huella o la contraseña ───────── */
// Devuelve el permiso de un solo uso para esa acción con esos datos, o null si se cancela.
function pideConfirmar(titulo, accion, parametros, extra) {
  return new Promise((res) => {
    let hecho = false;
    const fin = (v) => { if (!hecho) { hecho = true; res(v); } };
    const clave = S.confirmaCon !== "llave";
    const msg = h("p", { class: "mal", role: "alert" });
    const ok = h("button", { class: "btn gr", type: clave ? "submit" : "button", autofocus: !clave }, clave ? null : ico("dedo"), clave ? "Confirmar" : "Confirmar con la huella");
    const pw = clave ? h("input", { class: "bus", id: "clave", type: "password", autocomplete: "current-password", autofocus: true, required: true }) : null;
    const ocupa = (si, t) => { ok.disabled = si; if (si) ok.setAttribute("aria-busy", "true"); else ok.removeAttribute("aria-busy"); vacia(ok, si || clave ? null : ico("dedo"), t); };
    const enviado = (permiso) => { ocupa(true, "Enviando…"); alCerrar = null; fin(permiso); };
    async function conClave(ev) {
      ev.preventDefault();
      msg.textContent = "";
      ocupa(true, "Comprobando…");
      const v = await api("POST", "/api/acceso/reconfirmar/contrasena", { accion, parametros, contrasena: pw.value });
      pw.value = "";
      if (v.status === 200) { pw.disabled = true; enviado(v.json.permiso); return; }
      if (v.json.sesion_cerrada) { fin(null); muestraAcceso("Tres contraseñas mal seguidas: la sesión se ha cerrado."); return; }
      ocupa(false, "Confirmar");
      msg.textContent = motivoDe(v, "No se pudo confirmar") + (v.json.quedan ? " " + (v.json.quedan === 1 ? "Queda un intento" : "Quedan " + v.json.quedan + " intentos") + " antes de cerrar la sesión." : "");
      pw.focus();
    }
    async function conDedo() {
      msg.textContent = "";
      if (sinWebAuthn()) { msg.textContent = "Este navegador no deja usar la huella."; return; }
      ocupa(true, "Pon el dedo en el sensor");
      const falla = (t) => { ocupa(false, "Confirmar con la huella"); msg.textContent = t; };
      const o = await api("POST", "/api/acceso/reconfirmar/opciones", { accion, parametros });
      if (o.status !== 200) return falla(motivoDe(o, "No se pudo pedir la huella"));
      let cred;
      try { cred = await navigator.credentials.get(opcionesFirmar(o.json.opciones)); } catch (e) { return falla(errorLlave(e)); }
      const v = await api("POST", "/api/acceso/reconfirmar/verificar", { reto_id: o.json.reto_id, credencial: aJSON(cred) });
      if (v.status !== 200) return falla(motivoDe(v, "La huella no es válida"));
      enviado(v.json.permiso);
    }
    const cancelar = h("button", { type: "button", class: "btn sec gr", text: "Cancelar", onclick: () => cierra() });
    if (!clave) ok.addEventListener("click", conDedo);
    abre(titulo, lineaDe(extra.proyecto), [
      extra.riesgo ? h("div", { class: "avi" }, h("b", { text: "Ojo. " }), extra.riesgo) : null,
      (extra.lista || []).length ? h("ul", { class: "lis" }, extra.lista.filter(Boolean).map((t) => h("li", { text: t }))) : null,
      clave ? h("form", { class: "col", onsubmit: conClave }, h("label", { for: "clave" }, "Vuelve a escribir tu contraseña"), pw, msg, h("div", { class: "fila" }, ok, cancelar))
        : h("div", { class: "col" }, msg, h("div", { class: "fila" }, ok, cancelar), PRUEBA ? nota("Autenticador de prueba: no es una huella de verdad.") : null),
      nota("Vale solo para esto y durante cinco minutos." + (clave ? " Con tres contraseñas mal seguidas se cierra la sesión." : "")),
    ], () => fin(null));
  });
}
// Llama; si el servidor pide confirmar (403 con acción), lo pide y repite con el permiso. Null: se canceló.
async function conHuella(llamada, titulo, extra) {
  if (!S.confirmaCon) await cargaAcceso();
  let r = await llamada(null);
  if (r.status === 403 && r.json.accion) {
    const permiso = await pideConfirmar(titulo, r.json.accion, r.json.parametros, extra || {});
    if (!permiso) return null;
    r = await llamada(permiso);
    cierra();
  }
  return r;
}

/* ───────── Entrada (§ 4.1) ───────── */
let animado = null;
function simbolo() {
  const s = leeSvg('viewBox="0 0 48 48" aria-hidden="true"', EMBLEMAS.match(/<symbol id="marca"[^>]*>([\s\S]*?)<\/symbol>/)[1]);
  s.setAttribute("class", "gran");
  const mando = s.querySelector("g");
  mando.removeAttribute("transform");  // lo gira el estilo, al entrar
  mando.setAttribute("class", "kn");
  return s;
}
function muestraAcceso(motivo) {
  const caja = $("llave");
  if (!caja.hidden && !motivo) return;
  if ($("hoja").open) cierra();
  $("app").hidden = true;
  const msg = h("p", { class: "fallo", role: "alert", hidden: !motivo, text: motivo || "" });
  const di = (t) => { msg.textContent = t; msg.hidden = !t; };
  const pw = h("input", { id: "entraClave", type: "password", autocomplete: "current-password", required: true });
  const entrar = h("button", { class: "btn blanco gr", type: "submit", text: "Entrar" });
  const form = h("form", { class: "col entra", hidden: OFRECE_LLAVE, onsubmit: async (e) => {
    e.preventDefault();
    di("");
    entrar.disabled = true;
    const r = await api("POST", "/api/acceso/contrasena", { contrasena: pw.value });
    entrar.disabled = false;
    pw.value = "";
    if (r.status === 200) return entra(true);
    di(motivoDe(r, "No se pudo entrar"));
    pw.focus();
  } }, h("label", { for: "entraClave", text: "Contraseña" }), pw, entrar);
  const conClave = () => { form.hidden = false; otra.hidden = true; pw.focus(); };
  const dedo = h("button", { class: "btn blanco gr", type: "button", onclick: async () => {
    di("");
    if (sinWebAuthn()) { conClave(); return di("Este navegador no deja usar la huella: entra con la contraseña."); }
    const o = await api("POST", "/api/acceso/llave/opciones");
    if (o.status === 404) { conClave(); return di("Este móvil aún no tiene llave: entra con la contraseña y la registras."); }
    if (o.status !== 200) return di(motivoDe(o, "No se pudo pedir la huella"));
    let cred;
    try { cred = await navigator.credentials.get(opcionesFirmar(o.json.opciones)); } catch (e) { return di(errorLlave(e)); }
    const v = await api("POST", "/api/acceso/llave/verificar", { reto_id: o.json.reto_id, credencial: aJSON(cred) });
    if (v.status === 200) return entra(false);
    di(motivoDe(v, "La huella no es válida"));
  } }, ico("dedo"), "Entrar con la huella");
  const otra = h("button", { class: "enl", type: "button", text: "Usar la contraseña", onclick: conClave });
  const gran = simbolo();
  vacia(caja, gran, h("h1", { text: "Centro de mando" }), OFRECE_LLAVE ? dedo : null, msg, form, OFRECE_LLAVE ? otra : null,
    h("p", { text: "La sesión dura 30 días en este aparato." + (PRUEBA ? " Autenticador de prueba activo." : "") }));
  caja.hidden = false;
  animado = gran;
  (OFRECE_LLAVE ? dedo : pw).focus();
}
async function entra(conClave) {
  // El mando gira mientras se piden los datos: la animación no retrasa nada
  if (animado) animado.classList.add("si");
  const minimo = new Promise((ok) => setTimeout(ok, matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 900));
  S.corte = "cargando";
  await Promise.all([cargaAcceso(), refrescar(true), minimo]);
  $("llave").hidden = true;
  $("app").hidden = false;
  pinta();
  if (conClave && OFRECE_LLAVE && S.confirmaCon !== "llave" && !(S.llaves && S.llaves.llaves.length)) registraLlave(true);
}

/* ───────── Registrar y revocar llaves ───────── */
function registraLlave(primera) {
  const nombre = h("input", { class: "bus", id: "nomLlave", type: "text", maxlength: 60, value: /Android/i.test(navigator.userAgent) ? "Android" : "Móvil de prueba" });
  const msg = h("p", { class: "mal", role: "alert" });
  const b = h("button", { class: "btn gr", type: "button", autofocus: true, onclick: async () => {
    b.disabled = true;
    msg.textContent = "";
    let r = await registrarLlave(nombre.value);
    if (r.necesitaHuella) {
      if (S.confirmaCon !== "llave") { b.disabled = false; msg.textContent = "Ya hay una llave registrada, y la nueva se confirma con ella. Hazlo desde el aparato que la tiene, o revócala antes."; return; }
      const permiso = await pideConfirmar("Registrar otra llave", "llave.registrar", {}, { lista: ["Se confirma con la huella de una llave que ya tengas."] });
      if (!permiso) return;
      r = await registrarLlave(nombre.value, permiso);
      cierra();
      avisa(r.ok ? "Llave registrada: " + nombre.value + "." : r.error, !r.ok);
      if (r.ok) await cargaAcceso();
      return;
    }
    if (r.ok) { cierra(); await cargaAcceso(); avisa("Listo: aquí entras y confirmas con la huella."); return; }
    b.disabled = false;
    msg.textContent = r.error;
  } }, ico("dedo"), "Registrar la huella");
  abre("Registrar la huella de este móvil", null, [
    h("p", { text: "Con ella entras y confirmas lo que cambia algo. La huella no sale del móvil: el Centro solo guarda la parte pública." }),
    h("div", { class: "col" }, h("label", { for: "nomLlave", text: "Nombre del aparato" }), nombre, msg, h("div", { class: "fila" }, b, h("button", { class: "btn sec gr", type: "button", text: primera ? "Ahora no" : "Cancelar", onclick: () => cierra() }))),
    nota(PRUEBA ? "Autenticador de prueba: la llave vive en este navegador." : "Si no, confirmarás volviendo a escribir la contraseña.")]);
}
async function revoca(x) {
  const r = await conHuella((p) => api("POST", "/api/acceso/llaves/" + encodeURIComponent(x.id) + "/revocar", {}, conPermiso(p)), "Revocar la llave «" + x.nombre + "»",
    { lista: ["Ese aparato dejará de entrar y de confirmar con la huella.", "Si es la última llave, solo quedará la contraseña."] });
  if (!r) return ajustes();
  avisa(r.status === 200 ? "Revocada: " + x.nombre + "." : motivoDe(r, "No se pudo revocar"), r.status !== 200);
  await cargaAcceso();
}
async function sal() {
  await api("POST", "/api/acceso/salir");
  S.confirmaCon = null;
  muestraAcceso("");
}
