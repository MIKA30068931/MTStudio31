# À lancer dans l'éditeur, avant bp_ecrire.py : importe les voix (source_jeu\voix\*.wav) et crée BP_Voix avec la table
# « réplique → voix ». Pour ajouter une voix : déposer le fichier, ajouter sa ligne ci-dessous, relancer.
import os
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
D, F = '/Game/Glencairn/Jeu', '/Game/Glencairn/Voix'
SOURCE = 'C:/UnrealProjects/source_jeu/voix'
outils = unreal.AssetToolsHelpers.get_asset_tools()
# (nom du fichier, morceau de la réplique affichée)
REPLIQUES = [('baron_connaissons', 'Nous connaissons-nous'), ('passante_mains', 'mains sont glac'),
             ('renegat_sangsue', 'Alors viens, sangsue'), ('sentinelle_feu', 'teint le feu')]
cles, sons, absents = [], [], []
for nom, cle in REPLIQUES:
    fichier = f'{SOURCE}/{nom}.wav'
    if os.path.exists(fichier) and not lib.does_asset_exist(f'{F}/{nom}'):
        t = unreal.AssetImportTask()
        for k, v in (('filename', fichier), ('destination_path', F), ('destination_name', nom), ('automated', True),
                     ('replace_existing', False), ('save', True)):
            t.set_editor_property(k, v)
        outils.import_asset_tasks([t])
    son = unreal.load_asset(f'{F}/{nom}') if lib.does_asset_exist(f'{F}/{nom}') else None
    if son:
        cles.append(cle)
        sons.append(son)
    else:
        absents.append(nom)

def T(n):
    return BEL.get_basic_type_by_name(n)
def ref(c):
    return BEL.get_object_reference_type(c)
def classe(nom):
    return unreal.load_asset(f'{D}/BP_{nom}').generated_class()

chemin = f'{D}/BP_Voix'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    usine = unreal.BlueprintFactory()
    usine.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Voix', D, unreal.Blueprint, usine)
voulues = {'Jeu': ref(classe('Jeu')), 'Defis': ref(classe('Defis')), 'DernierMsg': T('string'), 'DerniereQ': T('string'),
           'Cles': BEL.get_array_type(T('string')), 'Sons': BEL.get_array_type(ref(unreal.SoundBase))}
deja = [str(n) for n in BEL.list_member_variable_names(bp)]
rates = [n for n, t in voulues.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]
BEL.compile_blueprint(bp)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property('Cles', cles)
cdo.set_editor_property('Sons', sons)
lib.save_loaded_asset(bp, False)
{'rates': rates, 'voix': [s.get_name() for s in sons], 'durees': [round(s.get_editor_property('duration'), 2) for s in sons], 'absents': absents}
