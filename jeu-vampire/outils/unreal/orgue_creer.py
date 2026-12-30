# À lancer dans l'éditeur : crée BP_Orgue et la variable d'aide des cartons. Relançable.
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
D = '/Game/Glencairn/Jeu'
T, tab, ref = BEL.get_basic_type_by_name, BEL.get_array_type, BEL.get_object_reference_type
ent, ree, boo, txt = T('int'), T('real'), T('bool'), T('string')
vec, rot = BEL.get_struct_type(unreal.Vector.static_struct()), BEL.get_struct_type(unreal.Rotator.static_struct())
jeu, ciel = unreal.load_asset(f'{D}/BP_Jeu'), unreal.load_asset(f'{D}/BP_Ciel')

def ajouter(bp, variables):
    deja = [str(n) for n in BEL.list_member_variable_names(bp)]
    return [n for n, t in variables.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]

rates = ajouter(jeu, {'CarteAide': txt})
BEL.compile_blueprint(jeu)
unreal.get_default_object(jeu.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(jeu, False)
pres = unreal.load_asset(f'{D}/BP_Presentations')
rates += ajouter(pres, {'EnCours': boo})
BEL.compile_blueprint(pres)
unreal.get_default_object(pres.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(pres, False)

chemin = f'{D}/BP_Orgue'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset('BP_Orgue', D, unreal.Blueprint, f)
DONNEES = {'Camera': ref(unreal.CameraActor), 'Morceau': ref(unreal.SoundBase), 'Geste': ref(unreal.AnimationAsset), 'Siege': vec,
           'Places': tab(vec), 'PlacesFin': tab(vec), 'Vises': tab(vec), 'Instants': tab(ree), 'Duree': ree}
rates += ajouter(bp, DONNEES)
rates += ajouter(bp, {'Joueur': ref(unreal.Character), 'PC': ref(unreal.PlayerController), 'Maitre': ref(jeu.generated_class()), 'Ciel': ref(ciel.generated_class()),
                      'Son': ref(unreal.AudioComponent), 'Joue': boo, 'Proche': boo, 'Plan': ent, 'T': ree, 'AvantPos': vec, 'AvantRot': rot, 'AvantCtrl': rot, 'AvantSang': ree})
for n in DONNEES:
    BEL.set_blueprint_variable_instance_editable(bp, n, True)
BEL.compile_blueprint(bp)
unreal.get_default_object(bp.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(bp, False)
{'rates': rates}
