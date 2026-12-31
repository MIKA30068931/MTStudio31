# À lancer dans l'éditeur, après bp_ecrire.py : pose les quatre mises en scène de morsure et règle chacune
# d'après source_jeu/morsures.json (caméra) et les lumières de l'image. Relançable.
import json, math
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not les.is_in_play_in_editor(), 'une partie est en cours'
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert monde.get_name() == 'Niveau_Chateau', monde.get_name()
data = json.load(open('C:/UnrealProjects/source_jeu/morsures.json', encoding='utf-8'))
classe = unreal.load_asset('/Game/Glencairn/Jeu/BP_Morsure').generated_class()
tous = {a.get_actor_label(): a for a in acteurs.get_all_level_actors()}
maille = lambda n: unreal.load_asset('/Game/Glencairn/Comte/comte/SkeletalMeshes/comte' if n == 'comte' else f'/Game/Glencairn/Persos/{n}/{n}/SkeletalMeshes/{n}')
bruit = next(o for o in (unreal.load_asset(str(a).split('.')[0]) for a in unreal.EditorAssetLibrary.list_assets('/Game/Glencairn/Morsures'))
             if isinstance(o, unreal.SoundWave))
u = lambda p: unreal.Vector(p[0] * 100, p[2] * 100, p[1] * 100)  # repère des .glb vers celui d'Unreal

# clé, contre-jour, lumière douce : lieu (droite de l'image +X, vers la caméra +Y, haut +Z), couleur, candelas
LUMIERES = {
    'corvin': (((120, 60, 220), (0.65, 0.76, 1.0), 6.0), ((60, -130, 215), (0.45, 0.62, 1.0), 12.0), ((-130, 150, 170), (1.0, 0.82, 0.68), 2.0)),
    'chasseur': (((-150, 50, 140), (1.0, 0.45, 0.14), 8.0), ((90, -110, 225), (1.0, 0.6, 0.3), 7.0), ((40, 170, 190), (0.6, 0.72, 1.0), 1.5)),
    'dame': (((-120, 90, 200), (1.0, 0.6, 0.32), 6.0), ((115, -120, 200), (1.0, 0.22, 0.15), 10.0), ((90, 160, 150), (0.95, 0.78, 0.68), 1.5)),
    'noble': (((-60, 100, 250), (1.0, 0.68, 0.38), 7.0), ((140, -100, 200), (0.55, 0.68, 1.0), 8.0), ((-140, 140, 150), (1.0, 0.76, 0.55), 1.5)),
}
VICTIMES = {'corvin': ['Maitre_Corvin'], 'chasseur': ['Chasseur_1', 'Chasseur_2', 'Chasseur_3'],
            'dame': ['Dame_1', 'Dame_2', 'Dame_3'], 'noble': ['Noble_1', 'Noble_2', 'Noble_3']}
res = {}
for nom, scene in data['scenes'].items():
    etiquette = f'Morsure_{nom.capitalize()}'
    a = tous.get(etiquette)
    if not a:
        a = acteurs.spawn_actor_from_class(classe, tous[VICTIMES[nom][0]].get_actor_location())
        a.set_actor_label(etiquette)
    cam = scene['camera']
    debut, fin, vise = u(cam['debut']), u(cam['fin']), u(cam['vise'])
    loin = math.hypot(vise.x - debut.x, vise.y - debut.y)
    rot = unreal.Rotator(roll=0, pitch=math.degrees(math.atan2(vise.z - debut.z, loin)), yaw=math.degrees(math.atan2(vise.y - debut.y, vise.x - debut.x)))
    (l1, c1, f1), (l2, c2, f2), (l3, c3, f3) = LUMIERES[nom]
    for k, v in (('Titre', scene['titre']), ('Victimes', [] if nom == 'chasseur' else [tous[n] for n in VICTIMES[nom]]), ('AvecGardes', nom == 'chasseur'),
                 ('MeshComte', maille('comte')), ('MeshVictime', maille(nom)),
                 ('AnimComte', unreal.load_asset(f'/Game/Glencairn/Morsures/{nom}_comte')),
                 ('AnimVictime', unreal.load_asset(f'/Game/Glencairn/Morsures/{nom}_{nom}')), ('Bruit', bruit),
                 ('CamDebut', debut), ('CamFin', fin), ('CamRot', rot),
                 ('LieuCle', unreal.Vector(*l1)), ('LieuContre', unreal.Vector(*l2)), ('LieuDouce', unreal.Vector(*l3)),
                 ('CoulCle', unreal.LinearColor(*c1, 1.0)), ('CoulContre', unreal.LinearColor(*c2, 1.0)), ('CoulDouce', unreal.LinearColor(*c3, 1.0)),
                 ('ForceCle', f1), ('ForceContre', f2), ('ForceDouce', f3)):
        a.set_editor_property(k, v)
    res[etiquette] = [len(a.get_editor_property('Victimes')), round(rot.pitch, 1), round(rot.yaw, 1)]
les.save_current_level()
res
