# À lancer dans l'éditeur, après bain_anim.py : importe les bruits du bain, crée les matières et le Blueprint BP_Bain
# (composants et variables). Relançable. Ensuite : bp_ecrire.py (écrit le graphe), puis bain_poser.py.
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL, ME = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary, unreal.MaterialEditingLibrary
D, F = '/Game/Glencairn/Jeu', '/Game/Glencairn/Bain'
outils = unreal.AssetToolsHelpers.get_asset_tools()

taches = []
for n in ('entree', 'plonge', 'sortie', 'goutte', 'clapotis'):
    t = unreal.AssetImportTask()
    for k, v in (('filename', f'C:/UnrealProjects/source_jeu/sons_bain/bain_{n}.wav'), ('destination_path', F),
                 ('automated', True), ('replace_existing', True), ('save', True)):
        t.set_editor_property(k, v)
    taches.append(t)
outils.import_asset_tasks(taches)

def actif(nom, classe, usine):
    return unreal.load_asset(f'{F}/{nom}') if lib.does_asset_exist(f'{F}/{nom}') else outils.create_asset(nom, F, classe, usine)

def noeud(m, classe, x, y, **props):
    e = ME.create_material_expression(m, getattr(unreal, 'MaterialExpression' + classe), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e

# le sang des gouttes et des ronds : sombre et brillant
sang = actif('M_Sang', unreal.Material, unreal.MaterialFactoryNew())
ME.delete_all_material_expressions(sang)
sang.set_editor_property('used_with_instanced_static_meshes', True)
ME.connect_material_property(noeud(sang, 'Constant3Vector', -300, 0, constant=unreal.LinearColor(0.16, 0.0, 0.004, 1.0)), '', unreal.MaterialProperty.MP_BASE_COLOR)
ME.connect_material_property(noeud(sang, 'Constant3Vector', -300, 120, constant=unreal.LinearColor(0.02, 0.0, 0.0, 1.0)), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
ME.connect_material_property(noeud(sang, 'Constant', -300, 240, r=0.07), '', unreal.MaterialProperty.MP_ROUGHNESS)
ME.recompile_material(sang)
lib.save_loaded_asset(sang, False)

# la vapeur : des boules aux bords fondus, à peine rouges
vapeur = actif('M_Vapeur', unreal.Material, unreal.MaterialFactoryNew())
ME.delete_all_material_expressions(vapeur)
vapeur.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
vapeur.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
vapeur.set_editor_property('used_with_instanced_static_meshes', True)
face = noeud(vapeur, 'DotProduct', -700, 0)
assert ME.connect_material_expressions(noeud(vapeur, 'PixelNormalWS', -900, -50), '', face, 'A')
assert ME.connect_material_expressions(noeud(vapeur, 'CameraVectorWS', -900, 80), '', face, 'B')
net = noeud(vapeur, 'Saturate', -550, 0)
assert ME.connect_material_expressions(face, '', net, '')
doux = noeud(vapeur, 'Power', -400, 0, const_exponent=3.0)
assert ME.connect_material_expressions(net, '', doux, 'Base')
alpha = noeud(vapeur, 'Multiply', -200, 0, const_b=0.09)
assert ME.connect_material_expressions(doux, '', alpha, 'A')
ME.connect_material_property(noeud(vapeur, 'Constant3Vector', -200, -200, constant=unreal.LinearColor(0.22, 0.035, 0.035, 1.0)), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
ME.connect_material_property(alpha, '', unreal.MaterialProperty.MP_OPACITY)
ME.recompile_material(vapeur)
lib.save_loaded_asset(vapeur, False)

# ---- le Blueprint
T, tab, ref = BEL.get_basic_type_by_name, BEL.get_array_type, BEL.get_object_reference_type
ent, ree, boo = T('int'), T('real'), T('bool')
vec, rot = BEL.get_struct_type(unreal.Vector.static_struct()), BEL.get_struct_type(unreal.Rotator.static_struct())
jeu, ciel = unreal.load_asset(f'{D}/BP_Jeu'), unreal.load_asset(f'{D}/BP_Ciel')
chemin = f'{D}/BP_Bain'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Bain', D, unreal.Blueprint, f)

sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
bfl = unreal.SubobjectDataBlueprintFunctionLibrary
def composants():
    res = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = bfl.get_data(h)
        res[str(bfl.get_variable_name(d))] = (h, bfl.get_object(d))
    return res
def composant(nom, classe, **props):
    deja = composants()
    if nom not in deja:
        h, raison = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=deja['DefaultSceneRoot'][0], new_class=classe, blueprint_context=bp))
        assert bfl.get_object(bfl.get_data(h)) is not None, str(raison)
        sds.rename_subobject(h, unreal.Text(nom))
    o = composants()[nom][1]
    for k, v in props.items():
        o.set_editor_property(k, v)
    return o
boule = unreal.load_asset('/Engine/BasicShapes/Sphere')
anneau = unreal.load_asset(f'{D}/Formes/formes/StaticMeshes/anneau')
for nom, m, mat in (('Gouttes', boule, sang), ('Ondes', anneau, sang), ('Vapeur', boule, vapeur)):
    o = composant(nom, unreal.InstancedStaticMeshComponent, static_mesh=m, override_materials=[mat])
    o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    o.set_editor_property('cast_shadow', False)
composant('Lueur', unreal.PointLightComponent, intensity_units=unreal.LightUnits.CANDELAS, intensity=9.0, attenuation_radius=650.0,
          light_color=unreal.Color(r=255, g=36, b=30, a=255), cast_shadows=False)

son = ref(unreal.SoundBase)
DONNEES = {'Camera': ref(unreal.CameraActor), 'Geste': ref(unreal.AnimationAsset), 'Clapotis': son, 'Bruits': tab(son), 'Quand': tab(ree),
           'Siege': vec, 'Centre': vec, 'Places': tab(vec), 'PlacesFin': tab(vec), 'Vises': tab(vec), 'Instants': tab(ree), 'Duree': ree}
RESTE = {'Joueur': ref(unreal.Character), 'PC': ref(unreal.PlayerController), 'Maitre': ref(jeu.generated_class()), 'Ciel': ref(ciel.generated_class()),
         'Son': ref(unreal.AudioComponent), 'Joue': boo, 'Proche': boo, 'Plan': ent, 'Etape': ent, 'T': ree, 'Attente': ree,
         'AvantPos': vec, 'AvantRot': rot, 'AvantCtrl': rot, 'AvantSang': ree}
deja = [str(n) for n in BEL.list_member_variable_names(bp)]
rates = [n for n, t in {**DONNEES, **RESTE}.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]
for n in DONNEES:
    BEL.set_blueprint_variable_instance_editable(bp, n, True)
BEL.compile_blueprint(bp)
unreal.get_default_object(bp.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(bp, False)
{'rates': rates, 'sons': [str(a).rsplit('/', 1)[1] for a in lib.list_assets(F)]}
