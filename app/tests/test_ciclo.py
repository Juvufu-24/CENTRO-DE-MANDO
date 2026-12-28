"""La guía del ciclo de MONEYS: siguiente paso, bloqueos, desbloqueo de un uso y cierre (C-MON-GUIA/BLOQ/DESBLOQ)."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from centro import acceso, ciclo, db, registro as reg
from centro.config import RAIZ_REPO
from conftest import TOKENS_CLARO
from test_lanzar import _csv, _lanzar, huella, puente  # noqa: F401

MAD = ZoneInfo("Europe/Madrid")
DIC, ENE = "2026-12", "2027-01"
PROCESO = {"csv": "moneys.fase1", "consolidar": "moneys.fase2", "exportar": "moneys.fase3", "actualizar": "moneys.actualizar"}


def mad(*a):
    return datetime(*a, tzinfo=MAD).astimezone(timezone.utc)


@pytest.fixture
def mono(cliente, puente, config, reloj):  # noqa: F811
    """Un Nieto de mentira: lanza, recibe el final, revisa y pregunta a la guía."""
    c = db.conectar(config.db)
    c.execute("UPDATE sesiones SET caduca = '2099-01-01T00:00:00+00:00'")  # los tests saltan de mes
    c.close()

    class Mono:
        n = 0

        def permiso(self, accion, parametros):
            c = db.conectar(config.db)
            try:
                return acceso.emitir_permiso(c, "nieto", accion, parametros, reloj())
            finally:
                c.close()

        def lanza(self, fase, mes):
            extra = {"ciclo_mes": mes} if fase == "csv" else {}
            pid = PROCESO[fase]
            params = _csv() if fase == "csv" else {"mes": int(mes[5:]), "anio": int(mes[:4])}
            r = _lanzar(cliente, pid, params, **extra)
            if r.status_code == 403:
                r = _lanzar(cliente, pid, params, permiso=self.permiso("lanzar", r.get_json()["parametros"]), **extra)
            return r

        def final(self, fase, r, estado="completado"):
            Mono.n += 1
            pid = PROCESO[fase]
            lid = r if isinstance(r, str) or r is None else r.get_json()["lanzamiento_id"]
            x = cliente.post("/api/eventos", headers={"Authorization": f"Bearer {TOKENS_CLARO['n8n']}"}, json={
                "proceso": pid, "proyecto": "moneys", "estado": estado, "id_evento": f"puente:{Mono.n}:final",
                "ocurrido_en": db.iso(reloj()), "lanzamiento_id": lid, "ejecucion_id": f"p{Mono.n}"})
            assert x.status_code == 201

        def guia(self):
            r = cliente.get("/api/ciclo")
            assert r.status_code == 200
            return r.get_json()["datos"]

        def frase(self):
            return self.guia()["siguiente"]["texto"]

        def fase(self, fase, mes=DIC):
            m = next(m for m in self.guia()["meses"] if m["mes"] == mes)
            return next(f for f in m["fases"] if f["id"] == fase)

        def abiertas(self):
            self.guia()
            return [x for x in cliente.get("/api/revisiones").get_json()["revisiones"] if x["estado"] == "abierta"][::-1]

        def revisa(self, resultado="buena", nota=None, cuantas=1):
            abiertas = self.abiertas()
            assert len(abiertas) == cuantas
            for x in abiertas:
                assert cliente.post(f"/api/revisiones/{x['id']}/cerrar",
                                    json={"resultado": resultado, "nota": nota}).status_code == 200

        def hecha(self, fase, mes=DIC):
            """El recorrido entero de una fase: lanzar, acabar, mirar y dar por buena."""
            r = self.lanza(fase, mes)
            assert r.status_code == 202, r.get_json()
            reloj.dt += timedelta(minutes=5)
            self.final(fase, r)
            self.guia()
            self.revisa(cuantas=2 if fase == "actualizar" else 1)
            reloj.dt += timedelta(minutes=5)

        def salta(self, proceso, mes, regla):
            que = {"proceso": proceso, "mes": mes, "regla": regla}
            r = cliente.post("/api/ciclo/saltar", json=que)
            if r.status_code != 403:
                return r
            return cliente.post("/api/ciclo/saltar", json=que, headers={"X-Permiso": self.permiso("saltar_bloqueo", que)})
    return Mono()


def test_con_el_mes_en_marcha_no_exige_nada(mono, reloj):
    reloj.dt = mad(2026, 12, 10, 10, 0)
    g = mono.guia()
    assert [m["mes"] for m in g["meses"]] == [DIC]  # nada cerrado, nada de antes del Centro
    assert g["ultimo_cerrado"] == {"mes": "2026-11", "nombre": "noviembre 2026", "reabrible": False}
    assert g["siguiente"]["tipo"] == "esperar" and "en marcha" in g["siguiente"]["texto"]


def test_noviembre_reabierto_se_actualiza_y_se_cierra_en_la_guia(mono, cliente, app, reloj):
    """Nieto reabrió noviembre el 10/12/2026: la guía arranca con octubre como último cerrado."""
    app.config["CICLO"]["ultimo_cerrado"] = "2026-10"
    reloj.dt = mad(2026, 12, 10, 13, 0)
    nov = "2026-11"
    assert [m["mes"] for m in mono.guia()["meses"]] == [nov, DIC]
    r = mono.lanza("csv", DIC)  # diciembre espera a que noviembre esté terminado
    assert r.status_code == 409 and r.get_json()["bloqueo"]["regla"] == "mes_anterior"
    assert cliente.post("/api/ciclo/confirmar", json={"mes": nov, "fase": "csv", "valor": "hecha"}).status_code == 200
    reloj.dt += timedelta(minutes=5)
    mono.hecha("actualizar", nov)
    assert cliente.post("/api/ciclo/cerrar-mes", json={"mes": nov, "cerrado": True}).status_code == 200
    g = mono.guia()
    assert [m["mes"] for m in g["meses"]] == [DIC] and g["ultimo_cerrado"]["reabrible"]
    assert mono.lanza("csv", DIC).status_code == 202


def test_decir_que_el_csv_esta_hecho_despues_de_actualizar_deja_cerrar(mono, cliente, app, reloj):
    """Lo que hizo Nieto el 10/12/2026: ACTUALIZAR, su revisión y, al final, «Está hecha» en el CSV."""
    app.config["CICLO"]["ultimo_cerrado"] = "2026-10"
    reloj.dt = mad(2026, 12, 10, 13, 0)
    nov = "2026-11"
    mono.hecha("actualizar", nov)
    reloj.dt += timedelta(hours=4)
    assert cliente.post("/api/ciclo/confirmar", json={"mes": nov, "fase": "csv", "valor": "hecha"}).status_code == 200
    assert mono.fase("consolidar", nov)["estado"] == mono.fase("exportar", nov)["estado"] == "revisada"
    assert mono.guia()["siguiente"]["tipo"] == "cerrar"
    assert cliente.post("/api/ciclo/cerrar-mes", json={"mes": nov, "cerrado": True}).status_code == 200


def test_un_csv_de_verdad_posterior_sigue_obligando_aunque_se_confirme(mono, cliente, reloj):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.hecha("actualizar")
    mono.hecha("csv")
    assert cliente.post("/api/ciclo/confirmar", json={"mes": DIC, "fase": "csv", "valor": "hecha"}).status_code == 200
    assert mono.fase("consolidar")["nota"] == "Hay un CSV más nuevo que la última vez"
    assert mono.fase("exportar")["nota"] == "Hay que repetirla después de la anterior"


def test_el_mes_entero_paso_a_paso(mono, cliente, reloj):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    assert mono.frase() == "Diciembre 2026. Próximo paso: subir el CSV."
    r = mono.lanza("csv", DIC)
    assert r.status_code == 202 and mono.fase("csv")["estado"] == "en_curso"
    reloj.dt += timedelta(minutes=3)
    mono.final("csv", r)
    assert mono.frase() == ("Diciembre 2026: «Fase I · CSV de Trade Republic» pendiente de revisión. Próximo paso: "
                            "actualizar el mes (se desbloquea al cerrar la revisión).")
    b = mono.lanza("actualizar", DIC)  # P16: antes hay que mirar la fase I
    assert b.status_code == 409 and "Revisión fase I · diciembre 2026" in b.get_json()["error"]
    mono.revisa()
    assert mono.frase() == "Diciembre 2026. Próximo paso: actualizar el mes."
    mono.hecha("actualizar")
    assert mono.guia()["siguiente"]["tipo"] == "cerrar"
    assert cliente.post("/api/ciclo/cerrar-mes", json={"mes": ENE, "cerrado": True}).status_code == 409  # en orden
    assert cliente.post("/api/ciclo/cerrar-mes", json={"mes": DIC, "cerrado": True}).status_code == 200
    g = mono.guia()
    assert [m["mes"] for m in g["meses"]] == [ENE] and g["ultimo_cerrado"]["reabrible"]
    r = mono.lanza("actualizar", DIC)  # y lo cerrado no se toca
    assert r.status_code == 409 and "cerrado" in r.get_json()["error"]
    assert mono.salta("moneys.actualizar", DIC, "mes_cerrado").status_code == 409
    assert cliente.post("/api/ciclo/cerrar-mes", json={"mes": DIC, "cerrado": False}).status_code == 200
    assert mono.guia()["meses"][0]["mes"] == DIC


def test_ejemplo_de_nieto_no_se_importa_dos_veces_el_mismo_mes(mono, cliente, puente, reloj, config):  # noqa: F811
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.hecha("csv")
    r = mono.lanza("csv", DIC)
    assert r.status_code == 409 and r.get_json()["error"] == "Ya se importó un CSV de diciembre 2026"
    assert "solo las nuevas" in r.get_json()["bloqueo"]["riesgo"] and len(puente.recibido) == 1
    # Saltarlo: con huella, una sola vez, y queda en el registro
    assert cliente.post("/api/ciclo/saltar", json={"proceso": "moneys.fase1", "mes": DIC, "regla": "ya_hecha"}).status_code == 403
    assert mono.salta("moneys.fase1", DIC, "ya_hecha").status_code == 200
    assert mono.fase("csv")["bloqueos"][0]["saltado_hasta"]
    r = mono.lanza("csv", DIC)
    assert r.status_code == 202 and len(puente.recibido) == 2
    reloj.dt += timedelta(minutes=2)
    mono.final("csv", r)
    mono.guia()
    mono.revisa()
    assert mono.lanza("csv", DIC).status_code == 409  # el permiso ya se gastó
    c = db.conectar(config.db)
    n = c.execute("SELECT COUNT(*) FROM acciones WHERE accion = 'desbloqueo' AND resultado LIKE '%solo las nuevas%'").fetchone()[0]
    c.close()
    assert n == 1
    act = [x for x in cliente.get("/api/actividad").get_json()["datos"] if x["tipo"] == "accion"]
    textos = {x["titulo"]: x["texto"] for x in act}
    assert textos["Saltaste un bloqueo"].startswith("Fase I · CSV de Trade Republic · diciembre 2026 · Ya se importó")
    assert textos["Cerraste una revisión"] == "Revisión fase I · diciembre 2026 · dada por buena"
    assert {x["proyecto"] for x in act if x["titulo"] == "Saltaste un bloqueo"} == {"moneys"}


def test_el_desbloqueo_caduca_y_vale_para_una_sola_regla(mono, reloj):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.hecha("csv")
    r = mono.lanza("actualizar", DIC)
    mono.final("actualizar", r)
    mono.guia()  # dos revisiones abiertas, y además ya_hecha: dos reglas
    assert [b["regla"] for b in mono.fase("csv")["bloqueos"]] == ["revision", "ya_hecha"]
    assert mono.salta("moneys.fase1", DIC, "ya_hecha").status_code == 200
    assert mono.lanza("csv", DIC).get_json()["bloqueo"]["regla"] == "revision"
    assert mono.salta("moneys.fase1", DIC, "revision").status_code == 200
    reloj.dt += timedelta(minutes=11)
    assert mono.lanza("csv", DIC).status_code == 409


def test_si_el_puente_no_acepta_el_permiso_no_se_gasta(mono, puente, reloj):  # noqa: F811
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.hecha("csv")
    mono.salta("moneys.fase1", DIC, "ya_hecha")
    puente.codigo = 500
    assert mono.lanza("csv", DIC).status_code == 502
    puente.codigo = 202
    assert mono.lanza("csv", DIC).status_code == 202


def test_no_empezar_enero_hasta_terminar_diciembre(mono, reloj):
    reloj.dt = mad(2027, 2, 3, 10, 0)
    r = mono.lanza("csv", ENE)
    assert r.status_code == 409 and r.get_json()["bloqueo"]["regla"] == "mes_anterior"
    assert "Diciembre 2026 no está terminado" in r.get_json()["error"]
    mono.hecha("csv")
    mono.hecha("actualizar")
    assert mono.lanza("csv", ENE).status_code == 202


def test_rechazar_la_revision_manda_rehacer(mono, reloj):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.final("csv", mono.lanza("csv", DIC))
    mono.guia()
    mono.revisa("rechazada", "faltan gastos")
    f = mono.fase("csv")
    assert f["estado"] == "rehacer" and f["nota"] == "faltan gastos" and f["bloqueos"] == []
    assert mono.frase() == "Diciembre 2026: hay que rehacer «Fase I · CSV de Trade Republic»."


def test_un_fallo_no_cuenta_como_hecha_y_un_rechazo_no_cuenta(mono, reloj):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.final("csv", mono.lanza("csv", DIC), "rechazado")
    assert mono.fase("csv")["estado"] == "pendiente"
    mono.final("csv", mono.lanza("csv", DIC), "fallido")
    assert mono.fase("csv")["estado"] == "por_revisar" and "subir el CSV" in mono.frase()
    mono.revisa()
    assert mono.fase("csv")["estado"] == "rehacer" and mono.fase("csv")["bloqueos"] == []


def test_actualizar_hay_que_repetirlo_tras_un_csv_o_al_acabar_el_mes(mono, reloj):
    reloj.dt = mad(2026, 12, 15, 10, 0)
    mono.hecha("actualizar")
    assert mono.fase("exportar")["estado"] == "revisada" and mono.guia()["siguiente"]["tipo"] == "esperar"
    reloj.dt = mad(2027, 1, 4, 10, 0)
    assert mono.fase("consolidar")["nota"] == "La última vez fue antes de acabar el mes"
    assert mono.fase("exportar")["estado"] == "pendiente"
    mono.hecha("actualizar")
    mono.hecha("csv")
    f = mono.fase("consolidar")
    assert f["estado"] == "pendiente" and "CSV más nuevo" in f["nota"]
    assert mono.frase() == "Diciembre 2026. Próximo paso: actualizar el mes."


def test_las_tres_revisiones_paso_a_paso(mono, puente, cliente, reloj):  # noqa: F811
    """C-1: el CSV, consolidar y exportar, cada uno con la suya. Siete paradas hasta cerrar."""
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.hecha("csv")
    b = mono.lanza("exportar", DIC)  # exportar sin consolidar: se dice, y se puede saltar
    assert b.status_code == 409 and b.get_json()["error"] == "Falta consolidar diciembre 2026"
    r = mono.lanza("consolidar", DIC)
    assert r.status_code == 202 and puente.recibido[-1]["accion"] == "moneys.consolida"
    assert puente.recibido[-1]["parametros"] == {"mes": 12, "anio": 2026}
    assert mono.fase("consolidar")["estado"] == "en_curso" and mono.fase("exportar")["estado"] == "pendiente"
    reloj.dt += timedelta(minutes=1)
    mono.final("consolidar", r)
    assert [x["titulo"] for x in mono.abiertas()] == ["Revisión fase II · diciembre 2026"]
    b = mono.lanza("exportar", DIC)  # P16: antes hay que mirar la II
    assert b.status_code == 409 and b.get_json()["bloqueo"]["regla"] == "revision"
    mono.revisa()
    assert mono.frase() == "Diciembre 2026. Próximo paso: exportar el mes."
    r = mono.lanza("exportar", DIC)
    assert r.status_code == 202 and puente.recibido[-1]["accion"] == "moneys.exporta"
    reloj.dt += timedelta(minutes=1)
    mono.final("exportar", r)
    assert [x["titulo"] for x in mono.abiertas()] == ["Revisión fase III · diciembre 2026"]
    mono.revisa()
    assert mono.guia()["siguiente"]["tipo"] == "cerrar"
    reloj.dt += timedelta(minutes=5)
    mono.hecha("consolidar")  # consolidar otra vez obliga a exportar otra vez
    f = mono.fase("exportar")
    assert f["estado"] == "pendiente" and f["nota"] == "Se ha consolidado después de la última vez"
    assert mono.frase().endswith("exportar el mes.")


def test_actualizar_deja_dos_revisiones_y_cada_una_decide_lo_suyo(mono, reloj, cliente):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.hecha("csv")
    r = mono.lanza("actualizar", DIC)
    m = mono.guia()["meses"][0]
    assert m["juntas"]["en_curso"] and mono.frase() == "Diciembre 2026: en marcha «Fases II y III · Actualizar»."
    b = mono.lanza("consolidar", DIC)  # de una en una
    assert b.status_code == 409 and "espera a que acabe" in b.get_json()["error"]
    reloj.dt += timedelta(minutes=1)
    mono.final("actualizar", r)
    dos = mono.abiertas()
    assert [x["titulo"] for x in dos] == ["Revisión fase II · diciembre 2026", "Revisión fase III · diciembre 2026"]
    assert mono.frase() == ("Diciembre 2026: «Fase II · Consolidar» y «Fase III · Exportar» pendientes de revisión. "
                            "Próximo paso: cerrar el mes (se desbloquea al cerrar la revisión).")
    j = mono.guia()["meses"][0]["juntas"]["bloqueos"]
    assert [x["regla"] for x in j] == ["revision"] and "fase II ·" in j[0]["motivo"] and "fase III ·" in j[0]["motivo"]
    cierra = lambda x, como, nota=None: cliente.post(f"/api/revisiones/{x['id']}/cerrar", json={"resultado": como, "nota": nota})
    assert cierra(dos[0], "rechazada", "falta un grupo").status_code == 200
    assert mono.fase("consolidar")["estado"] == "rehacer" and mono.fase("exportar")["estado"] == "por_revisar"
    assert mono.guia()["siguiente"]["tipo"] == "revisar"  # la que queda abierta no deja lanzar nada
    assert cierra(dos[1], "buena").status_code == 200
    f = mono.fase("exportar")  # se exportó sobre algo mal consolidado
    assert f["estado"] == "pendiente" and f["nota"] == "Hay que repetirla después de la anterior"
    mono.hecha("actualizar")
    assert mono.guia()["siguiente"]["tipo"] == "cerrar"


def test_gana_lo_que_diga_nieto_hasta_que_vuelva_a_lanzar(mono, cliente, reloj):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    di = lambda v: cliente.post("/api/ciclo/confirmar", json={"mes": DIC, "fase": "csv", "valor": v}).status_code
    assert di("hecha") == 200  # lo subió por Telegram
    assert mono.fase("csv")["estado"] == "revisada" and mono.frase().endswith("actualizar el mes.")
    assert di(None) == 200 and mono.fase("csv")["estado"] == "pendiente"
    mono.hecha("csv")
    assert di("no_hecha") == 200
    f = mono.fase("csv")
    assert f["estado"] == "pendiente" and "vale lo que has dicho tú" in f["nota"]
    reloj.dt += timedelta(minutes=1)
    mono.hecha("csv")  # y lo que él lanza después vuelve a contar
    assert mono.fase("csv")["estado"] == "revisada"
    assert cliente.post("/api/ciclo/confirmar", json={"mes": "2026-11", "fase": "csv", "valor": "hecha"}).status_code == 409


def test_lo_de_telegram_se_ve_sin_mes(mono, reloj):
    reloj.dt = mad(2027, 1, 4, 10, 0)
    mono.final("actualizar", None)
    g = mono.guia()
    assert [x["estado"] for x in g["sin_mes"]] == ["completado"] and g["revision_sin_mes"]["titulo"] == "Revisión fase II"
    assert mono.fase("consolidar")["estado"] == "pendiente" and len(mono.abiertas()) == 2


def test_el_csv_exige_un_mes_abierto(cliente, puente, reloj):  # noqa: F811
    reloj.dt = mad(2026, 12, 10, 10, 0)
    for extra in ({}, {"ciclo_mes": "2026-11"}, {"ciclo_mes": "2027-01"}, {"ciclo_mes": 12}):
        assert _lanzar(cliente, "moneys.fase1", _csv(), **extra).status_code == 400
    assert puente.recibido == []


def test_la_ejecucion_que_ya_conto_el_puente_no_reabre_la_revision(mono, config, reloj):
    """El puente avisa con su id de ejecución; la lectura de n8n ve la de ACTUALIZAR, con otro."""
    from centro.n8n_cliente import ClienteN8n
    R = reg.cargar(config.procesos)
    reloj.dt = mad(2027, 1, 4, 10, 0)
    r = mono.lanza("actualizar", DIC)
    reloj.dt += timedelta(minutes=5)
    mono.final("actualizar", r)
    mono.guia()
    mono.revisa(cuantas=2)
    c = db.conectar(config.db)
    try:
        def ejecucion(eid, a, b, pid="moneys.actualizar"):
            wf = R.get(pid)["n8n"]["workflow_id"]
            c.execute("INSERT INTO ejecuciones (id, workflow_id, estado, empezo_en, acabo_en, leido_en) VALUES (?,?,'success',?,?,?)",
                      (eid, wf, db.iso(mad(2027, 1, 4, 10, a)), db.iso(mad(2027, 1, 4, 10, b)), db.iso(reloj())))
        ejecucion("9001", 1, 4)
        ClienteN8n._red_de_seguridad(c, R, reloj() + timedelta(minutes=10))
        assert c.execute("SELECT COUNT(*) FROM eventos WHERE ejecucion_id = '9001'").fetchone()[0] == 0
        # Control: una de Telegram, más tarde, sí cuenta
        ejecucion("9002", 20, 22)
        ClienteN8n._red_de_seguridad(c, R, reloj() + timedelta(minutes=30))
        assert c.execute("SELECT COUNT(*) FROM eventos WHERE ejecucion_id = '9002'").fetchone()[0] == 1
    finally:
        c.close()


def _ejecuta(c, R, reloj, pid, eid, a, b, estado="success"):
    """Una ejecución leída de n8n, con los minutos de las 10."""
    c.execute("INSERT INTO ejecuciones (id, workflow_id, estado, empezo_en, acabo_en, leido_en) VALUES (?,?,?,?,?,?) "
              "ON CONFLICT(id) DO UPDATE SET estado = excluded.estado, acabo_en = excluded.acabo_en",
              (eid, R.get(pid)["n8n"]["workflow_id"], estado, db.iso(mad(2027, 1, 4, 10, a)),
               db.iso(mad(2027, 1, 4, 10, b)) if b is not None else None, db.iso(reloj())))


def test_lo_que_corre_dentro_de_actualizar_no_abre_otra_revision(mono, cliente, config, reloj):
    """n8n apunta aparte la fase II y la III de cada ACTUALIZAR (visto en producción: 3662, 3663 y 3664)."""
    from centro.n8n_cliente import ClienteN8n
    R = reg.cargar(config.procesos)
    reloj.dt = mad(2027, 1, 4, 10, 0)
    r = mono.lanza("actualizar", DIC)
    reloj.dt = mad(2027, 1, 4, 10, 8)
    mono.final("actualizar", r)
    assert len(mono.abiertas()) == 2
    c = db.conectar(config.db)
    try:
        _ejecuta(c, R, reloj, "moneys.fase2", "9011", 1, 3)
        _ejecuta(c, R, reloj, "moneys.fase3", "9012", 3, 7)
        _ejecuta(c, R, reloj, "moneys.actualizar", "9010", 1, 7)
        reloj.dt = mad(2027, 1, 4, 10, 20)
        ClienteN8n._red_de_seguridad(c, R, reloj())
        antes = [x["id"] for x in mono.abiertas()]
        assert len(antes) == 2 and mono.guia()["sin_mes"] == [] and mono.guia()["revision_sin_mes"] is None
        hoy = [x["proceso"] for x in cliente.get("/api/dia?fecha=2027-01-04").get_json()["datos"]["hechas"]]
        assert hoy == ["moneys.actualizar"]  # una parada, no tres
        # Control: una consolidación suelta de Telegram, fuera de ACTUALIZAR, sí abre la suya
        _ejecuta(c, R, reloj, "moneys.fase2", "9013", 12, 13)
        ClienteN8n._red_de_seguridad(c, R, reloj())
        g = mono.guia()
        assert [x["fase"] for x in g["sin_mes"]] == ["Fase II · Consolidar"]
        assert g["revision_sin_mes"]["titulo"] == "Revisión fase II"
    finally:
        c.close()


def test_si_una_fase_falla_dentro_de_actualizar_su_revision_lo_dice(mono, config, reloj):
    """ACTUALIZAR sigue aunque la II falle y acaba «parcial»: el fallo solo se ve en la ejecución de la II."""
    from centro.n8n_cliente import ClienteN8n
    R = reg.cargar(config.procesos)
    reloj.dt = mad(2027, 1, 4, 10, 0)
    r = mono.lanza("actualizar", DIC)
    c = db.conectar(config.db)
    try:
        _ejecuta(c, R, reloj, "moneys.actualizar", "9020", 1, None, "running")
        _ejecuta(c, R, reloj, "moneys.fase2", "9021", 1, 2, "error")
        ClienteN8n._red_de_seguridad(c, R, mad(2027, 1, 4, 10, 6))
        assert c.execute("SELECT COUNT(*) FROM eventos WHERE proceso = 'moneys.fase2'").fetchone()[0] == 0  # espera al final
        reloj.dt = mad(2027, 1, 4, 10, 8)
        mono.final("actualizar", r, "parcial")
        _ejecuta(c, R, reloj, "moneys.actualizar", "9020", 1, 7)
        ClienteN8n._red_de_seguridad(c, R, mad(2027, 1, 4, 10, 20))
    finally:
        c.close()
    assert [x["titulo"] for x in mono.abiertas()] == ["Revisión fase III · diciembre 2026",
                                                      "Revisión del fallo de la fase II · diciembre 2026"]
    assert mono.fase("consolidar")["nota"] == "La última ejecución falló"


def test_una_fase_nueva_es_solo_configuracion(config, tmp_path, reloj):
    """Caso de control de la ficha: con otra fase en el YAML, la frase la pide sin tocar código."""
    import yaml
    R = reg.cargar(config.procesos)
    ruta = RAIZ_REPO / "config" / "ciclos" / "moneys-mensual.yaml"
    d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    d["fases"].append({"id": "IV", "nombre": "Report", "corto": "mandar el report", "proceso": "moneys.errores"})
    otro = tmp_path / "c.yaml"
    otro.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    cfg = ciclo.cargar(otro, R)
    hechas = [{"estado": "revisada", "nota": None}] * 3 + [{"estado": "pendiente", "nota": None}]
    m = {"mes": DIC, "nombre": "diciembre 2026", "acabado": True, "fases": hechas}
    assert ciclo.siguiente(cfg, [m], "2026-11")["texto"] == "Diciembre 2026. Próximo paso: mandar el report."
    d["fases"][0]["reglas"][0]["regla"] = "inventada"
    otro.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError):
        ciclo.cargar(otro, R)
