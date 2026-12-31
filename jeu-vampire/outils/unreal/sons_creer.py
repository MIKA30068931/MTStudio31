# À lancer dans l'éditeur, après sons_preparer.sh : importe les sons, crée BP_Sons et la portée des bruits lointains. Relançable.
# Ensuite : bp_ecrire.py (écrit le graphe), puis sons_poser.py.
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
import os
lib, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
D, S, src = '/Game/Glencairn/Jeu', '/Game/Glencairn/Sons', 'C:/UnrealProjects/source_jeu/sons'
outils = unreal.AssetToolsHelpers.get_asset_tools()

noms = sorted(f[:-4] for f in os.listdir(src) if f.endswith('.wav'))
taches = []
for n in noms:
    t = unreal.AssetImportTask()
    for k, v in (('filename', f'{src}/{n}.wav'), ('destination_path', S), ('automated', True), ('replace_existing', True), ('save', False)):
        t.set_editor_property(k, v)
    taches.append(t)
outils.import_asset_tasks(taches)
son = {n: unreal.load_asset(f'{S}/{n}') for n in noms}
for n, a in son.items():
    if n in ('nuit', 'traque', 'vent', 'grillons', 'feu'):
        a.set_editor_property('looping', True)
        a.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
    lib.save_loaded_asset(a, False)

chemin = f'{S}/SA_Lointain'
portee = unreal.load_asset(chemin) if lib.does_asset_exist(chemin) else outils.create_asset('SA_Lointain', S, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
r = portee.get_editor_property('attenuation')
r.set_editor_property('attenuation_shape_extents', unreal.Vector(500, 0, 0))
r.set_editor_property('falloff_distance', 9000.0)
portee.set_editor_property('attenuation', r)
lib.save_loaded_asset(portee, False)

T, ref, liste = BEL.get_basic_type_by_name, BEL.get_object_reference_type, BEL.get_array_type
jeu, orgue, faune = (unreal.load_asset(f'{D}/BP_{n}') for n in ('Jeu', 'Orgue', 'Faune'))
chemin = f'{D}/BP_Sons'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Sons', D, unreal.Blueprint, f)

seuls = {'SonNuit': 'nuit', 'SonTraque': 'traque', 'SonVent': 'vent', 'SonGrillons': 'grillons', 'SonFeu': 'feu', 'Ailes': 'ailes', 'Coeur': 'coeur',
         'Branche': 'branche', 'Corbeau': 'corbeau', 'Tonnerre': 'tonnerre', 'Glas': 'glas', 'Boire': 'boire', 'Cloche': 'cloche', 'Envol': 'envol',
         'Siffle': 'siffle', 'Grille': 'grille', 'Brule': 'brule', 'Lame': 'lame'}
groupes = {'Herbes': ('herbe', 4), 'Pierres': ('pierre', 4), 'Notes': ('note', 4), 'Loups': ('loup', 2), 'Chouettes': ('chouette', 2),
           'Morsures': ('morsure', 2), 'Coups': ('coup', 2), 'Souffles': ('souffle', 2)}
son_ref = ref(unreal.SoundBase)
variables = {'Joueur': ref(unreal.Character), 'Maitre': ref(jeu.generated_class()), 'Orgue': ref(orgue.generated_class()), 'Faune': ref(faune.generated_class()), 'Lointain': ref(unreal.SoundAttenuation)}
variables.update({n: son_ref for n in seuls})
variables.update({n: liste(son_ref) for n in groupes})
variables.update({n: ref(unreal.AudioComponent) for n in ('Nuit', 'Traque', 'Vent', 'Grillons', 'Feu')})
variables.update({n: T('real') for n in ('VNuit', 'VTraque', 'VVent', 'VGrillons', 'VFeu', 'Danger', 'TFeu', 'DFeu', 'TAiles', 'Pas', 'TCoeur', 'TLoin', 'TAccord', 'TBrule', 'AvantSang')})
variables.update({n: T('int') for n in ('Accord', 'AvantSceaux', 'AvantRats', 'AvantAnneaux', 'AvantGardes')})
variables.update({n: T('bool') for n in ('AvantChauve', 'AvantDehors', 'AvantAlerte')})
vecteur = BEL.get_struct_type(unreal.Vector.static_struct())
variables.update({'Ici': vecteur, 'Feux': liste(vecteur), 'AvantEclats': liste(T('real'))})
deja = [str(n) for n in BEL.list_member_variable_names(bp)]
rates = [n for n, t in variables.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]
BEL.compile_blueprint(bp)

# les feux qui crépitent : les torches et les foyers posés dans le niveau
feux = [a.get_actor_location() for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        if a.get_actor_label().split('_')[0] in ('Torche', 'Feu')]
cdo = unreal.get_default_object(bp.generated_class())
for n, f in seuls.items():
    cdo.set_editor_property(n, son[f])
for n, (f, nb) in groupes.items():
    cdo.set_editor_property(n, [son[f'{f}{i}'] for i in range(nb)])
cdo.set_editor_property('Lointain', portee)
cdo.set_editor_property('Feux', feux)
cdo.set_editor_property('AvantEclats', [0.0] * 4)
lib.save_loaded_asset(bp, False)
{'sons': len(son), 'feux': len(feux), 'variables_rates': rates}
