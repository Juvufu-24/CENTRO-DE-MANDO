#!/usr/bin/env bash
# =============================================================================
# poner_limite_csv.sh -- deja subir el CSV de Trade Republic (§ A25.4) por el Centro.
# Lo lanza Nieto desde Git Bash:  bash despliegue/poner_limite_csv.sh
#
# El bloque del Centro admite 64 KB por petición. Este script añade, SOLO en el archivo del Centro
# (/etc/nginx/sites-available/centro, regla 2) y SOLO para la ruta de lanzar, un límite de 4 MB.
# Trabaja sobre el archivo vivo (que ya tiene la parte de certbot): copia antes, nginx -t, recarga,
# comprueba las otras apps y, si algo falla, vuelve a la copia. Si ya está puesto, no hace nada.
# =============================================================================
set -u
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
[ -r "$SERVIDOR/conectar.sh" ] || { echo "No encuentro $SERVIDOR/conectar.sh"; exit 1; }
echo; echo "  Centro de mando - límite del CSV en nginx"
bash "$SERVIDOR/conectar.sh" "sudo bash -s" <<'REMOTO'
set -u
A=/etc/nginx/sites-available/centro
ok(){ echo "  OK  $*"; }; mal(){ echo "  MAL $*"; }
otras(){ local f=0 c
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://coleccion-cerveza.duckdns.org/); [ "$c" = 302 ] && ok "colección $c" || { mal "colección $c"; f=1; }
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://juvufu.duckdns.org/healthz);      [ "$c" = 200 ] && ok "n8n $c" || { mal "n8n $c"; f=1; }
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://moneys-juvufu.duckdns.org/salud);  [ "$c" = 200 ] && ok "MONEYS $c" || { mal "MONEYS $c"; f=1; }
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://central-juvufu.duckdns.org/salud);  [ "$c" = 200 ] && ok "Centro $c" || { mal "Centro $c"; f=1; }
  return $f; }
[ -f "$A" ] || { mal "no existe $A"; exit 1; }
if grep -q 'CSV de Trade Republic' "$A"; then ok "ya estaba puesto: no cambio nada"; otras; exit 0; fi
n=$(grep -c 'location = /salud {' "$A")
[ "$n" -ge 1 ] || { mal "no encuentro dónde ponerlo: no cambio nada"; exit 1; }
B=$A.bak-$(date +%Y%m%d-%H%M%S); cp -a "$A" "$B" && ok "copia en $B"
python3 - "$A" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
bloque = '''    # CSV de Trade Republic (§ A25.4): solo la ruta de lanzar admite 4 MB
    location ~ ^/api/procesos/[^/]+/lanzar$ {
        client_max_body_size 4m;
        client_body_buffer_size 4m;
        proxy_pass http://127.0.0.1:8030;
        proxy_http_version 1.1;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 30s;
        proxy_no_cache 1;
        proxy_cache_bypass 1;
    }

    location = /salud {'''
open(p, "w").write(s.replace("    location = /salud {", bloque))
PY
if ! nginx -t 2>/dev/null; then cp -a "$B" "$A"; nginx -t; mal "nginx -t falla: vuelvo a la copia, sin recargar"; exit 1; fi
ok "nginx -t correcto"; systemctl reload nginx; sleep 2; ok "nginx recargado ($n bloque(s))"
if ! otras; then cp -a "$B" "$A"; nginx -t && systemctl reload nginx; mal "algo dejó de responder: vuelto a la copia"; exit 1; fi
c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' -X POST -H 'Content-Type: application/json' --data-binary @<(head -c 1500000 /dev/zero | tr '\0' 'x') https://central-juvufu.duckdns.org/api/procesos/x/lanzar)
[ "$c" != 413 ] && ok "1,5 MB a lanzar ya no lo corta nginx ($c, sin sesión)" || mal "nginx sigue cortando ($c)"
c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' -X POST -H 'Content-Type: application/json' --data-binary @<(head -c 200000 /dev/zero | tr '\0' 'x') https://central-juvufu.duckdns.org/api/acceso/contrasena)
[ "$c" = 413 ] && ok "el resto sigue en 64 KB (200 KB a otra ruta -> $c)" || mal "otra ruta con 200 KB -> $c (esperado 413)"
REMOTO
