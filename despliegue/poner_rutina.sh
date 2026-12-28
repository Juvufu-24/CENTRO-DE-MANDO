#!/usr/bin/env bash
# =============================================================================
# poner_rutina.sh -- conecta una rutina de Claude con el Centro: «identificar» (CM · Identificar fotos) o
# «marcas» (CM · Proponer marcas).
# La lanza Nieto desde Git Bash, con la rama ya desplegada:
#   bash despliegue/poner_rutina.sh marcas          conectar y probar
#   bash despliegue/poner_rutina.sh marcas probar   solo repetir la prueba
#
# Hay dos secretos, uno por sentido:
#   rutina -> Centro   lo crea este script y lo deja en el portapapeles como CENTRO_TOKEN_RUTINA...=...,
#                      para pegarlo en las variables del entorno de la rutina. El servidor guarda su hash.
#   Centro -> rutina   la URL y el token que da claude.ai al poner el disparador API. Los lee de
#                      rutinas-claude/TOKEN*IDENTIFICA*.txt o TOKEN*MARCAS*.txt (fuera de git) o los pide. El token no se enseña.
# En el servidor (solo root, 600), /etc/centro/rutinas.env, que leen centro-web y centro-tareas.
# La prueba no toca nada de verdad: «identificar» usa la carpeta «CM PRUEBA H2», nunca PDT LISTAR, y «marcas» no
# escribe en Notion. Gasta cuota de Claude, no API de pago.
# =============================================================================
set -u
# TAREA: `claude.tarea` del registro. EMISOR: el de config/emisores.yaml. VAR: la que lee la rutina en su entorno.
case "${1:-}" in
  identificar) NOMBRE="CM · Identificar fotos"; TAREA=identificar-lote-cerveza; EMISOR=rutina-identificar-lote
               VAR=CENTRO_TOKEN_RUTINA; PATRON=IDENTIFICA; UNIDAD=fotos;;
  marcas)      NOMBRE="CM · Proponer marcas"; TAREA=proponer-marcas; EMISOR=rutina-proponer-marcas
               VAR=CENTRO_TOKEN_RUTINA_MARCAS; PATRON=MARCAS; UNIDAD=candidatos;;
  *) echo "Di qué rutina: identificar o marcas. Por ejemplo: bash despliegue/poner_rutina.sh marcas"; exit 1;;
esac
shift
mayus() { printf '%s' "$1" | tr 'a-z-' 'A-Z_'; }
V_RUTINA="CENTRO_RUTINA_$(mayus "$TAREA")"; V_HASH="CENTRO_TOKEN_$(mayus "$EMISOR")_SHA256"
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
[ -r "$SERVIDOR/conectar.sh" ] || { echo "No encuentro $SERVIDOR/conectar.sh"; exit 1; }

probar() {
  echo
  echo "  Lanzando la rutina en modo prueba. Puede tardar unos minutos..."
  { printf 'export TAREA=%q UNIDAD=%q\n' "$TAREA" "$UNIDAD"; cat <<'REMOTO'
set -u
[ -f /etc/centro/rutinas.env ] || { echo "  Falta conectar la rutina: lanza este script sin «probar»."; exit 1; }
set -a; . /etc/centro/rutinas.env; set +a
cd /opt/centro/codigo/app && PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 /opt/centro/.venv/bin/python - <<'PY'
import os, secrets, sqlite3, sys, time
from centro import lanzar, registro
from centro.config import Config
tarea = os.environ["TAREA"]
nube = lanzar.nube_por_defecto(registro.cargar(Config().procesos))
if not nube.tiene(tarea):
    print("  Falta conectar la rutina: lanza este script sin «probar».")
    sys.exit(1)
lid, t0 = "prueba-" + secrets.token_urlsafe(8), time.time()
codigo, sesion = nube(tarea, {"lanzamiento_id": lid, "parametros": {"modo": "prueba"}})
if codigo != 200:
    print(f"  Claude no ha aceptado el lanzamiento (código {codigo}). 401: token mal copiado. 404: URL mal copiada.")
    sys.exit(1)
print("  Lanzada ............................................ OK")
print(f"  Para verla trabajar: {sesion}")
while time.time() - t0 < 20 * 60:
    time.sleep(15)
    c = sqlite3.connect("file:/data/centro/centro.db?mode=ro", uri=True, timeout=10)
    f = c.execute("SELECT estado, procesados, resumen FROM eventos WHERE lanzamiento_id = ? ORDER BY n DESC LIMIT 1", (lid,)).fetchone()
    c.close()
    if f:
        print(f"  Ha avisado al Centro en {int(time.time() - t0)} s: {f[0]} · {f[1]} {os.environ['UNIDAD']} · {f[2]}")
        sys.exit(0 if f[0] in ("completado", "sin_pendientes") else 1)
    print(f"     esperando... {int(time.time() - t0)} s")
print("  No ha avisado en 20 minutos. Abre el enlace de arriba: ahí dice qué ha pasado.")
sys.exit(1)
PY
REMOTO
  } | bash "$SERVIDOR/conectar.sh" "sudo bash -s"
}

case "${1:-}" in
  probar) probar; exit $?;;
  "") ;;
  *) echo "Modo no válido: $1 (nada, o «probar»)"; exit 1;;
esac

PY=python; command -v "$PY" >/dev/null 2>&1 || PY=python3
command -v clip.exe >/dev/null 2>&1 || { echo "No encuentro clip.exe (portapapeles de Windows)."; exit 1; }
bash "$SERVIDOR/conectar.sh" "grep -q rutinas.env /etc/systemd/system/centro-web.service && grep -q '^  $EMISOR:' /opt/centro/codigo/config/emisores.yaml" \
  || { echo "  El servidor todavía no tiene esta versión. Antes: bash despliegue/desplegar.sh"; exit 1; }

T=$("$PY" -c 'import secrets;print(secrets.token_urlsafe(32))' | tr -d '\r') || { echo "  ERROR al generar el token."; exit 1; }
S=$(printf '%s' "$T" | "$PY" -c 'import sys,hashlib;print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())' | tr -d '\r')
[ ${#S} -eq 64 ] || { echo "  ERROR al calcular el hash."; exit 1; }

echo
echo "  Centro de mando - conectar la rutina «$NOMBRE»"
printf '%s=%s' "$VAR" "$T" | clip.exe
unset T
echo
echo "  1) He copiado una línea al portapapeles. En claude.ai, en el entorno de la rutina,"
echo "     pégala (Ctrl+V) en «Environment variables», en una línea nueva, y guarda. Empieza por $VAR="
echo "     No borres las que ya haya."
read -rp "     Cuando esté guardada, pulsa Intro. " _
echo
# leer_dato <archivo> <url|token>: solo si hay exactamente uno en el archivo
leer_dato() {
  "$PY" -I - "$1" "$2" <<'LEER' | tr -d '\r'
import re, sys
b = open(sys.argv[1], "rb").read()
s = b.decode("utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")
v = set(re.findall({"url": r"https://api\.anthropic\.com/[A-Za-z0-9_/.-]+/fire\b", "token": r"sk-ant-[A-Za-z0-9_-]{20,}"}[sys.argv[2]], s))
print(v.pop() if len(v) == 1 else "")
LEER
}
URLR=""; TR=""
for F in "$(dirname "$0")"/../rutinas-claude/TOKEN*"$PATRON"*.txt; do
  [ -r "$F" ] || continue
  URLR=$(leer_dato "$F" url); TR=$(leer_dato "$F" token)
  [ -n "$URLR" ] && [ -n "$TR" ] && { echo "  2) URL y token leídos de rutinas-claude/$(basename "$F")"; break; }
  URLR=""; TR=""
done
[ -n "$URLR" ] || read -rp "  2) URL de la rutina (termina en /fire): " URLR
URLR=$(printf '%s' "$URLR" | tr -d '[:space:]')
[[ "$URLR" =~ ^https://api\.anthropic\.com/[A-Za-z0-9_/.-]+/fire$ ]] || { echo "  Esa no parece la URL de la rutina. No se ha cambiado nada."; exit 1; }
[ -n "$TR" ] || { read -rsp "  3) Token de la rutina (no se ve al pegarlo): " TR; echo; }
TR=$(printf '%s' "$TR" | tr -d '[:space:]')
[[ "$TR" =~ ^[A-Za-z0-9_.-]{20,}$ ]] || { echo "  Ese token no tiene buena forma. No se ha cambiado nada."; exit 1; }

echo
echo "  Escribiendo en el servidor..."
{ printf 'U=%q\nR=%q\nS=%q\nV=%q\nH=%q\n' "$URLR" "$TR" "$S" "$V_RUTINA" "$V_HASH"; cat <<'REMOTO'
set -u
umask 077
A=/etc/centro/rutinas.env
[ -f $A ] && cp -a $A $A.bak-$(date +%Y%m%d-%H%M%S)
touch $A
# Solo se cambian las líneas de esta rutina: las de otras se quedan
sed -i "/^${V}_URL=/d;/^${V}_TOKEN=/d;/^$H=/d" $A
printf '%s_URL=%s\n%s_TOKEN=%s\n%s=%s\n' "$V" "$U" "$V" "$R" "$H" "$S" >> $A
chown root:root $A; chmod 600 $A
unset U R S
stat -c '  Guardado: %A %U:%G %n' $A
systemctl restart centro-tareas centro-web || exit 1
sleep 8
systemctl is-active -q centro-web && systemctl is-active -q centro-tareas && echo "  Centro reiniciado con la rutina .................... OK" || { echo "  ERROR: el Centro no arranca."; exit 1; }
REMOTO
} | bash "$SERVIDOR/conectar.sh" "sudo bash -s" || { unset TR; echo "  ERROR en el servidor. Avisa a Claude."; exit 1; }
unset TR S URLR

echo
read -rp "  ¿La pruebo ahora, sin tocar nada de verdad? (Intro = sí, n = no) " R
[ "$R" = "n" ] || probar
