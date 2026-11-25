#!/usr/bin/env bash
# =============================================================================
# h0.sh -- comprobaciones del hito H0 del Centro de mando (PLAN/03_HOJA_DE_RUTA.md).
# Lo lanza Nieto desde Git Bash. Pide la clave de la API de n8n SIN mostrarla y la
# manda al servidor por la entrada estandar: no se guarda en disco ni en la linea
# de ordenes, y no aparece en la salida.
#
#   bash H0/h0.sh lecturas     # solo lee: estado de los flujos, campos, duraciones, rutas de la API,
#                              # y si el 5678 responde desde fuera. Se puede repetir cuando se quiera.
#   bash H0/h0.sh ambitos      # crea un flujo vacio y lo borra (H0-g). Escribe en n8n: pide confirmacion.
#   bash H0/h0.sh pruebas      # publica, ejecuta y despublica SOLO los flujos CM · PRUEBA* (H0-a, d, e, f).
#   bash H0/h0.sh eco          # H2: espera el aviso de la rutina de prueba en CM · PRUEBA-ECO.
#
# La salida se guarda tambien en H0/resultados/h0-<fecha>-<modo>.txt (sin la clave).
# =============================================================================
set -u
DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
IP_PUBLICA="130.61.37.251"
MODO="${1:-lecturas}"
mkdir -p "$DIR/resultados"
SALIDA="$DIR/resultados/h0-$(date +%Y%m%d-%H%M)-$MODO.txt"

[ -r "$SERVIDOR/conectar.sh" ] || { echo "No encuentro $SERVIDOR/conectar.sh (cambia SERVIDOR_ORACLE)."; exit 1; }

confirmar() { printf '%s [escribe SI para seguir] ' "$1"; read -r resp; [ "$resp" = "SI" ] || { echo "Cancelado."; exit 1; }; }
pedir_clave() {
  printf 'Clave de la API de n8n (no se ve al escribir): '; read -rs KEY; echo
  [ -n "$KEY" ] || { echo "Sin clave."; exit 1; }
}
remoto() {   # remoto <args para remoto_h0.sh...>
  { printf 'K=%q\n' "$KEY"; cat "$DIR/remoto_h0.sh"; } | bash "$SERVIDOR/conectar.sh" "bash -s -- $*"
}

{
echo "H0 · modo $MODO · $(date '+%Y-%m-%d %H:%M %z')"
case "$MODO" in
  lecturas)
    pedir_clave
    remoto lecturas
    echo; echo "===== H0-h: ¿responde el 5678 desde fuera? ====="
    c=$(curl -s -o /dev/null -m 6 -w '%{http_code}' "http://$IP_PUBLICA:5678/healthz" 2>/dev/null)
    if [ "$c" = "200" ]; then echo "RESPONDE ($c): el 5678 sigue ABIERTO a internet (Q-A7: no por ahora). Se vuelve a preguntar antes de publicar el puente (§ A23.2)."
    else echo "No responde (codigo '$c'): cerrado o filtrado. Correcto."; fi
    ;;
  ambitos)
    confirmar "Esto CREA un flujo vacio 'CM · PRUEBA-AMBITOS' en n8n y lo BORRA al momento."
    pedir_clave
    remoto ambitos
    ;;
  pruebas)
    echo "Necesito los ids de los flujos de prueba importados (salen en la URL de cada uno en n8n)."
    printf 'Id de CM · PRUEBA: '; read -r PADRE
    printf 'Id de CM · PRUEBA-SUB: '; read -r SUB
    printf 'Id de CM · PRUEBA-ERR: '; read -r ERR
    printf 'Id de CM · PRUEBA-FORM: '; read -r FORM
    printf 'URL de produccion del formulario de prueba (https://juvufu.duckdns.org/form/...): '; read -r URLFORM
    URLFORM_LOCAL="http://127.0.0.1:5678${URLFORM#https://juvufu.duckdns.org}"
    confirmar "Esto publica, ejecuta y despublica SOLO los flujos CM · PRUEBA*. Ningun flujo de produccion."
    pedir_clave
    remoto pruebas "$PADRE" "$SUB" "$ERR" "$FORM" "$URLFORM_LOCAL"
    ;;
  eco)
    printf 'Id de CM · PRUEBA-ECO (ya publicado): '; read -r ECO
    printf 'Hora UTC en que lanzaste la rutina (AAAA-MM-DDTHH:MM:SS, vacio = ahora): '; read -r DESDE
    [ -n "$DESDE" ] || DESDE=$(date -u +%Y-%m-%dT%H:%M:%S)
    pedir_clave
    remoto eco "$ECO" "$DESDE"
    ;;
  *) echo "Modo desconocido: $MODO (lecturas | ambitos | pruebas | eco)"; exit 1 ;;
esac
} 2>&1 | tee "$SALIDA"
echo; echo "Guardado en $SALIDA"
