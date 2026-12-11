"""Adaptador de n8n contra el n8n simulado (§ A6, § A20.2, M-17 a M-20)."""
from datetime import datetime, timedelta, timezone

import pytest

from centro import db, registro as reg, tareas
from centro.config import RAIZ_REPO
from centro.n8n_cliente import ClienteN8n
from centro_n8n.servicio import crear_app as crear_servicio
from simulados.n8n_falso import EstadoN8n, crear_app as crear_falso, sembrar

CLAVE = "clave-del-simulado"
INTERNO = "interno"
SQL, FOTOS, CONTROL = "Q0eDeja1cyYI1TJO", "L0ngfO6gTBYdwLZU", "RieCcY6Pwvxn4OCk"


def puente(cliente_flask, cabeceras):
    """Transporte que habla con una app Flask de prueba como si fuera HTTP."""
    def t(metodo, ruta, params=None, json=None):
        r = cliente_flask.open(ruta, method=metodo, query_string=params, json=json, headers=cabeceras)
        return r.status_code, r.get_json(silent=True)
    return t


@pytest.fixture
def registro():
    return reg.cargar(RAIZ_REPO / "config" / "procesos")


@pytest.fixture
def n8n(registro):
    est = sembrar(registro)
    return est, crear_falso(CLAVE, est).test_client()


@pytest.fixture
def servicio(registro, n8n):
    _, falso = n8n
    app = crear_servicio(registro, puente(falso, {"X-N8N-API-KEY": CLAVE}), INTERNO)
    return app.test_client()


@pytest.fixture
def cliente(servicio):
    return ClienteN8n("http://centro-n8n", INTERNO, transporte=puente(servicio, {"X-Centro-Interno": INTERNO}))


# --- el simulado imita las rutas medidas ---

def test_simulado_pide_clave_y_no_tiene_ejecutar(n8n):
    _, falso = n8n
    assert falso.get("/api/v1/workflows").status_code == 401
    h = {"X-N8N-API-KEY": CLAVE}
    assert falso.get("/api/v1/workflows", headers=h).status_code == 200
    assert falso.post(f"/api/v1/workflows/{SQL}/run", headers=h).status_code in (404, 405)  # M-17


# --- centro-n8n: lista cerrada ---

def test_servicio_exige_token_interno(servicio):
    assert servicio.get("/flujos").status_code == 401
    assert servicio.get("/flujos", headers={"X-Centro-Interno": "otro"}).status_code == 401


def test_solo_devuelve_flujos_del_registro(cliente, registro):
    datos = cliente.flujos()
    ids = {f["workflow_id"] for f in datos}
    assert len(ids) == len(registro.de_n8n())
    assert "zzOTROFLUJOajeno1" not in ids


def test_no_toca_candados_ni_ajenos(cliente, n8n):
    est, _ = n8n
    codigo, cuerpo = cliente.apagar(CONTROL)
    assert codigo == 403 and est.flujos[CONTROL]["active"] is True
    codigo, _ = cliente.apagar("zzOTROFLUJOajeno1")
    assert codigo == 404 and est.flujos["zzOTROFLUJOajeno1"]["active"] is True


def test_un_protocolo_enciende_un_candado_pero_no_lo_apaga_ni_toca_lo_ajeno(cliente, n8n):
    """P17 (§ A29)."""
    est, _ = n8n
    est.flujos[CONTROL]["active"] = False
    assert cliente.encender(CONTROL, aceptar_borrador=True)[0] == 403  # caso de control: sin protocolo, no
    assert cliente.encender(CONTROL, aceptar_borrador=True, protocolo=True)[0] == 200
    assert est.flujos[CONTROL]["active"] is True
    assert cliente.apagar(CONTROL)[0] == 403
    assert cliente.encender("zzOTROFLUJOajeno1", aceptar_borrador=True, protocolo=True)[0] == 404


def test_apagar_y_encender_con_la_version_publicada(cliente, n8n):
    """M-18: encender pasa el versionId publicado; el estado leído es el real."""
    est, _ = n8n
    codigo, r = cliente.apagar(FOTOS)
    assert codigo == 200 and r["publicado"] is False and est.flujos[FOTOS]["active"] is False
    codigo, r = cliente.encender(FOTOS)
    assert codigo == 200 and r["publicado"] is True
    assert est.flujos[FOTOS]["activeVersionId"] == f"{FOTOS}-v1"
    # Caso de control de C-SW-FLUJO: releer la API da el mismo estado que la pantalla
    leido = {f["workflow_id"]: f for f in cliente.flujos()}
    assert leido[FOTOS]["publicado"] is True


def test_encender_con_borrador_distinto_no_lo_publica_sin_permiso(cliente, n8n):
    """§ A6.2 / R-04: 6. SQL tiene un borrador guardado distinto del publicado."""
    est, _ = n8n
    cliente.apagar(SQL)
    codigo, r = cliente.encender(SQL)
    assert codigo == 409 and r["error"] == "borrador"
    assert est.flujos[SQL]["active"] is False
    codigo, r = cliente.encender(SQL, aceptar_borrador=True)
    assert codigo == 200 and est.flujos[SQL]["activeVersionId"] == f"{SQL}-v2"


def test_ejecuciones_sin_datos_de_nodos(cliente, n8n):
    """P15: centro-n8n nunca pide includeData y no deja pasar más campos que los suyos."""
    est, _ = n8n
    est.ejecucion("Nr7Chj5RIUqzwBvV", "success", "2026-11-24T13:00:00Z", "2026-11-24T13:02:00Z")
    est.ejecucion("zzOTROFLUJOajeno1", "success")
    datos = cliente.ejecuciones(0)
    assert len(datos) == 1
    assert set(datos[0]) == {"id", "workflowId", "status", "startedAt", "stoppedAt"}
    assert "Mercadona" not in str(datos)
    pedidas = [p for p in est.peticiones if p[1] == "/api/v1/executions"]
    assert pedidas and all(p[2].get("includeData") == "false" for p in pedidas)


def test_parar_solo_ejecuciones_del_registro(cliente, n8n):
    est, _ = n8n
    propia = est.ejecucion(SQL, "running")
    ajena = est.ejecucion("zzOTROFLUJOajeno1", "running")
    codigo, r = cliente.parar(propia["id"])
    assert codigo == 200 and r["status"] == "canceled"
    codigo, _ = cliente.parar(ajena["id"])
    assert codigo == 404 and ajena["status"] == "running"


def test_paginacion_de_ejecuciones(cliente, n8n):
    est, _ = n8n
    for _ in range(250):
        est.ejecucion(SQL, "success", "2026-11-24T03:00:00Z", "2026-11-24T03:01:00Z")
    datos = cliente.ejecuciones(0)
    assert len(datos) == 250
    assert len(cliente.ejecuciones(int(datos[-10]["id"]))) == 9


# --- sincronización en centro-tareas ---

def test_ciclo_completo_con_n8n_simulado(config, registro, cliente, n8n):
    est, _ = n8n
    ahora = datetime(2026, 11, 24, 13, 30, tzinfo=timezone.utc)
    # FASE I terminó bien y no avisa al terminar: necesita el evento mínimo de éxito (§ A19.4)
    est.ejecucion("Nr7Chj5RIUqzwBvV", "success", "2026-11-24T13:00:00Z", "2026-11-24T13:02:00Z")
    # FOTOS WEB falló y 10. sí mandó su evento: no se duplica
    e = est.ejecucion(FOTOS, "error", "2026-11-24T13:00:00Z", "2026-11-24T13:05:00Z")
    db.iniciar(config.db)
    c = db.conectar(config.db)
    try:
        from centro.eventos import guardar
        guardar(c, "n8n", {"id_evento": f"{e['id']}:fallido", "proceso": "cerveza.fotos-web", "proyecto": "cerveza",
                           "estado": "fallido", "ocurrido_en": "2026-11-24T13:05:00+00:00", "resumen": "Drive 403"})
    finally:
        c.close()
    r = tareas.ciclo(config, registro, ahora, cliente)
    assert r["n8n_leido"] is True
    c = db.conectar(config.db)
    try:
        assert c.execute("SELECT COUNT(*) FROM flujos").fetchone()[0] == len(registro.de_n8n())
        ev = c.execute("SELECT proceso, estado, emisor, resumen FROM eventos ORDER BY n").fetchall()
        fase1 = [x for x in ev if x["proceso"] == "moneys.fase1"]
        assert len(fase1) == 1 and fase1[0]["estado"] == "completado" and fase1[0]["emisor"] == "centro"
        assert len([x for x in ev if x["proceso"] == "cerveza.fotos-web"]) == 1
        # Segunda pasada: nada nuevo
        tareas.ciclo(config, registro, ahora + timedelta(minutes=1), cliente)
        assert c.execute("SELECT COUNT(*) FROM eventos WHERE estado != 'sin_senal'").fetchone()[0] == 2
    finally:
        c.close()


def test_despublicado_en_n8n_es_apagado_para_el_vigilante(config, registro, cliente, n8n):
    """El caso de control de § A5 de punta a punta: apagar 6. SQL en n8n y que no suene a las 04:21."""
    est, _ = n8n
    est.flujos[SQL]["active"] = False
    ahora = datetime(2026, 11, 24, 3, 21, tzinfo=timezone.utc)  # 04:21 en Madrid
    r = tareas.ciclo(config, registro, ahora, cliente)
    assert "cerveza.sql" not in r["sin_senal"]
    est.flujos[SQL]["active"] = True
    r = tareas.ciclo(config, registro, ahora + timedelta(minutes=1), cliente)
    assert "cerveza.sql" not in r["sin_senal"]  # a las 04:00 estaba apagado: no faltó
    r = tareas.ciclo(config, registro, ahora + timedelta(days=1), cliente)
    assert "cerveza.sql" in r["sin_senal"]      # al día siguiente, encendido y sin correr: sí


def test_ejecucion_en_curso_que_desaparece_no_se_queda_en_curso(config, registro, cliente, n8n):
    est, _ = n8n
    e = est.ejecucion(SQL, "running", "2026-11-24T03:00:00Z", None)
    ahora = datetime(2026, 11, 24, 3, 5, tzinfo=timezone.utc)
    tareas.ciclo(config, registro, ahora, cliente)
    c = db.conectar(config.db)
    try:
        assert c.execute("SELECT estado FROM ejecuciones WHERE id = ?", (e["id"],)).fetchone()[0] == "running"
        est.ejecuciones.remove(e)  # n8n la borra
        tareas.ciclo(config, registro, ahora + timedelta(minutes=1), cliente)
        assert c.execute("SELECT estado FROM ejecuciones WHERE id = ?", (e["id"],)).fetchone()[0] == "desaparecida"
    finally:
        c.close()


def test_un_flujo_borrado_de_n8n_no_deja_la_lectura_vieja(config, registro, cliente, n8n):
    """Su fila antigua hacía que el Centro dijera «n8n no responde» para siempre."""
    from datetime import timedelta
    from centro.estados import fuente_estado
    db.iniciar(config.db)
    c = db.conectar(config.db)
    try:
        ahora = db.ahora()
        c.execute("INSERT INTO flujos VALUES ('borrado', 1, NULL, ?)", (db.iso(ahora - timedelta(days=14)),))
        cliente.sincronizar(c, registro, ahora)
        assert fuente_estado(c, ahora)[0] == "fresco"
        assert c.execute("SELECT 1 FROM flujos WHERE workflow_id = 'borrado'").fetchone() is None
        assert fuente_estado(c, ahora + timedelta(hours=1))[0] == "viejo"  # y n8n caído sí se nota
    finally:
        c.close()
