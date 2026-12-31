# À lancer dans l'éditeur, après bp_ecrire.py : pose la troupe des figurants des défis, leur caméra et BP_Defis,
# et lui indique le décor du jeu libre à effacer pendant une épreuve. Relançable.
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not les.is_in_play_in_editor(), 'une partie est en cours'
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert monde.get_name() == 'Niveau_Chateau', monde.get_name()
D, F, P = '/Game/Glencairn/Jeu', '/Game/Glencairn/Defis', '/Game/Glencairn/Persos'
tous = {a.get_actor_label(): a for a in acteurs.get_all_level_actors()}

# la troupe : (maille, matière teinte, taille). L'ordre est celui qu'attend BP_Defis.py.
def T(nom, matiere):
    return unreal.load_asset(f'{F}/T_{nom}_{matiere}')
TROUPE = ([('noble', T(n, 'Habit'), 1.0) for n in ('duc', 'alchimiste', 'inquisiteur', 'noir', 'lie', 'prune', 'ocre', 'canard')]
          + [('dame', T(n, 'Robe'), 0.96) for n in ('rouge', 'bleue', 'verte', 'or', 'violette', 'noire')]
          + [('chasseur', T('capitaine', 'Cuir_de_gilet'), 1.1)]
          + [('chasseur', T('soldat', 'Cuir_de_gilet'), 1.0)] * 6
          + [('chasseur', T('milice', 'Cuir_de_gilet'), 1.0)] * 4
          + [('chasseur', T('pillard', 'Cuir_de_gilet'), 1.0)] * 2
          + [('corvin', None, 1.12)])
assert len(TROUPE) == 28

def anim(perso, sorte):
    base = f'{P}/{perso}/{perso}/SkeletalMeshes/{perso}{sorte}'
    if perso == 'chasseur' and sorte in ('Run', 'Punch'):
        base = f'/Game/Glencairn/Faune/chasseur{sorte}'
    a = unreal.load_asset(base)
    assert a, base
    return a
listes = {k: [] for k in ('Figs', 'AIdle', 'AWalk', 'ARun', 'APunch', 'ADeath', 'AMordV', 'AMordC')}
for i, (perso, mat, taille) in enumerate(TROUPE):
    nom = f'Figurant_{i:02d}'
    a = tous.get(nom)
    maille = unreal.load_asset(f'{P}/{perso}/{perso}/SkeletalMeshes/{perso}')
    if not a:
        a = acteurs.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(-200 + i * 20, 0, -3000))
        a.set_actor_label(nom)
    a.set_folder_path('Jeu/Defis')
    c = a.skeletal_mesh_component
    c.set_skinned_asset_and_update(maille)
    if mat:
        base = mat.get_editor_property('parent').get_name()
        place = [k for k, m in enumerate(maille.get_editor_property('materials')) if m.get_editor_property('material_interface').get_name() == base]
        assert place, (perso, base)
        c.set_material(place[0], mat)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    a.set_actor_enable_collision(False)
    a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.set_actor_scale3d(unreal.Vector(taille, taille, taille))
    a.set_actor_hidden_in_game(True)
    listes['Figs'].append(a)
    for cle, sorte in (('AIdle', 'Idle'), ('AWalk', 'Walk'), ('ARun', 'Run'), ('APunch', 'Punch'), ('ADeath', 'Death__fall_backward_')):
        listes[cle].append(anim(perso, sorte))
    listes['AMordV'].append(unreal.load_asset(f'/Game/Glencairn/Morsures/{perso}_{perso}'))
    listes['AMordC'].append(unreal.load_asset(f'/Game/Glencairn/Morsures/{perso}_comte'))

camera = tous.get('Camera_defi')
if not camera:
    camera = acteurs.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 900))
    camera.set_actor_label('Camera_defi')
camera.set_folder_path('Jeu/Defis')
camera.camera_component.set_editor_property('constrain_aspect_ratio', False)

# le décor du jeu libre : les personnages posés, les chasseurs de la forêt, les gardes des sceaux et leurs cônes
decors = []
for etiquette, a in sorted(tous.items()):
    if etiquette.startswith('Figurant_'):
        continue
    if isinstance(a, unreal.SkeletalMeshActor) or etiquette.startswith(('Cone_', 'Garde_', 'Rat_')):
        decors.append(a)

classe = unreal.load_asset(f'{D}/BP_Defis').generated_class()
moteur = tous.get('Livre_des_Defis')
if not moteur:
    moteur = acteurs.spawn_actor_from_class(classe, unreal.Vector(0, 0, 0))
    moteur.set_actor_label('Livre_des_Defis')
moteur.set_folder_path('Jeu')
for k, v in listes.items():
    moteur.set_editor_property(k, v)
moteur.set_editor_property('CamDefi', camera)
moteur.set_editor_property('Decors', decors)
les.save_current_level()
{'troupe': len(listes['Figs']), 'decor': [a.get_actor_label() for a in decors]}
