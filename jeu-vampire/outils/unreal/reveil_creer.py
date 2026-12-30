# À lancer dans l'éditeur : les éléments des vidéos (réveil, coucher, envol), et le Blueprint BP_Reveil. Relançable.
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary
D, C = '/Game/Glencairn/Jeu', '/Game/Glencairn/Cine/Reveil'
outils = unreal.AssetToolsHelpers.get_asset_tools()

def element(nom, classe, dossier=C):
    chemin = f'{dossier}/{nom}'
    return unreal.load_asset(chemin) if lib.does_asset_exist(chemin) else outils.create_asset(nom, dossier, classe, None)

source = element('FMS_Reveil', unreal.FileMediaSource)
source.set_file_path('./Movies/reveil.mp4')
coucher = element('FMS_Coucher', unreal.FileMediaSource)
coucher.set_file_path('./Movies/coucher.mp4')
envol = element('FMS_Chauve', unreal.FileMediaSource)
envol.set_file_path('./Movies/chauve.mp4')
lecteur = element('MP_Reveil', unreal.MediaPlayer)
lecteur.set_editor_property('play_on_open', True)
image = element('MT_Reveil', unreal.MediaTexture)
image.set_editor_property('auto_clear', True)
image.set_editor_property('clear_color', unreal.LinearColor(0, 0, 0, 1))
image.set_editor_property('media_player', lecteur)
image.update_resource()
for a in (source, coucher, envol, lecteur, image):
    lib.save_loaded_asset(a, False)

T, ref = BEL.get_basic_type_by_name, BEL.get_object_reference_type
jeu, ciel = unreal.load_asset(f'{D}/BP_Jeu'), unreal.load_asset(f'{D}/BP_Ciel')

def ajouter(bp, variables):
    deja = [str(n) for n in BEL.list_member_variable_names(bp)]
    return [n for n, t in variables.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]

rates = ajouter(jeu, {'Film': T('bool'), 'DemandeChauve': T('bool')})
BEL.compile_blueprint(jeu)
unreal.get_default_object(jeu.generated_class()).set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(jeu, False)

chemin = f'{D}/BP_Reveil'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Reveil', D, unreal.Blueprint, f)
rates += ajouter(bp, {'Lecteur': ref(unreal.MediaPlayer), 'Source': ref(unreal.MediaSource), 'SourceCoucher': ref(unreal.MediaSource), 'Soir': T('bool'), 'Envol': T('bool'), 'SourceEnvol': ref(unreal.MediaSource), 'Joueur': ref(unreal.Character), 'PC': ref(unreal.PlayerController),
                      'Maitre': ref(jeu.generated_class()), 'Ciel': ref(ciel.generated_class()), 'Joue': T('bool'), 'Dormait': T('bool'), 'T': T('real'), 'Debut': T('real')})

# le haut-parleur de la vidéo, entendu partout
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
bfl = unreal.SubobjectDataBlueprintFunctionLibrary
poignees = sds.k2_gather_subobject_data_for_blueprint(bp)
objets = [bfl.get_object(bfl.get_data(h)) for h in poignees]
son = next((o for o in objets if isinstance(o, unreal.MediaSoundComponent)), None)
if son is None:
    h, raison = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=poignees[0], new_class=unreal.MediaSoundComponent, blueprint_context=bp))
    son = bfl.get_object(bfl.get_data(h))
    assert son is not None, str(raison)
son.set_editor_property('media_player', lecteur)
son.set_editor_property('allow_spatialization', False)
son.set_editor_property('is_ui_sound', True)

BEL.compile_blueprint(bp)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property('Lecteur', lecteur)
cdo.set_editor_property('Source', source)
cdo.set_editor_property('SourceCoucher', coucher)
cdo.set_editor_property('SourceEnvol', envol)
cdo.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(bp, False)
import os
films = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), 'Movies')
{'rates': rates, 'videos': {n: os.path.exists(os.path.join(films, n)) for n in ('reveil.mp4', 'coucher.mp4', 'chauve.mp4')}}
