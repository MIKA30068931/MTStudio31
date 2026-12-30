# À lancer dans l'éditeur, après morsures_anim.py : importe le bruit de la morsure, crée BP_Morsure (composants et
# variables) et la variable BP_Jeu.Mordu. Relançable.
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
D, F = '/Game/Glencairn/Jeu', '/Game/Glencairn/Morsures'
outils = unreal.AssetToolsHelpers.get_asset_tools()

t = unreal.AssetImportTask()
for k, v in (('filename', 'C:/UnrealProjects/source_jeu/morsure.wav'), ('destination_path', F),
             ('automated', True), ('replace_existing', True), ('save', True)):
    t.set_editor_property(k, v)
outils.import_asset_tasks([t])

T, ref = BEL.get_basic_type_by_name, BEL.get_object_reference_type
struct = lambda c: BEL.get_struct_type(c.static_struct())

def ajouter(bp, variables):
    deja = [str(n) for n in BEL.list_member_variable_names(bp)]
    return [n for n, type_ in variables.items() if n not in deja and not BEL.add_member_variable(bp, n, type_)]

jeu = unreal.load_asset(f'{D}/BP_Jeu')
rates = ajouter(jeu, {'Mordu': ref(unreal.Actor)})
BEL.compile_blueprint(jeu)
unreal.get_default_object(jeu.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(jeu, False)

sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
bfl = unreal.SubobjectDataBlueprintFunctionLibrary

def composants(bp):
    res = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = bfl.get_data(h)
        res[str(bfl.get_variable_name(d))] = (h, bfl.get_object(d))
    return res

chemin = f'{D}/BP_Morsure'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Morsure', D, unreal.Blueprint, f)

def composant(nom, classe, **props):
    deja = composants(bp)
    if nom not in deja:
        h, raison = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=deja['DefaultSceneRoot'][0], new_class=classe, blueprint_context=bp))
        assert bfl.get_object(bfl.get_data(h)) is not None, str(raison)
        sds.rename_subobject(h, unreal.Text(nom))
    o = composants(bp)[nom][1]
    for k, v in props.items():
        o.set_editor_property(k, v)
    return o

for nom in ('Comte', 'Victime'):
    composant(nom, unreal.SkeletalMeshComponent).set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
composant('Vue', unreal.CameraComponent, field_of_view=50.9, constrain_aspect_ratio=True, aspect_ratio=16 / 9)
for nom in ('Cle', 'Contre', 'Douce'):
    composant(nom, unreal.PointLightComponent, intensity_units=unreal.LightUnits.CANDELAS, intensity=0.0, attenuation_radius=480.0,
              source_radius=12.0, cast_shadows=False)

V, R, C = struct(unreal.Vector), struct(unreal.Rotator), struct(unreal.LinearColor)
reglages = {'Titre': T('string'), 'Victimes': BEL.get_array_type(ref(unreal.Actor)), 'AvecGardes': T('bool'),
            'MeshComte': ref(unreal.SkeletalMesh), 'MeshVictime': ref(unreal.SkeletalMesh),
            'AnimComte': ref(unreal.AnimationAsset), 'AnimVictime': ref(unreal.AnimationAsset), 'Bruit': ref(unreal.SoundBase),
            'CamDebut': V, 'CamFin': V, 'CamRot': R, 'LieuCle': V, 'LieuContre': V, 'LieuDouce': V,
            'CoulCle': C, 'CoulContre': C, 'CoulDouce': C, 'ForceCle': T('real'), 'ForceContre': T('real'), 'ForceDouce': T('real')}
rates += ajouter(bp, dict(reglages, Joueur=ref(unreal.Character), PC=ref(unreal.PlayerController), Maitre=ref(jeu.generated_class()),
                          Joue=T('bool'), Pique=T('bool'), DeGarde=T('bool'), T=T('real'), Lacet=T('real'), Attente=T('real'),
                          Proie=ref(unreal.Actor), Rien=ref(unreal.Actor),
                          Tous=BEL.get_array_type(ref(unreal.Actor)), Caches=BEL.get_array_type(ref(unreal.Actor))))
for nom in reglages:
    BEL.set_blueprint_variable_instance_editable(bp, nom, True)
BEL.compile_blueprint(bp)
unreal.get_default_object(bp.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(bp, False)
{'rates': rates, 'composants': sorted(composants(bp))}
