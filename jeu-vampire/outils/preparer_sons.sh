#!/bin/sh
# Bruitages du jeu, tirés du paquet npm game-sound-effects (CC0) : mono, silence coupé, niveau égalisé.
# Usage : outils/preparer_sons.sh <paquet>/public/sounds assets/sons
set -e
sfx() { # nom source débit durée_max
  ffmpeg -y -v error -i "$SRC/$2.mp3" -t "${4:-6}" -af "silenceremove=start_periods=1:start_threshold=-50dB,$5,volume=0dB" -ac 1 -ar 32000 -f f32le /tmp/s$$.raw
  pic=$(ffmpeg -v info -f f32le -ar 32000 -ac 1 -i /tmp/s$$.raw -af volumedetect -f null - 2>&1 | sed -n 's/.*max_volume: \(-\{0,1\}[0-9.]*\) dB/\1/p')
  ffmpeg -y -v error -f f32le -ar 32000 -ac 1 -i /tmp/s$$.raw -af "volume=$(awk "BEGIN{print -2-($pic)}")dB" -b:a "${3:-48}k" -map_metadata -1 "$DST/$1.mp3"
  rm -f /tmp/s$$.raw
}
SRC=$1; DST=$2; N=anull
sfx vent opengameart/wind-4 48 15 $N;       sfx grillons opengameart/crickets-1 48 12 $N
sfx feu opengameart/campfire-1 48 15 highpass=f=60
sfx loup0 freesound/wolf_howl-1 40 5 $N;    sfx loup1 freesound/wolf_howl-2 40 5 $N
sfx grogne0 opengameart/roar-4 40 1 $N;     sfx grogne1 opengameart/roar-5 40 1 $N
sfx aboie0 opengameart/dog-1 40 1 $N;       sfx aboie1 opengameart/dog-3 40 1 $N
sfx chouette0 freesound/owl-1 40 5 $N;      sfx chouette1 freesound/owl-3 40 5 $N
sfx corbeau opengameart/crow-1 40 1 $N;     sfx tonnerre opengameart/thunder-1 40 4 $N
sfx coeur opengameart/heartbeat-1 40 1 $N;  sfx ailes opengameart/wing_flap-1 40 2 $N
sfx envol opengameart/wing_flap-2 40 1 $N;  sfx morsure0 opengameart/squish-1 48 1 $N
sfx morsure1 opengameart/squish-4 48 1 $N;  sfx boire opengameart/drink-4 48 1 $N
sfx brule opengameart/hiss-1 48 1 $N;       sfx siffle opengameart/whoosh-2 48 1 $N
sfx bois impact-sounds/impactWood_medium_000 48 1 $N
sfx coup0 impact-sounds/impactPunch_heavy_000 48 1 $N; sfx coup1 impact-sounds/impactPunch_heavy_002 48 1 $N
sfx cloche impact-sounds/impactBell_heavy_001 48 2 $N; sfx lame rpg-audio/drawKnife1 48 1 $N
sfx souffle0 freesound/gasp-1 48 1 $N;      sfx souffle1 freesound/gasp-2 48 1 $N
sfx branche opengameart/twig_snap-1 48 1 $N; sfx grille freesound/gate-2 40 3 $N
for i in 0 1 2 3; do sfx pierre$i impact-sounds/footstep_concrete_00$i 48 1 $N; sfx herbe$i impact-sounds/footstep_grass_00$i 48 0.35 $N; done
