#!/usr/bin/env bash
# =============================================================================
# instalar.sh — instala o actualiza el Centro de mando en el servidor. Corre como root:
#   sudo bash instalar.sh <fase> [args]
# Fases (cada una idempotente y con su comprobación):
#   reconocer            solo lectura: puertos, nginx -t, certificados, python, disco, memoria
#   copia                copia de /etc/nginx y del Centro anterior (si lo hay) en /home/ubuntu/backups
#   codigo <tgz> <sha>   usuarios, carpetas, código del commit <sha> (un git archive), venv y dependencias
#   servicios            comun.env (si falta), unidades de systemd, arrancar y comprobar
#   nginx                bloque propio, nginx -t, recarga y comprobación de las otras apps
#   certbot              certificado de central-juvufu y redirección a https
#   comprobar            casos de control en el propio servidor
#   modo M               lectura | interruptores | completo (§ A25.7): cambia CENTRO_MODO y reinicia
#   deshacer             para el Centro y quita su bloque de nginx (no toca nada más)
# Nunca: n8n, docker, el cortafuegos, otra app, ni abrir /etc/centro/*.env.
# =============================================================================
set -u
DOM=central-juvufu.duckdns.org
AQUI="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
F=$(date +%Y%m%d-%H%M%S)
ok()  { echo "  OK    $*"; }
mal() { echo "  FALLA $*"; }
para(){ echo "  PARADA: $*"; exit 1; }
[ "$(id -u)" = 0 ] || para "hay que lanzarlo con sudo"

otras_apps() {  # las otras apps, vistas desde fuera por su dominio público
  local fallo=0 c
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://coleccion-cerveza.duckdns.org/); [ "$c" = 302 ] && ok "colección $c" || { mal "colección $c (esperado 302)"; fallo=1; }
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://juvufu.duckdns.org/healthz);      [ "$c" = 200 ] && ok "n8n $c" || { mal "n8n $c (esperado 200)"; fallo=1; }
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://moneys-juvufu.duckdns.org/salud);  [ "$c" = 200 ] && ok "MONEYS $c" || { mal "MONEYS $c (esperado 200)"; fallo=1; }
  return $fallo
}

case "${1:-}" in
reconocer)
  echo "== Máquina"; uname -m; lsb_release -ds 2>/dev/null; uptime; df -h / | tail -1; free -h | sed -n 2p
  echo "== Python"; python3 --version; python3 -m venv --help >/dev/null 2>&1 && ok "venv disponible" || mal "falta python3-venv"
  echo "== Puertos 8030 y 8031"
  for p in 8030 8031; do ss -tln | grep -q ":$p " && mal "el $p está ocupado" || ok "el $p está libre"; done
  echo "== nginx"; nginx -t 2>&1 | tail -2; ls /etc/nginx/sites-enabled/
  echo "== DNS"; d=$(getent ahostsv4 $DOM | awk 'NR==1{print $1}'); [ "$d" = 130.61.37.251 ] && ok "$DOM -> $d" || mal "$DOM -> '$d'"
  echo "== Certificados"; certbot certificates 2>/dev/null | grep -E "Certificate Name|Expiry" | sed 's/^ */  /'
  echo "== Secretos (solo que existen y sus permisos, nunca el contenido)"; stat -c '  %A %U:%G %n' /etc/centro /etc/centro/web.env /etc/centro/n8n.env
  echo "== Un Centro anterior"; ls -d /opt/centro /data/centro 2>/dev/null || ok "no hay ninguno"
  echo "== Las otras apps"; otras_apps
  ;;
copia)
  B=/home/ubuntu/backups/pre-centro-$F; install -d -m 700 "$B"
  cp -a /etc/nginx "$B/nginx" && ok "copia de /etc/nginx en $B"
  [ -d /opt/centro ] && cp -a /opt/centro "/opt/centro.bak-$F" && ok "copia de /opt/centro"
  # Sin la orden sqlite3 en el servidor: la copia en caliente se hace con la API de backup de Python
  [ -f /data/centro/centro.db ] && /opt/centro/.venv/bin/python -c 'import sqlite3,sys
s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()'     /data/centro/centro.db "/data/centro/centro.db.bak-$F" && chown centro:centro "/data/centro/centro.db.bak-$F" && ok "copia de la base"
  echo "$B" > /home/ubuntu/backups/ULTIMA-centro.txt; ok "ruta anotada en /home/ubuntu/backups/ULTIMA-centro.txt"
  ;;
codigo)
  TGZ="${2:?falta el tgz}"; SHA="${3:?falta el sha}"
  for u in centro centro-n8n; do id "$u" >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin "$u"; done
  id centro | grep -qE 'sudo|docker' && para "centro no debe estar en sudo ni docker"
  id centro-n8n | grep -qE 'sudo|docker' && para "centro-n8n no debe estar en sudo ni docker"
  ok "usuarios: $(id centro) | $(id centro-n8n)"
  install -d -o root -g root -m 755 /opt/centro
  install -d -o centro -g centro -m 750 /data/centro /data/centro/copias
  N=/opt/centro/codigo.nuevo; rm -rf "$N"; mkdir -p "$N"; tar -xzf "$TGZ" -C "$N" || para "no se pudo abrir $TGZ"
  echo "$SHA" > "$N/COMMIT"
  [ -d /opt/centro/codigo ] && mv /opt/centro/codigo "/opt/centro/codigo.viejo-$F"
  mv "$N" /opt/centro/codigo; chown -R root:root /opt/centro/codigo; chmod -R a+rX,go-w /opt/centro/codigo
  ok "código del commit $SHA en /opt/centro/codigo"
  [ -x /opt/centro/.venv/bin/python ] || python3 -m venv /opt/centro/.venv
  /opt/centro/.venv/bin/pip install -q --upgrade pip >/dev/null 2>&1
  timeout 600 /opt/centro/.venv/bin/pip install -q -r /opt/centro/codigo/app/requirements.txt && ok "dependencias instaladas" || para "pip falló"
  echo "== Tests en el servidor (copia temporal, base temporal)"
  T=$(mktemp -d); cp -a /opt/centro/codigo/. "$T/"
  ( cd "$T" && timeout 900 /opt/centro/.venv/bin/python -m pytest app -q -p no:anyio -p no:cacheprovider 2>&1 | tail -3; exit "${PIPESTATUS[0]}" ); PRUEBAS=$?
  rm -rf "$T"
  if [ $PRUEBAS -ne 0 ]; then  # los servicios no se han reiniciado: se vuelve al código de antes y se para
    if [ -d "/opt/centro/codigo.viejo-$F" ]; then
      rm -rf /opt/centro/codigo && mv "/opt/centro/codigo.viejo-$F" /opt/centro/codigo && ok "vuelve el código de antes"
    fi
    para "fallan pruebas en el servidor: no se despliega $SHA"
  fi
  ;;
servicios)
  if [ ! -f /etc/centro/comun.env ]; then
    umask 077
    printf '%s\n' "CENTRO_DB=/data/centro/centro.db" "CENTRO_COPIAS=/data/centro/copias" \
      "CENTRO_N8N_URL=http://127.0.0.1:8031" "CENTRO_N8N_TOKEN_INTERNO=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')" \
      "CENTRO_SOLO_LECTURA=1" "CENTRO_DETRAS_DE_NGINX=1" "CENTRO_RP_ID=$DOM" "CENTRO_ORIGEN=https://$DOM" \
      "PYTHONPATH=/opt/centro/codigo/app" "PYTHONUNBUFFERED=1" "TZ=Europe/Madrid" > /etc/centro/comun.env
    chmod 600 /etc/centro/comun.env; ok "comun.env creado (con un token interno nuevo, sin enseñarlo)"
  else ok "comun.env ya existe: se deja"; fi
  if grep -q '^CENTRO_MODO=' /etc/centro/comun.env; then ok "modo: $(grep '^CENTRO_MODO=' /etc/centro/comun.env | cut -d= -f2)"
  else grep -q '^CENTRO_SOLO_LECTURA=1$' /etc/centro/comun.env && ok "solo lectura puesto" || para "comun.env sin CENTRO_MODO ni CENTRO_SOLO_LECTURA=1"; fi
  for s in centro-n8n centro-tareas centro-web; do install -m 644 "$AQUI/$s.service" /etc/systemd/system/$s.service; done
  systemctl daemon-reload
  for s in centro-n8n centro-web centro-tareas; do systemctl enable -q $s; systemctl restart $s; sleep 3; done
  sleep 8
  for s in centro-n8n centro-web centro-tareas; do systemctl is-active -q $s && ok "$s activo y $(systemctl is-enabled $s)" || { mal "$s no arranca"; journalctl -u $s -n 30 --no-pager; }; done
  c=$(curl -s -o /dev/null -m 10 -w '%{http_code}' http://127.0.0.1:8030/salud); [ "$c" = 200 ] && ok "/salud $c" || mal "/salud $c (si es 503 al principio, el latido tarda hasta 60 s)"
  c=$(curl -s -o /dev/null -m 10 -w '%{http_code}' http://127.0.0.1:8031/flujos); [ "$c" = 401 ] && ok "centro-n8n sin token interno -> 401" || mal "centro-n8n sin token -> $c"
  ;;
modo)
  # § A25.7: lectura (hito 1) | interruptores (hito 3a) | completo. Copia comun.env y reinicia el Centro.
  M="${2:-}"; case "$M" in lectura|interruptores|completo) ;; *) para "uso: instalar.sh modo lectura|interruptores|completo";; esac
  cp -a /etc/centro/comun.env "/etc/centro/comun.env.bak-$F"
  sed -i '/^CENTRO_SOLO_LECTURA=/d;/^CENTRO_MODO=/d' /etc/centro/comun.env
  echo "CENTRO_MODO=$M" >> /etc/centro/comun.env; chmod 600 /etc/centro/comun.env
  ok "comun.env: CENTRO_MODO=$M (copia en comun.env.bak-$F)"
  systemctl restart centro-n8n centro-web centro-tareas; sleep 6
  for s in centro-n8n centro-web centro-tareas; do systemctl is-active -q $s && ok "$s activo" || mal "$s no arranca"; done
  ;;
nginx)
  install -m 644 "$AQUI/nginx-centro.conf" /etc/nginx/sites-available/centro
  ln -sfn /etc/nginx/sites-available/centro /etc/nginx/sites-enabled/centro
  if ! nginx -t 2>/dev/null; then rm -f /etc/nginx/sites-enabled/centro; nginx -t; para "nginx -t falla con el bloque nuevo: quitado, sin recargar"; fi
  ok "nginx -t correcto"; systemctl reload nginx; sleep 2; ok "nginx recargado"
  if ! otras_apps; then
    B=$(cat /home/ubuntu/backups/ULTIMA-centro.txt); rm -f /etc/nginx/sites-enabled/centro
    nginx -t && systemctl reload nginx; para "otra app dejó de responder: bloque quitado y nginx recargado (copia en $B)"
  fi
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' http://$DOM/salud); [ "$c" = 200 ] && ok "http://$DOM/salud $c" || mal "http://$DOM/salud $c"
  ;;
certbot)
  certbot --nginx -d $DOM --non-interactive --redirect || { echo "certbot falló"; exit 1; }
  nginx -t || para "nginx -t falla tras certbot"
  systemctl reload nginx; sleep 2
  otras_apps || { echo "  AVISO: revisar las otras apps tras certbot"; exit 1; }
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://$DOM/salud); [ "$c" = 200 ] && ok "https://$DOM/salud $c" || mal "https://$DOM/salud $c"
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' http://$DOM/salud); [ "$c" = 301 ] && ok "http -> $c" || mal "http -> $c (esperado 301)"
  certbot certificates 2>/dev/null | grep -A3 "$DOM" | grep Expiry
  ;;
comprobar)
  echo "== Servicios"; for s in centro-n8n centro-web centro-tareas; do echo "  $s: $(systemctl is-active $s) / $(systemctl is-enabled $s)"; done
  echo "== Usuarios (sin sudo ni docker)"; id centro; id centro-n8n
  echo "== Quién puede leer cada secreto"; stat -c '  %A %U:%G %n' /etc/centro/*.env
  echo "== La web no tiene la clave de n8n en su entorno (se mira el NOMBRE, nunca el valor)"
  for s in centro-web centro-tareas; do P=$(systemctl show -p MainPID --value $s); tr '\0' '\n' < /proc/$P/environ | grep -q '^N8N_API_KEY=' && mal "$s TIENE N8N_API_KEY" || ok "$s sin N8N_API_KEY"; done
  echo "== Una contraseña equivocada se rechaza"
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' -H 'Content-Type: application/json' -d '{"contrasena":"esta-no-es-la-buena-0000"}' https://$DOM/api/acceso/contrasena); echo "  -> $c"
  echo "== Sin sesión, la API no responde datos"; echo "  /api/procesos -> $(curl -s -o /dev/null -m 15 -w '%{http_code}' https://$DOM/api/procesos)"
  echo "== Cabeceras"; curl -sI -m 15 https://$DOM/ | grep -iE '^(content-security-policy|x-frame-options|x-content-type-options|strict-transport|referrer-policy)' | sed 's/^/  /'
  echo "== Últimas líneas de centro-tareas"; journalctl -u centro-tareas -n 8 --no-pager | sed 's/^/  /'
  echo "== Las otras apps"; otras_apps
  ;;
deshacer)
  for s in centro-web centro-tareas centro-n8n; do systemctl disable --now $s 2>/dev/null; done
  rm -f /etc/nginx/sites-enabled/centro; nginx -t && systemctl reload nginx
  ok "Centro parado y fuera de nginx. Código, base y secretos se dejan para revisar."; otras_apps
  ;;
*) echo "Fases: reconocer | copia | codigo <tgz> <sha> | servicios | nginx | certbot | comprobar | deshacer"; exit 2 ;;
esac
