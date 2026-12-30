# À lancer dans l'éditeur : importe le morceau et la voûte corrigée, place l'orgue et sa caméra, enregistre le niveau.
import json
niveau = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not niveau.is_in_play_in_editor(), 'une partie est en cours'
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
lib = unreal.EditorAssetLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
SRC = 'C:/UnrealProjects/source_jeu'
res = {}

def importer(fichier, dossier):
    t = unreal.AssetImportTask()
    for cle, val in (('filename', f'{SRC}/{fichier}'), ('destination_path', dossier), ('automated', True), ('replace_existing', True), ('save', True)):
        t.set_editor_property(cle, val)
    outils.import_asset_tasks([t])
    return [str(p) for p in t.get_editor_property('imported_object_paths')]

# 1. la voûte de la chapelle ne traverse plus le plancher de l'étage
acteur = next(a for a in sub.get_all_level_actors() if a.get_actor_label() == 'M03_taille1')
comp = acteur.get_components_by_class(unreal.StaticMeshComponent)[0]
ancien = comp.get_editor_property('static_mesh')
dossier = '/Game/Glencairn/Chateau/voute'
maillages = lambda: [p.split('.')[0] for p in lib.list_assets(dossier, recursive=True) if str(lib.find_asset_data(p).asset_class_path.asset_name) == 'StaticMesh'] if lib.does_directory_exist(dossier) else []
if not maillages():
    importer('voute.glb', dossier)
neuf = unreal.load_asset(maillages()[0])
neuf.get_editor_property('body_setup').set_editor_property('collision_trace_flag', ancien.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))
lib.save_loaded_asset(neuf, False)
matieres = comp.get_materials()
o0, e0 = acteur.get_actor_bounds(False)
comp.set_static_mesh(neuf)
for i, m in enumerate(matieres):
    comp.set_material(i, m)
o1, e1 = acteur.get_actor_bounds(False)
res['voute'] = {'avant': [round(o0.x), round(o0.y), round(o0.z), round(e0.x), round(e0.y), round(e0.z)],
                'apres': [round(o1.x), round(o1.y), round(o1.z), round(e1.x), round(e1.y), round(e1.z)], 'matiere': [m.get_name() for m in comp.get_materials()]}

# 2. le morceau
if not lib.does_asset_exist('/Game/Glencairn/Sons/orgue'):
    importer('orgue.wav', '/Game/Glencairn/Sons')
son = unreal.load_asset('/Game/Glencairn/Sons/orgue')
geste = unreal.load_asset('/Game/Glencairn/Comte/Comte_orgue')
assert son and geste, 'son ou geste manquant'
duree = json.load(open(f'{SRC}/orgue.json'))['duree']

# 3. l'orgue et sa caméra
for a in sub.get_all_level_actors():
    if a.get_actor_label() in ('Orgue', 'Camera_orgue'):
        sub.destroy_actor(a)
cam = sub.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(2420, 390, 790), unreal.Rotator(0, 0, 0))
cam.set_actor_label('Camera_orgue')
cam.set_folder_path('Jeu')
optique = cam.get_component_by_class(unreal.CameraComponent)
optique.set_field_of_view(72.0)
optique.set_editor_property('constrain_aspect_ratio', False)
orgue = sub.spawn_actor_from_class(unreal.load_asset('/Game/Glencairn/Jeu/BP_Orgue').generated_class(), unreal.Vector(2850, 520, 640), unreal.Rotator(0, 0, 0))
orgue.set_actor_label('Orgue')
orgue.set_folder_path('Jeu')
V = lambda *l: [unreal.Vector(*p) for p in l]
for nom, val in (('Camera', cam), ('Morceau', son), ('Geste', geste), ('Siege', unreal.Vector(2714, 520, 630)), ('Duree', duree),
                 ('Instants', [0.0, 12.8, 22.3, 30.8]),
                 ('Places', V((2420, 390, 790), (2745, 322, 702), (2802, 424, 714), (2500, 640, 742))),
                 ('PlacesFin', V((2505, 418, 746), (2792, 346, 682), (2794, 452, 700), (2260, 565, 830))),
                 ('Vises', V((2800, 520, 690), (2758, 515, 645), (2718, 520, 674), (2800, 515, 700)))):
    orgue.set_editor_property(nom, val)
# une lueur de chandelles sur les claviers
for a in sub.get_all_level_actors():
    if a.get_actor_label() == 'Lumiere_orgue':
        sub.destroy_actor(a)
lueur = sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(2670, 440, 790), unreal.Rotator(0, 0, 0))
lueur.set_actor_label('Lumiere_orgue')
lueur.set_folder_path('Jeu')
lampe = lueur.get_component_by_class(unreal.PointLightComponent)
lampe.set_mobility(unreal.ComponentMobility.MOVABLE)
lampe.set_intensity_units(unreal.LightUnits.CANDELAS)
lampe.set_intensity(5.0)
lampe.set_light_color(unreal.LinearColor(1.0, 0.66, 0.36, 1.0))
lampe.set_attenuation_radius(450.0)
lampe.set_cast_shadows(False)
niveau.save_current_level()
res['orgue'] = {'duree': duree, 'instants': len(orgue.get_editor_property('Instants'))}
res
