from centro import db
from conftest import TOKENS_CLARO


def _ev(**k):
    e = {"proceso": "cerveza.fotos-web", "proyecto": "cerveza", "estado": "completado",
         "id_evento": "1234:completado", "ocurrido_en": "2026-11-24T03:04:00+01:00",
         "resumen": "12 fotos subidas", "procesados": 12}
    e.update(k)
    return e


def _post(cliente, cuerpo, emisor="n8n", token=None):
    t = token if token is not None else TOKENS_CLARO[emisor]
    return cliente.post("/api/eventos", json=cuerpo, headers={"Authorization": f"Bearer {t}"})


def _filas(config):
    c = db.conectar(config.db)
    try:
        return [dict(f) for f in c.execute("SELECT * FROM eventos ORDER BY n")]
    finally:
        c.close()


def test_evento_entra_y_se_guarda_en_utc(cliente, config):
    r = _post(cliente, _ev())
    assert r.status_code == 201
    f = _filas(config)
    assert len(f) == 1 and f[0]["emisor"] == "n8n" and f[0]["ocurrido_en"] == "2026-11-24T02:04:00+00:00"
    assert f[0]["resumen"] == "12 fotos subidas" and f[0]["procesados"] == 12


def test_idempotencia_por_emisor_e_id(cliente, config):
    assert _post(cliente, _ev()).status_code == 201
    r = _post(cliente, _ev(resumen="reenvío"))
    assert r.status_code == 200 and r.get_json()["duplicado"] is True
    assert len(_filas(config)) == 1


def test_sin_token_o_token_malo(cliente):
    assert cliente.post("/api/eventos", json=_ev()).status_code == 401
    assert _post(cliente, _ev(), token="inventado").status_code == 401


def test_token_atado_a_sus_procesos(cliente, config):
    """§ A20.5: la rutina de formato solo declara el suyo; n8n, solo flujos de n8n."""
    r = _post(cliente, _ev(), emisor="rutina-formato")
    assert r.status_code == 403
    r = _post(cliente, _ev(proceso="transcripciones.formato", proyecto="transcripciones"), emisor="n8n")
    assert r.status_code == 403
    r = _post(cliente, _ev(proceso="transcripciones.formato", proyecto="transcripciones"), emisor="rutina-formato")
    assert r.status_code == 201
    assert len(_filas(config)) == 1


def test_mismo_id_de_dos_emisores_no_choca(cliente, config):
    _post(cliente, _ev(proceso="cerveza.protocolo-marcas", id_evento="x:completado"), emisor="portatil")
    _post(cliente, _ev(id_evento="x:completado"), emisor="n8n")
    assert len(_filas(config)) == 2


def test_moneys_se_guarda_sin_resumen_ni_procesados(cliente, config):
    """P15 / Q-M5: ningún contenido de Splitwise entra en la base."""
    r = _post(cliente, _ev(proceso="moneys.fase2", proyecto="moneys", estado="fallido",
                           resumen="Gasto «Mercadona» 34,20 € duplicado", procesados=35))
    assert r.status_code == 201
    f = _filas(config)[0]
    assert f["resumen"] is None and f["procesados"] is None
    assert "Mercadona" not in str(f)


def test_validaciones(cliente):
    assert _post(cliente, _ev(estado="sin_senal")).status_code == 400  # solo lo escribe el Centro
    assert _post(cliente, _ev(estado="raro")).status_code == 400
    assert _post(cliente, _ev(proceso="no.existe")).status_code == 400
    assert _post(cliente, _ev(proyecto="moneys")).status_code == 400
    assert _post(cliente, _ev(ocurrido_en="2026-11-24T03:04:00")).status_code == 400  # sin zona
    assert _post(cliente, _ev(resumen="x" * 3000)).status_code == 400
    assert _post(cliente, _ev(procesados=-1)).status_code == 400
    assert _post(cliente, ["no", "es", "objeto"]).status_code == 400


def test_cuerpo_de_mas_de_16_kb(cliente):
    r = _post(cliente, _ev(relleno="x" * 17000))
    assert r.status_code == 413


def test_execution_url_solo_de_n8n(cliente, config):
    _post(cliente, _ev(id_evento="a", execution_url="https://juvufu.duckdns.org/workflow/x/executions/1"))
    _post(cliente, _ev(id_evento="b", execution_url="javascript:alert(1)"))
    f = _filas(config)
    assert f[0]["execution_url"].startswith("https://juvufu.duckdns.org/")
    assert f[1]["execution_url"] is None


def test_csp_y_salud_sin_latido(cliente):
    r = cliente.get("/salud")
    assert r.status_code == 503  # sin latido de centro-tareas
    assert "unsafe-inline" not in r.headers["Content-Security-Policy"]
