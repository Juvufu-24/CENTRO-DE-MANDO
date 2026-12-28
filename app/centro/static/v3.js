// Centro de mando · interfaz v3 (INTERFAZ_V3.md): la base. Utilidades, datos, armazón y pintado.
// Orden de carga: v3-iconos, v3, v3-acceso, v3-dia, v3-hojas, v3-marcas, v3-vistas. Arranca al final, en v3-vistas.
// Todo texto que llega del servidor se pinta como texto (textContent), nunca como HTML (§ A20.10).
"use strict";

/* ───────── Utilidades ───────── */
const $ = (id) => document.getElementById(id);
const DATOS = document.body.dataset;
const LOCAL = DATOS.local === "1";
const PRUEBA = DATOS.prueba === "1";
const MODO = DATOS.modo;

function h(tag, props, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "text") e.textContent = String(v);
    // La CSP no deja estilos en línea en el HTML; las variables se ponen desde aquí: { vars: { "--n": 5 } }
    else if (k === "vars") for (const [n, x] of Object.entries(v)) e.style.setProperty(n, x);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (["hidden", "disabled", "checked", "autofocus", "required", "selected"].includes(k)) e[k] = true;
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
const vacia = (e, ...hijos) => { const f = document.createDocumentFragment(); agrega(f, hijos); e.replaceChildren(f); return e; };
const guarda = (k, v) => { try { localStorage.setItem("cm:" + k, JSON.stringify(v)); } catch (e) { /* sin almacenamiento */ } };
const lee = (k, d) => { try { const v = localStorage.getItem("cm:" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } };
const pl = (n, uno, varios) => n + " " + (n === 1 ? uno : varios);
const mayus = (t) => t ? t[0].toUpperCase() + t.slice(1) : "";
const punto = (t) => !t ? "" : /[.!?…]$/.test(t.trim()) ? t.trim() : t.trim() + ".";
const NUMEROS = ["Nada", "Una cosa", "Dos cosas", "Tres cosas", "Cuatro cosas", "Cinco cosas"];
const enumera = (l) => l.length < 2 ? l.join("") : l.slice(0, -1).join(", ") + " y " + l.at(-1);

/* Horas: siempre las de Madrid, y «ahora» es el del servidor */
const ZONA = "Europe/Madrid";
const ahora = () => Date.now() + S.desfase;
const fmtH = (iso) => iso ? new Date(iso).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit", timeZone: ZONA }) : "sin hora";
const claveDia = (t) => new Date(t).toLocaleDateString("sv-SE", { timeZone: ZONA });
function nombreDia(iso) {
  const k = claveDia(iso), n = ahora();
  if (k === claveDia(n)) return "hoy";
  if (k === claveDia(n - 864e5)) return "ayer";
  if (k === claveDia(n + 864e5)) return "mañana";
  return new Date(iso).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", timeZone: ZONA });
}
const fecha = (iso) => nombreDia(iso) + " a las " + fmtH(iso);
// Desde las 14:05 si es de hoy; si no, con su día
const desdeHora = (iso) => claveDia(iso) === claveDia(ahora()) ? "a las " + fmtH(iso) : fecha(iso);
function rato(ms) {
  const m = Math.max(1, Math.round(ms / 6e4));
  return m < 60 ? m + " min" : Math.floor(m / 60) + " h" + (m % 60 ? " " + (m % 60) + " min" : "");
}
const falta = (iso) => "en " + rato(new Date(iso) - ahora());
const nombreMes = (m) => new Date(m + "-15T12:00:00Z").toLocaleDateString("es-ES", { month: "long", timeZone: "UTC" });

/* ───────── Proyectos ───────── */
const PROY = {
  cerveza: { n: "Cerveza", v: "cerveza", l: "c" },
  moneys: { n: "MONEYS", v: "moneys", l: "m" },
  transcripciones: { n: "Transcribir", v: "transcribir", l: "t" },
  centro: { n: "Centro", v: null, l: null },
};
const LINEAS = ["cerveza", "moneys", "transcripciones"];
const ENLACE = { cerveza: ["Ver la web", DATOS.coleccion], moneys: ["Ver el panel", DATOS.panel] };
const MOTOR = { "n8n": "n8n", "claude-nube": "Claude, en la nube", "claude-portatil": "Claude, en el portátil", "servidor": "El servidor" };
function bola(proyecto, clase) {
  const p = PROY[proyecto] || PROY.centro;
  if (!p.l) return h("span", { class: "b centro " + (clase || "") }, emblema("marca", ""));
  const e = emblema("e-" + p.l, "b " + (clase || ""));
  e.removeAttribute("aria-hidden"); e.setAttribute("role", "img"); e.setAttribute("aria-label", p.n);
  return e;
}

/* ───────── Tema: siempre claro al abrir, salvo que Nieto elija otro (§ 6, C-2) ───────── */
// Clave propia («v3:tema»): lo elegido en la interfaz de antes no cuenta aquí.
const TEMAS = [["light", "Claro"], ["dark", "Oscuro"], ["sistema", "El del móvil"]];
function ponTema(t) {
  const v = TEMAS.some(([k]) => k === t) ? t : "light";
  document.documentElement.dataset.tema = v;
  return v;
}
ponTema(lee("v3:tema", "light"));

/* ───────── Estado ───────── */
const VISTAS = [["hoy", "Hoy"], ["mandos", "Mandos"], ["avisos", "Avisos"], ["registro", "Registro"]];
const DE_PROYECTO = { cerveza: "cerveza", moneys: "moneys", transcribir: "transcripciones" };
const ALIAS = { procesos: "hoy", protocolo: "cerveza", guia: "moneys", enviar: "transcribir" };
const vistaDe = (hash) => { const v = ALIAS[hash] || hash; return DE_PROYECTO[v] || VISTAS.some(([k]) => k === v) ? v : null; };
const S = {
  v: vistaDe(location.hash.slice(1)) || "hoy",
  tab: { cerveza: "errores", moneys: "ciclo", transcribir: "links" },
  x: new Map(),  // cada proceso: lo de Mandos y su estado
  procesos: null, mandos: null, avisos: null, salud: null, rutinas: null, dia: null, ciclo: null, revisiones: null,
  marcas: null, marcasLeido: null, marcasFuente: null, protocolo: null, protoLeido: null, protoFuente: null, actividad: null, enviados: null, reglas: null, llaves: null,
  confirmaCon: null, desfase: 0, fuente: null, leido: null, buena: null, corte: "cargando",
  ocupado: new Set(), entero: false, avVer: "sin", avTipo: "todos", grupo: "todas", mes: null,
  rut: {}, envio: { link: "", forzar: false, estado: "reposo", msg: "", en: null }, sucio: false,
};
const X = (id) => S.x.get(id);
const corto = (id) => X(id) ? X(id).corto : id;
// Los textos del servidor llevan el nombre de n8n; en la pantalla, el corto
function llano(t) {
  if (!t) return "";
  for (const x of [...S.x.values()].filter((i) => i.nombre !== i.corto && i.nombre.length > 5).sort((a, b) => b.nombre.length - a.nombre.length)) t = t.split(x.nombre).join(x.corto);
  return t;
}

/* ───────── API ───────── */
async function api(metodo, url, cuerpo, cabeceras) {
  let r;
  try {
    r = await fetch(url, {
      method: metodo, credentials: "same-origin",
      headers: Object.assign({ "Content-Type": "application/json" }, cabeceras || {}),
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
  } catch (e) {
    return { status: 0, json: { error: "Sin conexión con el Centro" } };
  }
  let json = null;
  try { json = await r.json(); } catch (e) { json = {}; }
  if (r.status === 401 && !url.startsWith("/api/acceso/")) muestraAcceso();
  return { status: r.status, json: json || {} };
}
const conPermiso = (p) => p ? { "X-Permiso": p } : {};
const motivoDe = (r, defecto) => mayus(punto(llano(r.json.detalle || r.json.error || defecto)));

/* ───────── Qué se puede tocar ahora mismo ───────── */
// Con el dato viejo o sin conexión no se enciende ni se lanza nada. El modo lo hace cumplir el servidor.
const puedeEncender = () => !S.corte && MODO !== "lectura";
const puedeLanzar = () => !S.corte && MODO === "completo";
const puedeApuntar = () => S.corte !== "red" && S.corte !== "centro" && S.corte !== "cargando";
// Por qué no se puede lanzar este, o null si se puede
function porqueNo(x) {
  if (x.motor === "claude-portatil") return "Corre en el portátil, y hoy no hay nada que recoja esa cola. Se lanza desde el portátil.";
  if (!x.lanzable) return mayus(punto(x.motivo_no || "No se lanza desde aquí"));
  if (x.sin_conectar) return mayus(punto(x.sin_conectar));
  if (x.estado === "en_curso") return "Ya está en curso.";
  if (x.publicado === false) return "Está apagado. Enciéndelo para poder lanzarlo.";
  return null;
}
// Cuándo sale. Lo que no tiene hora: o lo lanza Nieto, o lo llama otro
const cuandoSale = (x) => !/^sin hora/.test(x.horario) ? x.horario : x.lanzable || x.motor !== "n8n" ? "cuando tú lo lanzas" : "cuando lo llaman";
const tieneBoton = (x) => x.lanzable && x.motor !== "claude-portatil";
const saleSolo = (x) => x.motor === "n8n" ? x.publicado !== false : x.programado === true;

/* ───────── Franjas de estado (§ 4.10) ───────── */
// Roja: algo no contesta o el dato es viejo. Gris: solo informa.
const FRANJAS = new Map();
const ORDEN_FRANJAS = ["conexion", "vigilante", "modo", "local"];
function franja(clave, datos) {
  const antes = JSON.stringify([...FRANJAS]);
  if (datos) FRANJAS.set(clave, datos); else FRANJAS.delete(clave);
  if (JSON.stringify([...FRANJAS]) === antes && $("franjas").childElementCount === FRANJAS.size) return;
  vacia($("franjas"), ORDEN_FRANJAS.filter((k) => FRANJAS.has(k)).map((k) => {
    const f = FRANJAS.get(k);
    return h("div", { class: f.roja ? "red" : "gris", role: f.roja ? "alert" : "status" },
      h("div", { class: "caja" }, h("span", { text: f.texto }),
        f.boton ? h("button", { class: "btn", type: "button", text: f.boton, onclick: () => ponAlDia(true) }) : null));
  }));
}
const TXT_MODO = {
  lectura: "Solo lectura: el Centro mira n8n, pero no enciende, apaga ni lanza nada.",
  interruptores: "De momento el Centro enciende y apaga flujos, pero todavía no lanza procesos ni envía a la cola.",
};
function miraConexion() {
  const de = S.buena ? " Ves la última lectura buena, de las " + fmtH(S.buena) + "." : "";
  franja("conexion", {
    red: { roja: true, texto: "Sin conexión." + de + " Cuando vuelva, esto se pone al día solo." },
    centro: { roja: true, texto: "El Centro no responde." + de, boton: "Reintentar" },
    n8n: { roja: true, texto: S.fuente === "sin_respuesta" ? "El Centro todavía no ha leído n8n. Hasta entonces no se puede lanzar ni encender nada."
      : "n8n no contesta. Esto es de las " + fmtH(S.leido) + ": se ve todo, pero no se puede lanzar ni encender nada." },
  }[S.corte] || null);
  franja("vigilante", S.salud && !S.salud.vigilante_vivo && !["red", "centro"].includes(S.corte)
    ? { roja: true, texto: "El vigilante del Centro no responde: puede faltar algún aviso." } : null);
}
window.addEventListener("offline", () => { S.corte = "red"; miraConexion(); pinta(); });
window.addEventListener("online", () => ponAlDia(true));

/* ───────── Traer los datos ───────── */
// Cada 5 s, lo que se mueve; cada 30 s, o en su vista, lo que cambia poco.
let lento = 0;
async function refrescar(todo) {
  const V = S.v, esLento = todo || Date.now() - lento > 3e4;
  const pide = { procesos: "/api/procesos", mandos: "/api/mandos", avisos: "/api/avisos?ver=" + S.avVer, dia: "/api/dia", rutinas: "/api/rutinas" };
  if (esLento || !S.salud) pide.salud = "/api/salud";
  if (esLento || V === "moneys" || V === "mandos") pide.ciclo = "/api/ciclo";
  if (esLento || V === "cerveza") { pide.protocolo = "/api/protocolo"; pide.marcas = "/api/marcas"; }
  if (V === "moneys") pide.revisiones = "/api/revisiones";
  if (V === "registro" && (esLento || !S.actividad)) pide.actividad = "/api/actividad";
  if (V === "transcribir" && (esLento || !S.enviados)) pide.enviados = "/api/enviar/ultimos";
  if (V === "avisos" && !S.reglas) pide.reglas = "/api/preferencias/avisos";
  if (esLento) lento = Date.now();
  const r = Object.fromEntries(await Promise.all(Object.entries(pide).map(async ([k, u]) => [k, await api("GET", u)])));
  if (Object.values(r).some((x) => x.status === 401)) return false;
  const bien = (k) => r[k] && r[k].status === 200;
  for (const k of ["mandos", "avisos", "rutinas", "salud", "ciclo", "actividad", "enviados", "reglas"]) if (bien(k)) S[k] = r[k].json.datos;
  if (bien("revisiones")) S.revisiones = r.revisiones.json.revisiones;
  if (bien("protocolo")) { S.protocolo = r.protocolo.json.datos; S.protoLeido = r.protocolo.json.leido_en; S.protoFuente = r.protocolo.json.fuente_estado; }
  if (bien("marcas")) { S.marcas = r.marcas.json.datos; S.marcasLeido = r.marcas.json.leido_en; S.marcasFuente = r.marcas.json.fuente_estado; }
  if (bien("dia")) { S.dia = r.dia.json.datos; S.desfase = new Date(S.dia.ahora) - Date.now(); if (Math.abs(S.desfase) < 2e3) S.desfase = 0; }
  if (bien("procesos")) {
    S.procesos = r.procesos.json.datos.procesos;
    S.fuente = r.procesos.json.fuente_estado; S.leido = r.procesos.json.leido_en; S.buena = new Date(ahora()).toISOString();
    S.corte = S.fuente === "fresco" ? null : "n8n";
  } else S.corte = r.procesos.status === 0 ? "red" : "centro";
  if (S.mandos && S.procesos) {
    S.x = new Map(Object.values(S.mandos.proyectos).flatMap((d) => [].concat(d.flujos, d.candados, d.sub, d.claude)).map((m) => [m.id, m]));
    for (const p of S.procesos) if (S.x.has(p.id)) Object.assign(S.x.get(p.id), { ultimo: p.ultimo, motivo: p.motivo, debia: p.debia, revision: p.revision, estado: p.estado, cuando: p.cuando });
  }
  miraConexion();
  return true;
}
// Lo que se ve, en una cadena: si no cambia, no se repinta (ni se pierde el foco ni lo que se está escribiendo)
const firma = () => JSON.stringify([S.procesos, S.mandos, S.avisos, S.rutinas, S.dia && [S.dia.hechas, S.dia.futuras], S.ciclo, S.protocolo, S.marcas, S.marcasLeido, S.marcasFuente, S.revisiones,
  S.actividad, S.enviados, S.salud && [S.salud.motores.map((m) => m.estado), S.salud.ultimo_claude], S.reglas, S.corte, S.v, Math.floor(ahora() / 6e4)]);
let pintado = "";
const escribiendo = () => { const a = document.activeElement; return a && $("cuerpo").parentElement.contains(a) && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && a.type !== "checkbox"; };
async function ponAlDia(todo) {
  const ok = await refrescar(todo);
  if (ok !== false) repinta();
  return ok;
}
function repinta() {
  if (firma() === pintado) return;
  if ($("hoja").open || escribiendo()) { S.sucio = true; return; }
  pinta();
}

/* ───────── Armazón: arriba lo común, debajo los proyectos ───────── */
const GRAVES = { sin_senal: 0, error: 1, revision: 2 };
const loQueToca = (proyecto) => [...S.x.values()].filter((x) => x.estado in GRAVES && (!proyecto || x.proyecto === proyecto))
  .sort((a, b) => GRAVES[a.estado] - GRAVES[b.estado] || (cuandoFue(a) < cuandoFue(b) ? 1 : -1));
// La hora de lo que falla: la debida, si no salió; si no, la de su último final
const cuandoFue = (x) => x.estado === "sin_senal" ? x.debia : (x.ultimo || {}).ocurrido_en;
const num = (n) => n ? h("span", { class: "num", text: n }) : null;
function nuevos() { return S.avisos ? Object.values(S.avisos.nuevos).reduce((t, x) => t + x.nuevos, 0) : 0; }
function frase(proyecto) {
  const f = loQueToca(proyecto).filter((x) => x.estado !== "revision").length, t = f ? pl(f, "fallo", "fallos") : "";
  if (proyecto === "cerveza") {
    const n = S.protocolo && S.protoFuente !== "sin_dato" ? S.protocolo.por_revisar : null;
    return [t, n === null ? "" : n ? pl(n, "pieza pendiente", "piezas pendientes") : ""].filter(Boolean).join(" y ") || "Todo en orden";
  }
  if (proyecto === "moneys") return S.ciclo && S.ciclo.siguiente.mes ? titularMes(mesDe(S.ciclo.siguiente.mes)).t : t || "Todo en orden";
  const cola = X("transcripciones.cola");
  return t || (cola && cola.publicado === false ? "La cola está apagada" : "Listo para recibir links");
}
const botonVista = ([k, n]) => h("button", { type: "button", "aria-current": S.v === k ? "page" : null, onclick: () => ir(k) }, ico(k), n, k === "avisos" ? num(nuevos()) : null);
function cabecera() {
  return [h("div", { class: "barra" }, h("div", { class: "caja top" },
    h("button", { type: "button", class: "logo", onclick: () => ir("hoy") }, emblema("marca", "marca"), "Centro de mando"),
    h("nav", { class: "menu", "aria-label": "General" }, VISTAS.map(botonVista)),
    h("div", { class: "herr" }, h("button", { type: "button", "aria-label": "Buscar y lanzar", title: "Buscar y lanzar ( / )", onclick: () => busca() }, ico("busca")),
      h("button", { type: "button", "aria-label": "Ajustes", title: "Ajustes", onclick: () => ajustes() }, ico("ajustes"))))),
  h("nav", { class: "caja proys", "aria-label": "Proyectos" }, LINEAS.map((k) => h("button", { type: "button", class: "p-" + PROY[k].l, "aria-current": S.v === PROY[k].v ? "page" : null, onclick: () => ir(PROY[k].v) },
    bola(k), h("span", {}, h("b", { text: PROY[k].n }), h("span", { text: S.procesos ? frase(k) : "Cargando" })), num(loQueToca(k).length))))];
}
const cab = (titulo, sub, ...dcha) => h("div", { class: "caja" }, h("div", { class: "cab" }, h("div", {}, h("h1", { text: titulo }), sub ? h("p", {}, sub) : null), dcha));
const sec = (titulo, ...dentro) => h("section", { class: "sec" }, titulo ? h("h2", { text: titulo }) : null, dentro);
const nota = (t, clase) => h("p", { class: "nota " + (clase || ""), text: t });
const par = (a, b) => h("div", { class: "par" }, h("span", { text: a }), typeof b === "string" ? h("b", { text: b }) : b);
const segm = (nombre, opciones, valor, alElegir, clase) => h("div", { class: "segm " + (clase || ""), role: "group", "aria-label": nombre },
  opciones.map(([k, t, c]) => h("button", { type: "button", "aria-pressed": String(valor === k), onclick: () => alElegir(k) }, t, c ? h("span", { class: "cu", text: c }) : null)));
const enlace = (url, texto, clase) => h("a", { class: "btn " + (clase || "sec"), href: url, target: "_blank", rel: "noopener noreferrer" }, ico("fuera"), texto);

function ir(v) {
  if (S.v === "cerveza" && v !== "cerveza") protoVistos();
  S.v = v;
  if ($("hoja").open) cierra();
  if (location.hash.slice(1) !== v) history.replaceState(null, "", "#" + v);
  pinta();
  scrollTo(0, 0);
  ponAlDia();
}
// Al repintar, el foco vuelve a su botón: se reconoce por su nombre
function dondeFoco() {
  const a = document.activeElement;
  if (!a || a === document.body) return null;
  const zona = a.closest("#campo, #cuerpo, #pulgar");
  if (!zona) return null;
  const nombre = (e) => e.tagName + "|" + (e.getAttribute("aria-label") || e.textContent);
  const n = nombre(a), iguales = [...zona.querySelectorAll(a.tagName)].filter((e) => nombre(e) === n), i = iguales.indexOf(a);
  return () => { const b = [...zona.querySelectorAll(a.tagName)].filter((e) => nombre(e) === n)[i]; if (b) b.focus({ preventScroll: true }); };
}
function pinta() {
  if ($("app").hidden) return;
  S.sucio = false;
  const foco = dondeFoco();
  const listo = S.procesos && S.mandos;
  const [arriba, abajo] = listo ? VISTA[S.v]() : cargando();
  vacia($("campo"), cabecera(), arriba);
  vacia($("cuerpo"), abajo);
  vacia($("pulgar"), VISTAS.map(botonVista));
  vigilaDia();
  if (foco) foco();
  pintado = firma();
}
const cargando = () => [cab(S.corte === "cargando" ? "Un momento" : "Sin datos todavía", S.corte === "cargando" ? "Leyendo cómo va todo." : "En cuanto el Centro conteste, aparecerá aquí."),
  S.corte === "cargando" ? h("ul", { class: "espera", "aria-hidden": "true" }, h("li"), h("li"), h("li")) : null];

/* ───────── Aviso flotante: el de éxito se va solo; el de error, al cerrarlo ───────── */
let tAvisa = null;
function avisa(texto, mal) {
  const a = $("avisa");
  clearTimeout(tAvisa);
  a.className = "avisa" + (mal ? " ko" : "");
  a.setAttribute("role", mal ? "alert" : "status");
  vacia(a, h("span", { text: texto }), mal ? h("button", { type: "button", text: "Cerrar", onclick: () => { a.hidden = true; } }) : null);
  a.hidden = false;
  // Una hoja abierta tapa lo de fuera: el aviso va dentro de ella
  ($("hoja").open ? $("hoja") : document.body).append(a);
  if (!mal) tAvisa = setTimeout(() => { a.hidden = true; }, 4500);
}

/* ───────── Hojas: panel lateral en el ordenador; desde abajo en el móvil ───────── */
let alCerrar = null;
function abre(titulo, linea, cuerpo, cb) {
  const d = $("hoja"), antes = alCerrar;
  alCerrar = cb || null;
  if (antes) antes();
  vacia(d, h("div", { class: "h-c" }, h("div", {}, linea || null), h("button", { type: "button", "aria-label": "Cerrar", onclick: () => cierra() }, ico("cierra")), h("h2", { id: "hojaTitulo", text: titulo })),
    h("div", { class: "h-b" }, cuerpo));
  if (!d.open) d.showModal();
  d.scrollTop = 0;
  const f = d.querySelector("[autofocus]");
  if (f) f.focus();
}
function cierra() {
  const cb = alCerrar, d = $("hoja");
  alCerrar = null;
  if (d.contains($("avisa"))) document.body.append($("avisa"));
  if (d.open) d.close();
  if (cb) cb();
  if (S.sucio) pinta();
}
const lineaDe = (proyecto) => proyecto && PROY[proyecto] ? [bola(proyecto), PROY[proyecto].n] : null;
const boton = (texto, icono, alPulsar, op) => h("button", Object.assign({ class: "btn " + ((op || {}).clase || ""), type: "button", onclick: alPulsar }, (op || {}).mas), icono ? ico(icono) : null, texto);
