#!/usr/bin/env bash
# =============================================================================
# desplegar.sh -- sube el commit actual de esta rama al servidor y lo instala.
# Lo lanza Claude (CLAUDE.md, 10/12/2026), o Nieto desde Git Bash, en la carpeta de la rama:
#   bash despliegue/desplegar.sh [lectura|interruptores|completo]
# Hace, en este orden: comprueba que el commit está en GitHub (regla 3), lo empaqueta con git archive,
# lo sube, y en el servidor: copia -> codigo (con los tests) -> modo -> servicios -> comprobar.
# Si algo falla, para. Volver atrás: DESPLIEGUE.md, «Vuelta atrás».
# =============================================================================
set -eu
MODO="${1:-}"
case "$MODO" in ""|lectura|interruptores|completo) ;; *) echo "Modo no válido: $MODO"; exit 1;; esac
SERVIDOR="${SERVIDOR_ORACLE:-/c/Users/aleja/Claude/Projects/SERVIDOR ORACLE}"
cd "$(git rev-parse --show-toplevel)"
SHA=$(git rev-parse --short HEAD)
[ -z "$(git status --porcelain app config despliegue)" ] || { echo "Hay cambios sin commit en app/, config/ o despliegue/. Para."; exit 1; }
git fetch -q origin
git branch -r --contains "$SHA" | grep -q . || { echo "El commit $SHA no está en GitHub (regla 3): haz el push antes."; exit 1; }
T="${TMPDIR:-${TMP:-/tmp}}/centro-$SHA.tgz"
git archive --format=tar.gz -o "$T" HEAD app config despliegue
echo "== Subiendo $SHA"
cat "$T" | bash "$SERVIDOR/conectar.sh" "mkdir -p ~/centro-despliegue/$SHA && cat > ~/centro-despliegue/centro-$SHA.tgz && tar -xzf ~/centro-despliegue/centro-$SHA.tgz -C ~/centro-despliegue/$SHA despliegue"
PASO_MODO=""; [ -n "$MODO" ] && PASO_MODO="&& sudo bash \$I modo $MODO"
echo "== Instalando $SHA ${MODO:+(modo $MODO)}"
bash "$SERVIDOR/conectar.sh" "I=~/centro-despliegue/$SHA/despliegue/servidor/instalar.sh; sudo bash \$I copia && sudo bash \$I codigo ~/centro-despliegue/centro-$SHA.tgz $SHA $PASO_MODO && sudo bash \$I servicios && sudo bash \$I comprobar"
echo "== Hecho: $SHA en https://central-juvufu.duckdns.org"
