#!/usr/bin/env bash
# =============================================================================
# poner_puente.sh -- crea el secreto del puente CM · PUENTE y lo deja en el servidor.
# Lo lanza Nieto desde Git Bash:  bash despliegue/poner_puente.sh
#
# Un solo token T sirve para los dos sentidos (§ A20.4):
#   Centro -> puente   el Centro llama al webhook con «Authorization: Bearer T»
#   puente -> Centro   el puente verifica el lanzamiento y manda sus eventos con el mismo T
# En el servidor (solo root, 600), /etc/centro/puente.env, que leen centro-web y centro-tareas
# (centro-n8n no):
#   CENTRO_PUENTE_URL=http://127.0.0.1:5678/webhook/centro-mando   (local: T no cruza internet)
#   CENTRO_PUENTE_TOKEN=T
#   CENTRO_TOKEN_PUENTE_SHA256=sha256(T)                          (emisor «puente» de emisores.yaml)
# Y deja «Bearer T» en el portapapeles, para pegarlo en la credencial «CM · PUENTE» de n8n.
# T no se ve en pantalla, no va en la línea de órdenes ni en ningún archivo del PC.
# =============================================================================
set -u
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
[ -r "$SERVIDOR/conectar.sh" ] || { echo "No encuentro $SERVIDOR/conectar.sh"; exit 1; }
PY=python; command -v "$PY" >/dev/null 2>&1 || PY=python3
command -v clip.exe >/dev/null 2>&1 || { echo "No encuentro clip.exe (portapapeles de Windows)."; exit 1; }

T=$("$PY" -c 'import secrets;print(secrets.token_urlsafe(32))') || { echo "  ERROR al generar el token."; exit 1; }
S=$(printf '%s' "$T" | "$PY" -c 'import sys,hashlib;print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())')
[ ${#S} -eq 64 ] || { echo "  ERROR al calcular el hash."; exit 1; }

echo
echo "  Centro de mando - secreto del puente"
echo "  Escribiendo en el servidor..."
{ printf 'T=%q\nS=%q\n' "$T" "$S"; cat <<'REMOTO'
set -u
umask 077
install -d -o root -g root -m 700 /etc/centro
F=$(date +%Y%m%d-%H%M%S)
[ -f /etc/centro/puente.env ] && cp -a /etc/centro/puente.env /etc/centro/puente.env.bak-$F
printf 'CENTRO_PUENTE_URL=%s\nCENTRO_PUENTE_TOKEN=%s\nCENTRO_TOKEN_PUENTE_SHA256=%s\n' \
  "http://127.0.0.1:5678/webhook/centro-mando" "$T" "$S" > /etc/centro/puente.env
chown root:root /etc/centro/puente.env; chmod 600 /etc/centro/puente.env
echo "  1) Archivo y permisos:"
stat -c '     %A %U:%G %n' /etc/centro/puente.env
# el hash guardado es el del token guardado (sin enseñar ninguno)
t=$(sed -n 's/^CENTRO_PUENTE_TOKEN=//p' /etc/centro/puente.env); s=$(sed -n 's/^CENTRO_TOKEN_PUENTE_SHA256=//p' /etc/centro/puente.env)
[ "$(printf '%s' "$t" | sha256sum | cut -d' ' -f1)" = "$s" ] && echo "  2) Token y hash casan ............................... OK" \
  || echo "  2) AVISO: el token y su hash no casan. Avisa a Claude."
unset t s
if grep -q 'puente.env' /etc/systemd/system/centro-web.service 2>/dev/null; then
  systemctl restart centro-tareas centro-web && echo "  3) Centro reiniciado con el puente ................. OK"
else
  echo "  3) Las unidades aún no leen puente.env: se aplicará al desplegar (bash despliegue/desplegar.sh)."
fi
unset T S
REMOTO
} | bash "$SERVIDOR/conectar.sh" "sudo bash -s" || { echo "  ERROR en el servidor: no copio nada al portapapeles."; unset T S; exit 1; }

printf 'Bearer %s' "$T" | clip.exe
unset T S
echo
echo "  Listo. En el portapapeles está el valor de la credencial (no se ha mostrado)."
echo "  En n8n: Credentials > Create > «Header Auth»:"
echo "     Nombre de la credencial:  CM · PUENTE"
echo "     Name:   Authorization"
echo "     Value:  pega (Ctrl+V)"
echo "  Después dile a Claude que ya está: la pondrá en los nodos del puente."
echo "  Cuando la hayas guardado, copia cualquier otra cosa para vaciar el portapapeles."
