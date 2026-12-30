# À lancer dans l'éditeur, après bp_ecrire.py : pose l'acteur du réveil dans le niveau et l'enregistre. Relançable.
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not les.is_in_play_in_editor(), 'une partie est en cours'
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert monde.get_name() == 'Niveau_Chateau', monde.get_name()
classe = unreal.load_asset('/Game/Glencairn/Jeu/BP_Reveil').generated_class()
deja = [a for a in acteurs.get_all_level_actors() if a.get_class() == classe]
if not deja:
    a = acteurs.spawn_actor_from_class(classe, unreal.Vector(0, 1800, 200))
    a.set_actor_label('Reveil_du_Comte')
    les.save_current_level()
{'deja': len(deja)}
