// Centro de mando · interfaz v3 (INTERFAZ_V3.md). Crece en /v3, al lado de la actual.
// Todo texto que llega del servidor se pinta como texto (textContent), nunca como HTML (§ A20.10).
"use strict";

/* ───────── Utilidades (las de app.js, ya probadas) ───────── */
const $ = (id) => document.getElementById(id);
const LOCAL = document.body.dataset.local === "1";
const MODO = document.body.dataset.modo;

function h(tag, props, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "text") e.textContent = String(v);
    // La CSP no deja estilos en línea en el HTML; las variables se ponen desde aquí: { vars: { "--n": 5 } }
    else if (k === "vars") for (const [n, x] of Object.entries(v)) e.style.setProperty(n, x);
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
const guarda = (k, v) => { try { localStorage.setItem("cm:" + k, JSON.stringify(v)); } catch (e) { /* sin almacenamiento */ } };
const lee = (k, d) => { try { const v = localStorage.getItem("cm:" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } };

/* ───────── Tema: siempre claro al abrir, salvo que Nieto elija otro (§ 6, C-2) ───────── */
// Clave propia («v3:tema»): lo elegido en la interfaz de antes no cuenta aquí.
const TEMAS = [["light", "Claro"], ["dark", "Oscuro"], ["sistema", "El del móvil"]];
function ponTema(t) {
  const v = TEMAS.some(([k]) => k === t) ? t : "light";
  document.documentElement.dataset.tema = v;
  return v;
}
ponTema(lee("v3:tema", "light"));

/* ───────── Franjas de estado (§ 4.10) ───────── */
// Roja: algo no contesta o el dato es viejo. Gris: solo informa.
const FRANJAS = new Map();
const ORDEN_FRANJAS = ["conexion", "modo", "local"];
function franja(clave, datos) {
  if (datos) FRANJAS.set(clave, datos); else FRANJAS.delete(clave);
  vacia($("franjas"), ORDEN_FRANJAS.filter((k) => FRANJAS.has(k)).map((k) => {
    const f = FRANJAS.get(k);
    return h("div", { class: f.roja ? "red" : "gris", role: f.roja ? "alert" : "status" },
      h("div", { class: "caja" }, h("span", { text: f.texto }),
        f.boton ? h("button", { class: "btn", type: "button", text: f.boton, onclick: f.alPulsar }) : null));
  }));
}
const TXT_MODO = {
  lectura: "Solo lectura: el Centro mira n8n, pero no enciende, apaga ni lanza nada.",
  interruptores: "De momento el Centro enciende y apaga flujos, pero todavía no lanza procesos ni envía a la cola.",
};
const miraConexion = () => franja("conexion", navigator.onLine ? null : { roja: true, texto: "Sin conexión. Cuando vuelva, esto se pone al día solo." });
window.addEventListener("online", miraConexion);
window.addEventListener("offline", miraConexion);

/* ───────── Base (trozo 1): muestra del diseño y comprobación del navegador ───────── */
// La política de seguridad manda aquí cada bloqueo: si sale alguno, se enseña.
const bloqueos = [];
document.addEventListener("securitypolicyviolation", (e) => { bloqueos.push(e.violatedDirective); if ($("comprobacion")) pintaComprobacion(); });

const NOMBRES = {
  hoy: "Hoy", mandos: "Mandos", avisos: "Avisos", registro: "Registro", busca: "Buscar", ajustes: "Ajustes", play: "Lanzar",
  cierra: "Cerrar", va: "Ir", fuera: "Abrir fuera", candado: "Candado", dedo: "Huella", importar: "Importar", identificar: "Identificar",
  alta: "Dar de alta", enriquecer: "Enriquecer", publicar: "Publicar", csv: "CSV", revisar: "Revisar", consolidar: "Consolidar",
  exportar: "Exportar", actualizar: "Actualizar", ok: "Bien", falla: "Fallo", pieza: "Pieza", enviar: "Enviar",
};

function pintaComprobacion() {
  const letras = ['600 17px "Sofia Sans"', '700 24px "Sofia Sans Semi Condensed"'].every((f) => document.fonts.check(f));
  const filas = [
    ["Colores claro y oscuro", CSS.supports("color", "light-dark(#fff,#000)")],
    ["Tarjetas que se adaptan", CSS.supports("container-type", "inline-size")],
    ["Letra del Centro", letras],
    ["Política de seguridad", bloqueos.length === 0],
  ];
  vacia($("comprobacion"), filas.map(([n, bien]) => h("li", { class: "par" }, h("b", { text: n }), h("span", { class: bien ? null : "mal", text: bien ? "Bien" : "No funciona" }))));
}

function pintaTema() {
  const actual = document.documentElement.dataset.tema;
  vacia($("tema"), TEMAS.map(([k, t]) => h("button", { type: "button", "aria-pressed": String(k === actual), text: t,
    onclick: () => { guarda("v3:tema", ponTema(k)); pintaTema(); $("tema").querySelector("[aria-pressed=true]").focus(); } })));
}

function pintaBase() {
  const figura = (dibujo, nombre) => h("figure", {}, dibujo, h("figcaption", { text: nombre }));
  vacia($("app"),
    h("header", { class: "campo" },
      h("div", { class: "caja barra" }, h("div", { class: "top" }, h("div", { class: "logo" }, emblema("marca", "marca"), "Centro de mando"))),
      h("div", { class: "caja pad" }, h("div", { class: "cab" }, h("div", {},
        h("h1", { text: "La nueva interfaz empieza aquí" }),
        h("p", { text: "De momento solo está la base: colores, letra, iconos y emblemas. Para trabajar, sigue usando la portada de siempre." })),
      h("a", { class: "btn blanco", href: "/", text: "Ir a la portada" })))),
    h("main", { class: "caja" }, h("div", { class: "dos" },
      h("div", {},
        h("section", { class: "sec" }, h("h2", { text: "Proyectos" }),
          h("div", { class: "muestra" }, [["e-c", "Cerveza"], ["e-m", "MONEYS"], ["e-t", "Transcribir"]].map(([id, n]) => figura(emblema(id), n)))),
        h("section", { class: "sec" }, h("h2", { text: "Iconos" }),
          h("div", { class: "muestra" }, Object.keys(I).map((k) => figura(ico(k), NOMBRES[k] || k))))),
      h("aside", {},
        h("section", { class: "sec" }, h("h2", { text: "Este navegador" }), h("ul", { id: "comprobacion" })),
        h("section", { class: "sec" }, h("h2", { text: "Tema" }), h("div", { class: "segm", id: "tema", role: "group", "aria-label": "Tema" }))))));
  pintaComprobacion();
  pintaTema();
  document.fonts.ready.then(pintaComprobacion);
}

/* ───────── Arranque ───────── */
document.body.append(sprite());
if (LOCAL) franja("local", { texto: "Datos de ejemplo" });
if (TXT_MODO[MODO]) franja("modo", { texto: TXT_MODO[MODO] });
miraConexion();
pintaBase();
