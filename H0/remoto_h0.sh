# remoto_h0.sh -- la parte de H0 que corre EN EL SERVIDOR. No se ejecuta a mano:
# la manda h0.sh por la entrada estandar, precedida de la linea K=<clave>, para que
# la clave de n8n no toque ningun disco ni aparezca en la linea de ordenes (ps).
#
# Modos: lecturas | pruebas <padre> <sub> <err> <form> <url_form> | ambitos | eco <id_eco> <desde_iso>
# Solo 'pruebas' y 'ambitos' escriben en n8n, y SOLO sobre los flujos de prueba CM · PRUEBA*.

set -u
MODO="${1:-lecturas}"
BASE="http://127.0.0.1:5678"

# api METODO RUTA [cuerpo-json]: imprime el cuerpo y, en la ULTIMA linea, el codigo HTTP.
# Se usa siempre como  r=$(api ...)  y luego  $(cod "$r")  y  $(cuerpo "$r").
api() {
  local m="$1" r="$2" b="${3:-}"
  if [ -n "$b" ]; then
    curl -s -m 60 -w '\n%{http_code}' -X "$m" -H @<(printf 'X-N8N-API-KEY: %s\nContent-Type: application/json\n' "$K") --data "$b" "$BASE/api/v1/$r"
  else
    curl -s -m 60 -w '\n%{http_code}' -X "$m" -H @<(printf 'X-N8N-API-KEY: %s\n' "$K") "$BASE/api/v1/$r"
  fi
}
cod()    { printf '%s' "${1##*$'\n'}"; }
cuerpo() { printf '%s' "${1%$'\n'*}"; }
titulo() { printf '\n===== %s =====\n' "$1"; }
desde_ahora() { date -u +%Y-%m-%dT%H:%M:%S; }

# Ids de produccion del inventario (PLAN/00_INVENTARIO.md), solo para LEER sus duraciones (H0-c).
DURACIONES="OzAw7HA2ytBfOq2d:3-importador qLh2HjUqGozf39Oq:1-rama-lote Rr874Wzu2UA2v67U:4-barrido L0ngfO6gTBYdwLZU:5-fotos-web Q0eDeja1cyYI1TJO:6-sql Nr7Chj5RIUqzwBvV:moneys-fase-1 A99pEc08Gdw2Hw0h:moneys-fase-2 MbU7OlFoNgqi6uIH:moneys-fase-3"

# ---------------------------------------------------------------- lecturas (no escribe nada)
if [ "$MODO" = "lecturas" ]; then
  titulo "La clave funciona"
  r=$(api GET "workflows?limit=1"); echo "GET /workflows -> $(cod "$r")  (200 = clave valida; 401 = clave mal copiada; 403 = a la clave le falta ese ambito)"

  titulo "F-02 / H0-d: rutas que declara la API de esta instancia"
  r=$(curl -s -m 30 -w '\n%{http_code}' -H @<(printf 'X-N8N-API-KEY: %s\n' "$K") "$BASE/api/v1/openapi.yml")
  echo "openapi.yml -> $(cod "$r")"
  cuerpo "$r" | grep -E '^  /[A-Za-z{]' || echo "(sin rutas legibles: mirar $BASE/api/v1/docs en el navegador)"

  titulo "H0-b + Q-N1: estado de cada flujo y campos de version"
  r=$(api GET "workflows?limit=250"); echo "(codigo $(cod "$r"))"
  cuerpo "$r" | python3 -c '
import json, sys
d = json.load(sys.stdin); w = d.get("data", [])
if not w: print("ninguno"); sys.exit()
print("Campos que da la API por flujo:", ", ".join(sorted(w[0].keys())))
vers = [k for k in w[0].keys() if k != "active" and ("version" in k.lower() or "publish" in k.lower())]
print("Campos de version/publicacion:", ", ".join(vers) or "ninguno")
for x in sorted(w, key=lambda x: x.get("name", "")):
    pub = x.get("activeVersionId")
    if not pub: est = "sin publicar"
    elif pub == x.get("versionId"): est = "publicado, sin cambios pendientes"
    else: est = "publicado, CON CAMBIOS GUARDADOS SIN PUBLICAR"
    print(str(x.get("id")) + "  active=" + str(x.get("active")) + "  " + est + "  |  " + str(x.get("name")))
'

  titulo "H0-c: duraciones reales (como mucho, los ultimos 14 dias: la instancia borra lo anterior)"
  for par in $DURACIONES; do
    wid="${par%%:*}"; nom="${par#*:}"
    r=$(api GET "executions?workflowId=$wid&limit=250")
    cuerpo "$r" | NOM="$nom" python3 -c '
import json, os, sys, statistics
from datetime import datetime
nom = os.environ["NOM"]
try: d = json.load(sys.stdin).get("data", [])
except Exception: print(f"{nom:16} respuesta ilegible"); sys.exit()
def t(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
dur = sorted((t(e["stoppedAt"]) - t(e["startedAt"])).total_seconds() for e in d if e.get("startedAt") and e.get("stoppedAt"))
est = {}
for e in d: est[e.get("status")] = est.get(e.get("status"), 0) + 1
if not dur: print(f"{nom:16} sin ejecuciones guardadas"); sys.exit()
p90 = dur[max(0, int(len(dur) * .9) - 1)]
fechas = sorted(e["startedAt"][:16] for e in d if e.get("startedAt"))
print(f"{nom:16} n={len(d):3}  estados={est}  mediana={statistics.median(dur):.0f}s  p90={p90:.0f}s  max={max(dur):.0f}s  de {fechas[0]} a {fechas[-1]}")
'
  done
  exit 0
fi

# ---------------------------------------------------------------- ambitos (crea y borra un flujo vacio)
if [ "$MODO" = "ambitos" ]; then
  titulo "H0-g: ¿la clave puede crear flujos? (crea uno vacio y lo borra)"
  r=$(api POST "workflows" '{"name":"CM · PRUEBA-AMBITOS (borrar)","nodes":[],"connections":{},"settings":{}}')
  echo "POST /workflows -> $(cod "$r")"
  id=$(cuerpo "$r" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("id",""))' 2>/dev/null)
  if [ -n "$id" ]; then
    r=$(api DELETE "workflows/$id"); echo "DELETE /workflows/$id -> $(cod "$r")"
    echo "CONCLUSION: la clave es TOTAL (equivale a administrador de n8n). Vale el diseño de § A20.2."
  else
    echo "CONCLUSION: no pudo crear flujos: la clave tiene ambitos limitados."
  fi
  exit 0
fi

# ---------------------------------------------------------------- pruebas (solo flujos CM · PRUEBA*)
if [ "$MODO" = "pruebas" ]; then
  PADRE="$2"; SUB="$3"; ERR="$4"; FORM="$5"; URLFORM="$6"
  limpiar() {
    titulo "Limpieza: despublicar los flujos de prueba"
    for w in "$PADRE" "$FORM" "$SUB"; do r=$(api POST "workflows/$w/deactivate"); echo "despublicar $w -> $(cod "$r")"; done
  }
  trap limpiar EXIT
  estado() { r=$(api GET "workflows/$1"); [ "$(cod "$r")" = "200" ] || { echo "GET workflows/$1 -> $(cod "$r"): $(cuerpo "$r" | head -c 300)"; return; }; cuerpo "$r" | python3 -c '
import json,sys; x=json.load(sys.stdin)
vers={k: ("(con valor)" if x.get(k) else "(vacio)") for k in x if k != "active" and ("version" in k.lower() or "publish" in k.lower())}
print(x.get("name"), "| active =", x.get("active"), "|", vers)'; }

  titulo "Punto de partida: el sub-flujo y el receptor NO deben estar publicados"
  estado "$SUB"; estado "$ERR"

  titulo "H0-a (medido el 26/11): n8n exige publicar los sub-flujos antes que el padre. Se publica CM · PRUEBA-SUB"
  r=$(api POST "workflows/$SUB/activate"); echo "publicar sub-flujo -> $(cod "$r")"
  [ "$(cod "$r")" = "200" ] || echo "MENSAJE DE n8n: $(cuerpo "$r" | head -c 600)"

  titulo "H0-d: publicar CM · PRUEBA con la API"
  r=$(api POST "workflows/$PADRE/activate"); echo "POST activate -> $(cod "$r")"
  [ "$(cod "$r")" = "200" ] || echo "MENSAJE DE n8n: $(cuerpo "$r" | head -c 600)"
  estado "$PADRE"
  sleep 3

  titulo "H0-a: el padre publicado llama al sub-flujo SIN publicar"
  t0=$(desde_ahora)
  r=$(curl -s -m 60 -w '\n%{http_code}' -X POST -H 'Content-Type: application/json' --data '{"falla":"no"}' "$BASE/webhook/cm-prueba-81aa815a771c")
  echo "respuesta ($(cod "$r")): $(cuerpo "$r")"
  echo "LECTURA: 200 con sub.eco=sub-ok -> se puede llamar sin publicar. 500, o un error que hable de publicar -> hay que publicar los sub-flujos."

  titulo "H0-f: si el sub-flujo falla, ¿salta su error workflow (CM · PRUEBA-ERR)?"
  r=$(curl -s -m 60 -w '\n%{http_code}' -X POST -H 'Content-Type: application/json' --data '{"falla":"si"}' "$BASE/webhook/cm-prueba-81aa815a771c")
  echo "respuesta ($(cod "$r")): $(cuerpo "$r")"
  sleep 8
  r=$(api GET "executions?workflowId=$ERR&limit=10")
  [ "$(cod "$r")" = "200" ] || echo "GET executions de ERR -> $(cod "$r"): $(cuerpo "$r" | head -c 300)"
  cuerpo "$r" | T0="$t0" python3 -c '
import json,os,sys
d=[e for e in json.load(sys.stdin).get("data",[]) if (e.get("startedAt") or "") >= os.environ["T0"]]
print("ejecuciones de CM · PRUEBA-ERR desde la prueba:", len(d), "->", "SÍ salta" if d else "NO salta")'

  titulo "H0-e: el servidor envia el formulario por POST"
  r=$(api POST "workflows/$FORM/activate"); echo "publicar formulario -> $(cod "$r")"; sleep 3
  printf 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==' | base64 -d > /tmp/cm-prueba.png
  t1=$(desde_ahora)
  for campos in "codigo foto" "field-0 field-1"; do
    set -- $campos
    c=$(curl -s -o /dev/null -m 30 -w '%{http_code}' -F "$1=PRUEBA-H0" -F "$2=@/tmp/cm-prueba.png;type=image/png" "$URLFORM")
    echo "POST con campos '$1' y '$2' -> $c"
  done
  rm -f /tmp/cm-prueba.png
  sleep 5
  r=$(api GET "executions?workflowId=$FORM&limit=10&includeData=true")
  cuerpo "$r" | T1="$t1" python3 -c '
import json,os,sys
d=[e for e in json.load(sys.stdin).get("data",[]) if (e.get("startedAt") or "") >= os.environ["T1"]]
print("ejecuciones del formulario de prueba:", len(d))
for e in d:
    try:
        print("  llegó:", e["data"]["resultData"]["runData"]["Qué ha llegado"][0]["data"]["main"][0][0]["json"])
    except Exception as ex:
        print("  (no se pudo leer el resultado:", type(ex).__name__, ")")'
  echo "LECTURA: una ejecucion con codigo=PRUEBA-H0 y trae_archivo=true -> el Centro puede reenviar a 9C por POST (§ A19.8 a)."
  exit 0
fi

# ---------------------------------------------------------------- eco_on (H2: publica el receptor)
if [ "$MODO" = "eco_on" ]; then
  titulo "H2: publicar CM · PRUEBA-ECO (el receptor del aviso)"
  r=$(api POST "workflows/$2/activate"); echo "publicar CM · PRUEBA-ECO -> $(cod "$r")"
  [ "$(cod "$r")" = "200" ] || echo "MENSAJE DE n8n: $(cuerpo "$r" | head -c 600)"
  exit 0
fi

# ---------------------------------------------------------------- eco (H2: espera el aviso de la rutina)
if [ "$MODO" = "eco" ]; then
  ECO="$2"; DESDE="$3"
  titulo "H2: esperando el aviso de la rutina en CM · PRUEBA-ECO (hasta 30 min)"
  llego=""
  for i in $(seq 1 180); do
    r=$(api GET "executions?workflowId=$ECO&limit=5")
    n=$(cuerpo "$r" | D="$DESDE" python3 -c '
import json,os,sys
try: d=[e for e in json.load(sys.stdin).get("data",[]) if (e.get("startedAt") or "") >= os.environ["D"]]
except Exception: d=[]
print(str(d[0]["id"]) + " " + d[0]["startedAt"] if d else "")')
    if [ -n "$n" ]; then llego="$n"; break; fi
    sleep 10
  done
  if [ -n "$llego" ]; then
    EID="${llego%% *}"
    echo "LLEGÓ: ${llego#* } (la rutina se lanzó a las $DESDE UTC)"
    r=$(api GET "executions/$EID?includeData=true")
    cuerpo "$r" | python3 -c '
import json,sys
try:
    d=json.load(sys.stdin)
    run=d["data"]["resultData"]["runData"]
    for nodo,ej in run.items():
        for e in ej:
            for it in (e.get("data",{}).get("main") or [[]])[0] or []:
                b=it.get("json",{}).get("body")
                if b is not None: print("cuerpo del aviso: " + json.dumps(b, ensure_ascii=False)); raise SystemExit
    print("(no encuentro el cuerpo del aviso en la ejecucion)")
except SystemExit: pass
except Exception as ex: print("no pude leer la ejecucion: " + str(ex))'
  else
    echo "No llegó en 30 minutos."
  fi
  titulo "Limpieza: despublicar CM · PRUEBA-ECO"
  r=$(api POST "workflows/$ECO/deactivate"); echo "despublicar $ECO -> $(cod "$r")"
  exit 0
fi

echo "Modo desconocido: $MODO"
