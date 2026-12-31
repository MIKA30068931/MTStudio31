# À lancer dans l'éditeur, après bp_ecrire.py : pose le bain et sa caméra dans la salle, et enregistre. Relançable.
niveau = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not niveau.is_in_play_in_editor(), 'une partie est en cours'
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
assert unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name() == 'Niveau_Chateau'

# la vasque : son centre et le plancher de la salle (blender/pieces.py, « BAIN DE SANG »)
CX, CY, SOL = -2460.0, 540.0, 540.0
def V(x, y, h):
    return unreal.Vector(x, y, SOL + h)

for a in sub.get_all_level_actors():
    if a.get_actor_label() in ('Bain_de_Sang', 'Camera_bain'):
        sub.destroy_actor(a)
cam = sub.spawn_actor_from_class(unreal.CameraActor, V(CX, CY, 200), unreal.Rotator(0, 0, 0))
cam.set_actor_label('Camera_bain')
cam.set_folder_path('Jeu')
optique = cam.get_component_by_class(unreal.CameraComponent)
optique.set_field_of_view(66.0)
optique.set_editor_property('constrain_aspect_ratio', False)
bain = sub.spawn_actor_from_class(unreal.load_asset('/Game/Glencairn/Jeu/BP_Bain').generated_class(), V(CX - 90, CY, 135), unreal.Rotator(0, 0, 0))
bain.set_actor_label('Bain_de_Sang')
bain.set_folder_path('Jeu')
F, S = '/Game/Glencairn/Bain', '/Game/Glencairn/Sons'
son = lambda dossier, n: unreal.load_asset(f'{dossier}/{n}')
# (instant, bruit) : il entre, les gouttes, il porte le sang à ses lèvres, il plonge, il ressort, le cœur repart
BRUITS = [(0.1, son(F, 'bain_entree')), (4.9, son(F, 'bain_goutte')), (5.7, son(F, 'bain_goutte')), (6.6, son(F, 'bain_goutte')),
          (8.4, son(S, 'boire')), (10.0, son(F, 'bain_plonge')), (11.8, son(F, 'bain_sortie')), (13.0, son(S, 'souffle0')), (13.6, son(S, 'coeur'))]
assert all(b for _, b in BRUITS), BRUITS
for nom, val in (('Camera', cam), ('Geste', unreal.load_asset('/Game/Glencairn/Comte/Comte_bain')), ('Clapotis', son(F, 'bain_clapotis')),
                 ('Quand', [q for q, _ in BRUITS]), ('Bruits', [b for _, b in BRUITS]),
                 ('Siege', V(CX - 140, CY, 0)), ('Centre', V(CX, CY, 82.5)),
                 # cinq plans : l'ensemble, la main et le visage, de profil, d'en haut quand il plonge, de face quand il ressort
                 ('Places', [V(-2150, 330, 215), V(-2440, 445, 146), V(-2560, 330, 140), V(-2455, 415, 265), V(-2350, 505, 132)]),
                 ('PlacesFin', [V(-2250, 370, 195), V(-2485, 470, 140), V(-2615, 345, 134), V(-2520, 440, 250), V(-2440, 530, 126)]),
                 ('Vises', [V(-2570, 540, 90), V(-2610, 540, 112), V(-2605, 540, 108), V(-2580, 540, 75), V(-2618, 540, 112)]),
                 ('Instants', [0.0, 3.5, 7.0, 9.5, 12.0]), ('Duree', 16.0)):
    assert val is not None, nom
    bain.set_editor_property(nom, val)
niveau.save_current_level()
{'pose': True, 'bruits': len(BRUITS)}
