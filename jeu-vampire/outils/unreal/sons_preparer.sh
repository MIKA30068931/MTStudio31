#!/usr/bin/env bash
# À lancer sur le PC, depuis un dossier contenant les .mp3 de assets/sons : en fait des .wav pour Unreal.
# Les boucles (musiques, vent, grillons, feu) sont raccordées : la fin se fond dans le début, comme dans src/sons.js.
set -e
dest=C:/UnrealProjects/source_jeu/sons
mkdir -p "$dest"
for f in *.mp3; do ffmpeg -v error -y -i "$f" -ar 44100 "$dest/${f%.mp3}.wav"; done

# musiques : la réverbération qui dépasse la boucle est reportée au début
queue() { ffmpeg -v error -y -i "$1.mp3" -filter_complex "[0]atrim=0:$2,asetpts=PTS-STARTPTS[a];[0]atrim=start=$2,asetpts=PTS-STARTPTS[b];[a][b]amix=inputs=2:duration=first:normalize=0" -ar 44100 "$dest/$1.wav"; }
queue nuit 80
queue traque 26.6667

# ambiances : fondu enchaîné entre la fin et le début
fondu() { # nom fondu longueur_de_boucle
  ffmpeg -v error -y -i "$1.mp3" -filter_complex "[0]atrim=0:$3,asetpts=PTS-STARTPTS,afade=t=in:d=$2[a];[0]atrim=start=$3:duration=$2,asetpts=PTS-STARTPTS,afade=t=out:d=$2[b];[a][b]amix=inputs=2:duration=first:normalize=0" -ar 44100 "$dest/$1.wav"; }
fondu vent 2.5 12.4
fondu grillons 2 9.9
fondu feu 1 13.9
ls "$dest" | wc -l
