#!/bin/sh
# Refait les corps habillés des défis (dame, noble, Maître Corvin) à partir de personnages/*.json
set -e
cd "$(dirname "$0")/.."
mkdir -p brut
un() {
  (cd personnages && ARA3D_TELEMETRY=0 ../node_modules/.bin/ara3d export --params "$1.json" --animations idle,walk,run,punch,death_backward --out ../brut | grep cm)
  node outils/optimiser.mjs "brut/$1.glb" "assets/persos/$1.glb" "$2" 512 "$1" | tail -1
}
for p in ${1:-dame:16000 noble:15000 corvin:20000}; do un "${p%:*}" "${p#*:}"; done
