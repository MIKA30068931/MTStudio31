# Essai en jeu : photographie les quatre morsures. Arrête la partie qu'il a lancée.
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
une = lambda n: unreal.GameplayStatics.get_actor_of_class(monde, unreal.load_asset(f'/Game/Glencairn/Jeu/{n}').generated_class())
jeu, c, pr = une('BP_Jeu'), une('BP_Ciel'), une('BP_Presentations')
scenes = {str(a.get_editor_property('Titre')): a for a in unreal.GameplayStatics.get_all_actors_of_class(monde, unreal.load_asset('/Game/Glencairn/Jeu/BP_Morsure').generated_class())}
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

try:
    await asyncio.sleep(2.0)
    c.set_editor_property('Heure', 23.0)
    pr.call_method('Passer')
    pr.call_method('Basculer')
    for titre, scene in scenes.items():
        proie = scene.get_editor_property('Victimes')[0]
        l = proie.get_actor_location()
        vers = unreal.MathLibrary.rotate_angle_axis(unreal.Vector(110, 0, 0), proie.get_actor_rotation().yaw + 90, unreal.Vector(0, 0, 1))
        perso.set_actor_location(unreal.Vector(l.x + vers.x, l.y + vers.y, l.z + 100), False, True)
        await asyncio.sleep(1.2)
        scene.call_method('Appui')
        vu = {'joue': scene.get_editor_property('Joue')}
        for t in (0.3, 3.0, 5.4):
            for _ in range(500):
                if not scene.get_editor_property('Joue') or scene.get_editor_property('T') >= t:
                    break
                await asyncio.sleep(0.02)
            vu[str(t)] = [round(scene.get_editor_property('T'), 2), await photo()]
        for _ in range(300):
            if not scene.get_editor_property('Joue'):
                break
            await asyncio.sleep(0.05)
        await asyncio.sleep(0.8)
        vu['apres'] = [jeu.get_editor_property('Presentation'), proie.is_hidden_ed() if hasattr(proie, 'is_hidden_ed') else None]
        res[titre] = vu
except Exception as e:
    res['ERREUR'] = str(e)[:500]
niveau.editor_request_end_play()
res
