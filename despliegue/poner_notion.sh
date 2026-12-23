#!/usr/bin/env bash
# =============================================================================
# poner_notion.sh -- deja que el Centro LEA el LOG DE MARCAS y la BIBLIOTECA CERVEZA (PLAN/06, marcas).
# Lo lanza Nieto en Git Bash, con el commit de Marcas ya desplegado:
#   bash despliegue/poner_notion.sh
# Pide la clave de la integración de Notion (solo lectura) y no la enseña al pegarla.
#   - viaja por la entrada estándar de ssh y queda en /etc/centro/notion-marcas, solo para root;
#   - systemd se la entrega SOLO a centro-tareas (LoadCredential); centro-web no la ve.
# Si centro-tareas no arranca con ella, la quita y lo deja como estaba.
# =============================================================================
set -u
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
[ -r "$SERVIDOR/conectar.sh" ] || { echo "No encuentro $SERVIDOR/conectar.sh"; exit 1; }
echo; echo "  Centro de mando - lectura de Notion para Marcas"
bash "$SERVIDOR/conectar.sh" "test -f /opt/centro/codigo/app/centro/notion.py" < /dev/null \
  || { echo "  El servidor todavía no tiene Marcas: hay que desplegar antes. No se ha cambiado nada."; exit 1; }
printf "  Pega la clave de la integración y pulsa Intro (no se verá): "
IFS= read -rs CLAVE; echo
CLAVE=$(printf %s "$CLAVE" | tr -d '[:space:]')
case "$CLAVE" in ntn_?*|secret_?*) ;; *) echo "  Eso no parece una clave de Notion (empieza por ntn_). No se ha cambiado nada."; exit 1;; esac
printf %s "$CLAVE" | bash "$SERVIDOR/conectar.sh" "sudo install -m 600 -o root -g root /dev/stdin /etc/centro/notion-marcas" \
  || { echo "  No se pudo dejar la clave en el servidor."; exit 1; }
unset CLAVE

bash "$SERVIDOR/conectar.sh" "sudo bash -s" <<'REMOTO'
set -u
ok(){ echo "  OK  $*"; }; mal(){ echo "  MAL $*"; }
K=/etc/centro/notion-marcas
[ "$(stat -c '%a %U' $K)" = "600 root" ] && ok "clave guardada, solo para root" || { mal "permisos de $K"; exit 1; }
DT=/etc/systemd/system/centro-tareas.service.d; DW=/etc/systemd/system/centro-web.service.d
install -d -m 755 $DT $DW
printf '[Service]\nLoadCredential=notion:%s\n' "$K" > $DT/notion.conf
# Los dos servicios corren con el usuario centro: a la web se le tapa la carpeta de las claves (igual que en poner_sheets.sh)
printf '[Service]\nInaccessiblePaths=-/run/credentials\n' > $DW/sin-claves.conf
systemctl daemon-reload
DESDE=$(date -u +%Y-%m-%dT%H:%M:%S)
systemctl restart centro-tareas; sleep 5
if ! systemctl is-active -q centro-tareas; then
  journalctl -u centro-tareas -n 10 --no-pager | sed 's/^/      /'
  rm -f $DT/notion.conf $K; systemctl daemon-reload; systemctl reset-failed centro-tareas; systemctl restart centro-tareas
  mal "centro-tareas no arrancaba con la clave: quitada, y vuelve a estar como antes ($(systemctl is-active centro-tareas))"; exit 1
fi
ok "centro-tareas activo con la clave"
systemctl restart centro-web; sleep 5
systemctl is-active -q centro-web && ok "centro-web activo" || mal "centro-web no arranca"
P=$(systemctl show -p MainPID --value centro-web)
nsenter -t "$P" -m sudo -u centro ls /run/credentials/centro-tareas.service >/dev/null 2>&1 && mal "centro-web PUEDE ver la clave" || ok "centro-web no puede ver la clave"
echo "  Esperando la primera lectura (hasta 2 minutos)..."
for i in $(seq 1 12); do
  sleep 10
  R=$(DESDE=$DESDE /opt/centro/.venv/bin/python - <<'PY'
import json, os, sqlite3
c = sqlite3.connect("file:/data/centro/centro.db?mode=ro", uri=True)
f = c.execute("SELECT leido_en, datos, error, intentado_en FROM marcas_lectura WHERE id = 1").fetchone()
if f and f[3] and f[3][:19] >= os.environ["DESDE"]:  # solo cuenta un intento hecho ya con esta clave
    d = json.loads(f[1] or '{"log": [], "biblioteca": []}')
    print("E " + f[2] if f[2] else f"L {len(d['log'])} filas del LOG y {len(d['biblioteca'])} artículos")
PY
)
  case "$R" in L*) ok "leído: ${R#L }"; exit 0;; E*) mal "no lee: ${R#E }"; echo "      401: la clave no es buena. 404: falta dar acceso a la integración al LOG DE MARCAS o a la BIBLIOTECA CERVEZA."; exit 1;; esac
done
mal "en dos minutos no ha leído nada: journalctl -u centro-tareas -n 20"
REMOTO
