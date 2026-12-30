# Essai en jeu des films du réveil et du coucher. Arrête la partie qu'il a lancée.
import asyncio, glob
niveau = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not niveau.is_in_play_in_editor(), 'une partie est deja en cours'
niveau.editor_request_begin_play()
for _ in range(300):
    if niveau.is_in_play_in_editor():
        break
    await asyncio.sleep(0.1)
await asyncio.sleep(1.5)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
une = lambda n: unreal.GameplayStatics.get_actor_of_class(monde, unreal.load_asset(f'/Game/Glencairn/Jeu/{n}').generated_class())
jeu, c, pr = une('BP_Jeu'), une('BP_Ciel'), une('BP_Presentations')
lecteur = unreal.load_asset('/Game/Glencairn/Cine/Reveil/MP_Reveil')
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

async def film(nom):
    vu = {'film': jeu.get_editor_property('Film'), 'lit': lecteur.is_playing(), 'url': str(lecteur.get_url())[-30:]}
    vu['photo'] = await photo()
    for i in range(400):
        if not jeu.get_editor_property('Film'):
            break
        await asyncio.sleep(0.05)
    await asyncio.sleep(2.0)
    vu['fini'] = not jeu.get_editor_property('Film')
    vu['apres'] = await photo()
    res[nom] = vu

try:
    await film('debut')
    res['presentation_avant'] = jeu.get_editor_property('Presentation')
    c.call_method('Coucher')  # pendant la présentation de la pièce : la vidéo doit attendre son tour
    await asyncio.sleep(0.5)
    pr.call_method('Passer')
    await asyncio.sleep(1.0)
    await film('coucher')
    c.call_method('Reveil')
    await asyncio.sleep(1.5)
    await film('reveil')
except Exception as e:
    res['ERREUR'] = str(e)[:500]
niveau.editor_request_end_play()
res
