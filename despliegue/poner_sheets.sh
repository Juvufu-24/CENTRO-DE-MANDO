#!/usr/bin/env bash
# =============================================================================
# poner_sheets.sh -- deja que el Centro LEA el Sheet de Cerveza (C-CER-PROT, Q-M7 b).
# Lo lanza Nieto, con el commit de Protocolo ya desplegado:
#   bash despliegue/poner_sheets.sh               abre una ventana para elegir el archivo de la clave
#   bash despliegue/poner_sheets.sh "ruta.json"   o se le dice la ruta
#
# La clave es la de la cuenta de servicio que ya usa Cerveza (no se crea ninguna). Aquí no se enseña:
#   - viaja por la entrada estándar de ssh y queda en /etc/centro/sheets-cerveza.json, solo para root;
#   - systemd se la entrega SOLO a centro-tareas (LoadCredential); centro-web no la ve;
#   - el código pide a Google permiso de solo lectura.
# Si centro-tareas no arranca o no lee, lo dice; si no arranca, vuelve a dejarlo como estaba.
# =============================================================================
set -u
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
[ -r "$SERVIDOR/conectar.sh" ] || { echo "No encuentro $SERVIDOR/conectar.sh"; exit 1; }
PY=python; command -v "$PY" >/dev/null 2>&1 || PY=python3
echo; echo "  Centro de mando - lectura del Sheet de Cerveza"
F="${1:-}"
if [ -z "$F" ]; then
  echo "  Elige en la ventana el archivo .json de la cuenta de servicio de Cerveza."
  F=$(powershell.exe -NoProfile -STA -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Add-Type -AssemblyName System.Windows.Forms; \$d=New-Object System.Windows.Forms.OpenFileDialog; \$d.Filter='Clave (*.json)|*.json'; \$d.Title='Cuenta de servicio de Cerveza'; if(\$d.ShowDialog() -eq 'OK'){\$d.FileName}" | tr -d '\r')
fi
[ -n "$F" ] && [ -r "$F" ] || { echo "  Sin archivo. No se ha cambiado nada."; exit 1; }
# Solo se comprueba que es una cuenta de servicio y se enseña su correo (no es secreto: es con quien se comparte el Sheet)
"$PY" - "$F" <<'PYEOF' || { echo "  Ese archivo no es una cuenta de servicio de Google. No se ha cambiado nada."; exit 1; }
import json, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    assert d["type"] == "service_account" and d["private_key"] and d["client_email"]
except Exception:
    sys.exit(1)
print("  Cuenta:", d["client_email"], "(el Sheet CERVEZAS tiene que estar compartido con ella)")
PYEOF

bash "$SERVIDOR/conectar.sh" "test -f /opt/centro/codigo/app/centro/sheets.py" \
  || { echo "  El servidor todavía no tiene Protocolo: despliega antes (desplegar.sh completo)."; exit 1; }
bash "$SERVIDOR/conectar.sh" "sudo install -m 600 -o root -g root /dev/stdin /etc/centro/sheets-cerveza.json" < "$F" \
  || { echo "  No se pudo dejar la clave en el servidor."; exit 1; }

bash "$SERVIDOR/conectar.sh" "sudo bash -s" <<'REMOTO'
set -u
ok(){ echo "  OK  $*"; }; mal(){ echo "  MAL $*"; }
K=/etc/centro/sheets-cerveza.json
v=$(systemctl --version | awk 'NR==1{print $2}' | cut -d. -f1)
[ "$v" -ge 247 ] || { mal "systemd $v no sabe entregar claves (hace falta 247)"; rm -f "$K"; exit 1; }
[ "$(stat -c '%a %U' $K)" = "600 root" ] && ok "clave guardada, solo para root" || { mal "permisos de $K"; exit 1; }
sudo -u centro test -r "$K" && mal "centro puede leer el archivo directamente" || ok "centro no puede leer el archivo directamente"
DT=/etc/systemd/system/centro-tareas.service.d; DW=/etc/systemd/system/centro-web.service.d
install -d -m 755 $DT $DW
printf '[Service]\nLoadCredential=sheets:%s\n' "$K" > $DT/sheets.conf
# Los dos servicios corren con el usuario centro: a la web se le tapa la carpeta donde systemd deja la clave
printf '[Service]\nInaccessiblePaths=-/run/credentials\n' > $DW/sin-claves.conf
systemctl daemon-reload
systemctl restart centro-tareas; sleep 5
if ! systemctl is-active -q centro-tareas; then
  journalctl -u centro-tareas -n 10 --no-pager | sed 's/^/      /'
  rm -f $DT/sheets.conf $DW/sin-claves.conf; systemctl daemon-reload; systemctl reset-failed centro-tareas; systemctl restart centro-tareas
  mal "centro-tareas no arrancaba con la clave: quitado, y vuelve a estar como antes ($(systemctl is-active centro-tareas))"; exit 1
fi
ok "centro-tareas activo con la clave"
systemctl restart centro-web; sleep 5
systemctl is-active -q centro-web && ok "centro-web activo" || mal "centro-web no arranca"
P=$(systemctl show -p MainPID --value centro-web)
nsenter -t "$P" -m sudo -u centro ls /run/credentials/centro-tareas.service >/dev/null 2>&1 && mal "centro-web PUEDE ver la clave" || ok "centro-web no puede ver la clave"
echo "  Esperando la primera lectura (hasta 2 minutos)..."
for i in $(seq 1 12); do
  sleep 10
  R=$(/opt/centro/.venv/bin/python - <<'PY'
import sqlite3
c = sqlite3.connect("file:/data/centro/centro.db?mode=ro", uri=True)
f = c.execute("SELECT leido_en, piezas, error FROM proto_lectura WHERE id = 1").fetchone() or (None, None, None)
n = c.execute("SELECT COUNT(*) FROM proto_codigos WHERE salio_en IS NULL").fetchone()[0]
print("E " + f[2] if f[2] else f"L {f[1]} piezas, {n} códigos en protocolo" if f[0] else "")
PY
)
  case "$R" in L*) ok "leído: ${R#L }"; exit 0;; E*) mal "no lee: ${R#E }"; echo "      Si pone 403: comparte el Sheet CERVEZAS con la cuenta de arriba (basta «Lector»). Lo reintenta solo."; exit 1;; esac
done
mal "en dos minutos no ha leído nada: journalctl -u centro-tareas -n 20"
REMOTO
