# À lancer dans l'éditeur : retire l'acteur et le Blueprint BP_Envol, pour les recréer avec envol_creer.py.
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not les.is_in_play_in_editor(), 'une partie est en cours'
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
classe = unreal.load_asset('/Game/Glencairn/Jeu/BP_Envol').generated_class()
for a in [a for a in acteurs.get_all_level_actors() if a.get_class() == classe]:
    acteurs.destroy_actor(a)
les.save_current_level()
unreal.SystemLibrary.collect_garbage()
unreal.EditorAssetLibrary.delete_asset('/Game/Glencairn/Jeu/BP_Envol')
