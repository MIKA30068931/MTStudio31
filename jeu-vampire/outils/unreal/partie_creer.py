# À lancer dans l'éditeur, avant bp_ecrire.py : les images de la carte, le Blueprint de sauvegarde, BP_Partie
# et les variables que BP_HUD emploie pour dessiner la carte. Relançable.
import asyncio
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
D, F = '/Game/Glencairn/Jeu', '/Game/Glencairn/Carte'
outils = unreal.AssetToolsHelpers.get_asset_tools()

# ---- les trois cartes, nettes à l'écran (sans compression ni niveaux de détail)
for nom in ('carte_rez', 'carte_etage', 'carte_domaine'):
    t = unreal.AssetImportTask()
    for k, v in (('filename', f'C:/UnrealProjects/source_jeu/carte/{nom}.png'), ('destination_path', F), ('destination_name', f'T_{nom}'),
                 ('automated', True), ('replace_existing', True), ('save', False)):
        t.set_editor_property(k, v)
    outils.import_asset_tasks([t])
    tex = unreal.load_asset(f'{F}/T_{nom}')
    assert tex, nom
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
    lib.save_loaded_asset(tex, False)

def T(n):
    return BEL.get_basic_type_by_name(n)
def ref(c):
    return BEL.get_object_reference_type(c)
def liste(t):
    return BEL.get_array_type(t)
def classe(nom):
    return unreal.load_asset(f'{D}/BP_{nom}').generated_class()

def blueprint(nom, parent):
    chemin = f'{D}/{nom}'
    if lib.does_asset_exist(chemin):
        return unreal.load_asset(chemin)
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', parent)
    return outils.create_asset(nom, D, unreal.Blueprint, f)

def ajouter(bp, voulues):
    deja = [str(n) for n in BEL.list_member_variable_names(bp)]
    return [n for n, t in voulues.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]

# ---- la sauvegarde : le jour et la saison reprennent le type qu'ils ont dans BP_Ciel
ciel_cdo = unreal.get_default_object(classe('Ciel'))
def type_de(nom):
    val = ciel_cdo.get_editor_property(nom)
    return T('bool' if isinstance(val, bool) else 'int' if isinstance(val, int) else 'real' if isinstance(val, float) else 'string')
vecteur = BEL.get_struct_type(unreal.Vector.static_struct())
sauve = blueprint('BP_Sauvegarde', unreal.SaveGame)
rates = ajouter(sauve, {'Sceaux': liste(T('bool')), 'NbSceaux': T('int'), 'Sang': T('real'), 'Jour': type_de('Jour'), 'Saison': type_de('Saison'),
                        'Vues': liste(T('bool')), 'Pos': vecteur, 'Lacet': T('real'), 'PosOk': T('bool'), 'Faits': liste(T('bool'))})
BEL.compile_blueprint(sauve)
lib.save_loaded_asset(sauve, False)

partie = blueprint('BP_Partie', unreal.Actor)
rates += ajouter(partie, {'Joueur': ref(unreal.Character), 'PC': ref(unreal.PlayerController), 'Jeu': ref(classe('Jeu')), 'Ciel': ref(classe('Ciel')),
                          'Pres': ref(classe('Presentations')), 'Reveil': ref(classe('Reveil')), 'Defis': ref(classe('Defis')),
                          'Pret': T('bool'), 'Effacee': T('bool'), 'TSauve': T('real'), 'TNouvelle': T('real'),
                          'Pos': vecteur, 'Lacet': T('real'), 'PosOk': T('bool'), 'MapMode': T('int')})
BEL.compile_blueprint(partie)
await asyncio.sleep(0)
unreal.get_default_object(partie.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(partie, False)

hud = unreal.load_asset(f'{D}/BP_HUD')
assert hud, 'BP_HUD'
voulues = {n: T('real') for n in ('MX', 'MY', 'MW', 'MH', 'OX', 'OY', 'SX', 'SY', 'U0', 'V0', 'UW', 'TP')}
voulues.update(Dedans=T('bool'), Grand=T('bool'))
rates += ajouter(hud, voulues)
BEL.compile_blueprint(hud)
lib.save_loaded_asset(hud, False)
{'rates': rates, 'jour': type(ciel_cdo.get_editor_property('Jour')).__name__, 'saison': type(ciel_cdo.get_editor_property('Saison')).__name__}
