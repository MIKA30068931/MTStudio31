"""Fiches des personnages originaux de Nitro Quartier.
    python personnages.py <dossier>   écrit un fichier .json par personnage et par niveau de détail,
    puis à construire avec l'outil libre ara3d (corps MakeHuman CC0, animations CMU) :
    npx ara3d export --params <fiche> --animations walk,run,idle,talk_gestures,look_around,drive_sports_car,cheer,clap,wave,dance_groove
puis à fusionner avec fusionner.py"""
import json
import sys
from pathlib import Path


def uni(couleur, **k):
    return {"pattern": "solid", "color": couleur, **k}


BASE = dict(weight=.45, muscle=.55, proportions=.75, attractiveness=.7, rig="game", restPose="A",
            faceShapes=False, speechShapes=False, underwear=True, eyelashes="eyelashes01", outfit="none", teeth="none", tongue=False)
FICHES = {
    "rafa": dict(seed=4101, gender=1, ageYears=34, muscle=.66, weight=.55, height=.58, african=.25, asian=.1, caucasian=.65, eyes="brown",
                 eyebrows="eyebrow006", hair="short04", hairTint="#2a1a12", facialHair="stubble", beardColor="#2a1a12",
                 top="camp_shirt", bottom="suit_trousers", skinTint="#efd3bd", shoes="combat_boots", accessories=["watch"],
                 garmentStyles=dict(camp_shirt=uni("#4a5a50"), suit_trousers=uni("#35383f"))),
    "ines": dict(seed=4202, gender=0, ageYears=28, height=.6, african=.35, asian=.05, caucasian=.6, eyes="green", eyebrows="eyebrow010",
                 hair="ponytail01", hairTint="#1d120d", makeup=.3, lipstick="nude", top="tank_top", jacket="racing_jacket_long",
                 bottom="suit_trousers", skinTint="#e6c3a6", shoes="sneakers",
                 garmentStyles=dict(racing_jacket_long=uni("#33353b"), tank_top=uni("#c9c4ba"), suit_trousers=uni("#26292f"))),
    "tao": dict(seed=4303, gender=1, ageYears=25, muscle=.5, weight=.38, height=.55, african=.05, asian=.9, caucasian=.05, eyes="darkbrown",
                eyebrows="eyebrow004", hair="short02", hairTint="#c9c3b6", top="oversized_tee", bottom="cargo_shorts", skinTint="#efd4bc", shoes="sneakers",
                accessories=["headphones"],
                garmentStyles=dict(oversized_tee=dict(pattern="jersey", color="#a67a2c", color2="#a67a2c"), cargo_shorts=uni("#434a4f"))),
    "jo": dict(seed=4404, gender=0, ageYears=36, muscle=.58, height=.62, african=.92, asian=.03, caucasian=.05, eyes="darkbrown",
               eyebrows="eyebrow009", hair="afro01", makeup=.25, lipstick="berry", earrings="small_hoops", top="camp_shirt",
               bottom="suit_trousers", shoes="sneakers",
               garmentStyles=dict(camp_shirt=uni("#2f625c"), suit_trousers=uni("#3c4a5e"))),
    "passant1": dict(seed=4505, gender=1, ageYears=62, weight=.66, muscle=.4, height=.45, african=.05, asian=.05, caucasian=.9, eyes="blue",
                     eyebrows="eyebrow003", hair="short03", hairTint="#b9b4ac", facialHair="mustache", beardColor="#b0aba2",
                     skinTint="#f0d2bf", top="tropical_short_shirt", bottom="resort_shorts", shoes="sandals", hat="none"),
    "passant2": dict(seed=4606, gender=0, ageYears=45, weight=.58, height=.45, african=.1, asian=.8, caucasian=.1, eyes="brown",
                     eyebrows="eyebrow008", hair="bob01", skinTint="#efd2bb", top="silk_blouse", bottom="suit_trousers", shoes="loafers",
                     garmentStyles=dict(silk_blouse=uni("#d8c8b4"), suit_trousers=uni("#5f5247"))),
    "passant3": dict(seed=4707, gender=1, ageYears=30, height=.7, african=.9, asian=.05, caucasian=.05, eyes="darkbrown",
                     eyebrows="eyebrow005", hair="crop_taper", hairColor="#0f0c0a", top="school_shirt", bottom="suit_trousers", shoes="oxfords",
                     garmentStyles=dict(school_shirt=uni("#dfe6ec"), suit_trousers=uni("#27304a"))),
    "passant4": dict(seed=4808, gender=0, ageYears=23, height=.55, african=.05, asian=.05, caucasian=.9, eyes="bluegreen", eyebrows="eyebrow011",
                     hair="long01", hairTint="#8a5c36", skinTint="#f0d0bc", top="oversized_tee", bottom="cargo_shorts", shoes="sneakers",
                     garmentStyles=dict(oversized_tee=dict(pattern="jersey", color="#9c5a62", color2="#9c5a62"), cargo_shorts=uni("#b7a88c"))),
}
if __name__ == "__main__":
    dossier = Path(sys.argv[1])
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, f in FICHES.items():
        for detail in ("low", "medium"):
            if detail == "medium" and nom.startswith("passant"):
                continue
            n = nom + ("" if detail == "low" else "_pres")
            (dossier / f"{n}.json").write_text(json.dumps(dict(kind="ara-character", version=1, params={**BASE, **f, "name": n, "detail": detail, "rig": "game_lite" if detail == "low" else "game"})))
