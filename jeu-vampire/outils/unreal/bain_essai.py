# Essai en jeu du Bain de Sang : le Comte monte à la salle, prend son bain ; images à différents moments.
# Arrête la partie qu'il a lancée.
import asyncio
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
jeu, pr, bain = une('BP_Jeu'), une('BP_Presentations'), une('BP_Bain')
comte = unreal.GameplayStatics.get_player_character(monde, 0)
res = {}
def p():
    v = comte.get_actor_location()
    return [round(v.x), round(v.y), round(v.z)]
async def passer():
    calme = 0
    for _ in range(300):
        if jeu.get_editor_property('Presentation'):
            calme = 0
            pr.call_method('Passer')
        else:
            calme += 1
            if calme > 15:
                return
        await asyncio.sleep(0.1)
try:
    await passer()  # la vidéo du réveil et la présentation de la crypte
    comte.set_actor_location(unreal.Vector(-2200, 320, 660), False, True)
    await asyncio.sleep(1.0)
    await passer()  # la présentation de la salle
    await asyncio.sleep(0.8)
    res['devant'] = {'ou': p(), 'proche': bain.get_editor_property('Proche'), 'message': jeu.get_editor_property('Msg')}
    jeu.set_editor_property('Sang', 30.0)
    bain.call_method('Appui')
    debut = unreal.GameplayStatics.get_time_seconds(monde)
    for quand in (1.2, 5.6, 8.6, 10.4, 11.2, 13.1, 15.2):
        while unreal.GameplayStatics.get_time_seconds(monde) - debut < quand:
            await asyncio.sleep(0.02)
        tete = comte.mesh.get_socket_location('Head')
        res[str(quand)] = {'t': round(bain.get_editor_property('T'), 1), 'plan': bain.get_editor_property('Plan'),
                           'tete': [round(tete.x), round(tete.y), round(tete.z - 540)], 'joue': bain.get_editor_property('Joue')}
        unreal.SystemLibrary.execute_console_command(monde, 'Shot showui' if quand == 1.2 else 'Shot')
    for _ in range(80):
        if not bain.get_editor_property('Joue'):
            break
        await asyncio.sleep(0.1)
    await asyncio.sleep(1.0)
    res['apres'] = {'ou': p(), 'sang': round(jeu.get_editor_property('Sang')), 'presentation': jeu.get_editor_property('Presentation'),
                    'message': jeu.get_editor_property('Msg')}
    unreal.SystemLibrary.execute_console_command(monde, 'Shot')
    await asyncio.sleep(0.5)
    bain.call_method('Appui')
    await asyncio.sleep(0.3)
    res['encore'] = {'joue': bain.get_editor_property('Joue'), 'message': jeu.get_editor_property('Msg')}
finally:
    niveau.editor_request_end_play()
res
