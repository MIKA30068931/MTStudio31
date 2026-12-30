# À lancer dans l'éditeur, après morsures_anim.py : importe les volutes et leur bruit, crée les matières et le
# Blueprint BP_Envol (composants et variables). Relançable.
import asyncio
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL, ME = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary, unreal.MaterialEditingLibrary
D, F = '/Game/Glencairn/Jeu', '/Game/Glencairn/Envol'
outils = unreal.AssetToolsHelpers.get_asset_tools()

for fichier in ('envol.glb', 'envol.wav'):
    t = unreal.AssetImportTask()
    for k, v in (('filename', f'C:/UnrealProjects/source_jeu/{fichier}'), ('destination_path', F),
                 ('automated', True), ('replace_existing', True), ('save', True)):
        t.set_editor_property(k, v)
    outils.import_asset_tasks([t])
    await asyncio.sleep(0)
actifs = [str(a).split('.')[0] for a in lib.list_assets(F)]
trouver = lambda nom: unreal.load_asset(next(a for a in actifs if a.rsplit('/', 1)[1] == nom))
volutes = [trouver('volute_a'), trouver('volute_b')]
bruit = trouver('envol') if isinstance(trouver('envol'), unreal.SoundWave) else next(
    unreal.load_asset(a) for a in actifs if isinstance(unreal.load_asset(a), unreal.SoundWave))

# ---- matières
def matiere(nom):
    chemin = f'{F}/{nom}'
    m = unreal.load_asset(chemin) if lib.does_asset_exist(chemin) else outils.create_asset(nom, F, unreal.Material, unreal.MaterialFactoryNew())
    ME.delete_all_material_expressions(m)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    return m

def noeud(m, classe, x, y, **props):
    e = ME.create_material_expression(m, getattr(unreal, 'MaterialExpression' + classe), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e

def relier(a, b, entree=''):
    assert ME.connect_material_expressions(a, '', b, entree), (a, b, entree)
    return b

def op(m, classe, a, b, x, y):
    e = noeud(m, classe, x, y)
    relier(a, e, 'A')
    relier(b, e, 'B')
    return e

def constante(m, v, x, y):
    return noeud(m, 'Constant', x, y, r=v)

# les volutes : un trait lumineux ou noir, aux bords fondus, parcouru de reflets
volute = matiere('M_Volute')
volute.set_editor_property('two_sided', True)
uv = noeud(volute, 'TextureCoordinate', -1400, 0)
u = relier(uv, noeud(volute, 'ComponentMask', -1200, -100, r=True, g=False, b=False, a=False))
v = relier(uv, noeud(volute, 'ComponentMask', -1200, 100, r=False, g=True, b=False, a=False))
temps = noeud(volute, 'Time', -1400, 300)
# (1) les bords : 4 v (1 - v) ; (2) les bouts : sin(pi u) ; (3) les reflets qui courent
bord = op(volute, 'Multiply', op(volute, 'Multiply', v, relier(v, noeud(volute, 'OneMinus', -1000, 100)), -850, 100), constante(volute, 4.0, -850, 200), -700, 100)
bouts = relier(op(volute, 'Multiply', u, constante(volute, 0.5, -1100, -200), -950, -200), noeud(volute, 'Sine', -800, -200, period=1.0))
course = op(volute, 'Subtract', op(volute, 'Multiply', u, constante(volute, 4.5, -1200, 250), -1000, 250),
            op(volute, 'Multiply', temps, constante(volute, 1.4, -1200, 350), -1000, 350), -850, 300)
reflet = op(volute, 'Add', op(volute, 'Multiply', relier(course, noeud(volute, 'Sine', -700, 300, period=1.0)), constante(volute, 0.4, -700, 400), -550, 300),
            constante(volute, 0.6, -550, 400), -400, 300)
force = noeud(volute, 'ScalarParameter', -550, -100, parameter_name='Force', default_value=0.0)
alpha = op(volute, 'Multiply', op(volute, 'Multiply', bord, bouts, -400, 0), op(volute, 'Multiply', reflet, force, -250, 200), -100, 100)
couleur = noeud(volute, 'VectorParameter', -300, -300, parameter_name='Couleur', default_value=unreal.LinearColor(7.0, 0.05, 0.12, 1.0))
ME.connect_material_property(couleur, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
ME.connect_material_property(relier(alpha, noeud(volute, 'Saturate', 50, 100)), '', unreal.MaterialProperty.MP_OPACITY)
ME.recompile_material(volute)
lib.save_loaded_asset(volute, False)

def teinte(nom, rvb):
    chemin = f'{F}/{nom}'
    mi = unreal.load_asset(chemin) if lib.does_asset_exist(chemin) else outils.create_asset(nom, F, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ME.set_material_instance_parent(mi, volute)
    ME.set_material_instance_vector_parameter_value(mi, 'Couleur', unreal.LinearColor(*rvb, 1.0))
    lib.save_loaded_asset(mi, False)
    return mi
rouge, noire = teinte('MI_Volute_rouge', (7.0, 0.05, 0.12)), teinte('MI_Volute_noire', (0.004, 0.003, 0.004))

# la fumée : des boules aux bords fondus, rongées par un bruit qui monte
fumee = matiere('M_Fumee')
fumee.set_editor_property('used_with_instanced_static_meshes', True)
face = op(fumee, 'DotProduct', noeud(fumee, 'PixelNormalWS', -1100, -100), noeud(fumee, 'CameraVectorWS', -1100, 0), -900, -100)
doux = op(fumee, 'Multiply', relier(face, noeud(fumee, 'Saturate', -750, -100)), relier(face, noeud(fumee, 'Saturate', -750, 0)), -600, -100)
monte = op(fumee, 'Multiply', noeud(fumee, 'Time', -1300, 300), noeud(fumee, 'Constant3Vector', -1300, 400, constant=unreal.LinearColor(0.0, 0.0, -1.1, 0.0)), -1100, 300)
place = op(fumee, 'Add', op(fumee, 'Multiply', noeud(fumee, 'WorldPosition', -1300, 200), constante(fumee, 0.045, -1300, 250), -1100, 200), monte, -900, 250)
bruit_m = noeud(fumee, 'Noise', -700, 250, scale=1.0, levels=2, output_min=0.0, output_max=1.0, turbulence=False, quality=1)
relier(place, bruit_m)  # la première entrée du bruit est la position
ronge = relier(op(fumee, 'Subtract', op(fumee, 'Multiply', bruit_m, constante(fumee, 2.2, -500, 350), -400, 250), constante(fumee, 0.45, -400, 350), -250, 250),
               noeud(fumee, 'Saturate', -100, 250))
force = noeud(fumee, 'ScalarParameter', -300, 100, parameter_name='Force', default_value=0.0)
alpha = op(fumee, 'Multiply', op(fumee, 'Multiply', doux, ronge, -50, 0), force, 100, 50)
ME.connect_material_property(noeud(fumee, 'Constant3Vector', -100, -300, constant=unreal.LinearColor(0.006, 0.005, 0.007, 1.0)), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
ME.connect_material_property(relier(alpha, noeud(fumee, 'Saturate', 250, 50)), '', unreal.MaterialProperty.MP_OPACITY)
ME.recompile_material(fumee)
lib.save_loaded_asset(fumee, False)

# ---- le Blueprint
T, ref = BEL.get_basic_type_by_name, BEL.get_object_reference_type
jeu = unreal.load_asset(f'{D}/BP_Jeu')

def ajouter(bp, variables):
    deja = [str(n) for n in BEL.list_member_variable_names(bp)]
    return [n for n, t in variables.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]

rates = ajouter(jeu, {'DemandeChauve': T('bool')})
BEL.set_blueprint_variable_instance_editable(jeu, 'DemandeChauve', True)  # l'essai en jeu l'actionne comme la touche F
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

# la taille des chauves-souris du jeu (et leurs formes)
formes = {n: o for n, (h, o) in composants(jeu).items() if isinstance(o, unreal.StaticMeshComponent)}
betes = {n: formes[n] for n in ('Corps', 'AileG', 'AileD')}
taille = betes['Corps'].get_editor_property('relative_scale3d').x

chemin = f'{D}/BP_Envol'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Envol', D, unreal.Blueprint, f)

def composant(nom, classe, parent=None, **props):
    deja = composants(bp)
    if nom not in deja:
        racine = deja['DefaultSceneRoot'][0]  # sans parent demandé, tout tient à la racine, jamais à la caméra
        h, raison = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=deja[parent][0] if parent else racine, new_class=classe, blueprint_context=bp))
        assert bfl.get_object(bfl.get_data(h)) is not None, str(raison)
        sds.rename_subobject(h, unreal.Text(nom))
    o = composants(bp)[nom][1]
    for k, v in props.items():
        o.set_editor_property(k, v)
    return o

bras = composant('Bras', unreal.SpringArmComponent, target_arm_length=335.0, do_collision_test=True, probe_size=14.0,
                 relative_location=unreal.Vector(0, 0, 118))
composant('Vue', unreal.CameraComponent, 'Bras', field_of_view=62.0)

def decor(o):
    o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    o.set_editor_property('cast_shadow', False)

for i, (maille, m) in enumerate(((0, rouge), (1, rouge), (0, noire), (1, rouge), (0, noire))):
    decor(composant(f'Ruban{i}', unreal.StaticMeshComponent, static_mesh=volutes[maille], override_materials=[m]))
decor(composant('Fumee', unreal.InstancedStaticMeshComponent, static_mesh=unreal.load_asset('/Engine/BasicShapes/Sphere'), override_materials=[fumee]))
for nom, modele in betes.items():
    decor(composant(nom, unreal.InstancedStaticMeshComponent, static_mesh=modele.get_editor_property('static_mesh')))
composant('Lueur', unreal.PointLightComponent, intensity_units=unreal.LightUnits.CANDELAS, intensity=0.0, attenuation_radius=520.0,
          light_color=unreal.Color(r=255, g=30, b=40, a=255), cast_shadows=False, relative_location=unreal.Vector(30, 0, 125))

mid = ref(unreal.MaterialInstanceDynamic)
rates += ajouter(bp, {'Joueur': ref(unreal.Character), 'PC': ref(unreal.PlayerController), 'Maitre': ref(jeu.generated_class()), 'Joue': T('bool'), 'Parti': T('bool'),
                      'T': T('real'), 'Lacet': T('real'), 'Taille': T('real'), 'Geste': ref(unreal.AnimationAsset), 'Bruit': ref(unreal.SoundBase),
                      'Mat0': mid, 'Mat1': mid, 'Mat2': mid, 'Mat3': mid, 'Mat4': mid, 'MatF': mid})
BEL.compile_blueprint(bp)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property('Geste', unreal.load_asset('/Game/Glencairn/Comte/Comte_envol'))
cdo.set_editor_property('Bruit', bruit)
cdo.set_editor_property('Taille', taille)
cdo.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(bp, False)
{'rates': rates, 'actifs': actifs, 'taille': taille, 'composants': sorted(composants(bp))}
