// Centro de mando · interfaz v3: lanzar, encender y las hojas (INTERFAZ_V3.md § 4.9 y § 4.11).
// Nada se da por hecho hasta que lo dice el servidor: tras cada acción se vuelve a leer.
"use strict";

$("hoja").addEventListener("cancel", (e) => { e.preventDefault(); cierra(); });
$("hoja").addEventListener("click", (e) => { if (e.target === $("hoja")) cierra(); });

const lista = (l) => h("ul", { class: "lis" }, l.filter(Boolean).map((t) => h("li", { text: t })));
const ojo = (titulo, texto) => h("div", { class: "avi" }, h("b", { text: titulo + " " }), texto);
const kv = (pares) => h("dl", { class: "kv" }, pares.filter((p) => p && p[1]).map(([a, b]) => [h("dt", { text: a }), h("dd", {}, b)]));

// Una confirmación sin huella: solo para lo que el servidor no pide confirmar
function confirma(titulo, proyecto, puntos, si, riesgo) {
  return new Promise((res) => {
    abre(titulo, lineaDe(proyecto), [riesgo ? ojo("Ojo.", riesgo) : null, lista(puntos),
      h("div", { class: "fila" }, boton(si, null, () => { alCerrar = null; cierra(); res(true); }, { clase: "gr" }),
        boton("Cancelar", null, () => cierra(), { clase: "sec gr", mas: { autofocus: true } }))], () => res(false));
  });
}

/* ───────── Lanzar ───────── */
async function lanzar(x, params, mes) {
  if (!x) return avisa("No encuentro ese proceso.", true);
  if (!puedeLanzar()) return avisa(S.corte ? "Ahora mismo no hay lectura buena de n8n: no se puede lanzar nada." : TXT_MODO[MODO], true);
  const no = porqueNo(x);
  if (no) return avisa(x.corto + ": " + no, true);
  if (!params && x.proyecto === "moneys" && x.id !== "moneys.fase1" && (x.parametros || []).some((p) => p.nombre === "mes")) return lanzaDelCiclo(x);
  if ((x.parametros || []).length && !params) return eligeParametros(x, mes);
  const re = x.estado === "error" || x.estado === "sin_senal";
  const con = params ? Object.entries(params).filter(([k]) => k !== "anio").map(([k, v]) => v && v.nombre ? v.nombre : k === "mes" ? nombreMes("2026-" + String(v).padStart(2, "0")) : v).join(", ") : "";
  const r = await conHuella((p) => api("POST", "/api/procesos/" + encodeURIComponent(x.id) + "/lanzar", { parametros: params || {}, ciclo_mes: mes }, conPermiso(p)),
    x.id === "moneys.actualizar" ? "Actualizar " + con : x.proyecto === "moneys" && params && params.mes ? x.corto + " " + con : x.id === "moneys.fase1" ? "Subir el CSV de " + nombreMes(mes) : (re ? "Reintentar " : "Lanzar ") + x.corto + (con ? ": " + con : ""), { proyecto: x.proyecto, lista: [
      x.para_que, mes ? "Archivo: " + con + "." : "",
      x.motor === "claude-nube" ? "Corre en la nube y gasta cuota de tu suscripción de Claude." : "",
      (x.gasta || []).includes("anthropic_api") ? "Gasta la API de pago que ya usaba este flujo." : "",
      x.id === "moneys.actualizar" ? "Al terminar te deja dos revisiones: la de consolidar y la de exportar." : x.proyecto === "moneys" ? "Al terminar te deja una revisión." : "",
      "No cambia ningún interruptor."] });
  if (!r) return;
  if (r.status === 202) avisa(x.corto + (r.json.estado === "en_cola" ? ": en cola." : ": enviado."));
  else if (r.status === 409 && r.json.bloqueo) {
    await ponAlDia(true);
    return bloqueo(x, r.json.bloqueo, mes || (params && params.anio ? params.anio + "-" + String(params.mes).padStart(2, "0") : null));
  } else avisa(x.corto + ": " + motivoDe(r, "no se pudo lanzar"), true);
  await ponAlDia(true);
}
const NOMBRE_PARAM = { coleccion: "Colección", mes: "Mes", anio: "Año", archivo: "Archivo" };
function eligeParametros(x, mes) {
  const msg = h("p", { class: "mal", role: "alert" });
  const campos = x.parametros.map((p, i) => {
    const id = "par" + i;
    const el = p.tipo === "lista" ? h("select", { class: "bus", id }, p.valores.map((v) => h("option", { value: v, text: v })))
      : p.tipo === "entero" ? h("input", { class: "bus", id, type: "number", inputmode: "numeric", min: p.min, max: p.max, step: 1 })
        // Sin `accept`: Android filtra por el tipo que cada app le pone al archivo y puede dejar un .csv en gris.
        // La extensión se comprueba al seguir, aquí y en el servidor.
        : h("input", { class: "bus", id, type: "file" });
    return { p, el, id };
  });
  // El CSV no dice de qué mes es: lo dice Nieto, entre los meses abiertos de la guía
  const meses = x.id === "moneys.fase1" ? (S.ciclo ? S.ciclo.meses : []) : null;
  const selMes = meses ? h("select", { class: "bus", id: "parMes" }, meses.map((m) => h("option", { value: m.mes, text: mayus(m.nombre), selected: m.mes === mes }))) : null;
  const leer = (f) => new Promise((ok, ko) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1] || ""); r.onerror = () => ko(r.error); r.readAsDataURL(f); });
  const seguir = h("button", { class: "btn gr", type: "submit", text: "Seguir" });
  async function sigue(ev) {
    ev.preventDefault();
    msg.textContent = "";
    const van = {};
    for (const { p, el } of campos) {
      const n = NOMBRE_PARAM[p.nombre] || p.nombre;
      const mal = (t) => { msg.textContent = t; el.focus(); };
      if (p.tipo === "lista") van[p.nombre] = el.value;
      else if (p.tipo === "entero") {
        const v = Number(el.value);
        if (el.value === "" || !Number.isInteger(v) || v < p.min || v > p.max) return mal(n + ": un número entre " + p.min + " y " + p.max + ".");
        van[p.nombre] = v;
      } else {
        const f = el.files && el.files[0];
        if (!f) return mal("Elige el archivo " + p.extension + ".");
        if (!f.name.toLowerCase().endsWith(p.extension.toLowerCase())) return mal("Tiene que ser un archivo " + p.extension + ".");
        if (f.size > p.max_bytes) return mal("El archivo pasa de " + Math.floor(p.max_bytes / 1048576) + " MB.");
        seguir.disabled = true;
        try { van[p.nombre] = { nombre: f.name, contenido: await leer(f) }; } catch (e) { seguir.disabled = false; return mal("No se pudo leer el archivo."); }
      }
    }
    cierra();
    lanzar(x, van, selMes ? selMes.value : undefined);
  }
  if (meses && !meses.length) return avisa("No hay ningún mes abierto al que llevar el CSV.", true);
  abre(x.id === "moneys.fase1" ? "Subir el CSV" : "Lanzar " + x.corto, lineaDe(x.proyecto), [x.para_que ? h("p", { text: x.para_que }) : null,
    h("form", { class: "col", novalidate: true, onsubmit: sigue },
      selMes ? [h("label", { for: "parMes", text: "¿De qué mes es?" }), selMes] : null,
      campos.map(({ p, el, id }) => [h("label", { for: id, text: p.tipo === "archivo" ? "Archivo " + p.extension + " de Trade Republic, hasta " + Math.floor(p.max_bytes / 1048576) + " MB" : NOMBRE_PARAM[p.nombre] || p.nombre }), el]),
      msg, h("div", { class: "fila" }, seguir, boton("Cancelar", null, () => cierra(), { clase: "sec gr" }))),
    meses ? nota("El Centro no guarda el archivo: lo pasa al Lanzador, que lo deja en Drive y lanza la fase I, como por Telegram.") : null]);
}

/* ───────── Encender y apagar (P10: solo cambia lo que Nieto toca) ───────── */
async function ocupa(id, hace) {
  S.ocupado.add(id); pinta();
  try { return await hace(); } finally { S.ocupado.delete(id); await refrescar(true); pinta(); }
}
const noEncender = () => S.corte ? "Ahora mismo no hay lectura buena de n8n: no se puede encender ni apagar nada." : TXT_MODO.lectura;
async function cambia(x) {
  if (!puedeEncender()) return avisa(noEncender(), true);
  if (x.motor !== "n8n") return cambiaHorario(x);
  if (x.publicado === null) return avisa("Aún no se ha leído este flujo de n8n: espera a la siguiente lectura.", true);
  const on = !x.publicado, dudoso = on && x.borrador_distinto === null;
  let riesgo = (on ? x.ojo_encender : x.ojo_apagar) || null;
  const aceptar = on && x.borrador_distinto !== false;
  if (aceptar) {
    riesgo = dudoso ? "El Centro no ha visto nunca este flujo encendido y no sabe qué versión tenía publicada. Encenderlo publica la que esté guardada en n8n."
      : "Tiene cambios sin publicar. Encenderlo publica lo guardado en n8n, no la última versión que estuvo en marcha.";
    if (!await confirma("Encender " + x.corto + " con otra versión", x.proyecto, ["Hazlo solo si sabes qué ha cambiado.", "Si no, míralo antes en n8n."], "Seguir", riesgo)) return;
  }
  const r = await conHuella((p) => api("POST", "/api/flujos/" + encodeURIComponent(x.id) + "/interruptor", { encender: on, aceptar_borrador: aceptar }, conPermiso(p)),
    (on ? "Encender " : "Apagar ") + x.corto, { proyecto: x.proyecto, riesgo, lista: [on ? "Cuándo sale: " + cuandoSale(x) + "." : "No saldrá hasta que lo enciendas, y no avisará de «Sin señal».", "Se queda así hasta que lo cambies tú."] });
  if (!r) return;
  await ocupa(x.id, async () => {});
  avisa(r.status === 200 ? x.corto + (r.json.publicado ? ": encendido." : ": apagado.") : x.corto + ": " + motivoDe(r, "n8n no aplicó el cambio, se queda como estaba"), r.status !== 200);
}
async function cambiaHorario(x) {
  const on = !x.programado;
  const r = await conHuella((p) => api("POST", "/api/horarios/" + encodeURIComponent(x.id) + "/interruptor", { encender: on }, conPermiso(p)),
    (on ? "Encender" : "Apagar") + " el horario de " + x.corto, { proyecto: x.proyecto, riesgo: on ? x.ojo_encender : x.ojo_apagar,
      lista: on ? ["La lanzará el Centro " + x.horario + ".", "Se queda así hasta que lo cambies tú."] : [x.id === "cerveza.identificar-lote" ? "Dejará de salir sola. A mano y dentro de «Publicar fotos» sigue funcionando." : "Dejará de salir sola. A mano sigue funcionando."] });
  if (!r) return;
  avisa(r.status === 200 ? x.corto + ": horario " + (r.json.programado ? "encendido." : "apagado.") : x.corto + ": " + motivoDe(r, "no se pudo cambiar el horario"), r.status !== 200);
  await refrescar(true); pinta();
}
async function cambiaTodos(ambito) {
  if (!puedeEncender()) return avisa(noEncender(), true);
  const on = S.mandos.todos[ambito].estado !== "encendido", global = ambito === "global";
  const cambian = [...S.x.values()].filter((x) => x.en_todos && x.interruptor === "normal" && (global || x.proyecto === ambito) && (on ? x.publicado !== true : x.publicado === true));
  const fuera = on ? cambian.filter((x) => x.borrador_distinto !== false) : [], van = cambian.filter((x) => !fuera.includes(x));
  const donde = global ? "todos los proyectos" : PROY[ambito].n;
  if (!van.length) return avisa(fuera.length ? "Los que faltan tienen cambios sin publicar: enciéndelos uno a uno." : "Ya están así.");
  const r = await conHuella((p) => api("POST", "/api/todos/" + ambito + "/interruptor", { encender: on }, conPermiso(p)),
    (on ? "Encender " : "Apagar ") + pl(van.length, "flujo", "flujos") + " de " + donde, { proyecto: global ? null : ambito,
      riesgo: on ? "Los que tienen hora empezarán a salir." : "Nada de esto saldrá hasta que lo enciendas.",
      lista: van.map((x) => x.corto).concat(fuera.map((x) => "Se queda fuera: " + x.corto + (x.borrador_distinto ? ", con cambios sin publicar." : ", sin versión conocida.") + " Hazlo aparte."), ["Los receptores de errores no cambian."]) });
  if (!r) return;
  await refrescar(true); pinta();
  if (r.status !== 200) return avisa(motivoDe(r, "No se pudo aplicar"), true);
  const mal = r.json.flujos.filter((f) => !f.ok);
  if (!mal.length) return avisa(pl(r.json.flujos.length, "flujo " + (on ? "encendido" : "apagado"), "flujos " + (on ? "encendidos" : "apagados")) + ".");
  abre(mal.length === r.json.flujos.length ? "No ha cambiado ninguno" : "Han quedado " + mal.length + " sin cambiar", lineaDe(global ? null : ambito), [
    h("div", {}, r.json.flujos.map((f) => h("div", { class: "par" }, h("span", { text: corto(f.id) }), h("b", { class: f.ok ? "" : "mal", text: f.ok ? (on ? "Encendido" : "Apagado") : mayus(f.motivo || "No ha cambiado") })))),
    h("div", { class: "fila" }, boton("Reintentar esos", null, () => { cierra(); cambiaTodos(ambito); }, { clase: "gr" }), boton("Dejarlo así", null, () => cierra(), { clase: "sec gr" })),
    nota("Nada se deshace ni se repite solo. Queda en el Registro.")]);
}

/* ───────── Interruptor y botón de lanzar, iguales en todas las pantallas ───────── */
const conInterruptor = (x) => (x.motor === "n8n" && x.interruptor === "normal") || x.programado === true || x.programado === false;
function llavin(x) {
  const on = x.motor === "n8n" ? x.publicado : x.programado, oc = S.ocupado.has(x.id);
  return h("button", { type: "button", class: "sw", role: "switch", "aria-checked": String(on === true), "aria-busy": oc || null, "aria-label": (x.motor === "n8n" ? "" : "Horario de ") + x.corto,
    disabled: !puedeEncender() || oc || (x.motor === "n8n" && x.publicado === null), onclick: () => cambia(x) });
}
const play = (x) => tieneBoton(x) ? h("button", { type: "button", class: "play", "aria-label": "Lanzar " + x.corto, title: porqueNo(x), disabled: !puedeLanzar() || Boolean(porqueNo(x)), onclick: () => lanzar(x) }, ico("play")) : h("span");
const verN8n = (url) => url ? enlace(url, "Ver en n8n", "sec gr") : null;

/* ───────── Ficha de un proceso ───────── */
function ficha(id) {
  const x = X(id);
  if (!x) return avisa("No encuentro ese proceso.", true);
  const u = x.ultimo, mal = x.estado === "error" || x.estado === "sin_senal", no = porqueNo(x), dias = h("div", {});
  const texto = x.estado === "sin_senal" ? x.motivo || "Tenía que haber salido y no hay ninguna ejecución." : u && u.resumen || "n8n no dice más: míralo en su ejecución.";
  const on = x.motor === "n8n" ? x.publicado : x.programado;
  abre(x.corto, lineaDe(x.proyecto) || [bola("centro"), "Centro"], [
    mal ? ojo(x.estado === "sin_senal" ? "Sin señal." : "Falló " + desdeHora(u.ocurrido_en) + ".", mayus(punto(llano(texto)))) : null,
    x.para_que ? h("p", { text: x.para_que }) : null,
    x.revision ? h("div", { class: "fila" }, boton("Abrir su revisión", "revisar", () => revision(x.revision), { clase: "gr" })) : null,
    tieneBoton(x) || (u && u.execution_url) ? h("div", { class: "fila" },
      tieneBoton(x) ? boton(x.estado === "en_curso" ? "En curso" : mal ? "Reintentar" : "Lanzar ahora", "play", () => lanzar(x), { clase: x.revision ? "sec gr" : "gr", mas: { disabled: !puedeLanzar() || Boolean(no) } }) : null,
      verN8n(u && u.execution_url)) : null,
    no && x.estado !== "en_curso" ? nota(no) : null,
    conInterruptor(x) ? h("div", { class: "par" }, h("span", { class: "q" }, h("b", { text: on === null ? "Sin leer de n8n" : on ? "Encendido" : "Apagado" }),
      h("span", { text: x.motor !== "n8n" ? "Su horario: " + x.horario : on ? "Sale a su hora" : "No saldrá hasta que lo enciendas" }), avisoVersion(x)), llavin(x))
      : x.interruptor === "siempre" ? h("div", { class: "par" }, h("span", { class: "q" }, h("b", { text: x.publicado === false ? "Apagado en n8n" : "Siempre encendido" }), h("span", { text: x.publicado === false ? "Debería estar encendido: enciéndelo en n8n" : "No se apaga desde aquí" })), h("span", { class: "hueco" }, ico("candado"))) : null,
    kv([["Cuándo", mayus(cuandoSale(x))], x.proxima && saleSolo(x) ? ["Próxima", mayus(fecha(x.proxima)) + ", " + falta(x.proxima)] : null,
      ["Última", u ? mayus(fecha(u.ocurrido_en)) + ". " + mayus(punto(llano(u.resumen) || { completado: "terminó bien", fallido: "falló", parcial: "terminó a medias", sin_pendientes: "no había nada pendiente", iniciado: "ha empezado", rechazado: "no se ejecutó" }[u.estado] || u.estado)) : "Sin ninguna ejecución apuntada"],
      u && u.duracion_segundos ? ["Tardó", u.duracion_segundos < 60 ? Math.round(u.duracion_segundos) + " s" : rato(u.duracion_segundos * 1e3)] : null,
      ["Motor", MOTOR[x.motor] || x.motor], x.nombre !== x.corto ? ["Su nombre", x.nombre] : null]),
    dias]);
  api("GET", "/api/procesos/" + encodeURIComponent(id) + "/dias").then((r) => {
    if (r.status !== 200 || !dias.isConnected || r.json.datos.every((d) => d.estado === "nada")) return;
    const dice = { bien: "bien", fallo: "falló", sin_senal: "no salió", en_curso: "en curso", nada: "sin ejecuciones" };
    agrega(dias, [h("h3", { text: "Los últimos siete días" }), h("ol", { class: "sem" }, r.json.datos.map((d, i) => {
      const letra = i === 6 ? "hoy" : new Date(d.fecha + "T12:00:00Z").toLocaleDateString("es-ES", { weekday: "narrow", timeZone: "UTC" });
      return h("li", { class: { fallo: "ko", sin_senal: "ko", nada: "no" }[d.estado], title: dice[d.estado] }, h("i"), h("span", { "aria-hidden": "true", text: letra }), h("span", { class: "sr", text: d.fecha + ": " + dice[d.estado] }));
    }))]);
  });
}
const avisoVersion = (x) => x.motor !== "n8n" || x.interruptor !== "normal" ? null : x.borrador_distinto ? h("span", { class: "ojo", text: "Con cambios sin publicar en n8n" })
  : x.publicado === false && x.borrador_distinto === null ? h("span", { text: "No se sabe qué versión tenía publicada" }) : null;

/* ───────── Revisión: la misma hoja desde Avisos, la ficha y MONEYS ───────── */
async function traeRevision(cual) {
  const r = await api("GET", "/api/revisiones");
  return r.status === 200 ? r.json.revisiones.find(cual) : null;
}
async function cierraRevision(rv, resultado, texto) {
  const r = await api("POST", "/api/revisiones/" + rv.id + "/cerrar", { resultado, nota: texto || "" });
  if (r.status !== 200) return motivoDe(r, "No se pudo cerrar la revisión");
  cierra();
  avisa(resultado === "buena" ? "Revisión cerrada: dada por buena." : "Rechazada. Queda apuntado qué falló.");
  await ponAlDia(true);
  return null;
}
async function revision(id, rechazar) {
  const rv = await traeRevision((x) => x.id === id);
  if (!rv) return avisa("No encuentro esa revisión.", true);
  hojaRevision(rv, rechazar);
}
function hojaRevision(rv, rechazar) {
  const abierta = rv.estado === "abierta" || rv.estado === "vista", p = X(rv.proceso);
  const msg = h("p", { class: "mal", role: "alert" });
  const texto = h("textarea", { class: "bus", id: "revNota", rows: 3, maxlength: 500, autofocus: rechazar });
  const bRech = boton("Rechazar", null, async (e) => {
    if (!texto.value.trim()) { msg.textContent = "Escribe qué no cuadra: sin nota no se puede rechazar."; texto.focus(); return; }
    await pulsa(e.currentTarget, () => cierraRevision(rv, "rechazada", texto.value.trim()));
  }, { clase: rechazar ? "gr" : "sec gr" });
  const pulsa = async (b, hace) => { b.disabled = true; const mal = await hace(); b.disabled = false; msg.textContent = mal || ""; };
  abre(llano(rv.titulo), lineaDe(p ? p.proyecto : "moneys"), [
    rv.motivo === "fallo" ? ojo("Falló.", "Esta ejecución no terminó bien.") : null,
    rv.mirar.length ? h("div", {}, h("h3", { text: "Qué mirar" }), lista(rv.mirar)) : null,
    kv([["Abierta", mayus(fecha(rv.abierta_en))], abierta ? null : ["Cómo quedó", mayus(rv.estado)], rv.nota ? ["Nota", rv.nota] : null]),
    rv.execution_url ? h("div", { class: "fila" }, verN8n(rv.execution_url)) : null,
    abierta ? [rechazar ? null : h("div", { class: "fila" }, boton("Dar por buena", "ok", (e) => pulsa(e.currentTarget, () => cierraRevision(rv, "buena")), { clase: "gr" })),
      h("div", { class: "col" }, h("label", { for: "revNota", text: rechazar ? "¿Qué no cuadra?" : "¿Algo no cuadra? Escríbelo para rechazarla" }), texto, msg,
        h("div", { class: "fila" }, bRech, boton("Dejarla abierta", null, () => cierra(), { clase: "sec gr" }))),
      nota("No copies importes ni textos de Splitwise: la nota se guarda. Mientras siga abierta, no deja lanzar lo siguiente.")] : null]);
}

/* ───────── Avisos ───────── */
const FALLOS = ["err", "sin", "salud", "cl"];
// Lo que abre el botón de cada aviso lo dice el servidor
function botonAviso(a) {
  const x = a.proceso ? X(a.proceso) : null;
  if (a.estado === "resuelto") return null;
  if (a.boton === "revision") return boton("Revisar", "revisar", () => avisoRevision(a));
  if (a.boton === "reintentar" && x && tieneBoton(x)) return boton(x.estado === "en_curso" ? "En curso" : "Reintentar", "play", () => lanzar(x), { mas: { disabled: !puedeLanzar() || Boolean(porqueNo(x)) } });
  if (a.boton === "interruptor" && x) return x.estado === "sin_senal" && tieneBoton(x) ? boton("Lanzar ahora", "play", () => lanzar(x), { mas: { disabled: !puedeLanzar() || Boolean(porqueNo(x)) } }) : boton("Ver el flujo", null, () => ficha(x.id), { clase: "sec" });
  if (a.boton === "salud") return boton("Ver los motores", null, () => ajustes(), { clase: "sec" });
  if (a.boton === "rutina") return boton("Ver la rutina", null, () => ir("mandos"), { clase: "sec" });
  if (a.boton === "marcas") return boton("Ver marcas", null, () => { S.tab.cerveza = "marcas"; ir("cerveza"); }, { clase: "sec" });
  if (a.boton === "protocolo") return boton("Ver las piezas", null, () => { S.tab.cerveza = "errores"; ir("cerveza"); }, { clase: "sec" });
  if (x) return boton("Ver el flujo", null, () => ficha(x.id), { clase: "sec" });
  return a.tipo === "Acceso" ? boton("Ver las llaves", null, () => ajustes(), { clase: "sec" }) : null;
}
async function avisoRevision(a) {
  if (a.estado === "nuevo") api("POST", "/api/avisos/" + a.id, { estado: "visto" });
  const rv = await traeRevision((x) => x.aviso_id === a.id);
  if (rv) hojaRevision(rv); else avisa("No encuentro la revisión de este aviso.", true);
}
async function marcaAviso(a, estado, dice) {
  const r = await api("POST", "/api/avisos/" + a.id, { estado });
  if (dice) { cierra(); avisa(r.status === 200 ? dice : motivoDe(r, "No se pudo cambiar el aviso"), r.status !== 200); }
  await ponAlDia();
}
function abreAviso(a) {
  if (a.boton === "revision") return avisoRevision(a);
  if (a.estado === "nuevo") marcaAviso(a, "visto");
  abre(llano(a.titulo), lineaDe(a.proyecto) || [bola("centro"), "Centro"], [
    a.detalle ? h("p", { text: mayus(punto(llano(a.detalle))) }) : null,
    h("div", { class: "fila" }, botonAviso(a), a.estado === "resuelto" ? boton("Reabrir", null, () => marcaAviso(a, "nuevo", "Reabierto."), { clase: "sec" })
      : boton("Marcar resuelto", null, () => marcaAviso(a, "resuelto", "Resuelto. Queda en el Registro."), { clase: "sec" })),
    kv([["Tipo", a.tipo], ["Cuándo", mayus(fecha(a.creado))], a.n > 1 ? ["Se repite", a.n + " veces, la última " + desdeHora(a.actualizado)] : null, ["Suena", a.suena ? "Sí" : "No"],
      a.resuelto_como ? ["Cómo acabó", mayus(a.resuelto_como)] : null])]);
}

/* Qué suena: las diez reglas, en tres grupos (P-5) */
const GRUPOS_REGLAS = [["Fallos", FALLOS], ["Te toca", ["rev", "marc", "rech", "tra"]], ["Informativos", ["rut", "lan", "prot"]]];
const VALORES_REGLA = [["suena", "Suena"], ["silencio", "En silencio"], ["registro", "Solo registro"]];
function queSuena() {
  const caja = h("div", {}), d = S.reglas;
  if (!d) return caja;
  const cambia1 = async (regla, valor) => {
    const r = await api("POST", "/api/preferencias/avisos", { regla, valor });
    if (r.status !== 200) return avisa(motivoDe(r, "No se pudo cambiar"), true);
    const n = await api("GET", "/api/preferencias/avisos");
    if (n.status === 200) S.reglas = n.json.datos;
    if (caja.isConnected) caja.replaceWith(queSuena());
  };
  const puestas = new Set(GRUPOS_REGLAS.flatMap(([, l]) => l)), otras = d.reglas.filter((r) => !puestas.has(r.k)).map((r) => r.k);
  return agrega(caja, [GRUPOS_REGLAS.concat(otras.length ? [["Otros", otras]] : []).map(([t, l]) => h("div", { class: "reglas" }, h("h3", { text: t }),
    d.reglas.filter((r) => l.includes(r.k)).map((r) => h("div", { class: "regla" }, h("b", { text: r.n }), segm(r.n, VALORES_REGLA, r.valor, (v) => cambia1(r.k, v)))))),
  h("div", { class: "par" }, h("span", { class: "q" }, h("b", { text: "Silencio de 23:00 a 08:00" }), h("span", { text: "Los fallos suenan igual" })),
    h("button", { type: "button", class: "sw", role: "switch", "aria-checked": String(Boolean(d.silencio_nocturno)), "aria-label": "Silencio de 23:00 a 08:00", onclick: () => cambia1("silencio_nocturno", d.silencio_nocturno ? "no" : "si") })),
  h("p", { class: "nota mt", text: "Vale para los avisos nuevos. De momento no llegan al móvil con la app cerrada. «Solo registro» no abre aviso." })]);
}

/* ───────── MONEYS: bloqueos ───────── */
function bloqueo(x, b, mes) {
  abre("Bloqueado por ahora", lineaDe("moneys"), [h("p", {}, h("b", { text: x.corto + (mes ? ", " + nombreMes(mes) : "") + ". " }), punto(b.motivo)), ojo("El riesgo.", b.riesgo),
    h("div", { class: "fila" }, b.revision ? boton("Abrir la revisión", "revisar", () => revision(b.revision), { clase: "gr" }) : null,
      b.saltable && mes ? boton("Saltar el bloqueo", null, () => saltaBloqueo(x, b, mes), { clase: "sec gr" }) : null, boton("Dejarlo", null, () => cierra(), { clase: "sec gr" })),
    b.saltable && mes ? nota("Saltarlo no lanza nada: te deja lanzarlo una sola vez en los diez minutos siguientes, y queda en el Registro.") : null]);
}
async function saltaBloqueo(x, b, mes) {
  const r = await conHuella((p) => api("POST", "/api/ciclo/saltar", { proceso: x.id, mes, regla: b.regla }, conPermiso(p)), "Saltar el bloqueo de " + nombreMes(mes),
    { proyecto: "moneys", riesgo: b.riesgo, lista: [punto(b.motivo), "Vale para lanzar «" + x.corto + "» una sola vez, en los próximos diez minutos."] });
  if (!r) return;
  avisa(r.status === 200 ? "Desbloqueado hasta las " + fmtH(r.json.hasta) + ", una sola vez. Ahora lánzalo tú." : motivoDe(r, "No se pudo desbloquear"), r.status !== 200);
  await ponAlDia(true);
}

/* ───────── Pieza de Cerveza ───────── */
const espera = (x) => x.desde_antes ? "De antes del Centro" : x.dias === 0 ? "Ha entrado hoy" : "Lleva " + pl(x.dias, "día", "días");
function pieza(x) {
  const g = S.protocolo.grupos.find((k) => k.k === x.grupo);
  abre(x.code_item, [bola("cerveza"), x.salio_en ? "Ya salió de la lista" : g ? g.nombre : "Cerveza"], [
    x.nombre ? h("p", { text: punto(x.nombre) }) : null,
    x.errata ? ojo("Errata.", "En el Sheet pone «" + x.estado + "»: ningún flujo reconoce ese estado.") : null,
    h("div", { class: "fila" }, x.url ? enlace(x.url, "Abrir su fila", "gr") : null, x.foto ? enlace(x.foto, "Ver la foto", "sec gr") : null),
    x.foto ? null : nota("Sin foto en el Sheet."),
    kv([["Marca", x.marca], ["Colección", x.coleccion], x.salio_en ? ["Salió", mayus(fecha(x.salio_en)) + ", a «" + x.estado_salida + "»"] : ["Espera", espera(x)],
      !x.salio_en && g ? ["Qué pasó", g.causa] : null, !x.salio_en && g ? ["Qué hacer", g.que_hacer] : null, x.reentradas ? ["Ha vuelto", pl(x.reentradas, "vez", "veces")] : null]),
    (x.historial || []).length ? h("div", {}, h("h3", { text: "Su historia" }), x.historial.map((e, i) => h("div", { class: "par" }, h("span", { text: e.estado + (i === 0 && x.desde_antes ? ", desde la primera lectura" : "") }), h("span", { class: "nota", text: fecha(e.en) })))) : null,
    x.salio_en ? null : nota("Sale de la lista sola, en cuanto cambia su estado en el Sheet. El Centro solo lee.")]);
}

/* ───────── Buscar y lanzar ───────── */
const liso = (t) => t.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
function busca() {
  const salen = h("div", {}), q = h("input", { class: "bus", id: "bq", type: "search", placeholder: "fotos, marcas, bot…", autocomplete: "off", autofocus: true, oninput: () => pon() });
  const pon = () => {
    const t = liso(q.value.trim()).split(/\s+/);
    const l = [...S.x.values()].filter((x) => { const d = liso([x.corto, x.nombre, (PROY[x.proyecto] || PROY.centro).n, MOTOR[x.motor], x.para_que].join(" ")); return t.every((p) => d.includes(p)); });
    vacia(salen, l.length ? l.map((x) => h("div", { class: "m bu" }, bola(x.proyecto), h("button", { type: "button", class: "q", onclick: () => ficha(x.id) }, h("b", { text: x.corto }), h("span", {}, lineaEstado(x))), play(x)))
      : h("p", { class: "nota", text: "Nada se llama así." }));
  };
  abre("Buscar y lanzar", null, [h("label", { class: "sr", for: "bq", text: "Buscar" }), q, salen]);
  pon();
}

/* ───────── Ajustes ───────── */
const TXT_MOTOR = { verde: "En línea", ambar: "Un fallo", rojo: "No responde", sin_dato: "Sin comprobar" };
const usoClaude = () => S.salud && S.salud.ultimo_claude ? "Usado " + desdeHora(S.salud.ultimo_claude) : "Sin usar todavía";
const filaMotor = (m) => par(m.nombre, h("b", { class: m.estado === "rojo" ? "mal" : "", text: TXT_MOTOR[m.estado] || m.estado }));
async function ajustes() {
  if (!S.reglas) { const r = await api("GET", "/api/preferencias/avisos"); if (r.status === 200) S.reglas = r.json.datos; }
  await cargaAcceso();
  const L = S.llaves || { llaves: [] }, s = S.salud;
  const tema = h("div", {}), pon = () => vacia(tema, segm("Tema", TEMAS, document.documentElement.dataset.tema, (t) => { guarda("v3:tema", ponTema(t)); pon(); dibuja(); }));
  pon();
  abre("Ajustes", null, [
    h("div", {}, h("h3", { text: "Tema" }), tema),
    h("div", {}, h("h3", { text: "Avisos" }), boton("Qué suena y qué no", "avisos", () => abre("Qué suena", null, [queSuena()]), { clase: "sec" })),
    h("div", {}, h("h3", { text: "Motores" }), s ? s.motores.map(filaMotor) : null, par("Claude en la nube", usoClaude()), par("Portátil", "Sin agente"),
      s ? par("Vigilante del Centro", h("b", { class: s.vigilante_vivo ? "" : "mal", text: s.vigilante_vivo ? "En marcha" : "No responde" })) : null,
      s && s.ultima_lectura_n8n ? h("p", { class: "nota mt", text: "Última lectura de n8n, " + desdeHora(s.ultima_lectura_n8n) + "." }) : null),
    h("div", {}, h("h3", { text: "Llaves con huella" }), L.llaves.length ? L.llaves.map((x) => h("div", { class: "par" }, h("span", { class: "q" }, h("b", { text: x.nombre }), h("span", { text: "Registrada " + nombreDia(x.creada) + (x.ultima_vez ? ", usada " + fecha(x.ultima_vez) : "") })), boton("Revocar", null, () => revoca(x), { clase: "sec" })))
      : nota("Ninguna. La del Android se registra desde el propio móvil."),
    OFRECE_LLAVE && S.confirmaCon !== "llave" ? h("div", { class: "fila mt" }, boton("Registrar la huella", "dedo", () => registraLlave(false), { clase: "sec" })) : null,
    PRUEBA ? h("div", { class: "fila mt" }, boton("Olvidar las llaves de prueba", null, () => { window.CENTRO_AUTENTICADOR_PRUEBA.borrar(); avisa("Borradas de este navegador. En el Centro siguen hasta que las revoques."); }, { clase: "sec" })) : null),
    h("div", {}, h("h3", { text: "Sesión" }), nota("Dura 30 días en este aparato. Aquí confirmas con " + (S.confirmaCon === "llave" ? "la huella." : "la contraseña.")), h("div", { class: "fila mt" }, boton("Cerrar sesión", null, () => sal(), { clase: "sec gr" }))),
    h("p", { class: "nota" }, h("a", { href: "/clasica", text: "Abrir la interfaz de antes" }))]);
}
