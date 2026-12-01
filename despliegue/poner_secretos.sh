#!/usr/bin/env bash
# =============================================================================
# poner_secretos.sh -- deja en el servidor los dos secretos del Centro de mando.
# Lo lanza Nieto desde Git Bash. Pide, SIN mostrarlos:
#   1. la contrasena de entrada al Centro (dos veces, minimo 20 caracteres, § A20.6).
#      En el PC se calcula su hash scrypt (el mismo formato que app/centro/acceso.py);
#      la contrasena en claro no sale del PC ni se guarda en ningun archivo.
#   2. la clave de la API de n8n «CENTRO DE MANDO».
# Y los escribe en el servidor, solo legibles por root (systemd los pasa a cada servicio):
#   /etc/centro/web.env   CENTRO_CLAVE_HASH=...   (para centro-web)
#   /etc/centro/n8n.env   N8N_API_KEY=...         (solo para centro-n8n, § A20.2)
# Viajan por la entrada estandar de ssh: ni en la linea de ordenes ni en disco local.
# Comprueba al final, sin ensenar ningun valor: permisos, y que la clave de n8n lee (200).
# =============================================================================
set -u
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
[ -r "$SERVIDOR/conectar.sh" ] || { echo "No encuentro $SERVIDOR/conectar.sh"; exit 1; }
PY=python; command -v "$PY" >/dev/null 2>&1 || PY=python3

echo
echo "  Centro de mando - secretos del servidor"
echo "  Nada de lo que escribas se vera en pantalla."

P=""
for INTENTO in 1 2 3; do
  echo
  read -rsp "  Contrasena de entrada al Centro: " P; echo
  read -rsp "  Repitela:                        " Q; echo
  if [ "$P" != "$Q" ]; then echo "  No coinciden. Te quedan $((3 - INTENTO)) intentos."; P=""; continue; fi
  if [ "${#P}" -lt 20 ]; then echo "  Demasiado corta: ${#P} caracteres, hacen falta 20 (§ A20.6). Te quedan $((3 - INTENTO)) intentos."; P=""; continue; fi
  break
done
[ -n "$P" ] || { echo "  Tres intentos sin acertar. No se ha cambiado nada."; exit 1; }

H=$(CM_P="$P" "$PY" -c 'import os,hashlib,secrets
s=secrets.token_bytes(16)
h=hashlib.scrypt(os.environ["CM_P"].encode(),salt=s,n=2**14,r=8,p=1,dklen=32)
print("scrypt$16384$8$1$"+s.hex()+"$"+h.hex())') || { echo "  ERROR al calcular el hash."; exit 1; }
unset P Q

echo
read -rsp "  Clave de la API de n8n «CENTRO DE MANDO»: " K; echo
[ -n "$K" ] || { echo "  Sin clave. No se ha cambiado nada."; exit 1; }

echo
echo "  Escribiendo en el servidor..."
{ printf 'H=%q\nK=%q\n' "$H" "$K"; cat <<'REMOTO'
set -u
umask 077
install -d -o root -g root -m 700 /etc/centro
F=$(date +%Y%m%d-%H%M%S)
for f in web.env n8n.env; do [ -f /etc/centro/$f ] && cp -a /etc/centro/$f /etc/centro/$f.bak-$F; done
printf 'CENTRO_CLAVE_HASH=%s\n' "$H" > /etc/centro/web.env
printf 'N8N_API_KEY=%s\n' "$K" > /etc/centro/n8n.env
chown root:root /etc/centro/web.env /etc/centro/n8n.env
chmod 600 /etc/centro/web.env /etc/centro/n8n.env
# systemd lee estos archivos al arrancar: si el Centro ya está instalado, se reinicia para usar los nuevos
if systemctl list-unit-files centro-web.service >/dev/null 2>&1 && systemctl is-enabled -q centro-web 2>/dev/null; then
  systemctl restart centro-n8n centro-web && echo "  0) Centro reiniciado con los secretos nuevos"
fi
echo "  1) Archivos y permisos:"
stat -c '     %A %U:%G %n' /etc/centro /etc/centro/web.env /etc/centro/n8n.env
c=$(curl -s -o /dev/null -m 20 -w '%{http_code}' -H @<(printf 'X-N8N-API-KEY: %s\n' "$K") "http://127.0.0.1:5678/api/v1/workflows?limit=1")
if [ "$c" = "200" ]; then echo "  2) La clave de n8n lee ............................ OK (200)"
else echo "  2) AVISO: la clave de n8n devuelve $c (se esperaba 200). Vuelve a lanzarlo y pegala de nuevo."; fi
grep -q '^CENTRO_CLAVE_HASH=scrypt\$16384\$8\$1\$[0-9a-f]\{32\}\$[0-9a-f]\{64\}$' /etc/centro/web.env \
  && echo "  3) El hash de la contrasena tiene su forma ......... OK" \
  || echo "  3) AVISO: el hash no tiene la forma esperada. Avisa a Claude."
unset H K
REMOTO
} | bash "$SERVIDOR/conectar.sh" "sudo bash -s"
unset H K
echo
echo "  Listo. La contrasena en claro no esta en ningun archivo, ni aqui ni en el servidor."
