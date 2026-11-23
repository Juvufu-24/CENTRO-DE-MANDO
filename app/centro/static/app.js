// Vista Procesos (C-PROC-LISTA). Todo texto de un emisor se pinta con textContent, nunca como HTML (§ A20.10).
"use strict";

const ESTADOS = [
  ["todos", "Todos"], ["sin_senal", "Sin señal"], ["error", "Error"], ["revision", "Revisión"],
  ["en_curso", "En curso"], ["programado", "Programado"], ["confirmado", "Confirmado"], ["apagado", "Apagado"],
];
const GRAVES = new Set(["sin_senal", "error", "revision"]);
const MOTORES = { "n8n": "n8n", "claude-nube": "Claude (nube)", "claude-portatil": "Claude (portátil)", "servidor": "servidor" };

let datos = null;
let salud = null;
let filtroEstado = "todos";
let filtroProyecto = "";

const $ = (id) => document.getElementById(id);

function el(tag, clase, texto) {
  const e = document.createElement(tag);
  if (clase) e.className = clase;
  if (texto !== undefined && texto !== null) e.textContent = String(texto);
  return e;
}

function hora(iso) {
  return new Date(iso).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Madrid" });
}

async function cargar() {
  let r;
  try {
    r = await fetch("/api/procesos", { credentials: "same-origin" });
  } catch (e) {
    pintarPie(null, "sin red: enseño la última lectura");
    return;
  }
  if (r.status === 401) { mostrarAcceso(); return; }
  if (!r.ok) { pintarPie(null, "el Centro no responde: enseño la última lectura"); return; }
  datos = await r.json();
  try {
    const rs = await fetch("/api/salud", { credentials: "same-origin" });
    salud = rs.ok ? await rs.json() : null;
  } catch (e) { salud = null; }
  $("acceso").hidden = true;
  $("app").hidden = false;
  pintar();
}

function visibles() {
  return datos.datos.procesos.filter((p) =>
    (!filtroProyecto || p.proyecto === filtroProyecto) && (filtroEstado === "todos" || p.estado === filtroEstado));
}

function pintar() {
  $("cargando").hidden = true;
  const delProyecto = datos.datos.procesos.filter((p) => !filtroProyecto || p.proyecto === filtroProyecto);
  const cont = { todos: delProyecto.length };
  for (const [k] of ESTADOS) if (k !== "todos") cont[k] = 0;
  for (const p of delProyecto) cont[p.estado] += 1;

  const cajaC = $("contadores");
  cajaC.replaceChildren();
  for (const [k, nombre] of ESTADOS) {
    if (k === "apagado" && cont[k] === 0) continue;  // Apagado se oculta si vale 0
    const b = el("button", "contador estado-" + k + (filtroEstado === k ? " activo" : ""));
    b.append(el("span", "cifra", cont[k]), el("span", "nombre", nombre));
    b.addEventListener("click", () => { filtroEstado = k; pintar(); });
    cajaC.append(b);
  }

  const graves = delProyecto.filter((p) => GRAVES.has(p.estado));
  $("atencion").hidden = graves.length === 0;
  const la = $("lista-atencion");
  la.replaceChildren();
  for (const p of graves) {
    const li = el("li", "estado-" + p.estado);
    li.append(el("strong", null, p.estado_nombre), el("span", null, " · " + p.nombre));
    li.addEventListener("click", () => { filtroEstado = p.estado; pintar(); });
    la.append(li);
  }

  const lista = $("procesos");
  lista.replaceChildren();
  const filas = visibles();
  $("vacio").hidden = filas.length > 0;
  for (const p of filas) {
    const li = el("li", "fila estado-" + p.estado);
    const cab = el("div", "fila-cab");
    cab.append(el("span", "insignia", p.estado_nombre),
               el("span", "nombre", p.nombre + (p.candado ? " 🔒" : "")),
               el("span", "cuando", p.cuando));
    const sub = el("div", "sub", p.proyecto + " · " + (MOTORES[p.motor] || p.motor));
    const det = el("div", "detalle");
    det.hidden = true;
    if (p.ultimo) {
      det.append(el("p", null, "Último: " + p.ultimo.estado + " a las " + hora(p.ultimo.ocurrido_en)));
      if (p.ultimo.resumen) det.append(el("p", null, p.ultimo.resumen));
      if (p.ultimo.procesados !== undefined && p.ultimo.procesados !== null) det.append(el("p", null, "Procesados: " + p.ultimo.procesados));
      if (p.ultimo.execution_url && p.ultimo.execution_url.startsWith("https://juvufu.duckdns.org/")) {
        const a = el("a", null, "Ver la ejecución en n8n");
        a.href = p.ultimo.execution_url; a.rel = "noopener noreferrer"; a.target = "_blank";
        det.append(a);
      }
    } else {
      det.append(el("p", null, "Sin eventos todavía."));
    }
    if (p.proxima) det.append(el("p", null, "Próxima: " + hora(p.proxima)));
    li.append(cab, sub, det);
    li.addEventListener("click", () => { det.hidden = !det.hidden; });
    lista.append(li);
  }
  pintarPie(datos);
}

function pintarPie(d, problema) {
  const pie = $("pie");
  pie.replaceChildren();
  if (problema) { pie.append(el("span", "rojo", problema)); }
  if (salud && salud.datos) {
    const sd = salud.datos;
    if (!sd.vigilante_vivo) pie.append(el("span", "rojo", "● " + sd.aviso_vigilante + " · "));
    for (const m of sd.motores) {
      const clase = m.estado === "verde" ? "verde" : m.estado === "rojo" ? "rojo" : "ambar";
      const txt = m.estado === "verde" ? "en línea" : m.estado === "rojo" ? "no responde" : m.estado === "ambar" ? "1 fallo" : "sin dato";
      pie.append(el("span", clase, "● " + m.nombre + " " + txt + " · "));
    }
  }
  if (d) {
    const txt = { fresco: "n8n leído", viejo: "lectura vieja", sin_respuesta: "n8n sin leer" }[d.fuente_estado] || d.fuente_estado;
    pie.append(el("span", d.fuente_estado === "fresco" ? "verde" : "rojo", "● " + txt),
               el("span", null, " · última lectura " + hora(d.leido_en)));
  }
}

function mostrarAcceso() {
  $("app").hidden = true;
  $("acceso").hidden = false;
}

document.addEventListener("DOMContentLoaded", () => {
  $("form-acceso").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    $("error-acceso").textContent = "";
    const r = await fetch("/api/acceso/contrasena", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "same-origin",
      body: JSON.stringify({ contrasena: $("contrasena").value }),
    });
    $("contrasena").value = "";
    if (r.ok) { cargar(); return; }
    const j = await r.json().catch(() => ({}));
    $("error-acceso").textContent = j.error || "No se pudo entrar";
  });
  for (const b of document.querySelectorAll("#pestanas button")) {
    b.addEventListener("click", () => {
      filtroProyecto = b.dataset.proyecto;
      for (const o of document.querySelectorAll("#pestanas button")) o.classList.toggle("activa", o === b);
      if (datos) pintar();
    });
  }
  cargar();
  setInterval(cargar, 15000);  // sin SSE todavía: pregunta cada 15 s (§ A1)
});
