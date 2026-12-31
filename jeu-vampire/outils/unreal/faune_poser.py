# À lancer dans l'éditeur, après bp_ecrire.py : pose l'acteur de la forêt vivante, lui confie les animaux et les
# chasseurs du niveau (un quatrième est ajouté), et enregistre. Relançable.
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not les.is_in_play_in_editor(), 'une partie est en cours'
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert monde.get_name() == 'Niveau_Chateau', monde.get_name()
EXPOSANT = 4.4  # la couleur est enregistrée en racine carrée, puis recodée en sRVB à l'import
tous = {a.get_actor_label(): a for a in acteurs.get_all_level_actors()}
if 'Chasseur_4' not in tous:
    a = acteurs.duplicate_actor(tous['Chasseur_1'])
    a.set_actor_label('Chasseur_4')
    tous['Chasseur_4'] = a
chasseurs = [tous[f'Chasseur_{i}'] for i in range(1, 5)]

# l'ordre compte : les loups sont les numéros 14 à 18, en deux meutes (trois et deux)
ESPECES = (  # nom, sang rendu, fuite (cm/s), marche, foulée de l'animation de galop, combien, « Un … »
    ('cerf', 45, 450, 130, 650, 4, 'Un cerf'), ('biche', 35, 460, 120, 650, 6, 'Une biche'),
    ('renard', 20, 420, 110, 500, 4, 'Un renard'), ('loup', 30, 430, 140, 600, 5, 'Un loup'))
val = {k: [] for k in ('Betes', 'Meute', 'Sang', 'Fuite', 'Pas', 'Foulee', 'Phrase', 'AIdle', 'AWalk', 'AGallop', 'AEat', 'ADeath')}
n = 0
for nom, sang, fuite, pas, foulee, nb, dit in ESPECES:
    base = f'/Game/Glencairn/Animaux/{nom}/{nom}/SkeletalMeshes/{nom}'
    anims = {k: unreal.load_asset(base + k) for k in ('Idle', 'Walk', 'Gallop', 'Eating', 'Death')}
    assert all(anims.values()), (nom, anims)
    for i in range(nb):
        a = tous[f'{nom}_{n}']
        val['Betes'].append(a)
        val['Meute'].append(-1 if nom != 'loup' else (0 if i < 3 else 1))
        val['Sang'].append(float(sang)); val['Fuite'].append(float(fuite)); val['Pas'].append(float(pas)); val['Foulee'].append(float(foulee))
        val['Phrase'].append(f'{dit} : le sang chaud vous rend vos forces (+{sang}).')
        for k, f in (('AIdle', 'Idle'), ('AWalk', 'Walk'), ('AGallop', 'Gallop'), ('AEat', 'Eating'), ('ADeath', 'Death')):
            val[k].append(anims[f])
        n += 1
# Les animations importées sont en vraie grandeur alors que la maille au repos est dans les unités compressées du
# fichier : à l'échelle qui convient à la pose de repos, une bête animée mesure 3 cm et disparaît sous le sol.
# On multiplie donc la taille de l'acteur par le rapport entre les deux (une seule fois).
P = unreal.AnimPoseExtensions
tailles = {}
for a, repos in zip(val['Betes'], val['AIdle']):
    k = a.get_actor_scale3d().x
    if k < 0.05:
        pose = P.get_anim_pose_at_time(repos, 0.0, unreal.AnimPoseEvaluationOptions())
        os_ = P.get_bone_names(pose)[1]
        rapport = (P.get_ref_bone_pose(pose, os_, unreal.AnimPoseSpaces.WORLD).scale3d.x
                   / P.get_bone_pose(pose, os_, unreal.AnimPoseSpaces.WORLD).scale3d.x)
        assert 10 < rapport < 200, (a.get_actor_label(), rapport)
        k *= rapport
        a.set_actor_scale3d(unreal.Vector(k, k, k))
    tailles[a.get_actor_label()] = round(k, 3)
# Le pelage de la première version est peint dans les sommets (en racine carrée) : la matière importée ne le montre
# pas. On habille chaque bête d'une matière qui le relit.
lib, ME = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
F = '/Game/Glencairn/Faune'
fabrique = unreal.AssetToolsHelpers.get_asset_tools()
def actif(nom, classe, usine):
    return unreal.load_asset(f'{F}/{nom}') if lib.does_asset_exist(f'{F}/{nom}') else fabrique.create_asset(nom, F, classe, usine)
pelage = actif('M_Pelage', unreal.Material, unreal.MaterialFactoryNew())
ME.delete_all_material_expressions(pelage)
pelage.set_editor_property('used_with_skeletal_mesh', True)
def noeud(classe, x, y, **props):
    e = ME.create_material_expression(pelage, getattr(unreal, 'MaterialExpression' + classe), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e
couleur, puissance = noeud('VertexColor', -600, 0), noeud('Power', -300, 0)
assert ME.connect_material_expressions(couleur, '', puissance, 'Base')
assert ME.connect_material_expressions(noeud('ScalarParameter', -600, 250, parameter_name='Exposant', default_value=EXPOSANT), '', puissance, 'Exp')
ME.connect_material_property(puissance, '', unreal.MaterialProperty.MP_BASE_COLOR)
ME.connect_material_property(noeud('ScalarParameter', -300, 250, parameter_name='Rugosite', default_value=0.92), '', unreal.MaterialProperty.MP_ROUGHNESS)
ME.recompile_material(pelage)
lib.save_loaded_asset(pelage, False)
oeil = actif('MI_Oeil', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
ME.set_material_instance_parent(oeil, pelage)
ME.set_material_instance_scalar_parameter_value(oeil, 'Rugosite', 0.08)
lib.save_loaded_asset(oeil, False)
for a in val['Betes']:
    c = a.skeletal_mesh_component
    noms = [str(n) for n in c.get_material_slot_names()]
    for i, n in enumerate(noms):
        c.set_material(i, oeil if n == 'oeil' else pelage)
# ils bougent sans arrêter personne
for a in val['Betes'] + chasseurs:
    a.get_components_by_class(unreal.SkeletalMeshComponent)[0].set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

classe = unreal.load_asset('/Game/Glencairn/Jeu/BP_Faune').generated_class()
deja = [a for a in acteurs.get_all_level_actors() if a.get_class() == classe]
moi = deja[0] if deja else acteurs.spawn_actor_from_class(classe, unreal.Vector(0, 0, 0))
moi.set_actor_label('Faune_de_la_Foret')
for k, v in val.items():
    moi.set_editor_property(k, v)
moi.set_editor_property('Chasseurs', chasseurs)
# en forêt, c'est désormais la forêt elle-même qui décide quand un chasseur peut être mordu
tous['Morsure_Chasseur'].set_editor_property('Victimes', [])
les.save_current_level()
{'betes': len(val['Betes']), 'chasseurs': len(chasseurs), 'deja': len(deja), 'tailles': tailles}
