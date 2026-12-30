# À lancer dans l'éditeur : crée les animations des morsures et de l'envol à partir de source_jeu/morsures.json.
# Les poses y sont dans le repère des .glb (Y en haut, mètres) ; Unreal a Z en haut : (x, y, z) devient (x, z, y)
# et un quaternion (x, y, z, w) devient (-x, -z, -y, w). La pose de référence d'Unreal est celle du .glb.
import json

assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
data = json.load(open('C:/UnrealProjects/source_jeu/morsures.json', encoding='utf-8'))
P, lib = unreal.AnimPoseExtensions, unreal.EditorAssetLibrary

def chemin_maille(nom):
    if nom == 'comte':
        return '/Game/Glencairn/Comte/comte/SkeletalMeshes/comte'
    return f'/Game/Glencairn/Persos/{nom}/{nom}/SkeletalMeshes/{nom}'

def ecrire(nom_anim, dossier, acteur, os_):
    sk = unreal.load_asset(chemin_maille(acteur))
    idle = unreal.load_asset(chemin_maille(acteur) + 'Idle')
    pose = P.get_anim_pose_at_time(idle, 0.0, unreal.AnimPoseEvaluationOptions())
    noms = [str(n) for n in P.get_bone_names(pose)]
    repos = data['repos'][acteur]
    images = max(len(x[k]) for x in os_.values() for k in ('q', 'p'))
    pistes, ecart = {}, 0.0
    for n in noms:
        ref = P.get_ref_bone_pose(pose, n, unreal.AnimPoseSpaces.LOCAL)
        rq, rp = ref.rotation, ref.translation
        s = ref.scale3d if n != noms[0] else unreal.Vector(1, 1, 1)
        if n not in os_:
            pistes[n] = ([unreal.Vector(rp.x, rp.y, rp.z)] * images, [unreal.Quat(rq.x, rq.y, rq.z, rq.w)] * images, s)
            continue
        q0 = repos[n][0]
        # la pose de référence doit être celle du glb, converti
        ecart = max(ecart, 1.0 - abs(-q0[0] * rq.x - q0[2] * rq.y - q0[1] * rq.z + q0[3] * rq.w))
        qs = [unreal.Quat(-q[0], -q[2], -q[1], q[3]) for q in os_[n]['q']]
        if n == noms[0]:  # la racine porte le déplacement, en vraie grandeur comme les animations du jeu (la pose de
            # référence, elle, est dans le repère compressé du maillage)
            ps = [unreal.Vector(100 * p[0], 100 * p[2], 100 * p[1]) for p in os_[n]['p']]
        else:
            ps = [unreal.Vector(rp.x, rp.y, rp.z)]
        pistes[n] = (ps * images if len(ps) == 1 else ps, qs * images if len(qs) == 1 else qs, s)
    chemin = f'{dossier}/{nom_anim}'
    if lib.does_asset_exist(chemin):
        anim = unreal.load_asset(chemin)
    else:
        f = unreal.AnimSequenceFactory()
        f.set_editor_property('target_skeleton', sk.get_editor_property('skeleton'))
        anim = unreal.AssetToolsHelpers.get_asset_tools().create_asset(nom_anim, dossier, unreal.AnimSequence, f)
    c = anim.controller
    c.open_bracket(unreal.Text(nom_anim), False)
    c.remove_all_bone_tracks(False)
    c.set_frame_rate(unreal.FrameRate(data['ips'], 1), False)
    c.set_number_of_frames(unreal.FrameNumber(images - 1), False)
    rates = []
    for n in noms:
        ps, qs, s = pistes[n]
        if not c.add_bone_curve(n, False) or not c.set_bone_track_keys(n, ps, qs, [unreal.Vector(s.x, s.y, s.z)] * images, False):
            rates.append(n)
    c.close_bracket(False)
    lib.save_loaded_asset(anim, False)
    return {'images': images, 'rates': rates, 'ecart_reference': round(ecart, 5)}

res = {'Comte_envol': ecrire('Comte_envol', '/Game/Glencairn/Comte', 'comte', data['envol']['comte'])}
for scene, d in data['scenes'].items():
    for acteur, os_ in d['acteurs'].items():
        res[f'{scene}_{acteur}'] = ecrire(f'{scene}_{acteur}', '/Game/Glencairn/Morsures', acteur, os_)
    await asyncio.sleep(0)
res
