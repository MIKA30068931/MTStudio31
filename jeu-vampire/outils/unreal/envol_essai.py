# Essai en jeu : photographie la transformation en deux lieux. Arrête la partie qu'il a lancée.
import asyncio, glob
niveau = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not niveau.is_in_play_in_editor(), 'une partie est deja en cours'
niveau.editor_request_begin_play()
for _ in range(300):
    if niveau.is_in_play_in_editor():
        break
    await asyncio.sleep(0.1)
await asyncio.sleep(2)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
perso = unreal.GameplayStatics.get_player_character(monde, 0)
pc = unreal.GameplayStatics.get_player_controller(monde, 0)
une = lambda n: unreal.GameplayStatics.get_actor_of_class(monde, unreal.load_asset(f'/Game/Glencairn/Jeu/{n}').generated_class())
jeu, c, pr, envol = une('BP_Jeu'), une('BP_Ciel'), une('BP_Presentations'), une('BP_Envol')
dossier = unreal.Paths.convert_relative_path_to_full(unreal.Paths.screen_shot_dir())
res = {}

async def photo():
    avant = set(glob.glob(dossier + '**/*.png', recursive=True))
    unreal.SystemLibrary.execute_console_command(monde, 'Shot')
    for _ in range(40):
        await asyncio.sleep(0.05)
        neuves = set(glob.glob(dossier + '**/*.png', recursive=True)) - avant
        if neuves:
            return sorted(neuves)[-1].replace('\\', '/').split('/')[-1]

async def essai(lieu, cap, instants):
    perso.set_actor_location(lieu, False, True)
    perso.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=cap), False)
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=cap))
    await asyncio.sleep(1.5)
    vu = {'avant': await photo()}
    jeu.set_editor_property('DemandeChauve', True)
    for t in instants:
        for _ in range(400):
            if envol.get_editor_property('Joue') and envol.get_editor_property('T') >= t:
                break
            await asyncio.sleep(0.02)
        instances = {}
        for comp in envol.get_components_by_class(unreal.InstancedStaticMeshComponent):
            x = comp.get_instance_transform(0, True) if comp.get_instance_count() else None
            x = x[1] if isinstance(x, tuple) else x
            instances[comp.get_name()] = [comp.get_instance_count(), comp.is_visible(), str(comp.static_mesh and comp.static_mesh.get_name()),
                                          x and [round(x.translation.x), round(x.translation.y), round(x.translation.z), round(x.scale3d.x, 2)]]
        vu[str(t)] = [round(envol.get_editor_property('T'), 2), await photo(), instances]
    for _ in range(300):
        if not envol.get_editor_property('Joue'):
            break
        await asyncio.sleep(0.05)
    await asyncio.sleep(1.0)
    vu['chauve'] = jeu.get_editor_property('Chauve')
    vu['apres'] = await photo()
    if vu['chauve']:
        jeu.call_method('Transformer')
    await asyncio.sleep(1.0)
    return vu

try:
    res['debut_film'] = jeu.get_editor_property('Film')
    await asyncio.sleep(2.0)
    res['apres_film'] = [jeu.get_editor_property('Film'), jeu.get_editor_property('Presentation')]
    c.set_editor_property('Heure', 23.0)
    pr.call_method('Passer')
    pr.call_method('Basculer')
    res['salle'] = await essai(unreal.Vector(-420, 160, 100), 0.0, (0.5, 1.9, 3.0, 3.6))  # face à la table et aux fauteuils
    res['cour'] = await essai(unreal.Vector(2000, -1700, 100), 90.0, (1.9, 3.3))
except Exception as e:
    res['ERREUR'] = str(e)[:500]
niveau.editor_request_end_play()
res
