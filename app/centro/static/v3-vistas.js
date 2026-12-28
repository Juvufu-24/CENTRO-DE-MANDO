// Centro de mando · interfaz v3: las siete pantallas y el arranque (INTERFAZ_V3.md § 4).
// Cada vista devuelve [lo que va en el campo verde, lo que va debajo].
"use strict";

const vacio = (titulo, texto, ...mas) => h("div", { class: "vacio" }, ico("ok"), h("b", { text: titulo }), h("p", { class: "nota", text: texto }), mas);
const pest = (v, l) => segm("Apartados", l, S.tab[v], (k) => { if (v === "cerveza" && S.tab.cerveza === "errores") protoVistos(); S.tab[v] = k; pinta(); }, "pest");
const plegado = (clave, titulo, ...dentro) => h("details", { class: "mas", open: S.abiertos.has(clave) || null, ontoggle: (e) => { if (e.target.open) S.abiertos.add(clave); else S.abiertos.delete(clave); } }, h("summary", { text: titulo }), dentro);
S.abiertos = new Set();

/* ───────── Piezas que se repiten ───────── */
// Cómo está un proceso, en una línea
function lineaEstado(x) {
  if (x.estado === "en_curso") return "En curso";
  if (x.estado === "error") return h("span", { class: "mal en", text: "Falló " + (x.ultimo ? desdeHora(x.ultimo.ocurrido_en) : "") });
  if (x.estado === "sin_senal") return h("span", { class: "mal en", text: "No ha salido a su hora" });
  if (x.estado === "revision") return h("span", { class: "mal en", text: x.revision ? "Espera tu revisión" : "Terminó a medias" });
  if (x.motor === "n8n" && x.publicado === false) return x.interruptor === "siempre" ? h("span", { class: "mal en", text: "Apagado en n8n, y debería estar encendido" }) : "Apagado, no saldrá";
  if (x.interruptor === "siempre") return "Siempre encendido";
  if (x.motor === "claude-portatil") return "En el portátil: se lanza desde allí";
  if (x.programado === false) return "Cuando tú lo lanzas";
  return mayus(cuandoSale(x)) + (x.motor === "claude-nube" ? ". Claude, en la nube" : "");
}
function filaToca(x) {
  // «revision» son dos cosas: una revisión de Nieto por cerrar, o algo que terminó a medias
  const u = x.ultimo, cu = cuandoFue(x), rev = x.estado === "revision" && x.revision, medias = x.estado === "revision" && !x.revision;
  const txt = x.estado === "sin_senal" ? x.motivo || "Tenía que haber salido" : rev ? "Ha terminado y falta tu visto bueno" : u && u.resumen || "Míralo en su ficha";
  const b = rev ? boton("Revisar", "revisar", () => revision(x.revision))
    : tieneBoton(x) && !medias ? boton(x.estado === "sin_senal" ? "Lanzar ahora" : "Reintentar", "play", () => lanzar(x), { mas: { disabled: !puedeLanzar() || Boolean(porqueNo(x)) } }) : boton("Ver", null, () => ficha(x.id), { clase: "sec" });
  return h("div", { class: "tj" }, h("div", { class: "t" }, h("time", {}, cu ? [fmtH(cu), claveDia(cu) === claveDia(ahora()) ? null : h("small", { text: diaCorto(cu) })] : "–"), bola(x.proyecto),
    h("button", { type: "button", class: "q", onclick: () => rev ? revision(x.revision) : ficha(x.id) }, h("b", { text: x.corto }),
      h("span", {}, h("span", { class: "mal en", text: { sin_senal: "Sin señal", error: "Falló", revision: medias ? "A medias" : "Por revisar" }[x.estado] + ". " }), mayus(punto(llano(txt))))), b));
}
const diaCorto = (iso) => { const n = nombreDia(iso); return ["hoy", "ayer", "mañana"].includes(n) ? n : new Date(iso).toLocaleDateString("es-ES", { day: "numeric", month: "short", timeZone: ZONA }); };
const tocan = (l, titulo) => l.length ? h("section", { class: "sec toca" }, h("h2", { text: titulo }), h("div", { class: "rej tar" }, l.map(filaToca))) : null;
function comoFue(r) {
  if (r.resuelta) return "Falló, y después ha salido bien";
  if (r.resumen) return mayus(llano(r.resumen));
  return mayus(COMO_SALIO[r.estado]) + (r.procesados ? ", " + pl(r.procesados, "procesado", "procesados") : "");
}
// Ahora y después, y lo que ya ha salido
function jornada(proyecto) {
  if (!S.dia) return null;
  const de = (r) => !proyecto || r.proyecto === proyecto, hoy = claveDia(ahora());
  const fila = (iso, r, linea, gira) => h("div", { class: "t" }, h("time", {}, fmtH(iso), claveDia(iso) === hoy ? null : h("small", { text: nombreDia(iso) })), gira ? h("span", { class: "girando" }, bola(r.proyecto)) : bola(r.proyecto),
    h("button", { type: "button", class: "q", onclick: () => r.revision ? revision(r.revision) : ficha(r.proceso) }, h("b", { text: corto(r.proceso) }), h("span", {}, linea)));
  const curso = S.dia.hechas.filter((r) => r.estado === "en_curso" && de(r)), fut = S.dia.futuras.filter(de), hechas = S.dia.hechas.filter((r) => r.estado !== "en_curso" && de(r)).reverse();
  const malo = (r) => ["fallo", "sin_senal", "rechazado"].includes(r.estado) && !r.resuelta;
  return [curso.length + fut.length ? sec("Ahora y después", h("div", { class: "via" }, curso.map((r) => fila(r.inicio, r, "En curso, lleva " + rato(ahora() - new Date(r.inicio)), true)),
    fut.slice(0, S.entero ? 99 : 4).map((r) => fila(r.en, r, "Sale " + falta(r.en))))) : sec("Ahora y después", nota("No hay nada con hora encendido.")),
  sec("Ya ha salido", hechas.length ? h("div", { class: "via" }, hechas.slice(0, S.entero ? 99 : 4).map((r) => fila(r.inicio, r, malo(r) ? h("span", { class: "mal en", text: comoFue(r) }) : comoFue(r)))) : nota("Hoy todavía no ha salido nada."),
    hechas.length > 4 || fut.length > 4 ? h("button", { type: "button", class: "btn sec mt", text: S.entero ? "Ver menos" : "Ver el día entero", onclick: () => { S.entero = !S.entero; pinta(); } }) : null)];
}
function filaMando(x) {
  const off = x.motor === "n8n" && x.publicado === false;
  return h("div", { class: "m" + (off ? " off" : "") }, conInterruptor(x) ? llavin(x)
    : h("span", { class: "hueco", title: x.interruptor === "siempre" ? "Siempre encendido" : x.motor === "n8n" ? "Lo llaman otros flujos: sin interruptor aquí" : "Tarea de Claude, sin interruptor" }, ico(x.interruptor === "siempre" ? "candado" : x.motor === "n8n" ? "actualizar" : "enriquecer")),
  h("button", { type: "button", class: "q", onclick: () => ficha(x.id) }, h("b", { text: x.corto }), h("span", {}, lineaEstado(x)), avisoVersion(x),
    conInterruptor(x) && x.motor === "n8n" && !x.en_todos ? h("span", { text: "Fuera de «todos»" }) : null), play(x));
}
function grupoFlujos(p) {
  const d = S.mandos.proyectos[p], t = S.mandos.todos[p];
  if (!d) return null;
  const lanzables = d.sub.filter((x) => x.lanzable), dentro = d.sub.filter((x) => !x.lanzable), oc = S.ocupado.has("todos:" + p);
  const txt = !t ? "" : t.estado === "encendido" ? (t.total > 1 ? "Los " + t.total + " encendidos" : "Encendido") : t.estado === "apagado" ? (t.total > 1 ? "Los " + t.total + " apagados" : "Apagado") : t.publicados + " de " + t.total + " encendidos";
  return h("section", { class: "sec" }, h("div", { class: "gr-h" }, bola(p), h("span", {}, h("h2", { text: PROY[p].n }), h("span", { class: "nota", text: txt })),
    t ? h("button", { type: "button", class: "sw", role: "switch", "aria-checked": { encendido: "true", apagado: "false" }[t.estado] || "mixed", "aria-busy": oc || null, "aria-label": "Todos los flujos de " + PROY[p].n, disabled: !puedeEncender() || oc, onclick: () => cambiaTodos(p) }) : null),
  h("div", { class: "rej" }, d.flujos.concat(lanzables, d.claude, d.candados).map((x) => filaMando(X(x.id)))),
  dentro.length ? plegado("dentro:" + p, "Dentro de otros flujos (" + dentro.length + ")", h("div", { class: "rej" }, dentro.map((x) => filaMando(X(x.id))))) : null,
  p === "moneys" && S.v !== "moneys" ? h("p", { class: "nota mt" }, "El CSV y la actualización llevan su mes. ", h("button", { type: "button", class: "enl", text: "Ir al ciclo", onclick: () => { S.tab.moneys = "ciclo"; ir("moneys"); } })) : null);
}
// Los pasos, dibujados. Redondo: lo hace la máquina. Rombo: lo miras tú
const DICE = { ok: "hecho", ya: "en curso", te: "te toca", ko: "ha fallado", av: "con avisos" };
const ruta = (l, col, clase) => h("ol", { class: "ruta " + (clase || ""), vars: { "--n": l.length, "--l": "var(--" + col + ")" } }, l.map((s) => h("li", { class: (s.s || "") + (s.rev ? " rev" : "") },
  h("span", { class: "e" }, ico(s.i)), h("b", { text: s.t }), h("span", { class: "d", text: s.d }), s.s ? h("span", { class: "sr", text: DICE[s.s] }) : null)));

/* ───────── Publicar fotos: la rutina entera (§ 4.3) ───────── */
const LOTE = "cerveza.rama-lote-completa", PUBLICAR = "cerveza.publicar-coleccion", PDT = "Lo que ya está en PDT LISTAR";
const VIVA = 12 * 36e5;
// La ejecución que hay que enseñar: la que corre, la parada, o la última si es de hace poco y no se ha descartado
function ejecucionDe(r) {
  const e = r && r.ejecucion;
  if (!e || lee("v3:rutina-vista", "") === e.id) return null;
  return e.estado === "curso" || e.estado === "parada" || ahora() - new Date(e.actualizado) < VIVA ? e : null;
}
function modulos() {
  const l = S.rutinas || [], pub = l.find((r) => r.id === PUBLICAR), lote = l.find((r) => r.id === LOTE);
  const juntas = [pub, lote].filter(Boolean);
  return (juntas.length ? [{ k: "fotos", rutinas: juntas }] : []).concat(l.filter((r) => !juntas.includes(r)).map((r) => ({ k: r.id, rutinas: [r] })));
}
function estadoModulo(m) {
  const peso = { curso: 0, parada: 1 };
  const con = m.rutinas.map((r) => ({ r, e: ejecucionDe(r) })).filter((z) => z.e).sort((a, b) => (peso[a.e.estado] ?? 2) - (peso[b.e.estado] ?? 2) || (a.e.actualizado < b.e.actualizado ? 1 : -1))[0];
  if (con) return con;
  const sel = S.rut[m.k] || (S.rut[m.k] = opcionesDe(m)[0].v);
  return { r: m.rutinas.find((r) => r.id === sel.id), e: null, sel };
}
const opcionesDe = (m) => m.rutinas.flatMap((r) => {
  const p = r.parametros[0];
  return p && p.valores ? p.valores.map((v) => ({ t: v, v: { id: r.id, params: { [p.nombre]: v } } })) : [{ t: r.id === LOTE ? PDT : r.nombre, v: { id: r.id, params: {} } }];
});
const nombreTanda = (r, params) => params.coleccion ? "las fotos de " + params.coleccion : r.id === LOTE ? "lo que hay en PDT LISTAR" : r.nombre;
function moduloRutina(m) {
  const { r, e, sel } = estadoModulo(m), que = nombreTanda(r, e ? e.parametros : sel.params), fotos = m.k === "fotos";
  const otra = boton(fotos ? "Publicar otra" : "Volver a empezar", null, () => { guarda("v3:rutina-vista", e.id); pinta(); }, { clase: "linea gr" });
  let t, s, b, pasos = r.pasos.map((p) => ({ t: p.corto, i: p.icono || "actualizar", d: (X(p.proceso) || {}).motor === "claude-nube" ? "Claude, en la nube" : corto(p.proceso), s: "" }));
  if (!e) {
    t = fotos ? "Publicar las fotos de una colección" : r.nombre;
    s = fotos ? "Del Drive a la web con una sola confirmación. Con 3 fotos tardó 8 minutos y medio." : r.descripcion;
    b = boton(sel.params.coleccion ? "Publicar " + sel.params.coleccion : fotos ? "Publicar" : "Empezar", "play", () => compruebaRutina(r, sel.params), { clase: "blanco gr", mas: { disabled: !puedeLanzar() } });
  } else {
    pasos = pasos.map((p, i) => {
      const hecho = e.estado === "fin" || i < e.paso, ahi = i === e.paso && e.estado !== "fin";
      return { ...p, s: hecho ? (e.parciales[i] ? "av" : "ok") : ahi ? { curso: "ya", parada: "ko" }[e.estado] || "" : "", d: (hecho || ahi) && e.textos[i] ? llano(e.textos[i]) : hecho ? "Hecho" : p.d };
    });
    const paso = "Paso " + (e.paso + 1) + " de " + r.pasos.length;
    const suma = r.pasos.map((p, i) => e.sumas[i] ? p.corto.toLowerCase() + ", " + e.sumas[i] : null).filter(Boolean).join("; ");
    if (e.estado === "curso") { t = "Publicando " + que; s = paso + ". " + punto(llano(e.textos[e.paso] || "Empezando")) + " Puedes cerrar la app: sigue sin ella."; b = boton("Cancelar", null, () => cancelaRutina(r, e), { clase: "linea gr" }); }
    if (e.estado === "parada") {
      const u = (X(r.pasos[e.paso].proceso) || {}).ultimo;
      t = "Se ha parado en «" + r.pasos[e.paso].corto + "»"; s = mayus(punto(llano(e.motivo || e.textos[e.paso] || "Sin motivo conocido"))) + " Lo hecho no se deshace.";
      b = h("div", { class: "acc" }, boton("Reintentar desde aquí", "play", () => reintentaRutina(r, e), { clase: "blanco gr", mas: { disabled: !puedeLanzar() } }), u && u.execution_url ? enlace(u.execution_url, "Ver en n8n", "linea gr") : null, otra);
    }
    if (e.estado === "fin") { const av = e.parciales.some(Boolean); t = av ? "Terminada con avisos" : mayus(que) + (que.startsWith("las") ? " ya están en la web" : " ya está en la web"); s = (suma ? "Piezas por paso: " + suma + "." : "No había nada pendiente.") + (av ? " Lo que quedó a medias está en Avisos y en Cerveza." : ""); b = h("div", { class: "acc" }, DATOS.coleccion ? enlace(DATOS.coleccion, "Ver la web", "blanco gr") : null, otra); }
    if (e.estado === "cancelada") { t = "Cancelada en el paso " + (e.paso + 1); s = "No se lanzó nada más. Lo que ya corría en n8n termina solo, y lo hecho se queda."; b = otra; }
  }
  const elige = !e && opcionesDe(m).length > 1 ? h("div", { class: "elige", role: "group", "aria-label": "Qué publicar" }, opcionesDe(m).map((o) => h("button", { type: "button", "aria-pressed": String(JSON.stringify(o.v) === JSON.stringify(sel)), text: o.t, onclick: () => { S.rut[m.k] = o.v; pinta(); } }))) : null;
  return [cab(t, s, b), h("div", { class: "caja pad" }, elige, ruta(pasos, (PROY[r.proyecto] || PROY.cerveza).l || "c", "corta"))];
}
async function compruebaRutina(r, params) {
  const dentro = h("div", { class: "col" }, nota("Comprobando…")), que = nombreTanda(r, params);
  abre("Publicar " + que, lineaDe(r.proyecto), [dentro]);
  const c = await api("POST", "/api/rutinas/" + r.id + "/comprobar", { parametros: params });
  if (!dentro.isConnected) return;
  if (c.status !== 200) return vacia(dentro, ojo("No se pudo comprobar.", motivoDe(c, "El servidor no ha contestado")));
  const l = c.json.datos.comprobaciones, puede = c.json.datos.puede_empezar;
  vacia(dentro, puede ? h("p", { text: "Todo listo para empezar." }) : ojo("No se puede empezar.", "Falta algo por conectar."),
    h("div", {}, l.map((k) => h("div", { class: "par bl" }, h("span", { class: "hueco " + (k.nivel === "ko" ? "mal" : "") }, ico(k.nivel === "ok" ? "ok" : "falla")), h("span", { class: "q" }, h("b", { text: llano(k.titulo) }), h("span", { class: k.nivel === "ko" ? "mal" : "", text: mayus(punto(llano(k.texto))) }))))),
    h("div", { class: "fila" }, puede ? boton("Empezar", "play", () => empiezaRutina(r, params), { clase: "gr", mas: { autofocus: true } }) : null, boton("Cancelar", null, () => cierra(), { clase: "sec gr" })));
}
async function empiezaRutina(r, params) {
  const x = await conHuella((p) => api("POST", "/api/rutinas/" + r.id + "/empezar", { parametros: params }, conPermiso(p)), "Publicar " + nombreTanda(r, params), { proyecto: r.proyecto,
    lista: [r.pasos.map((p) => p.corto).join(", ") + ": todo seguido.", "Usa Claude en la nube para identificar: gasta cuota de tu suscripción.", "Enciende lo que necesite, aunque esté apagado, y después lo deja como estaba."] });
  if (!x) return;
  if (x.status === 202) { cierra(); avisa("Rutina empezada."); } else avisa(motivoDe(x, "No se pudo empezar"), true);
  await ponAlDia(true);
}
async function cancelaRutina(r, e) {
  if (!await confirma("Cancelar la rutina", r.proyecto, ["No se lanzará el paso siguiente.", "Lo que ya corre en n8n no se para: termina solo.", "Lo hecho se queda."], "Cancelar la rutina")) return;
  const x = await api("POST", "/api/rutinas/ejecuciones/" + e.id + "/cancelar", {});
  avisa(x.status === 200 ? "Rutina cancelada." : motivoDe(x, "No se pudo cancelar"), x.status !== 200);
  await ponAlDia(true);
}
async function reintentaRutina(r, e) {
  const x = await conHuella((p) => api("POST", "/api/rutinas/ejecuciones/" + e.id + "/reintentar", {}, conPermiso(p)), "Seguir desde «" + r.pasos[e.paso].corto + "»", { proyecto: r.proyecto, lista: ["Repite este paso y sigue con los demás.", "Enciende lo que necesite, aunque esté apagado, y después lo deja como estaba."] });
  if (!x) return;
  avisa(x.status === 202 ? "Sigue desde «" + r.pasos[e.paso].corto + "»." : motivoDe(x, "No se pudo reintentar"), x.status !== 202);
  await ponAlDia(true);
}

/* ───────── MONEYS: el ciclo del mes (§ 4.7) ───────── */
const mesDe = (m) => S.ciclo ? S.ciclo.meses.find((x) => x.mes === m) || S.ciclo.meses[0] || null : null;
const TFASE = { csv: { t: "Importar el CSV", i: "csv", falta: "el CSV", mal: "Hay que volver a subir el CSV de ", ya: "Importando el CSV de " }, consolidar: { t: "Consolidar", i: "consolidar", falta: "consolidar", mal: "Hay que volver a consolidar ", ya: "Consolidando " }, exportar: { t: "Exportar", i: "exportar", falta: "exportar", mal: "Hay que volver a exportar ", ya: "Exportando " } };
const tf = (f) => TFASE[f.id] || { t: f.nombre, i: "actualizar", falta: f.nombre.toLowerCase(), mal: "Hay que rehacer «" + f.nombre + "» de ", ya: "En marcha «" + f.nombre + "» de " };
const ultimoDia = (mes) => new Date(Date.UTC(Number(mes.slice(0, 4)), Number(mes.slice(5)), 0)).getUTCDate();
// Qué falta para cerrar: sale de las fases que manda el servidor
function queFalta(m) {
  const n = nombreMes(m.mes);
  const l = m.fases.flatMap((f) => f.estado === "revisada" ? [] : f.estado === "por_revisar" ? ["tu revisión de «" + tf(f).t + "»"] : [tf(f).falta, "su revisión"]);
  if (!l.length) return m.acabado ? "Todo revisado: ya puedes cerrar " + n + "." : "Todo revisado. " + mayus(n) + " acaba el día " + ultimoDia(m.mes) + ": hasta entonces no se puede cerrar.";
  return (m.acabado ? "" : mayus(n) + " acaba el día " + ultimoDia(m.mes) + ". ") + "Para cerrar " + n + " falta: " + enumera(l) + ".";
}
function titularMes(m) {
  if (!m) return { t: "Todo cerrado", s: "Hasta " + S.ciclo.ultimo_cerrado.nombre + "." };
  const n = nombreMes(m.mes), f = m.fases.find((x) => x.estado !== "revisada"), s = queFalta(m);
  const curso = m.fases.find((x) => x.estado === "en_curso"), rev = m.fases.filter((x) => x.estado === "por_revisar").length;
  if (curso) return { t: (m.juntas && m.juntas.en_curso ? "Actualizando " : tf(curso).ya) + n, s: "Puedes cerrar la app: sigue sin ella. " + s };
  if (rev) return { t: mayus(n) + (rev > 1 ? " espera tus " + rev + " revisiones" : " espera tu revisión"), s };
  if (!f) return { t: m.acabado ? "Ya puedes cerrar " + n : mayus(n) + " está al día", s };
  if (f.estado === "rehacer") return { t: tf(f).mal + n, s: (f.nota ? punto(f.nota) + " " : "") + s };
  if (!m.acabado) return { t: mayus(n) + " va en marcha", s };
  return { t: f.id === "csv" ? "Falta el CSV de " + n : TFASE[f.id] ? "Falta " + (juntasTocan(m) ? "actualizar " : tf(f).falta + " ") + n : "Falta «" + f.nombre + "» de " + n, s };
}
// Toca la orden que hace varias fases seguidas cuando lo primero que falta es la primera de ellas y ninguna está hecha
function juntasTocan(m) {
  const f = m.fases.find((x) => x.estado !== "revisada"), j = m.juntas;
  return Boolean(j && f && f.id === j.fases[0] && m.fases.filter((x) => j.fases.includes(x.id)).every((x) => x.estado === "pendiente" || x.estado === "rehacer"));
}
const pendientesDe = (f) => f.bloqueos.filter((b) => !b.saltado_hasta);
function lanzaFase(f, m) {
  const x = X(f.proceso), b = pendientesDe(f)[0];
  if (!x) return avisa("No encuentro ese proceso.", true);
  if (b) return bloqueo(x, b, m.mes);
  return f.proceso === "moneys.fase1" ? lanzar(x, null, m.mes) : lanzar(x, { mes: Number(m.mes.slice(5)), anio: Number(m.mes.slice(0, 4)) });
}
function mesElegido() { return S.ciclo && (S.ciclo.meses.find((x) => x.mes === S.mes) || mesDe(S.ciclo.siguiente.mes)); }
// Lo del ciclo que se lanza con un mes, venga de donde venga: con el mes elegido y sus bloqueos a la vista
const delCiclo = (id) => { const m = mesElegido(); return m ? m.fases.concat(m.juntas || []).find((x) => x.proceso === id) : null; };
function lanzaDelCiclo(x) {
  const f = delCiclo(x.id);
  return f ? lanzaFase(f, mesElegido()) : avisa("No hay ningún mes abierto.", true);
}
async function cicloPost(donde, cuerpo, bien) {
  const r = await api("POST", "/api/ciclo/" + donde, cuerpo);
  avisa(r.status === 200 ? bien : motivoDe(r, "No se pudo"), r.status !== 200);
  await ponAlDia(true);
}
async function cierraMes(m) {
  const n = nombreMes(m.mes);
  if (await confirma("Cerrar " + n, "moneys", [S.ciclo.cierre.replace("{mes}", n), "Desde aquí ya no se podrá lanzar " + n + "."], "Está cerrado")) { S.mes = null; cicloPost("cerrar-mes", { mes: m.mes, cerrado: true }, mayus(n) + " cerrado."); }
}
async function reabreMes(u) {
  if (await confirma("Reabrir " + u.nombre, "moneys", ["Vuelve a salir como mes abierto.", "En MONEYS no cambia nada: allí lo reabres tú."], "Reabrir")) cicloPost("cerrar-mes", { mes: u.mes, cerrado: false }, mayus(u.nombre) + " vuelve a estar abierto.");
}
// La ruta sale de las fases del servidor: con tres fases y tres revisiones, se dibuja sola
function rutaMes(m) {
  const g = S.ciclo.siguiente, toca = (f) => g.mes === m.mes && g.fase === f.id && ["lanzar", "rehacer"].includes(g.tipo);
  const pasos = m.fases.flatMap((f) => {
    const e = f.estado, hecha = e === "revisada" || e === "por_revisar";
    return [{ t: tf(f).t, i: tf(f).i, s: hecha ? "ok" : e === "en_curso" ? "ya" : e === "rehacer" ? "ko" : toca(f) ? "te" : "", d: hecha ? "Hecho" : e === "en_curso" ? "En curso" : e === "rehacer" ? "Por rehacer" : toca(f) ? "Te toca" : pendientesDe(f).length ? "Bloqueado" : "Pendiente" },
      { t: "Revisión", i: "revisar", rev: true, s: e === "revisada" ? "ok" : e === "por_revisar" ? "te" : "", d: e === "revisada" ? (f.fuente === "confirmado" ? "Lo dijiste tú" : "Dada por buena") : e === "por_revisar" ? "Te toca" : "Al terminar" }];
  });
  const listo = m.completo && m.acabado;
  return ruta(pasos.concat([{ t: "Cerrar el mes", i: "candado", s: listo ? "te" : "", d: listo ? "Te toca" : "Con todo revisado" }]), "m", "ci");
}
const FASE = { pendiente: "Pendiente", en_curso: "En marcha", por_revisar: "Por revisar", revisada: "Revisada", rehacer: "Por rehacer" };
function filaFase(f, m, arriba) {
  const x = X(f.proceso), n = nombreMes(m.mes);
  const dice = (valor, t, bien) => boton(t, null, () => cicloPost("confirmar", { mes: m.mes, fase: f.id, valor }, bien), { clase: "sec", mas: { disabled: !puedeApuntar() } });
  const suyos = f.estado === "en_curso" ? null : f.confirmado && f.fuente === "confirmado" ? dice(null, "Quitar lo que dije", "Vuelve a contar lo que sabe el Centro.")
    : !f.hecha_en || f.estado === "pendiente" ? dice("hecha", "Está hecha", "Apuntado: hecha y revisada.") : f.estado === "revisada" ? dice("no_hecha", "No está hecha", "Apuntado: vuelve a estar pendiente.") : null;
  const bloq = pendientesDe(f), lanza = f.id === "csv" || f.proceso === "moneys.fase1" ? "Subir el CSV" : tf(f).t;
  return h("div", { class: "par bl" }, h("span", { class: "hueco" }, ico(tf(f).i)), h("span", { class: "q" }, h("b", { text: tf(f).t }),
    h("span", { text: FASE[f.estado] + (f.fuente === "confirmado" ? ", lo dijiste tú " + nombreDia(f.en) : f.estado === "en_curso" ? "" : f.en ? ", la última vez " + fecha(f.en) : ", sin lanzar desde el Centro") }), f.nota ? h("span", { text: f.nota }) : null,
    f.bloqueos.filter((b) => b.saltado_hasta).map((b) => h("span", { class: "ojo", text: "Desbloqueado hasta las " + fmtH(b.saltado_hasta) + ", una sola vez" }))),
  h("span", { class: "fila" }, f.revision ? boton("Revisar", "revisar", () => revision(f.revision), { clase: "sec" }) : f.estado === "en_curso" || bloq.length || !x || f === arriba ? null : boton(lanza, null, () => lanzaFase(f, m), { clase: "sec", mas: { disabled: !puedeLanzar() || Boolean(porqueNo(x)), "aria-label": lanza + ", " + n } }), suyos));
}

/* ───────── Cerveza: las piezas ───────── */
async function protoVistos() {
  const cods = ((S.protocolo && S.protocolo.codigos) || []).filter((x) => x.nuevo).map((x) => x.code_item);
  if (!cods.length || !puedeApuntar()) return;
  S.protocolo.codigos.forEach((x) => { x.nuevo = false; });
  S.protocolo.nuevos = 0;
  await api("POST", "/api/protocolo/visto", { codigos: cods });
}
const GRUPO = { identificacion: "Por identificar", revision: "Por revisar" };
let leyendo = false;
async function leeSheet() {
  const antes = S.protoLeido, r = await api("POST", "/api/protocolo/leer");
  if (r.status !== 202) return avisa(motivoDe(r, "No se pudo pedir la lectura"), true);
  leyendo = true; pinta();
  avisa("Pedido: se lee en menos de un minuto.");
  let bien = false, d = null;
  for (let i = 0; i < 16; i++) {
    await new Promise((ok) => setTimeout(ok, 5000));
    const x = await api("GET", "/api/protocolo");
    if (x.status === 200) { d = x.json.datos; if (x.json.leido_en !== antes) { bien = true; break; } if (d.error && !d.pedido) break; }
  }
  leyendo = false;
  avisa(bien ? "Sheet leído." : "No se ha podido leer el Sheet" + (d && d.error ? ": " + punto(d.error) : "."), !bien);
  await refrescar(true); pinta();
}
function filaPieza(x) {
  const dias = x.salio_en ? null : x.dias;
  return h("button", { type: "button", class: "p", onclick: () => pieza(x) }, h("span", { class: "dias" }, x.salio_en ? ico("ok") : dias || "hoy", dias ? h("small", { text: dias === 1 ? "día" : "días" }) : null),
    h("span", { class: "q" }, h("b", { text: x.code_item }), h("span", { text: [x.nombre, x.marca].filter(Boolean).join(", ") || "Sin nombre en el Sheet" }), x.errata ? h("span", { class: "ojo", text: "Errata: «" + x.estado + "»" }) : null),
    x.salio_en ? h("span", { class: "nota", text: x.estado_salida }) : x.nuevo ? h("span", { class: "num", text: "Nueva" }) : h("span", { class: "tag" + (x.grupo === "revision" ? " r" : ""), title: x.grupo === "revision" ? "Por revisar" : "Por identificar" }, ico(x.grupo === "revision" ? "revisar" : "identificar"), h("span", { text: x.grupo === "revision" ? "Por revisar" : "Por identificar" })));
}

/* ───────── Transcribir ───────── */
async function envia(repetir) {
  const E = S.envio, link = E.link.trim();
  if (!link) { E.estado = "mal"; E.msg = "Pega antes un link."; return pinta(); }
  E.estado = "enviando"; pinta();
  const r = await api("POST", "/api/enviar", { entrada: link, forzar_whisper: E.forzar, repetir: Boolean(repetir) });
  Object.assign(E, r.status === 200 ? { estado: "ok", msg: "Está en la cola de Notion" + (r.json.origen ? ". Origen: " + r.json.origen : "") + ".", link: "" }
    : r.status === 409 && r.json.error === "repetido" ? { estado: "repetido", en: r.json.enviado_en }
      : r.status === 422 ? { estado: "mal", msg: "Rechazado. " + mayus(punto(r.json.motivo || "La cola no lo admite")) } : { estado: "mal", msg: "No se ha enviado. " + motivoDe(r, "Sin respuesta") });
  await refrescar(true); pinta();
}

/* ───────── Las vistas ───────── */
const EV = { completado: "ha terminado bien", sin_pendientes: "no había nada pendiente", fallido: "ha fallado", parcial: "ha terminado a medias", iniciado: "ha empezado", esperando: "espera tu respuesta", sin_senal: "no ha salido", rechazado: "no se ha ejecutado" };
const VISTA = {
  hoy() {
    const a = loQueToca(), fut = S.dia ? S.dia.futuras : [], apagados = [...S.x.values()].filter((x) => x.motor === "n8n" && x.interruptor === "normal" && x.publicado === false && x.proyecto !== "centro");
    const fr = a.slice(0, 4).map((x) => x.corto + { sin_senal: " no ha salido", error: " falló", revision: x.revision ? " espera tu revisión" : " terminó a medias" }[x.estado]);
    if (a.length > 4) fr.push(pl(a.length - 4, "cosa más", "cosas más"));
    const sub = fr.length ? mayus(enumera(fr)) + ". Lo demás va a su hora." : fut.length ? "Lo siguiente es " + corto(fut[0].proceso) + ", " + falta(fut[0].en) + "." : "No hay nada con hora encendido.";
    const mot = S.salud ? S.salud.motores.filter((m) => m.motor === "n8n" || !["verde", "sin_dato"].includes(m.estado)) : [];
    return [[cab(a.length ? (NUMEROS[a.length] || a.length + " cosas") + (a.length > 1 ? " te esperan" : " te espera") : "Todo va a su hora", sub), fig(false)],
      h("div", { class: "dos" }, h("div", {}, tocan(a, "Te toca"), jornada()), h("aside", {},
        sec("Motores", mot.map(filaMotor), par("Claude en la nube", usoClaude()), par("Portátil", "Sin agente")),
        sec("Apagados", apagados.length ? apagados.map((x) => h("div", { class: "par" }, h("button", { type: "button", class: "q", onclick: () => ficha(x.id) }, h("b", { text: x.corto }), h("span", { text: "No saldrá" })), llavin(x))) : nota("Ninguno: todos los flujos están encendidos."))))];
  },
  mandos() {
    const g = S.mandos.todos.global, pruebas = S.mandos.proyectos.centro, l = pruebas ? pruebas.flujos.concat(pruebas.sub, pruebas.claude, pruebas.candados) : [];
    return [modulos().map(moduloRutina), [h("div", { class: "h2l todosf" }, h("div", {}, h("h2", { text: "Interruptores" }), nota(g.publicados + " de " + g.total + " flujos encendidos. Se quedan como tú los dejes; un protocolo enciende lo que necesita y luego lo deja como estaba.")),
      h("button", { type: "button", class: "btn sec", disabled: !puedeEncender(), text: g.estado === "encendido" ? "Apagar todos" : "Encender todos", onclick: () => cambiaTodos("global") })),
    h("div", { class: "cols" }, h("div", {}, grupoFlujos("cerveza")), h("div", {}, grupoFlujos("moneys"), grupoFlujos("transcripciones"))),
    l.length ? plegado("pruebas", "Pruebas del propio Centro (" + l.length + ")", h("div", { class: "rej" }, l.map((x) => filaMando(X(x.id))))) : null]];
  },
  avisos() {
    if (!S.avisos) return cargando();
    const todos = S.avisos.avisos, abiertos = todos.filter((a) => a.estado !== "resuelto"), cerrados = todos.filter((a) => a.estado === "resuelto"), tipos = [...new Set(todos.map((a) => a.tipo))];
    if (!tipos.includes(S.avTipo)) S.avTipo = "todos";
    const vale = (a) => S.avTipo === "todos" || a.tipo === S.avTipo, ab = abiertos.filter(vale), ce = cerrados.filter(vale);
    const tarjeta = (a) => h("div", { class: "tj" }, h("div", { class: "t" + (a.estado === "nuevo" ? " nuevo" : "") }, h("time", {}, fmtH(a.actualizado), claveDia(a.actualizado) === claveDia(ahora()) ? null : h("small", { text: diaCorto(a.actualizado) })), bola(a.proyecto),
      h("button", { type: "button", class: "q", onclick: () => abreAviso(a) }, h("b", { text: llano(a.titulo) }), h("span", {}, h("span", { class: "mal en", text: a.tipo + (a.n > 1 ? ", " + a.n + " veces" : "") + ". " }), a.detalle ? mayus(punto(llano(a.detalle))) : null)), botonAviso(a)));
    return [[cab(abiertos.length ? pl(abiertos.length, "aviso abierto", "avisos abiertos") : "Ningún aviso abierto", "Un error se cierra solo cuando el proceso vuelve a salir bien. Una revisión la cierras tú."), h("div", { class: "caja pad" })],
      h("div", { class: "dos" }, h("div", {}, h("section", { class: "sec toca" }, h("div", { class: "fila mb" }, segm("Qué avisos", [["sin", "Abiertos"], ["todos", "Todos"]], S.avVer, (k) => { S.avVer = k; pinta(); ponAlDia(); }),
        todos.length > 8 && tipos.length > 1 ? h("select", { class: "bus corto", "aria-label": "Tipo de aviso", onchange: (e) => { S.avTipo = e.target.value; e.target.blur(); pinta(); } }, [["todos", "Cualquier tipo"]].concat(tipos.map((t) => [t, t])).map(([v, t]) => h("option", { value: v, text: t, selected: v === S.avTipo }))) : null),
      ab.length ? h("div", { class: "rej tar" }, ab.map(tarjeta)) : S.avTipo !== "todos" && abiertos.length ? vacio("Ninguno de este tipo", "Hay otros avisos abiertos.", h("button", { type: "button", class: "btn sec mt", text: "Quitar el filtro", onclick: () => { S.avTipo = "todos"; pinta(); } })) : vacio("Nada te espera", "Cuando algo falle o no salga a su hora, aparecerá aquí.")),
      S.avVer === "todos" ? sec("Cerrados", ce.length ? h("div", {}, ce.map((a) => h("button", { type: "button", class: "lg", onclick: () => abreAviso(a) }, h("time", {}, fmtH(a.actualizado)), bola(a.proyecto, "s"), h("span", { class: "q" }, h("b", { text: llano(a.titulo) }), h("span", { text: mayus(diaCorto(a.actualizado)) + ". " + mayus(punto(a.resuelto_como || "resuelto")) }))))) : nota("Ninguno todavía.")) : null),
      h("aside", {}, h("section", { class: "sec" }, h("h2", { text: "Qué suena" }), queSuena())))];
  },
  registro() {
    if (!S.actividad) return cargando();
    const dias = [];
    for (const x of S.actividad) { const k = claveDia(x.en); if (!dias.length || dias.at(-1).k !== k) dias.push({ k, en: x.en, l: [] }); dias.at(-1).l.push(x); }
    const frase1 = (x) => x.tipo === "evento" ? [h("b", { text: x.proceso ? corto(x.proceso) : llano(x.titulo) }), " " + (EV[x.estado] || x.estado) + "." + (x.texto ? " " + mayus(punto(llano(x.texto))) : "") + (x.procesados ? " " + pl(x.procesados, "procesado", "procesados") + "." : "")]
      : [h("b", { text: "Tú. " }), punto(llano(x.titulo) + (x.texto ? " · " + llano(x.texto) : ""))];
    return [[cab(dias.length ? mayus(new Date(ahora()).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", timeZone: ZONA })) : "Nada apuntado todavía", "Lo que ha salido y lo que has tocado tú. Se guarda 90 días."), h("div", { class: "caja pad" })],
      dias.length ? h("div", {}, dias.map((d) => sec(mayus(nombreDia(d.en)), h("div", { class: "cro" }, d.l.map((x) => h("div", { class: "lg" }, h("time", { text: fmtH(x.en) }), bola(x.proyecto, "s"), h("span", {}, frase1(x), x.execution_url ? [" ", h("a", { class: "enl", href: x.execution_url, target: "_blank", rel: "noopener noreferrer", text: "Ver en n8n" })] : null))))))) : nota("Las ejecuciones y lo que hagas aparecerán aquí.")];
  },
  cerveza() {
    const a = loQueToca("cerveza"), d = S.protocolo, t = S.tab.cerveza, sinDato = !d || S.protoFuente === "sin_dato", n = sinDato ? 0 : d.codigos.length;
    const partes = [a.length ? pl(a.length, "flujo", "flujos") : "", n ? pl(n, "pieza", "piezas") : ""].filter(Boolean);
    const c = [cab(partes.length ? partes.join(" y ") + (a.length + n === 1 ? " pide atención" : " piden atención") : "Cerveza va bien", (a.length ? "Los flujos se relanzan desde aquí." : "Los flujos van bien.") + (n ? " Las piezas se arreglan en el Sheet maestro." : ""),
      h("div", { class: "acc" }, boton("Publicar fotos", "publicar", () => ir("mandos"), { clase: "blanco gr" }), DATOS.coleccion ? enlace(DATOS.coleccion, "Ver la web", "linea gr") : null)), fig(true)];
    const tabs = pest("cerveza", [["errores", "Errores", a.length + n], ["marcas", "Marcas", porDecidir()], ["dia", "Su día"], ["flujos", "Flujos"]]);
    if (t === "marcas") return vistaMarcas(tabs);
    if (t === "dia") return [c, [tabs, h("div", { class: "uno" }, jornada("cerveza"))]];
    if (t === "flujos") return [c, [tabs, h("div", { class: "uno" }, grupoFlujos("cerveza"))]];
    if (!d) return [c, [tabs, cargando()[1]]];
    const l = sinDato ? [] : d.codigos.filter((x) => S.grupo === "todas" || x.grupo === S.grupo), raros = Object.entries(d.desconocidos || {});
    const atajo = (id, icono, texto) => X(id) ? h("button", { type: "button", onclick: () => ficha(id) }, ico(icono), h("span", { class: "q" }, h("b", { text: corto(id) }), h("span", { text: texto })), ico("va")) : null;
    const piezas = sinDato ? vacio("Todavía no se lee el Sheet", d.error ? "El último intento falló: " + punto(d.error) : "En cuanto el Centro lo lea, las piezas saldrán aquí.")
      : [S.protoFuente === "viejo" ? h("div", { class: "avi mb" }, h("b", { text: "No puedo leer el Sheet. " }), (d.error ? punto(d.error) + " " : "") + "Esto es lo último que leí bien, " + fecha(S.protoLeido) + ".") : null,
        n ? segm("Qué piezas", [["todas", "Todas", n]].concat(d.grupos.map((g) => [g.k, GRUPO[g.k] || g.nombre, d.codigos.filter((x) => x.grupo === g.k).length])), S.grupo, (k) => { S.grupo = k; pinta(); }, "mb") : null,
        d.nuevos ? h("p", { class: "nota mb" }, pl(d.nuevos, "pieza nueva", "piezas nuevas") + ". ", h("button", { type: "button", class: "enl", text: "Marcar como vistas", onclick: () => protoVistos().then(() => { pintado = ""; pinta(); }) })) : null,
        l.length ? h("div", { class: "rej" }, l.map(filaPieza)) : n ? vacio("Ninguna en este grupo", "Hay piezas en el otro.", h("button", { type: "button", class: "btn sec mt", text: "Quitar el filtro", onclick: () => { S.grupo = "todas"; pinta(); } })) : vacio("Ninguna pieza pendiente", "No hay nada por identificar ni por revisar."),
        raros.length ? h("div", { class: "avi mt" }, h("b", { text: "Estados que no conozco. " }), enumera(raros.map(([e, k]) => "«" + e + "» en " + pl(k, "pieza", "piezas"))) + ". Ningún flujo los recoge: suele ser una errata en el Sheet.") : null,
        d.salidos.length ? plegado("salidos", "Han salido en los últimos 30 días (" + d.salidos.length + ")", h("div", { class: "rej" }, d.salidos.map(filaPieza))) : null];
    const pide = leyendo || d.pedido;
    return [c, [tabs, h("div", { class: "dos" }, h("div", {}, tocan(a, "Flujos que piden algo"), sec("Piezas pendientes", piezas)), h("aside", {},
      sinDato ? null : sec("Por qué están aquí", d.grupos.map((g) => h("div", { class: "cau" }, h("b", { text: g.nombre }), h("p", { text: g.causa })))),
      sec("Para vaciar la lista", h("div", { class: "vias" }, atajo("cerveza.identificar-lote", "identificar", "Claude, en la nube"), atajo("cerveza.barrido", "enriquecer", "Recoge los borradores")),
        h("p", { class: "nota mt", text: S.protoLeido ? "Sheet leído " + desdeHora(S.protoLeido) + ". Se lee cada 10 minutos." : "Sheet sin leer todavía." }),
        h("div", { class: "fila mt" }, boton(pide ? "Leyendo…" : "Leer el Sheet ahora", null, () => leeSheet(), { clase: "sec", mas: { disabled: pide || !puedeApuntar() } }), d.url_hoja ? enlace(d.url_hoja, "Abrir el Sheet") : null))))]];
  },
  moneys() {
    const d = S.ciclo, t = S.tab.moneys, tabs = pest("moneys", [["ciclo", "El ciclo"], ["flujos", "Flujos"]]);
    if (!d) return cargando();
    const m = mesElegido(), T = titularMes(m), u = d.ultimo_cerrado, act = m && m.juntas, curso = m && m.fases.some((f) => f.estado === "en_curso");
    const rev = m && m.fases.find((f) => f.revision), dos = m && m.fases.filter((x) => x.revision).length > 1, f = m && m.fases.find((x) => x.estado !== "revisada"), g = d.siguiente, rv = rev && (S.revisiones || []).find((x) => x.id === rev.revision);
    // `arriba`: la fase que no lleva botón en su fila, porque lo tiene arriba. Con «Dar por buena» arriba, ninguna:
    // si se salta el bloqueo de la revisión, se lanza desde su fila.
    let b = null, arriba = curso ? f : null;
    if (curso) b = boton("En curso", null, () => {}, { clase: "blanco gr", mas: { disabled: true } });
    else if (rev) b = boton("Dar por buena" + (dos ? ": " + tf(rev).t : ""), "ok", async (e) => { e.currentTarget.disabled = true; if (!rv) return revision(rev.revision); const mal = await cierraRevision(rv, "buena"); if (mal) { avisa(mal, true); pinta(); } }, { clase: "blanco gr", mas: { disabled: !puedeApuntar() } });
    else if (m && m.completo && m.acabado) b = boton("Cerrar " + nombreMes(m.mes), "candado", () => cierraMes(m), { clase: "blanco gr", mas: { disabled: !puedeApuntar() } });
    else if (f && !juntasTocan(m) && (m.acabado || f.estado === "rehacer")) {
      arriba = f;
      b = boton(f.id === "csv" ? "Subir el CSV" : tf(f).t, tf(f).i, () => lanzaFase(f, m), { clase: "blanco gr", mas: { disabled: !puedeLanzar() } });
    }
    const trabado = act && pendientesDe(act).length > 0;
    const bAct = act ? boton("Actualizar" + (b ? "" : " " + nombreMes(m.mes)), trabado ? "candado" : "actualizar", () => lanzaFase(act, m), { clase: (b ? "linea" : "blanco") + " gr", mas: { disabled: curso || !puedeLanzar() } }) : null;
    const c = [cab(T.t, T.s, h("div", { class: "acc" }, b, bAct, DATOS.panel ? enlace(DATOS.panel, "Ver el panel", "linea gr") : null)), m ? h("div", { class: "caja pad" }, rutaMes(m)) : h("div", { class: "caja pad" })];
    if (t === "flujos") return [c, [tabs, h("div", { class: "uno" }, grupoFlujos("moneys"))]];
    // Una línea por fase, con todos sus motivos: las del mes dibujado, o si no tiene ninguna, las de los demás
    const todos = d.meses.flatMap((mm) => mm.fases.filter((x) => x.estado !== "en_curso" && pendientesDe(x).length).map((x) => ({ m: mm, f: x, bs: pendientesDe(x) })));
    const bloqs = todos.some((z) => z.m === m) ? todos.filter((z) => z.m === m) : todos;
    const mirar = rv ? sec("Qué mirar en la revisión" + (dos ? " de «" + tf(rev).t + "»" : ""), lista(rv.mirar), h("div", { class: "par bl" }, h("span", { class: "q" }, h("b", { text: "¿Algo no cuadra?" }), h("span", { text: "Se apunta el motivo y toca rehacerlo." })), boton("Rechazar", null, () => hojaRevision(rv, true), { clase: "sec", mas: { disabled: !puedeApuntar() } }))) : null;
    return [c, [tabs, h("div", { class: "dos" }, h("div", {},
      d.revision_sin_mes ? h("section", { class: "sec" }, h("h2", { text: "Una revisión sin mes" }), h("div", { class: "par bl" }, h("span", { class: "q" }, h("b", { text: llano(d.revision_sin_mes.titulo) }), h("span", { text: "De algo lanzado por Telegram. No deja lanzar nada hasta que la cierres." })), boton("Revisar", "revisar", () => revision(d.revision_sin_mes.id)))) : null,
      mirar,
      m ? sec("Las fases de " + nombreMes(m.mes), m.fases.map((x) => filaFase(x, m, arriba))) : sec("Nada abierto", nota(g.texto)),
      sec(curso ? "Mientras tanto" : "Bloqueado por ahora", curso ? nota(act && act.en_curso ? "Al terminar te deja dos revisiones: la de consolidar y la de exportar." : "Al terminar te deja la revisión.") : bloqs.length ? bloqs.map((z) => h("div", { class: "par bl" }, h("span", { class: "hueco" }, ico("candado")), h("span", { class: "q" }, h("b", { text: tf(z.f).t + ", " + nombreMes(z.m.mes) }), h("span", { text: z.bs.map((x) => x.regla === "revision" && rev ? (dos ? "Espera tus revisiones." : "Espera tu revisión.") : punto(x.motivo)).join(" ") })),
        boton("Ver el riesgo", null, () => bloqueo(X(z.f.proceso), z.bs[0], z.m.mes), { clase: "sec" }))) : nota("Nada está bloqueado.")),
      d.sin_mes.length ? sec("Lanzado por Telegram", nota("n8n no dice de qué mes era, así que no cuenta arriba. Si vale, dilo tú con «Está hecha»."), d.sin_mes.map((x) => h("div", { class: "par" }, h("span", { text: x.fase.split(" · ").pop() + ", " + (EV[x.estado] || x.estado) }), h("span", { class: "nota", text: fecha(x.en) })))) : null),
    h("aside", {}, sec("Meses", h("div", { class: "vias uno1" }, d.meses.slice().reverse().map((x) => h("button", { type: "button", "aria-pressed": String(m === x), onclick: () => { S.mes = x.mes; pinta(); scrollTo(0, 0); } }, ico(m === x ? "ok" : "va"), h("span", { class: "q" }, h("b", { text: mayus(x.nombre) }), h("span", { text: titularMes(x).t })), h("span"))),
      h("div", {}, ico("candado"), h("span", { class: "q" }, h("b", { text: mayus(u.nombre) }), h("span", { text: "Cerrado" })), h("span"))),
    u.reabrible ? h("button", { type: "button", class: "enl mt", text: "Reabrir " + u.nombre, disabled: !puedeApuntar(), onclick: () => reabreMes(u) }) : null, h("p", { class: "nota mt", text: "Los meses se cierran en orden, y uno cerrado no se lanza." })),
    sec("El botón Actualizar", nota("Consolida y exporta de una vez, y te deja las dos revisiones juntas. Si prefieres parar en medio, usa Consolidar y luego Exportar. También sirve con el mes a medias; si después entra un CSV, toca repetirlo.")),
    sec("Lo que llega solo", nota("Revolut entra en Splitwise por su cuenta: no tiene parada en la línea. Aquí no se guarda ningún importe ni texto de Splitwise."))))]];
  },
  transcribir() {
    const E = S.envio, cola = X("transcripciones.cola"), apagada = cola && cola.publicado === false, va = E.estado === "enviando", t = S.tab.transcribir;
    const campo = h("input", { id: "link", type: "text", inputmode: "url", placeholder: "Pega aquí el link", autocomplete: "off", value: E.link, disabled: va || apagada, oninput: (e) => { E.link = e.target.value; } });
    const dice = apagada ? h("div", { class: "res mala" }, h("span", { text: "La cola está apagada: no recibirá nada hasta que la enciendas." }), boton("Encender", null, () => cambia(cola), { clase: "blanco", mas: { disabled: !puedeEncender() } }))
      : E.estado === "ok" ? h("div", { class: "res", role: "status" }, ico("ok"), h("span", { text: E.msg })) : E.estado === "mal" ? h("div", { class: "res mala", role: "alert" }, h("span", { text: E.msg }))
        : E.estado === "repetido" ? h("div", { class: "res", role: "alert" }, h("span", { text: "Este link ya lo enviaste " + fecha(E.en) + "." }), boton("Enviar otra vez", null, () => envia(true), { clase: "blanco" }), boton("No", null, () => { E.estado = "reposo"; E.link = ""; pinta(); }, { clase: "linea" })) : null;
    const c = [cab("Envía un link a transcribir", "De YouTube, de X o de otra web. Llega a la cola de Notion."), h("div", { class: "caja pad" }, h("form", { class: "envio", novalidate: true, onsubmit: (e) => { e.preventDefault(); campo.blur(); envia(false); } }, h("label", { class: "sr", for: "link", text: "Link" }), campo,
      h("button", { type: "button", class: "btn linea gr", text: "Pegar", disabled: va || apagada, onclick: async () => { try { E.link = (await navigator.clipboard.readText()).trim(); E.estado = "reposo"; pinta(); } catch (x) { avisa("El navegador no deja leer lo copiado: pégalo a mano.", true); } } }),
      h("button", { type: "submit", class: "btn blanco gr", disabled: va || apagada || !puedeLanzar() }, ico("enviar"), va ? "Enviando…" : "Transcribir")),
    h("label", { class: "marca1" }, h("input", { type: "checkbox", checked: E.forzar, onchange: (e) => { E.forzar = e.target.checked; } }), "Forzar Whisper: no usar los subtítulos del vídeo"), dice)];
    const tabs = pest("transcribir", [["links", "Links"], ["flujos", "Flujos"]]);
    if (t === "flujos") return [c, [tabs, h("div", { class: "uno" }, grupoFlujos("transcripciones"))]];
    const l = S.enviados, R = { aceptado: "En la cola de Notion", rechazado: "Rechazado", fallo: "No llegó" }, a = loQueToca("transcripciones");
    return [c, [tabs, h("div", { class: "dos" }, h("div", {}, tocan(a, "Te toca"), sec("Tus últimos links", !l ? cargando()[1] : l.length ? h("div", { class: "rej" }, l.map((x) => h("div", { class: "p li" }, h("div", { class: "q" }, h("b", { text: x.entrada }), h("span", { class: x.resultado === "aceptado" ? "" : "mal", text: (R[x.resultado] || x.resultado) + (x.motivo && x.resultado !== "aceptado" ? ". " + mayus(punto(x.motivo)) : "") })), h("span", { class: "nota", text: [x.origen, nombreDia(x.en) === "hoy" ? fmtH(x.en) : diaCorto(x.en)].filter(Boolean).join(", ") })))) : nota("Nada enviado todavía desde el Centro."))),
      h("aside", {}, sec("Después de enviarlo", nota("El Centro sabe que el link llegó a la cola, pero no cómo avanza: eso se ve en Notion."), DATOS.cola ? h("div", { class: "fila mt" }, enlace(DATOS.cola, "Abrir la cola en Notion")) : null)))]];
  },
};

/* ───────── Arranque ───────── */
document.body.prepend(sprite());
franja("modo", TXT_MODO[MODO] ? { texto: TXT_MODO[MODO] } : null);
franja("local", LOCAL ? { texto: "Datos de ejemplo: aquí no se toca nada de verdad." } : null);
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && !$("hoja").open && !$("app").hidden && S.procesos && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); busca(); }
});
window.addEventListener("hashchange", () => { const v = vistaDe(location.hash.slice(1)); if (v && v !== S.v) ir(v); });
document.addEventListener("visibilitychange", () => { if (!document.hidden && !$("app").hidden) ponAlDia(); });
let yendo = false;
setInterval(async () => {
  if (document.hidden || $("app").hidden || yendo) return;
  yendo = true;
  try { await ponAlDia(); } finally { yendo = false; }
}, 5000);
(async () => {
  const l = await cargaAcceso();
  if (l.status === 401) return muestraAcceso();
  $("app").hidden = false;
  pinta();
  await refrescar(true);
  pinta();
})();
