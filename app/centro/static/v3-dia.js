// Centro de mando · interfaz v3: las 24 horas de hoy, dibujadas (INTERFAZ_V3.md, Anexo D).
// Cada proyecto es una línea y cada ejecución, una estación. Los datos, de /api/dia.
"use strict";

function sv(tag, atr, ...hijos) {
  const e = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(atr || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "onclick") e.addEventListener("click", v); else e.setAttribute(k, String(v));
  }
  for (const x of hijos.flat(Infinity)) if (x !== null && x !== undefined && x !== false) e.append(x instanceof Node ? x : document.createTextNode(String(x)));
  return e;
}
// Un botón dentro del dibujo: con nombre para el lector y foco con el teclado
const estacion = (nombre, alTocar, ...dentro) => {
  const g = sv("g", { class: "est", role: "button", tabindex: 0, "aria-label": nombre, onclick: alTocar }, sv("title", {}, nombre), dentro);
  g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); alTocar(); } });
  return g;
};
const fig = (una) => h("div", { class: "caja pad" }, h("div", { class: "fig" + (una ? " una" : "") }, sv("svg", { id: "dia", role: "group", "aria-label": "Las 24 horas de hoy, con cada ejecución en su hora" })));
const COMO_SALIO = { ok: "terminó bien", parcial: "terminó a medias", fallo: "falló", sin_senal: "no salió a su hora", rechazado: "no se ejecutó", en_curso: "en curso" };

const PESOS = { sin: 0, ko: 1, rv: 1, ya: 2, fu: 3, ok: 4 };
function estaciones(proyecto) {
  const hasta = new Date(S.dia.hasta);
  const est = S.dia.hechas.filter((r) => r.proyecto === proyecto).map((r) => ({
    id: r.proceso, en: new Date(r.inicio), dice: COMO_SALIO[r.estado],
    s: r.revision ? "rv" : r.estado === "en_curso" ? "ya" : r.resuelta ? "ok" : { fallo: "ko", sin_senal: "sin" }[r.estado] || "ok", revision: r.revision,
  }));
  const fut = S.dia.futuras.filter((r) => r.proyecto === proyecto && new Date(r.en) < hasta).map((r, i) => ({ id: r.proceso, en: new Date(r.en), s: "fu", primera: i === 0, dice: "saldrá" }));
  return est.concat(fut);
}
function dibuja() {
  const s = $("dia");
  if (!s || !S.dia) return;
  const W = s.clientWidth, A = s.clientHeight;
  if (!W) return;
  const ch = W < 600, ls = DE_PROYECTO[S.v] ? [DE_PROYECTO[S.v]] : LINEAS;
  const L = ch ? 44 : 194, R = ch ? 10 : 22, T = ch ? 36 : 50, B = 28, alto = (A - T - B) / ls.length;
  const d0 = new Date(S.dia.desde).getTime(), d1 = new Date(S.dia.hasta).getTime();
  const x = (t) => L + (W - L - R) * Math.min(1, Math.max(0, (t - d0) / (d1 - d0))), n = x(ahora());
  const out = [];
  for (let k = 0; k <= 24; k += ch ? 6 : 3) {
    const X = L + (W - L - R) * k / 24;
    out.push(sv("path", { d: `M${X} ${T - 6}V${A - B + 2}`, stroke: "#fff", "stroke-opacity": ".1" }),
      sv("text", { class: "eje", x: X, y: A - 6, "text-anchor": k === 0 ? "start" : k === 24 ? "end" : "middle" }, String(k).padStart(2, "0")));
  }
  out.push(sv("path", { d: `M${n} 26V${A - B + 2}`, stroke: "#fff", "stroke-width": 2 }));
  ls.forEach((p, i) => {
    const y = T + alto * (i + .5) + (p === "cerveza" && !ch ? 5 : 0), col = `var(--${PROY[p].l})`, gr = ch ? 7 : 9, eb = ch ? 30 : 36, q = ch ? .8 : 1;
    out.push(sv("path", { d: `M${x(d0)} ${y}H${n}`, stroke: col, "stroke-width": gr, "stroke-linecap": "round" }),
      sv("path", { d: `M${n} ${y}H${x(d1)}`, stroke: col, "stroke-opacity": ".34", "stroke-width": gr, "stroke-linecap": "round" }));
    const placa = [sv("use", { href: "#e-" + PROY[p].l, x: 0, y: y - eb / 2, width: eb, height: eb }), ch ? null : sv("text", { class: "nom", x: 46, y: y + 5.5 }, PROY[p].n)];
    out.push(ls.length > 1 ? estacion(PROY[p].n, () => ir(PROY[p].v), placa) : sv("g", {}, placa));
    const todas = estaciones(p).sort((a, b) => a.en - b.en);
    // Dos a la vez: la que va mal (o la de detrás) sube con un tallo
    todas.forEach((e, j) => {
      const cerca = todas.filter((z) => z !== e && Math.abs(x(z.en) - x(e.en)) < 13 * q);
      if (!cerca.length) return;
      const mal = PESOS[e.s] < 2, otraMal = cerca.some((z) => PESOS[z.s] < 2);
      e.arriba = mal ? !cerca.some((z) => PESOS[z.s] < 2 && z.arriba) : !otraMal && j > 0 && !todas[j - 1].arriba && cerca.includes(todas[j - 1]);
    });
    const puntos = [], rotulos = [], ocupado = { u: todas.filter((e) => e.arriba).map((e) => [x(e.en) - 5, x(e.en) + 5]), d: [] };
    const cabe = (l, a, b) => ocupado[l].every(([c, d]) => b < c - 12 || a > d + 12);
    todas.slice().sort((a, b) => PESOS[b.s] - PESOS[a.s]).forEach((e) => {
      const X = x(e.en), Y = e.arriba ? y - (ch ? 15 : 20) : y, c = [];
      if (e.arriba) c.push(sv("path", { d: `M${X} ${y}V${Y}`, stroke: col, "stroke-width": 5 }));
      const bolo = (r, fondo, borde, g) => sv("circle", { class: "o", cx: X, cy: Y, r: r * q, fill: fondo, stroke: borde, "stroke-width": g });
      const trazo = (d, g) => sv("path", { d, stroke: "#fff", "stroke-width": g, "stroke-linecap": "round" });
      if (e.s === "rv") { const z = 10 * q; c.push(sv("rect", { class: "o", x: X - z, y: Y - z, width: 2 * z, height: 2 * z, rx: 5, transform: `rotate(45 ${X} ${Y})`, fill: "var(--marca)", stroke: "#fff", "stroke-width": 3 }), sv("circle", { cx: X, cy: Y, r: 3.2 * q, fill: "#fff" })); }
      else if (e.s === "ko") c.push(bolo(11, "var(--marca)", "#fff", 3), trazo(`M${X - 4 * q} ${Y - 4 * q}l${8 * q} ${8 * q}M${X + 4 * q} ${Y - 4 * q}l${-8 * q} ${8 * q}`, 2.5));
      else if (e.s === "sin") c.push(bolo(11, "var(--marca)", "#fff", 3), trazo(`M${X} ${Y - 5 * q}v${5.5 * q}M${X} ${Y + 4.5 * q}v.1`, 3));
      else if (e.s === "ya") c.push(sv("circle", { class: "late", cx: X, cy: Y, r: 12 * q, fill: "none", stroke: "#fff", "stroke-width": 3 }), bolo(9, "#fff", "var(--campo)", 3));
      else if (e.s === "fu") c.push(bolo(7, "var(--campo)", col, 4 * q));
      else c.push(bolo(7, "#fff", "var(--campo)", 3 * q));
      puntos.push(estacion(corto(e.id) + ", " + fmtH(e.en) + ", " + (e.s === "rv" ? "te toca revisar" : e.dice), () => e.revision ? revision(e.revision) : ficha(e.id), c));
    });
    if (!ch) todas.slice().sort((a, b) => PESOS[a.s] - PESOS[b.s]).forEach((e) => {
      const mal = PESOS[e.s] < 2;
      if (!mal && e.s !== "ya" && !e.primera) return;
      const X = x(e.en), t = corto(e.id) + (e.s === "rv" ? ", te toca revisar" : e.s === "sin" ? ", sin señal" : e.s === "ko" ? ", falló" : e.s === "ya" ? ", en curso" : " " + fmtH(e.en)), w = t.length * 7.6;
      const sitios = e.s === "rv" ? [["d", X + 12 - w, X + 12, "end", y + 33], ["d", X - 10, X + w, "start", y + 33]]
        : e.arriba ? [["u", X - 18 - w, X - 18, "end", y - 15], ["u", X + 18, X + 18 + w, "start", y - 15]]
          : e.s === "fu" ? [["u", X - 6, X - 6 + w, "start", y - 17], ["d", X - 6, X - 6 + w, "start", y + 29]]
            : [["d", X + (e.s === "ya" ? 10 : -10), X + w + 10, "start", y + 29], ["u", X - 10, X + w, "start", y - 17], ["d", X + 10 - w, X + 10, "end", y + 29]];
      for (const [l, a, b, ancla, yy] of sitios) if (a > L - 10 && b < W && cabe(l, a, b)) {
        ocupado[l].push([a, b]);
        rotulos.push(sv("text", { x: ancla === "end" ? b : a, y: yy, "text-anchor": ancla, class: mal ? "nm" : null }, t));
        break;
      }
    });
    out.push(puntos, rotulos);
  });
  const nx = Math.max(26, Math.min(W - 26, n));
  out.push(sv("rect", { x: nx - 26, y: 4, width: 52, height: 24, rx: 12, fill: "#fff" }), sv("text", { class: "hora", x: nx, y: 21.5, "text-anchor": "middle" }, fmtH(new Date(ahora()).toISOString())));
  const dentro = s.contains(document.activeElement) ? document.activeElement.getAttribute("aria-label") : null;
  s.replaceChildren(...out.flat(Infinity));
  if (dentro) { const e = [...s.querySelectorAll(".est")].find((g) => g.getAttribute("aria-label") === dentro); if (e) e.focus({ preventScroll: true }); }
}
let anchoDia = 0;
const mideDia = new ResizeObserver(() => { const s = $("dia"), w = s ? s.clientWidth : 0; if (w && w !== anchoDia) { anchoDia = w; dibuja(); } });
function vigilaDia() {
  mideDia.disconnect();
  const s = $("dia");
  if (!s) return;
  anchoDia = s.clientWidth;
  dibuja();
  mideDia.observe(s);
}
