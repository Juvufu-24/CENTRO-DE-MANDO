// Centro de mando · interfaz v2 (INTERFAZ_V2.md y su maqueta), conectada a la API de la app.
// Todo texto que llega del servidor se pinta como texto (textContent), nunca como HTML (§ A20.10).
"use strict";

/* ───────── Utilidades ───────── */
const $ = (id) => document.getElementById(id);
const LOCAL = document.body.dataset.local === "1";
const PRUEBA = document.body.dataset.prueba === "1";
const SOLO = document.body.dataset.solo === "1";  // hito 1: solo lectura (el servidor lo hace cumplir)
const TXT_SOLO = "Solo lectura (hito 1): el Centro mira n8n, pero no enciende, apaga ni lanza nada.";
const RUTAS_QUE_ACTUAN = ["/api/flujos/", "/api/todos/", "/api/procesos/", "/api/rutinas/", "/api/enviar", "/api/horarios/"];
// Hito 3a (§ A25.7): enciende y apaga, pero todavía no lanza ni envía (el servidor lo hace cumplir).
const SOLO_INTERRUPTORES = document.body.dataset.modo === "interruptores";
const TXT_INTERRUPTORES = "De momento el Centro enciende y apaga flujos, pero todavía no lanza procesos ni envía a la cola: eso llega con el puente.";
const RUTAS_INTERRUPTORES = ["/api/flujos/", "/api/todos/"];

function h(tag, props, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "text") e.textContent = String(v);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "hidden" || k === "disabled" || k === "checked" || k === "autofocus") e[k] = true;
    else e.setAttribute(k, v === true ? "" : String(v));
  }
  agrega(e, hijos);
  return e;
}
function agrega(e, hijos) {
  for (const x of hijos.flat(Infinity)) {
    if (x === null || x === undefined || x === false) continue;
    e.append(x instanceof Node ? x : document.createTextNode(String(x)));
  }
  return e;
}
const vacia = (e, ...hijos) => { e.replaceChildren(); return agrega(e, hijos); };

const SVG = {
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  play: '<path d="M8 5v14l11-7z" fill="currentColor" stroke="none"/>',
  dedo: '<path d="M7 11a5 5 0 0 1 10 0v2"/><path d="M12 11v4a6 6 0 0 1-1.5 4"/><path d="M9.5 11.5v2.5a8 8 0 0 1-1 4"/><path d="M14.5 13.5a10 10 0 0 1-1 5.5"/><path d="M4.5 9a8 8 0 0 1 15 0"/><path d="M17 15.5c0 1.2-.2 2.3-.6 3.4"/>',
  procesos: '<path d="M4 6h16M4 12h16M4 18h10"/>',
  mandos: '<rect x="3" y="8" width="18" height="8" rx="2"/><circle cx="16" cy="12" r="2"/>',
  avisos: '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  enviar: '<path d="M4 12l16-8-6 16-2-7z"/>',
  mas: '<circle cx="5" cy="12" r="2" fill="currentColor"/><circle cx="12" cy="12" r="2" fill="currentColor"/><circle cx="19" cy="12" r="2" fill="currentColor"/>',
  prefs: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
};
const parser = new DOMParser();
function ico(nombre) {
  const doc = parser.parseFromString('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">' + SVG[nombre] + "</svg>", "image/svg+xml");
  const s = document.importNode(doc.documentElement, true);
  s.setAttribute("class", "ico");
  return s;
}

const fmtH = (iso) => iso ? new Date(iso).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Madrid" }) : "—";
const fmtDia = (iso) => {
  const d = new Date(iso), hoy = new Date();
  const k = (x) => x.toLocaleDateString("es-ES", { timeZone: "Europe/Madrid" });
  if (k(d) === k(hoy)) return "Hoy";
  if (k(d) === k(new Date(hoy - 864e5))) return "Ayer";
  return d.toLocaleDateString("es-ES", { weekday: "long", day: "2-digit", month: "2-digit", timeZone: "Europe/Madrid" });
};
const guarda = (k, v) => { try { localStorage.setItem("cm:" + k, JSON.stringify(v)); } catch (e) { /* sin almacenamiento */ } };
const lee = (k, d) => { try { const v = localStorage.getItem("cm:" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } };

/* ───────── Datos fijos ───────── */
const PROY = {
  cerveza: { n: "Cerveza", d: "La colección familiar: de PDT LISTAR al Sheet maestro, enriquecida y publicada en la web.", link: ["Abrir la web", "https://coleccion-cerveza.duckdns.org"] },
  moneys: { n: "MONEYS", d: "Ciclo mensual de las finanzas: Trade Republic y Revolut a Splitwise, consolidación y exportación al Sheet MONEYS.", link: ["Abrir el panel", "https://moneys-juvufu.duckdns.org"] },
  transcripciones: { n: "Transcripciones", d: "Links de YouTube, X o archivos a la cola de Notion. El portátil transcribe; Claude da formato.", link: null },
  centro: { n: "Pruebas", d: "Los flujos CM · PRUEBA: solo sirven para comprobar el propio Centro. No tocan datos de nadie.", link: null },
};
const EST = {
  apagado: ["Apagado", "off"], sin_senal: ["Sin señal", "alarma"], en_curso: ["En curso", "curso"], error: ["Error", "err"],
  revision: ["Revisión", "rev"], confirmado: ["Confirmado", "ok"], programado: ["Programado", "prog"],
};
const ORDEN = ["sin_senal", "error", "revision", "en_curso", "programado", "confirmado", "apagado"];
const VISTAS = [
  { k: "procesos", t: "Procesos" }, { k: "mandos", t: "Mandos" }, { k: "avisos", t: "Avisos" },
  { k: "protocolo", t: "Protocolo", solo: "cerveza" }, { k: "guia", t: "Guía", solo: "moneys" },
  { k: "enviar", t: "Enviar", solo: "transcripciones" }, { k: "registro", t: "Registro" },
];
const MOTOR = { "n8n": "n8n", "claude-nube": "Claude · nube", "claude-portatil": "Claude · portátil", "servidor": "servidor" };

/* ───────── Estado ───────── */
const S = {
  vista: (location.hash.slice(1) && VISTAS.some((v) => v.k === location.hash.slice(1))) ? location.hash.slice(1) : "procesos",
  proy: lee("proy", "todos"), filtroEst: "todos", q: "", abierto: new Set(),
  procesos: null, mandos: null, avisos: null, salud: null, rutinas: null, actividad: null, enviados: null,
  avVer: "sin", avTipo: "todos", lista: lee("lista", "tabla"), fuente: null, leido: null, error: null,
  enviar: { link: "", forzar: false, estado: "reposo", msg: "", enviadoEn: null },
  pidiendo: false,
};

/* ───────── API ───────── */
async function api(metodo, url, cuerpo, cabeceras) {
  if (SOLO && metodo !== "GET" && RUTAS_QUE_ACTUAN.some((p) => url.startsWith(p))) {
    toast(TXT_SOLO);
    return { status: 403, json: { error: "solo_lectura", detalle: TXT_SOLO } };
  }
  if (SOLO_INTERRUPTORES && metodo !== "GET" && RUTAS_QUE_ACTUAN.some((p) => url.startsWith(p)) && !RUTAS_INTERRUPTORES.some((p) => url.startsWith(p))) {
    toast(TXT_INTERRUPTORES);
    return { status: 403, json: { error: "aun_no", detalle: TXT_INTERRUPTORES } };
  }
  let r;
  try {
    r = await fetch(url, {
      method: metodo, credentials: "same-origin",
      headers: Object.assign({ "Content-Type": "application/json" }, cabeceras || {}),
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
  } catch (e) {
    return { status: 0, json: { error: "sin conexión" } };
  }
  let json = null;
  try { json = await r.json(); } catch (e) { json = {}; }
  if (r.status === 401 && url.startsWith("/api/") && !url.startsWith("/api/acceso/")) { muestraAcceso(); }
  return { status: r.status, json: json || {} };
}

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
  if (e && e.name === "NotAllowedError") return "Cancelada o sin respuesta de la llave.";
  if (e && e.name === "SecurityError") return "Este origen no vale para la llave: abre http://localhost:8020 (no 127.0.0.1).";
  if (e && e.name === "InvalidStateError") return "Esta llave ya está registrada en este aparato.";
  return "La llave no respondió: " + ((e && e.message) || e);
}

async function registrarLlave(nombre, permiso) {
  const r = await api("POST", "/api/acceso/llaves/registro/opciones", {}, permiso ? { "X-Permiso": permiso } : {});
  if (r.status === 403 && r.json.accion === "llave.registrar") return { necesitaHuella: true };
  if (r.status !== 200) return { error: r.json.error || "No se pudo empezar el registro" };
  let cred;
  try { cred = await navigator.credentials.create(opcionesCrear(r.json.opciones)); } catch (e) { return { error: errorLlave(e) }; }
  const v = await api("POST", "/api/acceso/llaves/registro/verificar", { reto_id: r.json.reto_id, credencial: aJSON(cred), nombre });
  return v.status === 200 ? { ok: true } : { error: v.json.error || "La llave no es válida" };
}

/* ───────── Capas, avisos flotantes ───────── */
let capaEl = null;
function capa(...hijos) {
  cierraCapa();
  const panel = h("div", { class: "capa__p", role: "dialog", "aria-modal": "true" }, ...hijos);
  capaEl = h("div", { class: "capa" }, panel);
  capaEl._t0 = Date.now();
  capaEl.addEventListener("click", (e) => { if (e.target === capaEl && Date.now() - capaEl._t0 > 300 && !capaEl._fija) cierraCapa(); });
  document.body.append(capaEl);
  const f = panel.querySelector("[autofocus]") || panel.querySelector("button");
  if (f) f.focus();
  return panel;
}
function cierraCapa() {
  if (capaEl) { const cb = capaEl._alCerrar; capaEl.remove(); capaEl = null; if (cb) cb(); }
}
const cabCapa = (titulo, cerrar = "Cerrar") => h("div", { class: "capa__h" }, h("h2", { text: titulo }),
  cerrar ? h("button", { class: "btn btn--ghost", type: "button", onclick: cierraCapa, text: cerrar }) : null);
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && capaEl && !capaEl._fija) cierraCapa(); });

let toastT = null;
function toast(m, ko) {
  const v = document.querySelector(".toast"); if (v) v.remove();
  const t = h("div", { class: "toast" + (ko ? " toast--ko" : ""), role: ko ? "alert" : "status" }, h("span", { text: m }),
    ko ? h("button", { type: "button", onclick: () => t.remove(), text: "Cerrar" }) : null);
  document.body.append(t);
  clearTimeout(toastT);
  if (!ko) toastT = setTimeout(() => t.remove(), 4500);
}

/* ───────── Reconfirmación (C-ARM-REAUTH) ───────── */
// Decisión de Nieto (25/11/2026): la huella se queda en el Android; el ordenador confirma volviendo a
// escribir la contraseña. Qué usa este aparato lo dice el servidor (S.confirmaCon), según su sesión:
// con una llave registrada en ella, la huella; sin llave, la contraseña. El user-agent solo decide si
// se OFRECE registrar una llave (en el móvil, o con el autenticador de prueba).
const ES_MOVIL = /Android|iPhone|iPad/i.test(navigator.userAgent) || (window.matchMedia && matchMedia("(pointer: coarse)").matches);
const OFRECE_LLAVE = ES_MOVIL || PRUEBA;
async function cargaAcceso() {
  const l = await api("GET", "/api/acceso/llaves");
  if (l.status === 200) { S.confirmaCon = l.json.datos.confirma_con; S.llaves = l.json.datos.llaves; }
  return l;
}

// Devuelve el permiso de un solo uso para esa acción con esos datos (o null si se cancela).
function huella(que, accion, parametros, extra) {
  extra = extra || {};
  const conClave = S.confirmaCon !== "llave";
  return new Promise((resolver) => {
    let hecho = false;
    const fin = (v) => { if (!hecho) { hecho = true; resolver(v); } };
    const msg = h("p", { class: "motivo ko-txt", role: "alert" });
    let zona;
    if (conClave) {
      const pw = h("input", { type: "password", autocomplete: "current-password", "aria-label": "Contraseña", placeholder: "la contraseña de respaldo", autofocus: true });
      const boton = h("button", { class: "btn btn--lanzar btn--grande", type: "submit", text: "Confirmar" });
      zona = h("form", { class: "col", onsubmit: async (ev) => {
        ev.preventDefault();
        msg.textContent = "";
        boton.disabled = true;
        const v = await api("POST", "/api/acceso/reconfirmar/contrasena", { accion, parametros, contrasena: pw.value });
        pw.value = "";
        boton.disabled = false;
        if (v.status === 200) { fin(v.json.permiso); cierraCapa(); return; }
        if (v.json.sesion_cerrada) { fin(null); cierraCapa(); muestraAcceso("Tres contraseñas mal seguidas al confirmar: la sesión se ha cerrado."); return; }
        msg.textContent = (v.json.error || "No se pudo confirmar") + (v.json.quedan ? " · " + v.json.quedan + (v.json.quedan === 1 ? " intento más y se cierra la sesión" : " intentos más y se cierra la sesión") : "");
        pw.focus();
      } }, h("label", { class: "lab", text: "Vuelve a escribir la contraseña" }), pw, boton);
    } else {
      const txt = h("p", {}, "Pon el dedo en el sensor", h("span", { class: "motivo", text: PRUEBA ? "Autenticador de prueba: no es una huella de verdad." : "La huella de este móvil." }));
      zona = h("div", { class: "huella", id: "huella" });
      const dedo = h("button", { class: "dedo", type: "button", "aria-label": "Poner la huella", autofocus: true, onclick: poner }, ico("dedo"));
      agrega(zona, [dedo, txt]);
      async function poner() {
        msg.textContent = "";
        if (sinWebAuthn()) { msg.textContent = "Este navegador no tiene llaves de acceso."; return; }
        dedo.disabled = true;
        const o = await api("POST", "/api/acceso/reconfirmar/opciones", { accion, parametros });
        if (o.status !== 200) { dedo.disabled = false; msg.textContent = o.json.error || "No se pudo pedir la huella"; return; }
        let cred;
        try { cred = await navigator.credentials.get(opcionesFirmar(o.json.opciones)); } catch (e) { dedo.disabled = false; msg.textContent = errorLlave(e); return; }
        const v = await api("POST", "/api/acceso/reconfirmar/verificar", { reto_id: o.json.reto_id, credencial: aJSON(cred) });
        if (v.status !== 200) { dedo.disabled = false; msg.textContent = v.json.error || "La llave no es válida"; return; }
        zona.classList.add("is-ok");
        txt.textContent = "Confirmado";
        setTimeout(() => { fin(v.json.permiso); cierraCapa(); }, 350);
      }
    }
    const p = capa(cabCapa(conClave ? "Confirmar con la contraseña" : "Confirmar con huella", null),
      h("div", {}, h("span", { class: "lab", text: "Qué hace" }), h("p", { class: "mt2", text: que })),
      extra.riesgo ? h("div", { class: "riesgo", text: extra.riesgo }) : null,
      extra.lista && extra.lista.length ? h("ul", {}, extra.lista.map((x) => h("li", { text: x }))) : null,
      zona, msg,
      h("div", { class: "botonera" }, h("button", { class: "btn btn--sec", type: "button", text: "Cancelar", onclick: () => { fin(null); cierraCapa(); } })),
      h("p", { class: "motivo", text: "El permiso vale 5 minutos y solo para esta acción con estos datos. Se confirma todo cambio de interruptor, todo lo que escribe en tus datos, lo que gasta cuota o API de pago, las rutinas y las llaves." +
        (conClave ? " Tres contraseñas mal seguidas cierran la sesión; cada intento queda en el Registro." : "") }));
    capaEl._fija = true;
    capaEl._alCerrar = () => fin(null);
    return p;
  });
}

// Llama; si el servidor pide confirmar (403 con acción), la pide y vuelve a llamar con el permiso.
async function conHuella(llamada, que, extra) {
  let r = await llamada(null);
  if (r.status === 403 && r.json.accion) {
    const permiso = await huella(que, r.json.accion, r.json.parametros, extra);
    if (!permiso) return null;
    r = await llamada(permiso);
  }
  return r;
}

/* ───────── Acceso (C-ARM-ACCESO) ───────── */
function muestraAcceso(msgInicial) {
  $("app").hidden = true;
  const caja = $("acceso");
  caja.hidden = false;
  const msg = h("p", { class: "msg", role: "alert", hidden: !msgInicial, text: msgInicial || "" });
  const pw = h("input", { id: "accPw", type: "password", autocomplete: "current-password", placeholder: "20 caracteres o más", "aria-label": "Contraseña" });
  const form = h("form", { hidden: OFRECE_LLAVE, onsubmit: async (e) => {
    e.preventDefault();
    msg.hidden = true;
    const r = await api("POST", "/api/acceso/contrasena", { contrasena: pw.value });
    pw.value = "";
    if (r.status === 200) { entra(true); return; }
    msg.hidden = false;
    msg.textContent = r.json.error || "No se pudo entrar";
  } }, h("label", { class: "lab", for: "accPw", text: OFRECE_LLAVE ? "Contraseña de respaldo" : "Contraseña" }), pw,
  h("button", { class: OFRECE_LLAVE ? "btn btn--sec" : "btn btn--lanzar btn--grande", type: "submit", text: "Entrar" }));
  const conLlave = async () => {
    msg.hidden = true;
    if (sinWebAuthn()) { msg.hidden = false; msg.textContent = "Este navegador no ofrece llaves de acceso: entra con la contraseña."; return; }
    const o = await api("POST", "/api/acceso/llave/opciones");
    if (o.status === 404) { msg.hidden = false; msg.textContent = "Aún no hay ninguna llave registrada: entra con la contraseña y regístrala."; form.hidden = false; pw.focus(); return; }
    if (o.status !== 200) { msg.hidden = false; msg.textContent = o.json.error || "No se pudo pedir la llave"; return; }
    let cred;
    try { cred = await navigator.credentials.get(opcionesFirmar(o.json.opciones)); } catch (e) { msg.hidden = false; msg.textContent = errorLlave(e); return; }
    const v = await api("POST", "/api/acceso/llave/verificar", { reto_id: o.json.reto_id, credencial: aJSON(cred) });
    if (v.status === 200) { entra(false); return; }
    msg.hidden = false;
    msg.textContent = v.json.error || "La llave no es válida";
  };
  vacia(caja, h("div", { class: "lock" }, h("div", { class: "lock__c" },
    h("h1", { text: "Centro de mando" }),
    h("pre", { text: "sesión: cerrada\nproyectos: MONEYS · Cerveza · Transcripciones\n\n" + (SOLO ? "Solo lectura: aquí se ve el estado real de los procesos." : "Desde aquí se lanzan procesos reales.") + "\nHace falta identificarse." }),
    OFRECE_LLAVE ? h("button", { class: "btn btn--lanzar btn--grande", type: "button", onclick: conLlave }, ico("dedo"), "Entrar con huella") : null,
    msg,
    OFRECE_LLAVE ? h("button", { class: "btn btn--ghost", type: "button", text: "Usar contraseña", onclick: () => { form.hidden = false; pw.focus(); } }) : null,
    form,
    h("small", { text: OFRECE_LLAVE
      ? "Sesión de 30 días en este aparato. Lo que cambia un interruptor, escribe en tus datos o gasta cuota vuelve a pedir la huella."
      : "Sesión de 30 días en este ordenador. Lo que cambia un interruptor, escribe en tus datos o gasta cuota vuelve a pedir la contraseña. La huella se usa en el Android." }),
    PRUEBA ? h("small", { class: "av-txt", text: "Autenticador de prueba activo: sirve para probar desde el ordenador el flujo del Android. La «huella» la pone el navegador." }) : null,
  )));
  if (!OFRECE_LLAVE) setTimeout(() => pw.focus(), 0);
}
async function entra(conContrasena) {
  $("acceso").hidden = true;
  $("app").hidden = false;
  await cargaAcceso();
  await refrescar();
  pinta();
  if (conContrasena) {
    if (OFRECE_LLAVE && S.confirmaCon !== "llave" && !(S.llaves || []).length) abreRegistroLlave(true);
    else toast("Has entrado con la contraseña. Queda en Avisos.");
  }
}

function abreRegistroLlave(primera) {
  const nombre = h("input", { class: "op", type: "text", value: /Android/i.test(navigator.userAgent) ? "Android" : "Móvil de prueba", "aria-label": "Nombre del aparato", maxlength: "60" });
  const msg = h("p", { class: "motivo", role: "alert" });
  const boton = h("button", { class: "btn btn--lanzar btn--grande", type: "button", autofocus: true, onclick: async () => {
    boton.disabled = true;
    msg.textContent = "";
    let r = await registrarLlave(nombre.value);
    if (r.necesitaHuella) {
      cierraCapa();
      if (S.confirmaCon !== "llave") { toast("Ya hay una llave registrada: la nueva pide la huella de esa (§ A20.6). Hazlo desde el aparato que la tiene.", true); return; }
      const permiso = await huella("Registrar otra llave: " + nombre.value, "llave.registrar", {}, { lista: ["Con una llave ya registrada, la nueva pide la huella de una que exista (§ A20.6)."] });
      if (!permiso) return;
      r = await registrarLlave(nombre.value, permiso);
      if (r.ok) { toast("Llave registrada: " + nombre.value); await cargaAcceso(); refrescar().then(pinta); } else toast(r.error, true);
      return;
    }
    if (r.ok) { cierraCapa(); await cargaAcceso(); toast("Llave registrada. En este aparato entras y confirmas con la huella."); refrescar().then(pinta); return; }
    boton.disabled = false;
    msg.textContent = r.error;
  } }, ico("dedo"), "Registrar la llave de este móvil");
  capa(cabCapa(primera ? "Registra la llave de este móvil" : "Registrar una llave", primera ? "Ahora no" : "Cerrar"),
    h("p", { class: "prosa", text: primera ? "Has entrado con la contraseña. Registra la llave de este móvil para entrar con la huella y confirmar con ella lo que cambia algo. Si no, confirmarás volviendo a escribir la contraseña." : "La huella no sale del móvil: el Centro solo guarda la parte pública. En el ordenador no hace falta llave: se confirma con la contraseña." }),
    h("label", { class: "lab", text: "Nombre del aparato" }), nombre, boton, msg,
    PRUEBA ? h("p", { class: "motivo av-txt", text: "Autenticador de prueba activo: la llave vive en este navegador, para probar el flujo del Android." }) : null);
}

/* ───────── Carga de datos ───────── */
async function refrescar() {
  const [p, m, a, s, r] = await Promise.all([api("GET", "/api/procesos"), api("GET", "/api/mandos"),
    api("GET", "/api/avisos?ver=" + S.avVer), api("GET", "/api/salud"), api("GET", "/api/rutinas")]);
  if (p.status === 401) return false;
  if (p.status === 200) { S.procesos = p.json.datos; S.fuente = p.json.fuente_estado; S.leido = p.json.leido_en; S.error = null; }
  else S.error = p.status === 0 ? "sin red" : "el Centro no responde";
  if (m.status === 200) S.mandos = m.json.datos;
  if (a.status === 200) S.avisos = a.json.datos;
  if (s.status === 200) S.salud = s.json.datos;
  if (r.status === 200) S.rutinas = r.json.datos;
  const pr = await api("GET", "/api/protocolo");
  if (pr.status === 200) { S.protocolo = pr.json.datos; S.protoLeido = pr.json.leido_en; S.protoFuente = pr.json.fuente_estado; }
  const ci = await api("GET", "/api/ciclo");
  if (ci.status === 200) S.ciclo = ci.json.datos;
  if (S.vista === "registro") { const x = await api("GET", "/api/actividad"); if (x.status === 200) S.actividad = x.json.datos; }
  if (S.vista === "enviar" && !S.enviados) { const x = await api("GET", "/api/enviar/ultimos"); if (x.status === 200) S.enviados = x.json.datos; }
  return true;
}

function item(id) {
  if (!S.mandos) return null;
  for (const d of Object.values(S.mandos.proyectos)) for (const g of ["flujos", "candados", "sub", "claude"]) {
    const x = d[g].find((i) => i.id === id); if (x) return x;
  }
  return null;
}
const proyOk = (p) => S.proy === "todos" || p === S.proy;
const vistaDisponible = (k) => { const v = VISTAS.find((x) => x.k === k); return !v.solo || S.proy === "todos" || S.proy === v.solo; };
const railDe = (p) => "p-" + (p || "centro");
function tag(e, texto) {
  const [t, c] = EST[e] || [e, "prog"];
  return h("span", { class: "st st--" + c }, h("span", { class: "st__p" }), texto || t);
}

/* ───────── Pintado general ───────── */
function pinta() {
  if (!vistaDisponible(S.vista)) S.vista = "procesos";
  pintaTabs(); pintaVistas(); pintaCont(); pintaPie();
  $("buscWrap").hidden = !["procesos", "mandos"].includes(S.vista);
  $("cont").hidden = S.vista !== "procesos";
  const v = { procesos: vProcesos, mandos: vMandos, avisos: vAvisos, protocolo: vProtocolo, guia: vGuia, enviar: vEnviar, registro: vRegistro }[S.vista];
  const lienzo = $("lienzo");
  vacia(lienzo, franjas(), S.procesos ? v() : cargando());
}
function franjas() {
  const out = [];
  if (LOCAL) out.push(h("p", { class: "local", text: "Local · n8n, el puente y Claude son simulados; los datos son de ejemplo." }));
  if (SOLO) out.push(h("p", { class: "local", text: TXT_SOLO }));
  if (SOLO_INTERRUPTORES) out.push(h("p", { class: "local", text: TXT_INTERRUPTORES }));
  if (S.error) out.push(h("div", { class: "franja-est franja-est--ko" }, h("b", { text: S.error === "sin red" ? "Sin conexión" : "El Centro no responde" }),
    h("span", { text: "Lo de abajo es la última lectura buena" + (S.leido ? ", de las " + fmtH(S.leido) : "") + ", y puede estar vieja. No se puede lanzar nada hasta que vuelva." })));
  else if (S.fuente === "viejo") out.push(h("div", { class: "franja-est franja-est--ko" }, h("b", { text: "n8n no responde" }),
    h("span", { text: "Lo de abajo es la última lectura buena, de las " + fmtH(S.leido) + ", y puede estar vieja." })));
  return out;
}
function cargando() {
  const t = h("div", { class: "tabla" });
  for (let i = 0; i < 8; i++) t.append(h("div", { class: "sk" }, h("i"), h("i")));
  return [t, h("p", { class: "prosa mt", text: "Leyendo n8n, la cola del portátil y las rutinas de Claude." })];
}
function avisosNuevos(proy) {
  if (!S.avisos) return 0;
  return Object.entries(S.avisos.nuevos).filter(([k]) => proy === "todos" || k === proy || k === "centro").reduce((n, [, v]) => n + v.nuevos, 0);
}
function pintaTabs() {
  const lista = (S.procesos && S.procesos.procesos) || [];
  const tab = (k, nombre) => {
    const n = k === "todos" ? lista.length : lista.filter((p) => p.proyecto === k).length;
    const grave = k !== "todos" && S.avisos && S.avisos.graves_abiertos[k];
    return h("button", { class: "tab " + (k === "todos" ? "p-todos" : railDe(k)), role: "tab", type: "button", "aria-selected": String(S.proy === k),
      onclick: () => { S.proy = k; guarda("proy", k); S.filtroEst = "todos"; pinta(); } },
    h("i"), nombre, " ", h("b", { text: n }), grave ? h("span", { class: "grave", title: "Aviso grave sin resolver" }, h("span", { class: "sr", text: "aviso grave sin resolver" })) : null);
  };
  vacia($("tabs"), tab("todos", "Todos"), Object.entries(PROY).map(([k, v]) => tab(k, v.n)));
}
function pintaVistas() {
  const n = avisosNuevos(S.proy);
  vacia($("vistas"), VISTAS.map((v) => h("button", { class: "vista", type: "button", "aria-pressed": String(S.vista === v.k), disabled: !vistaDisponible(v.k),
    title: vistaDisponible(v.k) ? null : "Este proyecto no tiene esta vista", onclick: () => irVista(v.k) },
  v.t, v.k === "protocolo" && vistaDisponible(v.k) && S.protocolo && S.protocolo.nuevos ? h("span", { class: "badge badge--suave", "aria-label": S.protocolo.nuevos + " códigos nuevos", text: S.protocolo.nuevos }) : null,
  v.k === "avisos" && n ? h("span", { class: "badge", "aria-label": n + " avisos nuevos", text: n }) : null)));
  const enMas = ["protocolo", "guia", "registro"].includes(S.vista);
  const it = (k, t, i, extra) => h("button", { type: "button", "aria-current": (S.vista === k || (k === "mas" && enMas)) ? "page" : null,
    disabled: k !== "mas" && !vistaDisponible(k), onclick: () => irVista(k) }, ico(i), t, extra);
  vacia($("nav"), it("procesos", "Procesos", "procesos"), it("mandos", "Mandos", "mandos"),
    it("avisos", "Avisos", "avisos", n ? h("span", { class: "badge", "aria-label": n + " avisos nuevos", text: n }) : null),
    it("enviar", "Enviar", "enviar"), it("mas", "Más", "mas"));
}
function visibles() {
  if (!S.procesos) return [];
  const q = S.q.toLowerCase();
  return S.procesos.procesos.filter((p) => proyOk(p.proyecto) && (S.filtroEst === "todos" || p.estado === S.filtroEst) &&
    (!q || (p.nombre + " " + PROY[p.proyecto].n + " " + EST[p.estado][0] + " " + MOTOR[p.motor]).toLowerCase().includes(q)));
}
function pintaCont() {
  if (!S.procesos) { vacia($("cont")); return; }
  const base = S.procesos.procesos.filter((p) => proyOk(p.proyecto));
  // Cada contador lleva nombre accesible: «Sin señal: 5 procesos», no un «botón» a secas
  const b = (k, n, nombre) => h("button", { class: "cnt" + (k === "sin_senal" ? " cnt--alarma" : ""), type: "button", "aria-pressed": String(S.filtroEst === k),
    "aria-label": nombre + ": " + n + (n === 1 ? " proceso" : " procesos"), onclick: () => { S.filtroEst = k; pinta(); } }, h("b", { text: n }), " " + nombre);
  vacia($("cont"), b("todos", base.length, "Todos"), ORDEN.map((k) => {
    const n = base.filter((p) => p.estado === k).length;
    return k === "apagado" && !n ? null : b(k, n, EST[k][0]);
  }));
}
function pintaPie() {
  const pie = $("pie");
  const out = [];
  if (S.error) out.push(h("span", {}, h("b", { class: "ko", text: S.error })));
  if (S.salud) {
    if (!S.salud.vigilante_vivo) out.push(h("span", {}, h("b", { class: "ko", text: "el vigilante no responde" })));
    const n8n = S.salud.motores.find((m) => m.motor === "n8n");
    if (n8n) out.push(h("span", {}, "n8n ", h("b", { class: n8n.estado === "verde" ? "ok" : n8n.estado === "rojo" ? "ko" : "av2", text: n8n.estado === "verde" ? "en línea" : n8n.estado === "rojo" ? "no responde" : n8n.estado === "ambar" ? "1 fallo" : "sin dato" })));
    out.push(h("span", {}, "portátil: ", h("b", { text: "sin agente" })));
  }
  out.push(h("span", {}, h("span", { class: "pie__x", text: "última " }), "lectura ", h("b", { text: S.leido ? fmtH(S.leido) : "—" })));
  out.push(h("span", { class: "pie__x" }, h("b", { text: visibles().length }), " procesos"));
  const malos = S.salud ? S.salud.motores.filter((m) => m.estado === "rojo").length + (S.salud.vigilante_vivo ? 0 : 1) : 0;
  if (malos) out.push(h("span", { class: "ko", title: "Motores con problemas", text: "● " + malos }));
  vacia(pie, out);
}
function irVista(v) {
  if (v === "mas") return abreMas();
  if (S.vista === "protocolo" && v !== "protocolo") protoVistos();
  if (!vistaDisponible(v)) S.proy = "todos";
  S.vista = v;
  cierraCapa();
  try { history.replaceState(null, "", "#" + v); } catch (e) { location.hash = v; }
  if (v === "registro" || v === "enviar") refrescar().then(pinta); else pinta();
  $("main").scrollTop = 0;
}

/* ───────── Cabecera de proyecto ───────── */
function cabProyecto() {
  if (S.proy === "todos") return null;
  const P = PROY[S.proy];
  return h("div", { class: "phead " + railDe(S.proy) }, h("h2", { text: P.n }), h("p", { class: "prosa", text: P.d }),
    h("div", { class: "phead__f" }, P.link ? h("a", { class: "btn btn--sec", href: P.link[1], target: "_blank", rel: "noopener noreferrer", text: P.link[0] + " →" }) : null,
      S.proy === "cerveza" ? null : h("span", { class: "motivo", text: "Cifras del proyecto (tesorería, cola): próximamente, cuando cada proyecto dé su acceso de lectura." })),
    S.proy === "cerveza" ? cifrasCerveza() : null);
}
/* Cabecera de Cerveza (C-CAB-CER): la misma lectura que Protocolo, no se cuenta dos veces */
function cifrasCerveza() {
  const d = S.protocolo;
  if (!d || S.protoFuente === "sin_dato") return h("p", { class: "motivo mt2", text: "Cifras de la colección: el Centro todavía no lee el Sheet." });
  const c = (n, t, ir) => h(ir ? "button" : "div", { class: "cifra", type: ir ? "button" : null, onclick: ir }, h("b", { text: n }), h("span", { class: "lab", text: t }));
  return [h("div", { class: "cifras" + (S.protoFuente === "viejo" ? " cifras--viejo" : "") },
    c(d.piezas.toLocaleString("es-ES"), "Piezas"), c(d.por_revisar, "Por revisar", () => irVista("protocolo")),
    c(d.ultimo_lote ? fmtDia(d.ultimo_lote) : "—", "Último lote")),
  h("p", { class: "motivo mt2", text: (S.protoFuente === "viejo" ? "Dato viejo: leído " : "Sheet leído ") + hace(S.protoLeido) })];
}

/* ───────── Vista: Procesos ───────── */
function franjaAtencion() {
  const l = visibles().filter((p) => ["sin_senal", "error", "revision"].includes(p.estado));
  if (!l.length || S.filtroEst !== "todos") return null;
  return h("div", { class: "aten" }, h("div", { class: "aten__h" }, h("span", { class: "lab", text: "Requiere tu atención" }), h("span", { class: "lab", text: l.length })),
    h("div", { class: "aten__l" }, l.map((p) => h("button", { class: "av " + railDe(p.proyecto) + (p.estado === "sin_senal" ? " av--alarma" : ""), type: "button",
      onclick: () => { S.abierto.add(p.id); S.filtroEst = "todos"; pinta(); const f = document.querySelector('[data-fila="' + CSS.escape(p.id) + '"]'); if (f) f.scrollIntoView({ block: "center" }); } },
    h("span", { class: "av__w", text: PROY[p.proyecto].n + " · " + MOTOR[p.motor] }), h("span", { class: "av__t", text: p.nombre }), h("span", {}, tag(p.estado))))));
}
function vProcesos() {
  const lista = visibles().sort((a, b) => ORDEN.indexOf(a.estado) - ORDEN.indexOf(b.estado));
  const cuerpo = [cabProyecto(), franjaAtencion()];
  if (!lista.length) {
    cuerpo.push(S.q || S.filtroEst !== "todos"
      ? h("div", { class: "vacio" }, h("b", { text: "Nada coincide" + (S.q ? " con «" + S.q + "»" : "") }), h("p", { text: "Quita el filtro de estado o borra lo que has escrito arriba." }),
        h("button", { class: "btn btn--sec", type: "button", text: "Quitar filtros", onclick: () => { S.q = ""; $("q").value = ""; S.filtroEst = "todos"; pinta(); } }))
      : h("div", { class: "vacio" }, h("b", { text: "Ningún proceso" }), h("p", { text: "Este proyecto no tiene procesos en el registro." })));
  } else if (S.lista === "grupos") {
    for (const k of ORDEN) {
      const g = lista.filter((p) => p.estado === k);
      if (!g.length) continue;
      cuerpo.push(h("div", { class: "gh" }, tag(k), h("i"), h("span", { class: "lab", text: g.length })), h("div", { class: "tabla" }, g.map(fila)));
    }
  } else {
    cuerpo.push(h("div", { class: "thead", "aria-hidden": "true" }, h("span", { text: "Estado" }), h("span", { text: "Proceso" }), h("span", { text: "Proyecto · motor" }), h("span", { text: "Cuándo" }), h("span")),
      h("div", { class: "tabla" }, lista.map(fila)));
  }
  return h("div", { class: "mesa" }, h("div", {}, cuerpo), h("aside", {}, lateral()));
}
function fila(p) {
  const ab = S.abierto.has(p.id);
  return h("div", { class: "fila " + railDe(p.proyecto) + (p.estado === "sin_senal" ? " fila--alarma" : "") + (p.estado === "apagado" ? " fila--off" : ""), "data-fila": p.id },
    h("button", { class: "f__sum", type: "button", "aria-expanded": String(ab), onclick: () => { ab ? S.abierto.delete(p.id) : S.abierto.add(p.id); pinta(); } },
      h("span", { class: "f__e" }, tag(p.estado)), h("span", { class: "f__n", text: p.nombre }),
      h("span", { class: "f__m", text: PROY[p.proyecto].n.toLowerCase() + " · " + MOTOR[p.motor] }),
      h("span", { class: "f__h", text: p.cuando }), h("span", { class: "f__g", text: ab ? "cerrar" : "abrir" })),
    ab ? h("div", { class: "f__x" }, detalle(p)) : null);
}
function detalle(p) {
  const m = item(p.id) || {};
  const out = [];
  if (p.motivo) out.push(h("p", { class: "prosa ko-txt", text: p.motivo }));
  if (p.ultimo) {
    const u = p.ultimo;
    let t = "Último: " + (EST[{ completado: "confirmado", sin_pendientes: "confirmado", fallido: "error", parcial: "revision", iniciado: "en_curso", esperando: "en_curso" }[u.estado]] || [u.estado])[0].toLowerCase() + " a las " + fmtH(u.ocurrido_en);
    if (u.procesados !== undefined && u.procesados !== null) t += " · " + u.procesados + " procesados";
    out.push(h("p", { class: "prosa", text: t }));
    if (u.resumen) out.push(h("p", { class: "prosa", text: u.resumen }));
  } else out.push(h("p", { class: "prosa", text: "Sin eventos todavía." }));
  if (p.estado === "en_curso") out.push(h("p", { class: "motivo", text: "Sin porcentaje: el flujo no emite avance." }));
  if (m.horario) out.push(h("p", { class: "motivo", text: "Horario: " + m.horario + (m.proxima && m.publicado !== false ? " · próxima: " + fmtH(m.proxima) : "") + (m.publicado === false ? " · apagado: no correrá" : "") + (m.programado === false ? " · horario apagado: solo a mano" : "") }));
  if (m.nota) out.push(h("p", { class: "motivo", text: m.nota }));
  if (p.proyecto === "moneys") out.push(h("p", { class: "motivo", text: "De MONEYS no se guarda detalle: ni importes ni textos de Splitwise (P15)." }));
  const acc = h("div", { class: "f__a" });
  const reintenta = ["error", "sin_senal", "revision"].includes(p.estado);
  if (p.estado === "en_curso") acc.append(h("button", { class: "btn btn--lanzar", type: "button", disabled: true, text: "Ya está en curso" }));
  else if (p.revision) acc.append(h("button", { class: "btn btn--lanzar", type: "button", text: "Ver la revisión", onclick: () => abreRevisionDe(p.revision) }));  // relanzar está bloqueado hasta cerrarla (P16)
  else if (m.lanzable) acc.append(h("button", { class: "btn btn--lanzar", type: "button", onclick: () => lanzar(m, reintenta) }, ico("play"),
    reintenta ? "Reintentar" : m.motor === "claude-portatil" ? "Poner en cola" : m.motor === "n8n" ? "Lanzar ahora" : "Lanzar"));
  else if (p.id === "transcripciones.cola") acc.append(h("button", { class: "btn btn--lanzar", type: "button", text: "Enviar un link", onclick: () => irVista("enviar") }));
  else if (m.motivo_no) acc.append(h("span", { class: "motivo", text: m.motivo_no }));
  if (p.ultimo && p.ultimo.execution_url) acc.append(h("a", { class: "btn btn--sec", href: p.ultimo.execution_url, target: "_blank", rel: "noopener noreferrer", text: "Ver log" }));
  else acc.append(h("button", { class: "btn btn--sec", type: "button", "aria-disabled": "true", title: "Sin enlace a la ejecución", text: "Ver log", onclick: () => toast(p.motor === "n8n" ? "Este evento no trae enlace a su ejecución en n8n." : "Las rutinas de Claude no dan enlace a su ejecución: el resumen va en el aviso.") }));
  if (m.interruptor === "normal") acc.append(h("button", { class: "btn btn--ghost", type: "button", text: "Ir al interruptor", onclick: () => irAlInterruptor(p.id) }));
  out.push(acc);
  return out;
}
function irAlInterruptor(id) {
  irVista("mandos");
  requestAnimationFrame(() => { const f = document.querySelector('[data-flujo="' + CSS.escape(id) + '"]'); if (f) { f.scrollIntoView({ block: "center" }); const b = f.querySelector(".sw"); if (b) b.focus(); } });
}
function lateral() {
  const prox = Object.values(S.mandos ? S.mandos.proyectos : {}).flatMap((d) => d.flujos.concat(d.candados, d.claude))
    .filter((x) => proyOk(x.proyecto) && x.proxima && x.publicado !== false && (x.motor === "n8n" || x.programado)).sort((a, b) => a.proxima < b.proxima ? -1 : 1).slice(0, 8);
  return h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Próximas ejecuciones" }), h("i")),
    prox.length ? h("div", { class: "log" }, prox.map((x) => h("div", { class: "lg lg--fijo lg--2" }, h("time", { text: fmtH(x.proxima) }), h("span", {}, h("b", { text: x.nombre })))))
      : h("p", { class: "prosa", text: "Nada encendido con hora en este proyecto." }),
    h("p", { class: "motivo mt2", text: "Lo apagado no aparece: no correrá." }));
}

/* ───────── Lanzar (C-LAN-N8N, C-CMD, C-PROC-ACC) ───────── */
async function lanzar(m, re, params, mes) {
  if (S.error) { toast("Sin conexión con el Centro: no se puede lanzar nada.", true); return; }
  if (!S.confirmaCon) await cargaAcceso();
  const lista = m.parametros || [];
  if (lista.length && !params) return eligeParametros(m, re, mes);
  const que = (re ? "Reintentar: " : m.motor === "claude-portatil" ? "Poner en cola: " : "Lanzar ahora: ") + m.nombre + (params ? " · " + Object.values(params).map((v) => v && v.nombre ? v.nombre : v).join(", ") : "") + (mes ? " · " + nombreMes(mes) : "");
  const notas = [];
  if (m.motor === "n8n") notas.push("Lo lanza el puente con la misma entrada que Telegram.");
  if (m.motor === "claude-nube") notas.push("Rutina de Claude en la nube: gasta cuota de la suscripción.");
  if (m.motor === "claude-portatil") notas.push("Queda en cola hasta que el portátil se encienda; caduca a las 24 h.");
  if ((m.gasta || []).includes("anthropic_api")) notas.push("Gasta la API de pago de Anthropic que ya usaba el flujo (Q-C6).");
  if (m.publicado === false) notas.push("El flujo está apagado y seguirá apagado: el puente lo ejecuta igual (pendiente de H0-a).");
  const r = await conHuella((permiso) => api("POST", "/api/procesos/" + encodeURIComponent(m.id) + "/lanzar", { parametros: params || {}, ciclo_mes: mes }, permiso ? { "X-Permiso": permiso } : {}), que, { lista: notas });
  if (!r) return;
  if (r.status === 202) toast(r.json.estado === "en_cola" ? "En cola: correrá cuando el portátil la recoja." : "Aceptado: " + m.nombre + ". El estado cambiará al llegar sus eventos.");
  else if (r.status === 409 && r.json.bloqueo) { await refrescar(); pinta(); return abreBloqueo(m, r.json.bloqueo, mes || (params && params.anio ? params.anio + "-" + String(params.mes).padStart(2, "0") : null)); }
  else toast(r.json.error || "No se pudo lanzar", true);
  await refrescar(); pinta();
}
function eligeParametros(m, re, mes) {
  const ps = m.parametros;
  if (ps.length === 1 && ps[0].tipo === "lista") {  // una sola lista: un botón por opción
    const p = ps[0], elegidos = {};
    capa(cabCapa(m.nombre), h("p", { class: "prosa", text: p.nombre === "coleccion" ? "Elige la colección. El importador mueve 17 por vez en EDU y 20 en las demás." : "Elige " + p.nombre + "." }),
      h("div", { class: "opciones" }, (p.valores || []).map((v) => h("button", { class: "op", type: "button", text: v, onclick: () => { elegidos[p.nombre] = v; cierraCapa(); lanzar(m, re, elegidos); } }))));
    return;
  }
  // Varios parámetros, o un archivo: un formulario. El servidor vuelve a comprobarlo todo.
  const msg = h("p", { class: "motivo ko-txt", role: "alert" });
  const campos = ps.map((p) => {
    let el;
    if (p.tipo === "lista") el = h("select", { "aria-label": p.nombre }, p.valores.map((v) => h("option", { value: v, text: v })));
    else if (p.tipo === "entero") el = h("input", { type: "number", inputmode: "numeric", min: p.min, max: p.max, step: 1, "aria-label": p.nombre, required: true });
    // Sin `accept`: en Android puede dejar un .csv en gris (ver v3-hojas.js)
    else el = h("input", { type: "file", "aria-label": p.nombre, required: true });
    return { p, el };
  });
  // El CSV no dice de qué mes es: lo dice Nieto, entre los meses abiertos de la guía
  const meses = m.id === "moneys.fase1" ? ((S.ciclo && S.ciclo.meses) || []) : [];
  const selMes = m.id === "moneys.fase1" ? h("select", { "aria-label": "Mes del CSV" }, meses.map((x) => h("option", { value: x.mes, text: x.nombre, selected: x.mes === mes }))) : null;
  const boton = h("button", { class: "btn btn--lanzar btn--grande", type: "submit", text: "Seguir" });
  const leer = (f) => new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1] || ""); r.onerror = () => ko(r.error); r.readAsDataURL(f); });
  capa(cabCapa(m.nombre),
    h("form", { class: "col", onsubmit: async (ev) => {
      ev.preventDefault();
      msg.textContent = "";
      const elegidos = {};
      for (const { p, el } of campos) {
        if (p.tipo === "lista") elegidos[p.nombre] = el.value;
        else if (p.tipo === "entero") {
          const v = Number(el.value);
          if (!Number.isInteger(v) || v < p.min || v > p.max) { msg.textContent = p.nombre + ": entre " + p.min + " y " + p.max; el.focus(); return; }
          elegidos[p.nombre] = v;
        } else {
          const f = el.files && el.files[0];
          if (!f) { msg.textContent = "Elige el archivo " + p.extension; return; }
          if (!f.name.toLowerCase().endsWith(p.extension.toLowerCase())) { msg.textContent = "Tiene que ser un archivo " + p.extension; return; }
          if (f.size > p.max_bytes) { msg.textContent = "El archivo pasa de " + Math.floor(p.max_bytes / 1024) + " KB"; return; }
          boton.disabled = true;
          try { elegidos[p.nombre] = { nombre: f.name, contenido: await leer(f) }; } catch (e) { boton.disabled = false; msg.textContent = "No se pudo leer el archivo"; return; }
        }
      }
      cierraCapa();
      lanzar(m, re, elegidos, selMes ? selMes.value : undefined);
    } },
      selMes ? h("label", { class: "lab" }, "Mes del CSV", selMes) : null,
      campos.map(({ p, el }) => h("label", { class: "lab" }, p.tipo === "archivo" ? "Archivo " + p.extension + " (hasta " + Math.floor(p.max_bytes / 1024) + " KB)" : p.nombre, el)),
      m.id === "moneys.fase1" ? h("p", { class: "motivo", text: "El CSV de Trade Republic. El Centro no lo guarda: lo pasa al Lanzador, que lo deja en Drive y lanza la fase I, como por Telegram." }) : null,
      boton, msg));
}

/* ───────── Vista: Mandos ───────── */
function filtraQ(t) { return !S.q || t.toLowerCase().includes(S.q.toLowerCase()); }
function vMandos() {
  if (!S.mandos) return cargando();
  const out = [cabProyecto()];
  const proys = S.proy === "todos" ? Object.keys(PROY) : [S.proy];
  if (proys.includes("cerveza") && S.rutinas) S.rutinas.filter((r) => filtraQ(r.nombre + " rutina")).forEach((r) => out.push(rutinaBloque(r)));
  const bloqueTodos = h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Interruptor de todos los flujos" }), h("i")),
    h("p", { class: "prosa", text: "Se queda como lo dejes: ninguna rutina ni ningún botón lo cambia por su cuenta. El estado es el que dice n8n en cada lectura." }));
  // Solo los ámbitos que tienen «todos» en el servidor: Pruebas no lo tiene (sus flujos van fuera de «todos»)
  const ambitos = (S.proy === "todos" ? ["global"] : []).concat(proys).filter((k) => S.mandos.todos[k]);
  ambitos.forEach((k) => bloqueTodos.append(todosBoton(k)));
  if (ambitos.length) out.push(bloqueTodos);
  const cols = h("div", { class: "cols" });
  for (const k of proys) {
    const d = S.mandos.proyectos[k];
    if (!d) continue;
    const flujos = d.flujos.filter((x) => filtraQ(x.nombre));
    if (flujos.length || d.candados.length) {
      cols.append(h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Flujos de n8n · " + PROY[k].n }), h("i")),
        h("p", { class: "prosa", text: "Interruptor a la izquierda; «play» a la derecha para lanzarlo ya. Todo cambio de interruptor pide confirmación (la huella en el móvil, la contraseña en el ordenador)." }),
        flujos.map(flujoFila), d.candados.map(candadoFila), d.sub.filter((x) => x.lanzable && filtraQ(x.nombre)).map(subFila),
        d.sub.some((x) => !x.lanzable) ? h("p", { class: "motivo mt2", text: "Sin interruptor aquí: " + d.sub.filter((x) => !x.lanzable).map((x) => x.nombre).join(", ") + ". Son sub-flujos; entrarían en «todos» solo si H0-a lo exige." + "" }) : null));
    }
    const cl = d.claude.filter((x) => filtraQ(x.nombre));
    if (cl.length) cols.append(h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Claude · " + PROY[k].n }), h("i")),
      h("p", { class: "prosa", text: "«Nube»: rutina de Claude, corre aunque el portátil esté apagado. «Portátil»: queda en cola hasta que se encienda." }),
      cl.map(cmdFila)));
    if (k === "moneys") cols.append(h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Fases del ciclo" }), h("i")),
      h("p", { class: "prosa", text: (S.ciclo ? S.ciclo.siguiente.texto + " " : "") + "La guía lleva el mes ya elegido y dice qué está bloqueado y por qué." }),
      h("button", { class: "btn btn--sec", type: "button", text: "Ver la guía", onclick: () => irVista("guia") })));
    if (k === "transcripciones") cols.append(h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Enviar un link" }), h("i")),
      h("p", { class: "prosa", text: "El único «lanzar» del flujo de la cola es mandarle una entrada." }),
      h("button", { class: "btn btn--lanzar", type: "button", text: "Ir a Enviar", onclick: () => irVista("enviar") })));
  }
  out.push(cols);
  return out;
}
function todosBoton(ambito) {
  const e = S.mandos.todos[ambito];
  const nombre = ambito === "global" ? "Todos los proyectos" : PROY[ambito].n;
  const aria = e.estado === "encendido" ? "true" : e.estado === "apagado" ? "false" : "mixed";
  const sub = e.estado === "encendido" ? "Encendidos: " + e.publicados + " de " + e.total : e.estado === "apagado" ? "Apagados: 0 de " + e.total : "Mixto: " + e.publicados + " de " + e.total;
  return h("button", { class: "todos", type: "button", "aria-label": "Interruptor de todos: " + nombre + ", " + sub, onclick: () => cambiaTodos(ambito) },
    h("span", { class: "sw", "aria-hidden": "true", "aria-checked": aria }, h("span", { class: "sw__k" })),
    h("span", { class: "todos__b" }, h("span", { class: "todos__n", text: nombre }), h("span", { class: "todos__s", text: sub })));
}
function flujoFila(x) {
  const on = x.publicado === true;
  const estado = h("span", { class: "fl__e" });
  if (x.publicado === null) estado.append(h("span", { class: "lab", text: "sin leer de n8n" }));
  else if (on) estado.append(h("span", { class: "lab lab--acento", text: "encendido" }));
  else estado.append(tag("apagado", "Apagado: no correrá"));
  if (x.borrador_distinto) estado.append(" ", h("span", { class: "st st--rev", title: "Encenderlo publicaría el borrador guardado", text: "⚠ cambios sin publicar" }));
  else if (x.publicado === false && x.borrador_distinto === null) estado.append(" ", h("span", { class: "ej", title: "El Centro no lo ha visto encendido: no sabe qué versión publicar", text: "versión publicada desconocida" }));
  if (!x.en_todos) estado.append(" ", h("span", { class: "ej", text: "fuera de «todos»" }));
  if (!["apagado", "programado", "confirmado"].includes(x.estado)) estado.append(" ", tag(x.estado));
  const sw = h("button", { class: "sw", type: "button", role: "switch", "aria-checked": String(on), "aria-label": "Interruptor de " + x.nombre, onclick: () => cambiaSw(x) }, h("span", { class: "sw__k" }));
  return h("div", { class: "fl", "data-flujo": x.id }, h("span", { class: "sw-wrap" }, sw),
    h("span", { class: "fl__b" }, h("span", { class: "fl__n", text: x.nombre }), h("span", { class: "fl__s", text: x.horario + (on && x.proxima ? " · próxima: " + fmtH(x.proxima) : "") }), estado),
    h("span", { class: "fl__r" }, playBoton(x)));
}
function playBoton(x) {
  if (!x.lanzable) return null;
  if (x.estado === "en_curso") return h("button", { class: "btn btn--sec btn--play", type: "button", disabled: true, "aria-label": "Ya está en curso", text: "…" });
  return h("button", { class: "btn btn--lanzar btn--play", type: "button", "aria-label": "Lanzar " + x.nombre, onclick: () => lanzar(x, false) }, ico("play"));
}
function subFila(x) {  // sub-flujo con entrada en el puente: sin interruptor, pero con «play»
  return h("div", { class: "fl", "data-flujo": x.id }, h("span", { class: "sw-wrap" }),
    h("span", { class: "fl__b" }, h("span", { class: "fl__n", text: x.nombre }), h("span", { class: "fl__s", text: "sub-flujo · lo lanza el puente" }),
      h("span", { class: "fl__e" }, x.estado !== "programado" ? tag(x.estado) : null)),
    h("span", { class: "fl__r" }, playBoton(x)));
}
function candadoFila(x) {
  return h("div", { class: "fl" }, h("span", { class: "sw-wrap" }, h("span", { class: "sw", role: "switch", "aria-checked": "true", "aria-disabled": "true", "aria-label": x.nombre + ": siempre encendido" }, h("span", { class: "sw__k" }))),
    h("span", { class: "fl__b" }, h("span", { class: "fl__n", text: x.nombre }), h("span", { class: "fl__s", text: "recibe los avisos y errores" }),
      h("span", { class: "fl__e" }, h("span", { class: "candado" }, ico("lock"), "siempre encendido · no entra en «todos»"),
        x.publicado === false ? tag("error", "¡Apagado en n8n!") : null)));
}
function cmdFila(x) {
  const tipo = h("span", { class: "motor " + (x.motor === "claude-nube" ? "motor--nube" : "motor--portatil"), text: x.motor === "claude-nube" ? "nube" : "portátil" });
  const acc = h("div", { class: "cmd__a" });
  if (x.estado === "en_curso") acc.append(h("button", { class: "btn btn--lanzar", type: "button", disabled: true, text: "Ya está en curso" }));
  else if (x.lanzable) acc.append(h("button", { class: "btn btn--lanzar", type: "button", onclick: () => lanzar(x, x.estado === "error") }, ico("play"), x.motor === "claude-portatil" ? "Poner en cola" : x.estado === "error" ? "Reintentar" : "Lanzar"));
  const on = x.programado === true;
  const horario = x.programado === null ? null : h("div", { class: "fl", "data-flujo": x.id },
    h("span", { class: "sw-wrap" }, h("button", { class: "sw", type: "button", role: "switch", "aria-checked": String(on), "aria-label": "Horario de " + x.nombre, onclick: () => cambiaHorario(x) }, h("span", { class: "sw__k" }))),
    h("span", { class: "fl__b" }, h("span", { class: "fl__n", text: "Horario" }), h("span", { class: "fl__s", text: x.horario + (on && x.proxima ? " · próxima: " + fmtH(x.proxima) : "") }),
      h("span", { class: "fl__e" }, on ? h("span", { class: "lab lab--acento", text: "encendido" }) : tag("apagado", "Apagado: solo a mano"))));
  return h("div", { class: "cmd" }, h("div", { class: "cmd__h" }, h("span", { class: "cmd__n", text: x.nombre }), tipo, " ", tag(x.estado)),
    h("p", { class: "cmd__e", text: x.cuando + (x.nota ? " · " + x.nota : "") }), horario, acc);
}
async function cambiaHorario(x) {
  const on = !x.programado;
  const r = await conHuella((permiso) => api("POST", "/api/horarios/" + encodeURIComponent(x.id) + "/interruptor", { encender: on }, permiso ? { "X-Permiso": permiso } : {}),
    (on ? "Encender" : "Apagar") + " el horario de " + x.nombre, { lista: on ? ["La lanzará el Centro " + x.horario + ".", "Cada vez gasta cuota de la suscripción de Claude, poca si no hay fotos."] : ["Dejará de lanzarse sola. A mano y dentro de las rutinas sigue funcionando."] });
  if (!r) return;
  if (r.status === 200) toast("Horario " + (r.json.programado ? "encendido" : "apagado") + ": " + x.nombre + ".");
  else toast(r.json.error || "No se pudo cambiar el horario", true);
  await refrescar(); pinta();
}

/* Interruptor de un flujo (C-SW-FLUJO) */
async function cambiaSw(x) {
  if (x.publicado === null) { toast("Aún no se ha leído este flujo de n8n: espera a la siguiente lectura.", true); return; }
  const on = !x.publicado;
  let aceptar = false;
  let riesgo = null;
  const lista = [];
  if (on && (x.borrador_distinto || x.borrador_distinto === null)) {
    const dudoso = x.borrador_distinto === null;
    const ok = await confirma(dudoso ? "No se sabe qué versión estaba publicada" : "Este flujo tiene cambios sin publicar",
      dudoso ? "El Centro no ha visto nunca este flujo encendido, y n8n no dice qué versión tenía publicada. Encenderlo publicará la versión guardada en n8n. Si alguien la ha cambiado, esos cambios pasan a producción."
        : "Encenderlo pondrá en producción el borrador guardado en n8n, no la última versión publicada. Hazlo solo si sabes qué cambió.",
      "Encender publicando la versión guardada");
    if (!ok) return;
    aceptar = true;
    riesgo = "Publica la versión guardada en n8n: lo que no estuviera publicado pasa a producción.";
  }
  if (on) lista.push("Correrá a su hora: " + x.horario + ".");
  else lista.push("Apagado: no correrá y no saldrá «Sin señal» por él.");
  if (!on && x.id === "transcripciones.cola") lista.push("La pestaña Enviar dejará de funcionar.");
  if (!on && ["moneys.lanzador", "cerveza.centro-mando-tg"].includes(x.id)) lista.push("El bot de Telegram dejará de responder.");
  const r = await conHuella((permiso) => api("POST", "/api/flujos/" + encodeURIComponent(x.id) + "/interruptor", { encender: on, aceptar_borrador: aceptar },
    permiso ? { "X-Permiso": permiso } : {}), (on ? "Encender " : "Apagar ") + x.nombre, { riesgo, lista });
  if (!r) return;
  if (r.status === 200) toast((r.json.publicado ? "Encendido" : "Apagado") + ": " + x.nombre + ". Lo dice n8n al releer.");
  else if (r.status === 409) toast(r.json.detalle || "Tiene cambios sin publicar", true);
  else toast(r.json.error || "n8n no aplicó el cambio: el flujo queda como estaba.", true);
  await refrescar(); pinta();
}
function confirma(titulo, texto, si) {
  return new Promise((res) => {
    capa(cabCapa(titulo, null), h("div", { class: "riesgo", text: texto }),
      h("div", { class: "botonera" }, h("button", { class: "btn btn--peligro", type: "button", text: si, onclick: () => { res(true); capaEl._alCerrar = null; cierraCapa(); } }),
        h("button", { class: "btn btn--sec", type: "button", text: "Cancelar", autofocus: true, onclick: () => { res(false); cierraCapa(); } })));
    capaEl._alCerrar = () => res(false);
  });
}

/* Interruptor de «todos» (C-SW-TODOS) */
async function cambiaTodos(ambito) {
  const e = S.mandos.todos[ambito];
  const encender = e.estado !== "encendido";
  const grupo = Object.values(S.mandos.proyectos).flatMap((d) => d.flujos).filter((x) => x.en_todos && (ambito === "global" || x.proyecto === ambito));
  const cambian = grupo.filter((x) => encender ? x.publicado !== true : x.publicado === true);
  const excluidos = encender ? cambian.filter((x) => x.borrador_distinto || (x.publicado === false && x.borrador_distinto === null)) : [];
  const van = cambian.filter((x) => !excluidos.includes(x));
  const nombre = ambito === "global" ? "todos los proyectos" : PROY[ambito].n;
  if (!van.length) { toast("Nada que " + (encender ? "encender" : "apagar") + (excluidos.length ? ": los que faltan tienen cambios sin publicar; hazlo uno a uno." : ": ya están así.")); return; }
  const riesgo = encender ? "Enciende " + van.length + " flujos de " + nombre + ": los programados empezarán a correr a su hora."
    : "Apaga " + van.length + " flujos de " + nombre + ": no correrán hasta que los enciendas. Se apagan primero las entradas.";
  const lista = van.map((x) => x.nombre).concat(excluidos.map((x) => "Excluido: " + x.nombre + (x.borrador_distinto ? " · tiene cambios sin publicar." : " · no se sabe qué versión estaba publicada.") + " Hazlo uno a uno."),
    ["Receptores y puente con candado: no cambian."]);
  const r = await conHuella((permiso) => api("POST", "/api/todos/" + ambito + "/interruptor", { encender }, permiso ? { "X-Permiso": permiso } : {}),
    (encender ? "Encender" : "Apagar") + " todos los flujos de " + nombre, { riesgo, lista });
  if (!r) return;
  if (r.status !== 200) { toast(r.json.error || "No se pudo aplicar", true); return; }
  const m = r.json.maestro;
  capa(cabCapa("Resultado"), h("p", { class: "mt2", text: m.texto }),
    h("div", {}, r.json.flujos.map((f) => h("div", { class: "fl" }, h("span", { class: "fl__b" }, h("span", { class: "fl__n", text: (item(f.id) || { nombre: f.id }).nombre })),
      h("span", { class: "fl__r " + (f.ok ? "ok-txt" : "ko-txt"), text: f.ok ? "✓ " + (encender ? "encendido" : "apagado") : "✗ " + f.motivo })))),
    r.json.reintentar.length ? h("div", { class: "botonera" }, h("p", { class: "motivo", text: "Nada se deshace ni se vuelve a aplicar solo. Lo que falló, por qué y cuándo queda en el Registro." })) : null);
  await refrescar(); pinta();
}

/* ───────── Rutinas: publicar una colección y RAMA LOTE completa (C-RUT) ───────── */
function rutina() { return S.rutinas && rutC && S.rutinas.find((r) => r.id === rutC.id); }
function pasosBarra(r) {
  const e = r.ejecucion;
  return h("div", { class: "pasos", role: "img", "aria-label": e ? "Paso " + (e.paso + 1) + " de " + r.pasos.length : "Pasos de la rutina" },
    r.pasos.map((_, i) => {
      let c = "";
      if (e && e.estado !== "cancelada") {
        if (i < e.paso || e.estado === "fin") c = e.parciales[i] ? "w" : "h";
        else if (i === e.paso) c = e.estado === "curso" ? "c" : e.estado === "parada" ? "f" : "";
      }
      return h("i", { class: c });
    }));
}
function rutinaBloque(r) {
  const conCol = r.parametros.length > 0;
  const e = r.ejecucion;
  let est;
  if (e && e.estado === "curso") est = tag("en_curso", "Paso " + (e.paso + 1) + " de " + r.pasos.length);
  else if (e && e.estado === "parada") est = tag("error", "Parada en el paso " + (e.paso + 1));
  else if (e && e.estado === "fin") est = e.parciales.some(Boolean) ? tag("revision", "Terminada con avisos") : tag("confirmado", "Terminada");
  else est = tag("programado", "Lista");
  return h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Rutina" }), h("i")), h("div", { class: "rut" },
    h("div", {}, h("span", { class: "rut__n", text: r.nombre }), h("p", { class: "rut__p", text: r.descripcion })),
    pasosBarra(r), h("div", {}, est, e && e.parametros.coleccion ? h("span", { class: "motivo", text: " · " + e.parametros.coleccion }) : null),
    h("button", { class: "btn btn--lanzar btn--grande", type: "button", onclick: () => abreRutina(r.id), text: e && e.estado === "curso" ? "Ver cómo va" : e && e.estado === "fin" ? "Ver el resultado" : (!e || e.estado === "cancelada") ? conCol ? "Publicar fotos de una colección" : "Lanzar RAMA LOTE completa" : "Abrir la rutina" }),
    h("p", { class: "motivo", text: "Un toque y una confirmación. Enciende lo que necesite y después lo deja como estaba." + (conCol ? " Tarda de 40 a 90 min: estimación sin medir (H0 y H2)." : "") })));
}
let rutC = null;
function abreRutina(id) {
  rutC = { id, col: null, chk: null, nueva: false };
  const r = rutina();
  if (!r) { rutC = null; return; }
  if (!r.ejecucion || r.ejecucion.estado === "cancelada") rutC.nueva = true;
  const panel = capa(h("div", { id: "rutc" }));
  capaEl._alCerrar = () => { rutC = null; };
  pintaRutina(panel);
  if (rutC.nueva && !r.parametros.length) compruebaRutina();
}
function paramsRutina(r) { return r.parametros.length ? { coleccion: rutC.col } : {}; }
async function compruebaRutina() {
  const r = rutina();
  rutC.chk = null; pintaRutina();
  const c = await api("POST", "/api/rutinas/" + r.id + "/comprobar", { parametros: paramsRutina(r) });
  if (!rutC || rutC.id !== r.id) return;
  rutC.chk = c.status === 200 ? c.json.datos : { comprobaciones: [{ nivel: "ko", titulo: "No se pudo comprobar", texto: c.json.error || "", bloquea: true }], puede_empezar: false };
  pintaRutina();
}
function rutinaOtraVez() { rutC.nueva = true; rutC.col = null; rutC.chk = null; if (rutina().parametros.length) pintaRutina(); else compruebaRutina(); }
async function pintaRutina() {
  const caja = $("rutc");
  if (!caja || !rutC) return;
  const r = rutina();
  const e = r.ejecucion;
  const nueva = rutC.nueva;
  const cuerpo = [h("div", { class: "capa__h" }, h("h2", { text: r.nombre }), h("button", { class: "btn btn--ghost", type: "button", onclick: cierraCapa, text: e && e.estado === "curso" && !nueva ? "Seguir en segundo plano" : "Cerrar" }))];
  if (nueva) {
    const p = r.parametros[0];
    if (p) cuerpo.push(h("span", { class: "lab", text: "1 · ¿De qué colección?" }),
      h("div", { class: "opciones" }, p.valores.map((v) => h("button", { class: "op", type: "button", "aria-pressed": String(rutC.col === v), text: v, onclick: () => { rutC.col = v; compruebaRutina(); } }))));
    else cuerpo.push(h("p", { class: "prosa", text: r.descripcion }));
    if (rutC.col || !p) {
      cuerpo.push(h("span", { class: "lab mt2", text: (p ? "2 · " : "") + "Comprobación previa" }));
      if (!rutC.chk) cuerpo.push(h("p", { class: "motivo", text: "Comprobando…" }));
      else {
        cuerpo.push(h("div", {}, rutC.chk.comprobaciones.map((c) => h("div", { class: "chk" }, h("span", { class: c.nivel === "ok" ? "ok" : c.nivel === "ko" ? "ko" : "av2", text: c.nivel === "ok" ? "✓" : c.nivel === "ko" ? "✗" : "!" }),
          h("span", {}, h("b", { text: c.titulo }), h("br"), c.texto)))));
        cuerpo.push(h("p", { class: "prosa", text: "Las piezas dudosas no llegan a la web: se quedan en Protocolo. Al terminar te suena un aviso." }));
        cuerpo.push(h("button", { class: "btn btn--lanzar btn--grande", type: "button", disabled: !rutC.chk.puede_empezar, onclick: empezarRutina }, ico("dedo"), "Confirmar y empezar"));
      }
    }
  } else {
    const titulo = { curso: "En curso · paso " + (e.paso + 1) + " de " + r.pasos.length, parada: "Parada en el paso " + (e.paso + 1), fin: "Listo", cancelada: "Cancelada" }[e.estado];
    cuerpo.push(h("div", { class: "fl" }, h("b", { text: titulo + (e.parametros.coleccion ? " · " + e.parametros.coleccion : "") }), h("span", { class: "motivo", text: "desde " + fmtH(e.desde) })), pasosBarra(r));
    cuerpo.push(h("div", {}, r.pasos.map((p, i) => {
      let cls = "", icono = String(i + 1), d = p.detalle || p.proceso;
      if (i < e.paso || e.estado === "fin") { cls = e.parciales[i] ? "paso--w" : "paso--h"; icono = e.parciales[i] ? "!" : "✓"; d = e.textos[i] || "Hecho"; }
      if (i === e.paso && e.estado === "curso") { cls = "paso--c"; icono = "…"; d = e.textos[i] || "Empezando"; }
      if (i === e.paso && e.estado === "parada") { cls = "paso--f"; icono = "✗"; d = e.textos[i]; }
      return h("div", { class: "paso " + cls }, h("span", { class: "paso__i", text: icono }), h("span", {}, h("span", { class: "paso__n", text: p.nombre }), h("br"), h("span", { class: "paso__d", text: d })), h("span"));
    })));
    if (e.estado === "curso") cuerpo.push(h("p", { class: "motivo", text: "Sin porcentajes: cada paso dice en qué va y, al acabar, cuántas procesó." }),
      h("button", { class: "btn btn--sec", type: "button", text: "Cancelar la rutina", onclick: async () => { await api("POST", "/api/rutinas/ejecuciones/" + e.id + "/cancelar"); await refrescar(); pinta(); pintaRutina(); } }),
      h("p", { class: "motivo", text: "Cancelar no lanza el paso siguiente; lo que ya corre termina solo." }));
    if (e.estado === "parada") cuerpo.push(h("div", { class: "res res--ko" }, h("b", { text: "La rutina se ha parado" }), h("span", { text: (e.motivo || "") + ". Lo hecho no se deshace." })),
      h("button", { class: "btn btn--lanzar btn--grande", type: "button", text: "Reintentar desde este paso", onclick: async () => {
        const x = await conHuella((permiso) => api("POST", "/api/rutinas/ejecuciones/" + e.id + "/reintentar", {}, permiso ? { "X-Permiso": permiso } : {}), "Reintentar la rutina desde el paso " + (e.paso + 1));
        if (x && x.status !== 202) toast(x.json.error || "No se pudo reintentar", true);
        await refrescar(); pinta(); abreRutina(r.id);
      } }),
      h("button", { class: "btn btn--ghost", type: "button", text: "Dejarlo para luego", onclick: cierraCapa }));
    if (e.estado === "fin") {
      const s = e.sumas;
      cuerpo.push(h("div", { class: "res " + (e.parciales.some(Boolean) ? "res--av" : "res--ok") }, h("b", { text: "Listo: " + (s[s.length - 1] || 0) + " piezas en la web" }),
        h("span", { text: r.pasos.map((p, i) => s[i] ? p.nombre + ": " + s[i] : null).filter(Boolean).join(" · ") + (e.parciales.some(Boolean) ? ". Lo que quedó a medias está en Avisos y en Protocolo." : ".") })),
      h("a", { class: "btn btn--lanzar btn--grande", href: PROY.cerveza.link[1], target: "_blank", rel: "noopener noreferrer", text: "Abrir la web" }),
      h("button", { class: "btn btn--ghost", type: "button", text: "Volver a empezar", onclick: rutinaOtraVez }));
    }
    if (e.estado === "cancelada") cuerpo.push(h("p", { class: "prosa", text: "No se lanzó el paso siguiente. Lo hecho se queda." }),
      h("button", { class: "btn btn--ghost", type: "button", text: "Volver a empezar", onclick: rutinaOtraVez }));
  }
  vacia(caja, cuerpo);
}
async function empezarRutina() {
  const r = rutina();
  const params = paramsRutina(r);
  const x = await conHuella((permiso) => api("POST", "/api/rutinas/" + r.id + "/empezar", { parametros: params }, permiso ? { "X-Permiso": permiso } : {}),
    params.coleccion ? "Publicar las fotos de " + params.coleccion : r.nombre, { lista: [r.pasos.map((p) => p.nombre).join(" → ") + ".", "Una sola confirmación para toda la rutina. Enciende lo que necesite y después lo deja como estaba."] });
  if (!x) { abreRutina(r.id); return; }
  if (x.status !== 202) { toast(x.json.error || "No se pudo empezar", true); return; }
  await refrescar(); pinta();
  abreRutina(r.id);
}

/* ───────── Vista: Avisos (C-AV-PEST) ───────── */
function vAvisos() {
  if (!S.avisos) return cargando();
  const todos = S.avisos.avisos.filter((a) => S.proy === "todos" || a.proyecto === S.proy || a.proyecto === null);
  const tipos = [...new Set(todos.map((a) => a.tipo))];
  const filtro = (activo, txt, fn) => h("button", { class: "cnt", type: "button", "aria-pressed": String(activo), text: txt, onclick: fn });
  const l = todos.filter((a) => S.avTipo === "todos" || a.tipo === S.avTipo);
  const out = [h("div", { class: "afil", role: "group", "aria-label": "Filtrar avisos" },
    filtro(S.avVer === "sin", "Sin resolver", () => { S.avVer = "sin"; refrescar().then(pinta); }),
    filtro(S.avVer === "todos", "Todos", () => { S.avVer = "todos"; refrescar().then(pinta); }),
    filtro(S.avTipo === "todos", "Cualquier tipo", () => { S.avTipo = "todos"; pinta(); }),
    tipos.map((t) => filtro(S.avTipo === t, t, () => { S.avTipo = t; pinta(); })))];
  if (!l.length) out.push(h("div", { class: "vacio" }, h("b", { text: "Nada pendiente" }), h("p", { text: "Ningún aviso sin resolver con este filtro." })));
  else out.push(h("div", { class: "tabla" }, l.map((a) => h("button", { class: "aviso aviso--" + a.estado + (a.grave ? " aviso--grave" : "") + " " + railDe(a.proyecto), type: "button", onclick: () => abreAviso(a) },
    h("span", { class: "aviso__p" }), h("span", { class: "aviso__t", text: a.titulo }), h("span", { class: "aviso__h", text: fmtH(a.actualizado) }), h("span"),
    h("span", { class: "aviso__m", text: (a.proyecto ? PROY[a.proyecto].n : "Centro") + " · " + a.estado + (a.suena ? " · suena" : " · no suena") + (a.resuelto_como ? " · " + a.resuelto_como : "") }),
    h("span", { class: "aviso__k" }, a.tipo === "Sin señal" ? h("span", { class: "st st--alarma", text: "Sin señal" }) : h("span", { class: "ej", text: a.tipo }))))));
  out.push(h("p", { class: "motivo mt", text: "Un error se resuelve solo cuando la siguiente ejecución del mismo proceso termina bien. Una revisión, nunca sola. Los repetidos en 30 min se agrupan en uno." }),
    h("div", { class: "f__a mt" }, h("button", { class: "btn btn--sec", type: "button", text: "Qué suena y qué no", onclick: () => abrePrefs("avisos") })));
  return out;
}
async function abreAviso(a) {
  if (a.estado === "nuevo") { api("POST", "/api/avisos/" + a.id, { estado: "visto" }).then(() => refrescar().then(pinta)); }
  const m = a.proceso ? item(a.proceso) : null;
  const acc = h("div", { class: "botonera" });
  if (m && m.lanzable && a.estado !== "resuelto" && ["Error de n8n", "Error de Claude", "Sin señal"].includes(a.tipo)) acc.append(h("button", { class: "btn btn--lanzar", type: "button", onclick: () => { cierraCapa(); lanzar(m, true); } }, ico("play"), "Reintentar"));
  if (m && m.interruptor === "normal") acc.append(h("button", { class: "btn btn--sec", type: "button", text: "Ir al interruptor", onclick: () => irAlInterruptor(m.id) }));
  if (a.boton === "rutina") acc.append(h("button", { class: "btn btn--sec", type: "button", text: "Abrir la rutina", onclick: () => { irVista("mandos"); abreRutina((a.proceso || "").replace(/^rutina\./, "")); } }));
  if (a.boton === "protocolo") acc.append(h("button", { class: "btn btn--lanzar", type: "button", text: "Ver Protocolo", onclick: () => irVista("protocolo") }));
  if (a.boton === "salud") acc.append(h("button", { class: "btn btn--sec", type: "button", text: "Ver la salud de los motores", onclick: abreSalud }));
  if (a.tipo === "Acceso") acc.append(h("button", { class: "btn btn--sec", type: "button", text: "Ver las llaves", onclick: () => abrePrefs() }));
  if (a.boton === "revision") return abreRevision(a);
  acc.append(a.estado === "resuelto"
    ? h("button", { class: "btn btn--ghost", type: "button", text: "Reabrir", onclick: async () => { await api("POST", "/api/avisos/" + a.id, { estado: "nuevo" }); cierraCapa(); await refrescar(); pinta(); } })
    : h("button", { class: "btn btn--ghost", type: "button", text: "Marcar resuelto", onclick: async () => { await api("POST", "/api/avisos/" + a.id, { estado: "resuelto" }); cierraCapa(); await refrescar(); pinta(); toast("Resuelto a mano. Queda en el Registro."); } }));
  capa(cabCapa(a.tipo), h("p", { class: "mt2", text: a.titulo }), a.detalle ? h("p", { class: "prosa", text: a.detalle }) : null,
    h("div", { class: "kv" }, h("span", { text: "Proyecto" }), h("b", { text: a.proyecto ? PROY[a.proyecto].n : "Centro" }),
      h("span", { text: "Cuándo" }), h("b", { text: fmtDia(a.creado) + " " + fmtH(a.creado) + (a.n > 1 ? " · " + a.n + " veces, la última a las " + fmtH(a.actualizado) : "") }),
      h("span", { text: "Suena" }), h("b", { text: a.suena ? "sí" : "no" }), a.resuelto_como ? [h("span", { text: "Estado" }), h("b", { text: a.resuelto_como })] : null),
    acc);
}

/* Revisión de Nieto (P16, C-REV): se cierra «buena» o «rechazada», nunca sola */
async function abreRevision(a) {
  const r = await api("GET", "/api/revisiones");
  const rv = r.status === 200 ? r.json.revisiones.find((x) => x.aviso_id === a.id) : null;
  if (!rv) { toast("No encuentro la revisión de este aviso", true); return; }
  const abierta = ["abierta", "vista"].includes(rv.estado);
  const msg = h("p", { class: "motivo ko-txt", role: "alert" });
  const nota = h("textarea", { maxlength: 500, rows: 3, "aria-label": "Nota", placeholder: "Qué está mal (sin importes ni datos de Splitwise)" });
  const cierra = async (resultado) => {
    msg.textContent = "";
    const x = await api("POST", "/api/revisiones/" + rv.id + "/cerrar", { resultado, nota: nota.value });
    if (x.status !== 200) { msg.textContent = x.json.error || "No se pudo cerrar"; return; }
    cierraCapa(); toast(resultado === "buena" ? "Dada por buena. Ya se puede lanzar lo siguiente." : "Rechazada. Queda en el Registro.");
    await refrescar(); pinta();
  };
  capa(cabCapa("Revisión"), h("p", { class: "mt2", text: rv.titulo }),
    h("div", { class: "kv" }, h("span", { text: "Abierta" }), h("b", { text: fmtDia(rv.abierta_en) + " " + fmtH(rv.abierta_en) }),
      h("span", { text: "Estado" }), h("b", { text: rv.estado + (rv.nota ? " · " + rv.nota : "") })),
    rv.mirar.length ? [h("span", { class: "lab", text: "Dónde mirar" }), h("ul", {}, rv.mirar.map((t) => h("li", { text: t })))] : null,
    rv.execution_url ? h("p", {}, h("a", { href: rv.execution_url, target: "_blank", rel: "noopener", text: "Ver la ejecución en n8n" })) : null,
    abierta ? [h("p", { class: "motivo", text: "Mientras esté abierta, la guía no deja subir otro CSV ni ACTUALIZAR." }),
      h("label", { class: "lab" }, "Nota (obligatoria para rechazar)", nota),
      h("div", { class: "botonera" },
        h("button", { class: "btn btn--lanzar", type: "button", text: "Dar por buena", onclick: () => cierra("buena") }),
        h("button", { class: "btn btn--sec", type: "button", text: "Rechazar", onclick: () => cierra("rechazada") })), msg] : null);
}

/* ───────── Vista: Enviar (C-TRA-ENVIO) ───────── */
function origenDe(l) {
  if (!l) return "";
  if (/(^|\/\/|\.)(youtube\.com|youtu\.be)\//i.test(l)) return "YouTube";
  if (/(^|\/\/)(www\.)?(x|twitter)\.com\//i.test(l)) return "X";
  if (/^[a-zA-Z]:\\/.test(l) || l.startsWith("/")) return "Archivo local";
  if (/^https?:\/\//i.test(l)) return "Otro link";
  return "";
}
function vEnviar() {
  const E = S.enviar;
  const cola = item("transcripciones.cola");
  const apagado = cola && cola.publicado === false;
  const etiqueta = h("span", { class: "ej", hidden: !origenDe(E.link), text: origenDe(E.link) });
  const input = h("input", { id: "envLink", type: "url", inputmode: "url", placeholder: "https://youtu.be/…", autocomplete: "off", value: E.link, "aria-label": "Link para transcribir",
    oninput: (ev) => { E.link = ev.target.value; const o = origenDe(E.link); etiqueta.hidden = !o; etiqueta.textContent = o; if (E.estado !== "enviando") { E.estado = "reposo"; } } });
  const resultado = [];
  if (apagado) resultado.push(h("div", { class: "res res--ko" }, h("b", { text: "El flujo de Transcripciones está apagado" }), h("span", { text: "No recibirá nada hasta que lo enciendas." }),
    h("button", { class: "btn btn--sec", type: "button", text: "Ir a su interruptor", onclick: () => irAlInterruptor("transcripciones.cola") })));
  else if (E.estado === "ok") resultado.push(h("div", { class: "res res--ok" }, h("b", { text: "Aceptado: está en la cola" }), h("span", { text: E.msg })));
  else if (E.estado === "rechazado") resultado.push(h("div", { class: "res res--ko" }, h("b", { text: "Rechazado por n8n" }), h("span", { text: E.msg })));
  else if (E.estado === "error") resultado.push(h("div", { class: "res res--ko" }, h("b", { text: "No se ha enviado" }), h("span", { text: E.msg })));
  else if (E.estado === "repetido") resultado.push(h("div", { class: "res res--av" }, h("b", { text: "Este link lo enviaste " + fmtDia(E.enviadoEn).toLowerCase() + " a las " + fmtH(E.enviadoEn) }), h("span", { text: "¿Enviar otra vez?" }),
    h("div", { class: "f__a" }, h("button", { class: "btn btn--lanzar", type: "button", text: "Enviar otra vez", onclick: () => enviar(true) }), h("button", { class: "btn btn--ghost", type: "button", text: "No", onclick: () => { E.estado = "reposo"; E.link = ""; pinta(); } }))));
  const enviando = E.estado === "enviando";
  return h("div", { class: "env" },
    h("label", { class: "lab", for: "envLink", text: "Link para transcribir" }),
    h("div", { class: "env__c" }, input, h("button", { class: "btn btn--sec", type: "button", text: "Pegar", onclick: async () => {
      try { const t = await navigator.clipboard.readText(); E.link = t.trim(); pinta(); } catch (e) { toast("El navegador no deja leer el portapapeles: pega a mano.", true); }
    } })),
    h("div", {}, etiqueta),
    h("label", { class: "check" }, h("input", { type: "checkbox", checked: E.forzar, onchange: (ev) => { E.forzar = ev.target.checked; } }), "Forzar Whisper (no usar los subtítulos del vídeo)"),
    h("button", { class: "btn btn--lanzar btn--grande", type: "button", disabled: enviando || apagado, onclick: () => enviar(false) }, enviando ? "Enviando…" : [ico("enviar"), "Enviar a la cola"]),
    resultado,
    h("p", { class: "motivo", text: "Va al mismo webhook que el formulario de /entrada/, que sigue funcionando, con los mismos dos campos." }),
    h("div", { class: "blo mt2" }, h("div", { class: "blo__h" }, h("h2", { text: "Últimos envíos" }), h("i")),
      S.enviados && S.enviados.length ? h("div", { class: "log" }, S.enviados.map((x) => h("div", { class: "lg lg--fijo" }, h("time", { text: fmtH(x.en) }), h("span", {}, h("b", { text: x.entrada })), h("em", { text: x.resultado }))))
        : h("p", { class: "prosa", text: "Nada enviado todavía desde el Centro." })));
}
async function enviar(repetir) {
  const E = S.enviar;
  if (!E.link.trim()) { toast("Pega un link o una ruta.", true); return; }
  E.estado = "enviando"; pinta();
  const r = await api("POST", "/api/enviar", { entrada: E.link, forzar_whisper: E.forzar, repetir });
  if (r.status === 200) { E.estado = "ok"; E.msg = (r.json.origen || "Entrada") + " · estado " + (r.json.estado || "Pendiente") + " en la cola de Notion."; E.link = ""; }
  else if (r.status === 409 && r.json.error === "repetido") { E.estado = "repetido"; E.enviadoEn = r.json.enviado_en; }
  else if (r.status === 422) { E.estado = "rechazado"; E.msg = r.json.motivo; }
  else { E.estado = "error"; E.msg = r.json.detalle || r.json.error || "Sin respuesta"; }
  const x = await api("GET", "/api/enviar/ultimos"); if (x.status === 200) S.enviados = x.json.datos;
  pinta();
}

/* ───────── Vista: Registro (C-REG) ───────── */
function vRegistro() {
  if (!S.actividad) return cargando();
  const l = S.actividad.filter((x) => S.proy === "todos" || x.proyecto === S.proy || x.proyecto === null);
  if (!l.length) return h("div", { class: "vacio" }, h("b", { text: "Nada registrado todavía" }), h("p", { text: "Las ejecuciones y lo que hagas aparecerán aquí." }));
  const out = h("div", { class: "log" });
  let dia = "";
  const EV = { completado: "confirmado", sin_pendientes: "confirmado", fallido: "error", parcial: "revision", iniciado: "en_curso", esperando: "en_curso", sin_senal: "sin_senal" };
  for (const x of l) {
    const d = fmtDia(x.en);
    if (d !== dia) { dia = d; out.append(h("div", { class: "log__d lab", text: d })); }
    const estado = x.tipo === "accion" ? h("span", { class: "ej", text: "tú" }) : tag(EV[x.estado] || "programado");
    out.append(h("div", { class: "lg lg--fijo" }, h("time", { text: fmtH(x.en) }),
      h("span", {}, h("b", { text: x.titulo }), h("em", { text: " · " + (x.proyecto ? PROY[x.proyecto].n.toLowerCase() : "centro") + (x.texto ? " · " + x.texto : "") + (x.procesados ? " · " + x.procesados + " procesados" : "") })), h("span", {}, estado)));
  }
  return [out, h("p", { class: "motivo mt", text: "Es historia: sin botones de acción. Se guarda 90 días. De MONEYS, sin detalle." })];
}

/* ───────── Vista: Protocolo de Cerveza (C-CER-PROT) ───────── */
const hace = (iso) => {
  if (!iso) return "nunca";
  const m = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
  return m < 1 ? "ahora mismo" : m < 60 ? "hace " + m + " min" : fmtDia(iso).toLowerCase() + " a las " + fmtH(iso);
};
const dias = (n) => n === 0 ? "desde hoy" : n === 1 ? "lleva 1 día" : "lleva " + n + " días";
async function protoVistos() {
  const cods = ((S.protocolo && S.protocolo.codigos) || []).filter((x) => x.nuevo).map((x) => x.code_item);
  if (!cods.length) return;
  S.protocolo.codigos.forEach((x) => { x.nuevo = false; });
  S.protocolo.nuevos = 0;
  await api("POST", "/api/protocolo/visto", { codigos: cods });
}
async function protoLeer(boton) {
  boton.disabled = true;
  const antes = S.protoLeido;
  const r = await api("POST", "/api/protocolo/leer");
  if (r.status !== 202) { boton.disabled = false; toast("No se pudo pedir la lectura", true); return; }
  toast("Pedido: el Centro lee el Sheet en menos de un minuto.");
  for (let i = 0; i < 16 && S.vista === "protocolo"; i++) {
    await new Promise((ok) => setTimeout(ok, 5000));
    const x = await api("GET", "/api/protocolo");
    if (x.status === 200 && (x.json.leido_en !== antes || (x.json.datos.error && !x.json.datos.pedido))) break;
  }
  await refrescar(); pinta();
}
function vProtocolo() {
  const d = S.protocolo;
  if (!d) return cargando();
  if (S.protoFuente === "sin_dato") return h("div", { class: "vacio" }, h("b", { text: "El Centro todavía no lee el Sheet" }),
    h("p", { text: d.error ? "El último intento falló: " + d.error + "." : "Falta darle la cuenta de servicio que ya usa Cerveza (poner_sheets.sh). Solo pedirá permiso de lectura." }));
  const out = [h("div", { class: "prot__h" },
    h("p", {}, h("b", { text: d.por_revisar + (d.por_revisar === 1 ? " código" : " códigos") }), d.nuevos ? h("span", { class: "st st--curso", text: d.nuevos + (d.nuevos === 1 ? " nuevo" : " nuevos") }) : null,
      h("span", { class: "motivo", text: "Sheet leído " + hace(S.protoLeido) })),
    h("div", { class: "f__a" }, d.nuevos ? h("button", { class: "btn btn--ghost", type: "button", text: "Marcar como vistos", onclick: () => protoVistos().then(pinta) }) : null,
      h("button", { class: "btn btn--sec", type: "button", disabled: d.pedido, text: d.pedido ? "Leyendo…" : "Actualizar ahora", onclick: (ev) => protoLeer(ev.currentTarget) }),
      h("a", { class: "btn btn--sec", href: d.url_hoja, target: "_blank", rel: "noopener noreferrer", text: "Abrir el Sheet" })))];
  if (S.protoFuente === "viejo") out.push(h("div", { class: "franja-est franja-est--ko" }, h("b", { text: "No puedo leer el Sheet" }),
    h("span", { text: (d.error ? d.error + ". " : "") + "Esto es lo último que leí bien, " + hace(S.protoLeido) + "." })));
  if (!d.codigos.length) out.push(h("div", { class: "vacio" }, h("b", { text: "Ningún código en protocolo" }), h("p", { text: "No hay piezas pendientes de identificar ni de revisar." })));
  for (const gr of d.grupos) {
    const l = d.codigos.filter((x) => x.grupo === gr.k);
    if (l.length) out.push(h("div", { class: "gh" }, h("h2", { class: "lab", text: gr.nombre }), h("i"), h("span", { class: "lab", text: l.length })),
      h("div", { class: "tabla" }, l.map((x) => protoFila(x, gr))));
  }
  const raros = Object.entries(d.desconocidos);
  if (raros.length) out.push(h("div", { class: "franja-est" }, h("b", { text: "Estados que no conozco" }),
    h("span", { text: raros.map(([e, n]) => "«" + e + "» (" + n + ")").join(", ") + ". Ningún flujo los recoge: suele ser una errata en el Sheet." })));
  if (d.salidos.length) out.push(h("div", { class: "gh" }, h("h2", { class: "lab", text: "Salieron en los últimos 30 días" }), h("i"), h("span", { class: "lab", text: d.salidos.length })),
    h("div", { class: "tabla" }, d.salidos.map((x) => protoFila(x, null))));
  out.push(h("p", { class: "motivo mt", text: "El Centro solo lee: el estado se cambia en el Sheet, o lo cambia un flujo. Lee cada 10 minutos." }));
  return out;
}
function protoFila(x, gr) {
  const k = "proto:" + x.code_item, ab = S.abierto.has(k);
  const marca = [x.marca, x.coleccion].filter(Boolean).join(" · ");
  const estado = x.salio_en ? h("span", { class: "st st--ok", text: "salió" }) : x.nuevo ? h("span", { class: "st st--curso", text: "nuevo" }) : x.errata ? h("span", { class: "ej", title: "En el Sheet pone «" + x.estado + "»", text: "errata" }) : null;
  return h("div", { class: "fila p-cerveza" + (x.salio_en ? " fila--off" : "") },
    h("button", { class: "f__sum prot__f", type: "button", "aria-expanded": String(ab), onclick: () => { ab ? S.abierto.delete(k) : S.abierto.add(k); pinta(); } },
      h("span", { class: "f__e" }, estado), h("span", { class: "f__n" }, x.code_item, h("em", { text: x.nombre ? " · " + x.nombre : "" })),
      h("span", { class: "f__m", text: marca || "sin marca" }),
      h("span", { class: "f__h", text: x.salio_en ? x.estado_salida : x.desde_antes ? "de antes del Centro" : dias(x.dias) }), h("span", { class: "f__g", text: ab ? "cerrar" : "abrir" })),
    ab ? h("div", { class: "f__x" },
      gr ? [h("p", { class: "prosa", text: "Por qué suele estar aquí: " + gr.causa }), h("p", { class: "prosa", text: "Qué hacer: " + gr.que_hacer })] : null,
      x.errata ? h("p", { class: "prosa", text: "En el Sheet pone «" + x.estado + "», una errata de «pendiente_revision»: ningún flujo la reconoce." }) : null,
      x.reentradas ? h("p", { class: "motivo", text: "Ha vuelto a entrar " + x.reentradas + (x.reentradas === 1 ? " vez." : " veces.") }) : null,
      h("div", { class: "log" }, x.historial.map((e, i) => h("div", { class: "lg lg--fijo prot__l" }, h("time", { text: fmtDia(e.en) + " " + fmtH(e.en) }), h("span", { text: e.estado + (i === 0 && x.desde_antes ? " (ya estaba así en la primera lectura)" : "") })))),
      h("div", { class: "f__a" }, h("a", { class: "btn btn--lanzar", href: x.url, target: "_blank", rel: "noopener noreferrer", text: "Abrir su fila" }),
        x.foto ? h("a", { class: "btn btn--sec", href: x.foto, target: "_blank", rel: "noopener noreferrer", text: "Ver la foto" }) : h("span", { class: "motivo", text: "Sin foto en el Sheet" }))) : null);
}

/* ───────── Vista: la guía de MONEYS (C-MON-GUIA, C-MON-BLOQ, C-MON-DESBLOQ) ───────── */
const nombreMes = (m) => new Date(m + "-15T12:00:00Z").toLocaleDateString("es-ES", { month: "long", year: "numeric", timeZone: "UTC" }).replace(" de ", " ");
const FASE = { pendiente: ["Pendiente", "gris"], en_curso: ["En marcha", "curso"], por_revisar: ["Por revisar", "rev"], revisada: ["Revisada", "ok"], rehacer: ["Rehacer", "err"] };
async function cicloPost(ruta, cuerpo, bien) {
  const r = await api("POST", "/api/ciclo/" + ruta, cuerpo);
  if (r.status === 200) toast(bien); else toast(r.json.error || "No se pudo", true);
  await refrescar(); pinta();
}
function lanzaFase(f, mes) {
  const m = item(f.proceso);
  if (!m) { toast("No encuentro ese proceso", true); return; }
  if (f.proceso === "moneys.fase1") lanzar(m, false, null, mes);
  else lanzar(m, false, { mes: Number(mes.slice(5)), anio: Number(mes.slice(0, 4)) });
}
async function abreRevisionDe(id) {
  const r = await api("GET", "/api/revisiones");
  const rv = r.status === 200 ? r.json.revisiones.find((x) => x.id === id) : null;
  if (rv) abreRevision({ id: rv.aviso_id }); else toast("No encuentro esa revisión", true);
}
/* Saltar un bloqueo (P14): el riesgo a la vista, la huella, un solo uso y diez minutos */
function abreBloqueo(m, b, mes) {
  const puede = b.saltable && mes;
  capa(cabCapa("Bloqueado"), h("p", { class: "mt2", text: m.nombre + (mes ? " · " + nombreMes(mes) : "") }),
    h("p", { class: "prosa", text: b.motivo }), h("div", { class: "riesgo", text: b.riesgo }),
    h("div", { class: "botonera" },
      b.revision ? h("button", { class: "btn btn--lanzar", type: "button", text: "Abrir la revisión", onclick: () => { cierraCapa(); abreRevisionDe(b.revision); } }) : null,
      puede ? h("button", { class: "btn btn--peligro", type: "button", text: "Saltar el bloqueo", onclick: () => { cierraCapa(); saltaBloqueo(m, b, mes); } }) : null,
      h("button", { class: "btn btn--sec", type: "button", text: "Dejarlo", onclick: () => cierraCapa() })),
    puede ? h("p", { class: "motivo", text: "Saltarlo no lanza nada: da permiso para lanzarlo una sola vez en los diez minutos siguientes, y queda en el Registro." }) : null);
}
async function saltaBloqueo(m, b, mes) {
  if (!S.confirmaCon) await cargaAcceso();
  const r = await conHuella((permiso) => api("POST", "/api/ciclo/saltar", { proceso: m.id, mes, regla: b.regla }, permiso ? { "X-Permiso": permiso } : {}),
    "Saltar el bloqueo «" + b.motivo + "» para " + m.nombre, { riesgo: b.riesgo });
  if (!r) return;
  if (r.status === 200) toast("Desbloqueado hasta las " + fmtH(r.json.hasta) + ", una sola vez.");
  else toast(r.json.error || "No se pudo desbloquear", true);
  await refrescar(); pinta();
}
function vGuia() {
  const d = S.ciclo;
  if (!d) return cargando();
  const g = d.siguiente, out = [];
  const mesG = d.meses.find((x) => x.mes === g.mes), fG = mesG && mesG.fases.find((x) => x.id === g.fase);
  const acc = h("div", { class: "f__a" });
  if (g.tipo === "revisar" && fG && fG.revision) acc.append(h("button", { class: "btn btn--lanzar btn--grande", type: "button", text: "Abrir la revisión", onclick: () => abreRevisionDe(fG.revision) }));
  if (g.tipo === "cerrar") acc.append(h("button", { class: "btn btn--lanzar btn--grande", type: "button", text: "Cerrar " + mesG.nombre, onclick: () => cierraMes(mesG) }));
  out.push(h("div", { class: "guia__sig" }, h("span", { class: "lab", text: "Siguiente paso" }), h("p", { text: g.texto }), acc.childNodes.length ? acc : null));
  if (d.revision_sin_mes) out.push(h("div", { class: "franja-est" }, h("b", { text: "Hay una revisión abierta" }),
    h("span", { text: "«" + d.revision_sin_mes.titulo + "», de algo lanzado por Telegram. Bloquea hasta que la cierres." }),
    h("button", { class: "btn btn--sec", type: "button", text: "Abrirla", onclick: () => abreRevisionDe(d.revision_sin_mes.id) })));
  for (const m of d.meses) out.push(h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: m.nombre }), h("i"), h("span", { class: "lab", text: m.acabado ? m.completo ? "completo" : "abierto" : "en marcha" })),
    m.fases.map((f, i) => guiaFase(f, m, i, g)),
    m.juntas ? h("div", { class: "f__a" }, h("button", { class: "btn btn--sec", type: "button", disabled: m.juntas.bloqueos.some((b) => !b.saltado_hasta) || m.fases.some((f) => f.estado === "en_curso"), text: "Actualizar " + m.nombre.split(" ")[0] + " (consolidar y exportar)", onclick: () => lanzaFase(m.juntas, m.mes) })) : null,
    m.completo && m.acabado ? h("p", { class: "prosa mt2", text: d.cierre.replace("{mes}", m.nombre) }) : null));
  if (!d.meses.length) out.push(h("div", { class: "vacio" }, h("b", { text: "Ningún mes abierto" }), h("p", { text: "Todo está cerrado hasta " + d.ultimo_cerrado.nombre + "." })));
  if (d.sin_mes.length) out.push(h("div", { class: "blo" }, h("div", { class: "blo__h" }, h("h2", { text: "Lanzado por Telegram" }), h("i")),
    h("p", { class: "prosa", text: "n8n no dice de qué mes era, así que no cuenta en las fases de arriba. Si vale, dilo tú con «Está hecha»." }),
    h("div", { class: "log" }, d.sin_mes.map((x) => h("div", { class: "lg lg--fijo prot__l" }, h("time", { text: fmtDia(x.en) + " " + fmtH(x.en) }), h("span", { text: x.fase + " · " + x.estado }))))));
  out.push(h("div", { class: "guia__pie" }, h("p", { class: "motivo", text: "Último mes cerrado: " + d.ultimo_cerrado.nombre + ". La guía sabe lo que has lanzado desde el Centro y lo que le digas." }),
    d.ultimo_cerrado.reabrible ? h("button", { class: "btn btn--ghost", type: "button", text: "Reabrir " + d.ultimo_cerrado.nombre, onclick: async () => { if (await confirma("Reabrir " + d.ultimo_cerrado.nombre, "Vuelve a salir en la guía como mes abierto. No cambia nada en MONEYS.", "Reabrir")) cicloPost("cerrar-mes", { mes: d.ultimo_cerrado.mes, cerrado: false }, "Reabierto."); } }) : null));
  return out;
}
async function cierraMes(m) {
  if (await confirma("Cerrar " + m.nombre, S.ciclo.cierre.replace("{mes}", m.nombre), "Está cerrado")) cicloPost("cerrar-mes", { mes: m.mes, cerrado: true }, "Cerrado. La guía pasa al mes siguiente.");
}
function guiaFase(f, m, i, g) {
  const [txt, clase] = FASE[f.estado];
  const pendientes = f.bloqueos.filter((b) => !b.saltado_hasta), saltados = f.bloqueos.filter((b) => b.saltado_hasta);
  const toca = g.tipo !== "revisar" && g.mes === m.mes && g.fase === f.id;
  const proc = item(f.proceso), acc = h("div", { class: "f__a" });
  const etiqueta = f.proceso === "moneys.fase1" ? "Subir el CSV" : f.nombre.split(" · ").pop() + " " + m.nombre.split(" ")[0];
  if (f.estado === "en_curso") acc.append(h("button", { class: "btn btn--sec", type: "button", disabled: true, text: "En marcha" }));
  else if (f.revision) acc.append(h("button", { class: "btn btn--lanzar", type: "button", text: "Abrir la revisión", onclick: () => abreRevisionDe(f.revision) }));
  else acc.append(h("button", { class: "btn " + (toca ? "btn--lanzar" : "btn--sec"), type: "button", disabled: pendientes.length > 0, text: etiqueta, onclick: () => lanzaFase(f, m.mes) }));
  const dice = (valor, t, bien) => h("button", { class: "btn btn--ghost", type: "button", text: t, onclick: () => cicloPost("confirmar", { mes: m.mes, fase: f.id, valor }, bien) });
  if (f.estado !== "en_curso") {
    if (f.confirmado && f.fuente === "confirmado") acc.append(dice(null, "Quitar lo que dije", "Vuelve a contar lo que sabe el Centro."));
    else if (!f.hecha_en || f.estado === "pendiente") acc.append(dice("hecha", "Está hecha", "Apuntado: hecha y revisada."));
    else if (f.estado === "revisada") acc.append(dice("no_hecha", "No está hecha", "Apuntado: vuelve a estar pendiente."));
  }
  return h("div", { class: "paso paso--" + ({ revisada: "h", en_curso: "c", rehacer: "f", por_revisar: "w" }[f.estado] || "p") },
    h("span", { class: "paso__i", text: f.estado === "revisada" ? "✓" : i + 1 }),
    h("div", { class: "guia__f" }, h("span", { class: "paso__n", text: f.nombre }),
      h("span", { class: "paso__d", text: f.fuente === "confirmado" ? "Lo dijiste tú " + hace(f.en) : f.en ? "Última ejecución " + hace(f.en) : "Sin lanzar desde el Centro" }),
      f.nota ? h("span", { class: "paso__d", text: f.nota }) : null,
      f.revision ? null : pendientes.map((b) => h("div", { class: "bloq" }, h("b", { text: "Bloqueado" }), h("span", { text: b.motivo }),
        proc ? h("button", { class: "btn btn--ghost", type: "button", text: b.saltable ? "Ver el riesgo o saltarlo" : "Por qué", onclick: () => abreBloqueo(proc, b, m.mes) }) : null)),
      saltados.map((b) => h("p", { class: "motivo", text: "Desbloqueado hasta las " + fmtH(b.saltado_hasta) + ", una sola vez: " + b.motivo })),
      acc),
    h("span", { class: "st st--" + clase, text: txt }));
}
function abreMas() {
  capa(cabCapa("Más"), h("div", { class: "botonera" },
    ["guia", "protocolo", "registro"].map((k) => { const v = VISTAS.find((x) => x.k === k); return h("button", { class: "btn btn--sec btn--grande", type: "button", disabled: !vistaDisponible(k), text: v.t + (vistaDisponible(k) ? "" : " · solo en " + PROY[v.solo].n), onclick: () => irVista(k) }); }),
    h("button", { class: "btn btn--ghost btn--grande", type: "button", text: "Preferencias", onclick: () => abrePrefs() })));
}
function abreSalud() {
  const s = S.salud;
  const fila = (c, n, t, hora) => h("div", { class: "mot" }, h("i", { class: c }), h("span", {}, h("b", { text: n }), h("small", { text: t })), h("span", { class: "motivo", text: hora }));
  const col = { verde: "g", ambar: "a", rojo: "r", sin_dato: "n" };
  const txt = { verde: "responde", ambar: "1 fallo", rojo: "no responde", sin_dato: "aún sin comprobar" };
  capa(cabCapa("Salud de los motores"), h("p", { class: "prosa", text: "Cada sonda se comprueba cada minuto. Suena tras 2 fallos seguidos (el Sheet, tras 5)." }),
    s ? s.motores.map((m) => fila(col[m.estado], m.nombre, txt[m.estado], m.comprobado_en ? fmtH(m.comprobado_en) : "—")) : null,
    s ? fila(s.vigilante_vivo ? "g" : "r", "Vigilante del Centro", s.vigilante_vivo ? "latido reciente" : "el vigilante no responde", "") : null,
    fila("n", "Portátil", "sin agente todavía: la cola la recogerá cuando exista", ""),
    h("p", { class: "motivo", text: "Faltan las sondas del servidor (CPU, memoria, disco), certificados, Notion y Claude: próximamente. «Claude en línea» no existe: no hay forma de preguntarle a Claude si está vivo." }));
}
$("pie").addEventListener("click", abreSalud);

async function abrePrefs(seccion) {
  const [ll, rg] = await Promise.all([api("GET", "/api/acceso/llaves"), api("GET", "/api/preferencias/avisos")]);
  const seg = (valor, ops, al) => h("div", { class: "seg" }, ops.map(([v, t]) => h("button", { type: "button", "aria-pressed": String(valor === v), text: t, onclick: () => al(v) })));
  const tema = document.documentElement.getAttribute("data-theme") || "auto";
  const reglas = rg.status === 200 ? rg.json.datos : { reglas: [], silencio_nocturno: true };
  const llaves = ll.status === 200 ? ll.json.datos : { llaves: [], sesion_via: null };
  const cambiaRegla = async (k, v) => { await api("POST", "/api/preferencias/avisos", { regla: k, valor: v }); abrePrefs(seccion); };
  const avisosH = h("h3", { text: "Avisos: qué suena" });
  capa(cabCapa("Preferencias"),
    h("h3", { text: "Vista" }), h("span", { class: "lab", text: "Lista de procesos" }),
    seg(S.lista, [["tabla", "Tabla"], ["grupos", "Por estado"]], (v) => { S.lista = v; guarda("lista", v); pinta(); abrePrefs(); }),
    h("span", { class: "lab", text: "Densidad" }),
    seg($("app").dataset.den, [["normal", "Normal"], ["apretada", "Apretada"]], (v) => { $("app").dataset.den = v; guarda("den", v); abrePrefs(); }),
    h("span", { class: "lab", text: "Tema" }),
    seg(tema, [["auto", "Sistema"], ["dark", "Oscuro"], ["light", "Claro"]], (v) => { if (v === "auto") document.documentElement.removeAttribute("data-theme"); else document.documentElement.setAttribute("data-theme", v); guarda("tema", v); abrePrefs(); }),
    avisosH, h("p", { class: "prosa", text: "Vale para los avisos nuevos. De 23:00 a 08:00 solo suena lo grave. Los de acceso suenan siempre." }),
    h("div", { class: "regla" }, h("div", { class: "regla__n" }, h("b", { text: "Horas de silencio 23:00–08:00" })),
      seg(reglas.silencio_nocturno ? "si" : "no", [["si", "Activas"], ["no", "Desactivadas"]], (v) => cambiaRegla("silencio_nocturno", v))),
    reglas.reglas.map((r) => h("div", { class: "regla" }, h("div", { class: "regla__n" }, h("b", { text: r.n }),
      r.valor !== r.def ? h("button", { class: "btn btn--ghost btn--min", type: "button", text: "cambiada por ti · restablecer", onclick: () => cambiaRegla(r.k, null) }) : null),
    seg(r.valor, [["suena", "Suena"], ["silencio", "Silencio"], ["registro", "Solo registro"]], (v) => cambiaRegla(r.k, v)))),
    h("p", { class: "motivo", text: "El aviso en el móvil con la app cerrada (push) llega con la app instalable: próximamente (C-ARM-PWA). Hoy «suena» solo se marca en la pestaña." }),
    h("h3", { text: "Llaves de acceso" }),
    llaves.llaves.length ? h("div", { class: "kv" }, llaves.llaves.map((x) => [h("span", { text: x.nombre }),
      h("b", {}, "registrada " + fmtDia(x.creada).toLowerCase() + (x.ultima_vez ? " · usada " + fmtH(x.ultima_vez) : "") + " · ",
        h("button", { class: "btn btn--ghost btn--min", type: "button", text: "revocar", onclick: () => revocar(x) }))]))
      : h("p", { class: "prosa", text: "Ninguna llave registrada. La del Android se registra desde el propio móvil." }),
    OFRECE_LLAVE && llaves.confirma_con !== "llave" ? h("button", { class: "btn btn--sec", type: "button", text: "Registrar la llave de este móvil", onclick: () => abreRegistroLlave(false) }) : null,
    h("p", { class: "motivo", text: "Sesión de 30 días en este aparato, abierta con " + (llaves.sesion_via === "llave" ? "la llave" : "la contraseña") + ". Aquí confirmas con " + (llaves.confirma_con === "llave" ? "la huella." : "la contraseña. La huella se registra y se usa en el Android.") + " Revocar la llave de un móvil perdido se puede hacer desde aquí." }),
    PRUEBA ? h("button", { class: "btn btn--ghost", type: "button", text: "Olvidar las llaves de prueba de este navegador", onclick: () => { window.CENTRO_AUTENTICADOR_PRUEBA.borrar(); toast("Borradas del navegador. En el Centro siguen hasta que las revoques."); } }) : null,
    h("h3", { text: "Sesión" }),
    h("button", { class: "btn btn--sec", type: "button", text: "Cerrar la sesión en este aparato", onclick: async () => { await api("POST", "/api/acceso/salir"); cierraCapa(); muestraAcceso(); } }));
  if (seccion === "avisos") avisosH.scrollIntoView({ block: "start" });
}
async function revocar(x) {
  const r = await conHuella((permiso) => api("POST", "/api/acceso/llaves/" + encodeURIComponent(x.id) + "/revocar", {}, permiso ? { "X-Permiso": permiso } : {}),
    "Revocar la llave «" + x.nombre + "»", { lista: ["Esa llave dejará de entrar y de confirmar. Si es la última, solo quedará la contraseña."] });
  if (!r) return;
  if (r.status === 200) toast("Revocada: " + x.nombre); else toast(r.json.error || "No se pudo revocar", true);
  abrePrefs();
}

/* ───────── Arranque ───────── */
function reloj() { $("reloj").textContent = new Date().toLocaleString("es-ES", { weekday: "short", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Madrid" }); }
(function iniciar() {
  const tema = lee("tema", "auto");
  if (tema !== "auto") document.documentElement.setAttribute("data-theme", tema);
  $("app").dataset.den = lee("den", "normal");
  vacia($("btnPrefs"), ico("prefs"), h("span", { class: "lab lab--heredado", id: "prefsLab", text: "Preferencias" }));
  $("btnPrefs").addEventListener("click", () => abrePrefs());
  $("q").addEventListener("input", (e) => { S.q = e.target.value; pinta(); $("q").focus(); });
  window.addEventListener("hashchange", () => { const v = location.hash.slice(1); if (VISTAS.some((x) => x.k === v) && v !== S.vista) { S.vista = v; pinta(); } });
  reloj(); setInterval(reloj, 15000);
  cargaAcceso().then(() => refrescar()).then((ok) => {
    if (ok === false) return;
    $("app").hidden = false;
    pinta();
  });
  // Sin canal en vivo (SSE) todavía: se pregunta cada 5 s mientras la pestaña está a la vista (§ A1).
  // Solo se repinta si cambió lo que se ve (así no se pierde el foco ni parpadea); el pie, siempre.
  let firma = "";
  setInterval(async () => {
    if (document.hidden || !$("acceso").hidden) return;
    const ok = await refrescar();
    if (ok === false) return;
    const nueva = JSON.stringify([S.procesos, S.mandos, S.avisos, S.rutinas, S.error, S.fuente, S.actividad]);
    if (nueva !== firma && (S.vista !== "enviar" || S.enviar.estado !== "reposo")) { firma = nueva; pinta(); }
    else pintaPie();
    if (rutC && !rutC.nueva) pintaRutina();
  }, 5000);
})();
