// Centro de mando · interfaz v3: marcas (PLAN/06_TRAMO_4_PASO_A_PASO.md). La semana por fases y contestar a los
// candidatos. El artículo se lee en Notion; la respuesta se da aquí una vez, y n8n la escribe en las dos bases.
"use strict";

const DICHO = { subir: "Subir ya", aceptar: "Aceptar", mas_adelante: "Más adelante", rechazar: "Rechazar" };
const M_FLUJO = "cerveza.marcas", M_PROPONE = "cerveza.protocolo-marcas";
const sinMarcas = () => !S.marcas || S.marcasFuente === "sin_dato";
const porDecidir = () => sinMarcas() ? 0 : S.marcas.decidir.filter((a) => !enCamino(a)).length;
const enCamino = (a) => a.respuesta && a.respuesta.estado === "enviada";
const propone = (clase) => { const p = X(M_PROPONE); return p && tieneBoton(p) ? boton(p.estado === "en_curso" ? "Proponiendo…" : "Pedir candidatos", "enriquecer", () => lanzar(p), { clase, mas: { title: porqueNo(p), disabled: !puedeLanzar() || Boolean(porqueNo(p)) } }) : null; };
const deMarca = (a) => a.marca || a.nombre || a.codigo;
const saleSolo8 = () => { const x = X(M_FLUJO); return x && x.publicado !== false && x.proxima ? nombreDia(x.proxima).replace(/^(\S+), .*/, "el $1") : null; };

/* ───────── La semana, en cuatro fases ───────── */
function fasesMarcas(d) {
  const n = porDecidir(), x = X(M_FLUJO) || {}, p = X(M_PROPONE) || {}, s = d.semana, sale = saleSolo8();
  const subiendo = d.decidir.concat(d.listo, d.mas_adelante, d.rechazado).some((a) => enCamino(a) && a.respuesta.respuesta === "subir");
  return [{ t: "Proponer", i: "enriquecer", s: p.estado === "en_curso" ? "ya" : p.estado === "error" ? "ko" : s.propuesto ? "ok" : "", d: p.estado === "en_curso" ? "Claude está en ello" : p.estado === "error" ? "Falló" : s.propuesto ? "Hecho esta semana" : s.propuesta_en ? "Última, " + diaCorto(s.propuesta_en + "T12:00:00Z") : "Sin ninguna" },
    { t: "Decidir", i: "revisar", rev: true, s: n ? "te" : s.propuesto ? "ok" : "", d: n ? pl(n, "te espera", "te esperan") : "Nada pendiente" },
    { t: "Publicar", i: "publicar", s: x.estado === "en_curso" || subiendo ? "ya" : x.estado === "error" ? "ko" : "", d: x.estado === "en_curso" || subiendo ? "Subiendo" : x.estado === "error" ? "Falló" : x.publicado === false ? "Apagado, no saldrá" : pl(d.listo.length, "listo", "listos") + (d.listo.length && sale ? ", " + sale : "") },
    { t: "En la web", i: "ok", s: s.publicados ? "ok" : "", d: s.publicados ? pl(s.publicados, "nuevo", "nuevos") + " esta semana" : pl(d.en_web, "en total", "en total") }];
}
function campoMarcas(d) {
  const n = porDecidir(), sale = saleSolo8(), x = X(M_FLUJO) || {};
  const t = n ? pl(n, "artículo espera", "artículos esperan") + " tu respuesta" : d.listo.length ? pl(d.listo.length, "artículo listo", "artículos listos") + " para la web" : "Marcas al día";
  const s = n ? "Léelos en Notion y contesta aquí: una respuesta vale para todo." : d.listo.length ? (x.publicado === false ? "El flujo que los sube está apagado: enciéndelo en Flujos." : sale ? "Salen " + sale + "." : "Salen cuando lances Marcas y artículos.") : "No hay nada que contestar.";
  return [cab(t, s, h("div", { class: "fila" }, propone("blanco gr"), boton("Subir un artículo", "publicar", () => buscaArticulo(), { clase: "blanco gr" }))), h("div", { class: "caja pad" }, ruta(fasesMarcas(d), "c", "ci"))];
}

/* ───────── Contestar ───────── */
function comoVa(a) {
  const r = a.respuesta;
  if (r && r.estado === "enviada") return "«" + DICHO[r.respuesta] + "», en camino";
  if (r && r.estado === "fallida") return h("span", { class: "mal en", text: "«" + DICHO[r.respuesta] + "» no llegó" });
  if (a.sin_marcar) return "Dijiste que sí, pero no está marcado para la web";
  if (a.grupo === "listo" && a.sin_pulir) return "Espera a que se pula, el martes";
  return a.nombre || "";
}
function filaArticulo(a) {
  return h("div", { class: "p li" }, h("button", { type: "button", class: "q", onclick: () => contesta(a) }, h("b", { text: deMarca(a) }), h("span", {}, comoVa(a)), h("span", { text: [a.codigo, a.piezas ? pl(a.piezas, "pieza", "piezas") : ""].filter(Boolean).join(", ") })),
    enCamino(a) ? h("span", { class: "nota", text: fmtH(a.respuesta.en) }) : a.grupo === "publicado" ? ico("ok") : boton(a.grupo === "decidir" ? "Contestar" : "Cambiar", null, () => contesta(a), { clase: a.grupo === "decidir" ? "" : "sec", mas: { "aria-label": (a.grupo === "decidir" ? "Contestar, " : "Cambiar, ") + deMarca(a) } }));
}
function contesta(a) {
  const d = S.marcas, puede = d.conectado && puedeLanzar() && S.marcasFuente === "fresco" && !enCamino(a), web = a.grupo === "publicado";
  const nota1 = h("textarea", { class: "bus", id: "mNota", rows: 2, maxlength: d.max_comentario });
  const b = (k, icono, texto, no, clase) => boton(texto, icono, () => responde(a, k, nota1.value), { clase: clase + " gr", mas: { disabled: !puede || Boolean(no) } });
  const x = X(M_FLUJO), sale = saleSolo8(), noSubir = a.no_subir || (x && x.publicado === false ? "«" + x.corto + "» está apagado: enciéndelo para poder subirlo" : null);
  const porque = web ? null : noSubir;
  abre(deMarca(a), [bola("cerveza"), a.codigo], [
    a.nombre ? h("p", { text: punto(a.nombre) }) : null,
    a.respuesta && a.respuesta.estado === "fallida" ? ojo("No llegó.", punto(a.respuesta.motivo)) : null,
    h("div", { class: "fila" }, a.url ? enlace(a.url, "Leer el artículo", "sec gr") : nota("Sin enlace en Notion.")),
    kv([["Por qué", a.motivo], ["Alternativa", (a.alternativa || "").replace(/^Alternativa: */, "")], ["Piezas", a.piezas], ["Dijiste", a.comentario]]),
    web ? nota("Ya está en la web.") : enCamino(a) ? nota("«" + DICHO[a.respuesta.respuesta] + "» enviada " + desdeHora(a.respuesta.en) + ". Se da por hecha cuando se vea en Notion.") : [
      h("div", { class: "col" }, h("label", { for: "mNota", text: "Un comentario, si quieres" }), nota1),
      h("div", { class: "fila" }, b("subir", "publicar", "Subir ya", noSubir, ""), a.grupo === "listo" ? null : b("aceptar", "ok", "Aceptar", a.no_aceptar, "sec"),
        a.estado && a.grupo !== "mas_adelante" ? b("mas_adelante", null, "Más adelante", null, "sec") : null, a.estado && a.grupo !== "rechazado" ? b("rechazar", null, "Rechazar", null, "sec") : null),
      porque ? nota(punto(porque)) : null,
      nota(!d.conectado ? "Todavía no se puede contestar desde aquí: falta conectarlo con n8n. De momento, en Notion." : S.marcasFuente !== "fresco" ? "No hay una lectura reciente de Notion: no se contesta a ciegas."
        : a.grupo === "listo" || a.no_aceptar ? "" : "«Aceptar» lo deja listo" + (sale ? " y sale " + sale : " para la próxima salida") + ". «Subir ya» lo publica ahora.")]]);
}
async function responde(a, k, texto) {
  const que = { codigo: a.codigo, respuesta: k, comentario: texto.trim() };
  const r = await conHuella((p) => api("POST", "/api/marcas/responder", que, conPermiso(p)), DICHO[k] + ": " + deMarca(a), { proyecto: "cerveza", lista: [
    { subir: "Queda aceptado y marcado, y se publica solo este artículo.", aceptar: "Queda aceptado y marcado para la web.", mas_adelante: "Queda guardado para otra semana.", rechazar: "Queda rechazado." }[k],
    "Se escribe en el LOG y en la Biblioteca: no tienes que tocar Notion.", k === "subir" ? "Gasta la API de pago que ya usaba este flujo." : "", que.comentario ? "Tu comentario: " + punto(que.comentario) : ""] });
  if (!r) return;
  if (r.status === 202) { if ($("hoja").open) cierra(); avisa(deMarca(a) + ": enviado."); } else avisa(motivoDe(r, "No se pudo contestar"), true);
  await ponAlDia(true);
}
// Subir uno que nadie ha propuesto: por código, marca o nombre
function buscaArticulo() {
  const salen = h("div", {}), q = h("input", { class: "bus", id: "mq", type: "search", placeholder: "Código, marca o cerveza", autocomplete: "off", autofocus: true, oninput: () => { clearTimeout(t); t = setTimeout(pon, 250); } });
  let t = null, vez = 0;
  async function pon() {
    const v = q.value.trim(), yo = ++vez;
    if (v.length < 2) return vacia(salen, nota("Escribe al menos dos letras."));
    const r = await api("GET", "/api/marcas/buscar?q=" + encodeURIComponent(v));
    if (yo !== vez || !salen.isConnected) return;
    if (r.status !== 200) return vacia(salen, nota(motivoDe(r, "No se pudo buscar")));
    const l = r.json.datos;
    vacia(salen, l.length ? l.map((a) => h("button", { type: "button", class: "p li", onclick: () => contesta(a) }, h("span", { class: "q" }, h("b", { text: deMarca(a) }), h("span", { text: [a.nombre, a.codigo].filter(Boolean).join(", ") }), a.no_subir ? h("span", { text: punto(a.no_subir) }) : null), ico(a.grupo === "publicado" ? "ok" : "va"))) : nota("Ningún artículo de la Biblioteca se llama así."),
      r.json.total > l.length ? nota("Hay " + r.json.total + ": escribe algo más.", "mt") : null);
  }
  abre("Subir un artículo", lineaDe("cerveza"), [h("label", { class: "sr", for: "mq", text: "Buscar un artículo" }), q, salen]);
  pon();
}

/* ───────── La pestaña ───────── */
let leyendoNotion = false;
async function leeNotion() {
  const antes = S.marcasLeido, r = await api("POST", "/api/marcas/leer");
  if (r.status !== 202) return avisa(motivoDe(r, "No se pudo pedir la lectura"), true);
  leyendoNotion = true; pinta();
  for (let i = 0; i < 16 && S.marcasLeido === antes; i++) { await new Promise((ok) => setTimeout(ok, 5000)); await refrescar(true); }
  leyendoNotion = false;
  avisa(S.marcasLeido !== antes ? "Notion leído." : "No se ha podido leer Notion.", S.marcasLeido === antes);
  pinta();
}
function vistaMarcas(tabs) {
  const d = S.marcas;
  if (sinMarcas()) return [cab("Marcas", "La semana, por fases, y los artículos que esperan tu respuesta."),
    [tabs, vacio("Todavía no se lee Notion", d && d.error ? "El último intento falló: " + punto(d.error) : "En cuanto el Centro lo lea, los candidatos saldrán aquí.")]];
  const x = X(M_FLUJO), p = X(M_PROPONE), pide = leyendoNotion || d.pedido, reja = (l) => h("div", { class: "rej" }, l.map(filaArticulo));
  return [campoMarcas(d), [tabs, h("div", { class: "dos" }, h("div", {},
    S.marcasFuente === "viejo" ? h("div", { class: "avi mb" }, h("b", { text: "No puedo leer Notion. " }), (d.error ? punto(d.error) + " " : "") + "Esto es lo último que leí bien, " + fecha(S.marcasLeido) + ".") : null,
    sec("Esperan tu respuesta", d.decidir.length ? reja(d.decidir) : vacio("Nada que contestar", "Cuando haya candidatos nuevos, saldrán aquí.")),
    d.listo.length ? sec("Listos para la web", reja(d.listo)) : null,
    d.propuestas.length ? sec("También pendiente en el LOG", nota("Nombres y conflictos: de momento se contestan en Notion."), h("div", { class: "rej" }, d.propuestas.map((f) => h("div", { class: "p li" }, h("span", { class: "q" }, h("b", { text: f.titulo }), h("span", { text: f.motivo || f.tipo })), f.url ? enlace(f.url, "Abrir") : null)))) : null,
    d.mas_adelante.length ? plegado("mAdelante", "Más adelante (" + d.mas_adelante.length + ")", reja(d.mas_adelante)) : null,
    d.rechazado.length ? plegado("mNo", "Rechazados (" + d.rechazado.length + ")", reja(d.rechazado)) : null,
    d.publicados.length ? plegado("mWeb", "Publicados hace poco (" + d.publicados.length + ")", reja(d.publicados)) : null),
  h("aside", {}, sec("Quién hace qué", h("div", { class: "cau" }, h("b", { text: "Proponer" }), h("p", { text: p ? "Claude, en la nube. " + punto(cuandoPropone(p)) : "Claude." }), p && p.sin_conectar ? nota(porqueNo(p), "mt") : null), h("div", { class: "cau" }, h("b", { text: "Decidir" }), h("p", { text: "Tú, aquí. Se escribe en el LOG y en la Biblioteca a la vez." })),
    h("div", { class: "cau" }, h("b", { text: "Publicar" }), h("p", { text: x ? (x.publicado === false ? "n8n. Apagado: no saldrá." : "n8n, " + cuandoSale(x) + ".") : "n8n." }))),
  sec("Notion", h("p", { class: "nota", text: "Leído " + desdeHora(S.marcasLeido) + ". Se lee cada 10 minutos." }), h("div", { class: "fila mt" }, boton(pide ? "Leyendo…" : "Leer Notion ahora", null, () => leeNotion(), { clase: "sec", mas: { disabled: pide || !puedeApuntar() } })))))]];
}
const cuandoPropone = (x) => x.programado === false ? "Cuando tú se lo pides: su horario está apagado" : mayus(cuandoSale(x));
