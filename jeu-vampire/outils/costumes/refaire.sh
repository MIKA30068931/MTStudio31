#!/bin/sh
# Rhabille les cinq personnages : corps nus exportés par ara3d, costumes taillés dessus, têtes détaillées greffées.
set -e
cd "$(dirname "$0")/../.."
nus=$(mktemp -d)
mkdir "$nus/haut"
python3 - "$nus" <<'PY'
import json, sys
for n in ('comte', 'corvin', 'chasseur', 'dame', 'noble'):
    d = json.load(open(f'personnages/{n}.json'))
    p = d['params']
    for k in ('outfit', 'top', 'jacket', 'bottom', 'shoes', 'hat'):
        if k in p:
            p[k] = 'none'
    p['accessories'] = [a for a in p.get('accessories', []) if 'pearl' in a or 'earring' in a]
    p['garmentStyles'] = {}
    p['name'] = n + '_nu'
    json.dump(d, open(f'{sys.argv[1]}/{n}_nu.json', 'w'))
    p['detail'] = 'high'  # pour la tête et les mains
    json.dump(d, open(f'{sys.argv[1]}/haut/{n}_nu.json', 'w'))
PY
ara3d="$PWD/node_modules/.bin/ara3d"
for n in comte corvin chasseur dame noble; do
  (cd "$nus" && ARA3D_TELEMETRY=0 "$ara3d" export --params ${n}_nu.json --animations idle --out . >/dev/null)
  (cd "$nus/haut" && ARA3D_TELEMETRY=0 "$ara3d" export --params ${n}_nu.json --detail high --animations idle --out . >/dev/null)
done
mkdir -p unreal/export/costumes
PYTHONDONTWRITEBYTECODE=1 python3 outils/costumes/costumes.py "$nus" "$nus/haut" unreal/export/persos unreal/export/costumes
rm -r "$nus"  # les visages (outils/costumes/tetes) se refont à part : voir tete.py
