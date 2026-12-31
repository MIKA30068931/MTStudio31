# Essai en jeu des sons : enregistre ce que joue la partie pendant qu'on fait arriver des événements. Arrête la partie qu'il a lancée.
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
jeu, pr, sons = une('BP_Jeu'), une('BP_Presentations'), une('BP_Sons')
comte = unreal.GameplayStatics.get_player_character(monde, 0)
res = {}
# la fenêtre n'a pas le focus pendant l'essai : Unreal couperait alors le son de la partie (rétabli à la fin)
unreal.SystemLibrary.execute_console_command(monde, 'au.DisableAppVolume 1')
try:
    for _ in range(300):  # la vidéo du réveil et la présentation de la pièce d'abord
        if not jeu.get_editor_property('Presentation'):
            break
        pr.call_method('Passer')
        await asyncio.sleep(0.1)
    boucles = ('Nuit', 'Traque', 'Vent', 'Grillons', 'Feu')
    res['jouent'] = {n: bool(sons.get_editor_property(n) and sons.get_editor_property(n).is_playing()) for n in boucles}
    unreal.AudioMixerLibrary.start_recording_output(monde, 40.0)
    debut = unreal.GameplayStatics.get_real_time_seconds(monde)
    def noter(nom):
        res[nom] = {'t': round(unreal.GameplayStatics.get_real_time_seconds(monde) - debut, 1),
                    **{n: round(sons.get_editor_property('V' + n), 2) for n in boucles}}
    async def marcher(duree, sens):
        fin = unreal.GameplayStatics.get_real_time_seconds(monde) + duree
        while unreal.GameplayStatics.get_real_time_seconds(monde) < fin:
            comte.add_movement_input(sens, 1.0, False)
            await asyncio.sleep(0.01)

    await asyncio.sleep(4.0); noter('crypte')
    await marcher(3.0, unreal.Vector(1, 0, 0)); noter('pas_dalles')
    jeu.call_method('Blesser', args=(10.0, 'Essai')); await asyncio.sleep(2.0); noter('coup')
    jeu.call_method('Gagner', args=(0,)); await asyncio.sleep(3.0); noter('sceau')
    jeu.call_method('Allumer', args=(2,)); await asyncio.sleep(2.0); noter('note')
    comte.set_actor_location(unreal.Vector(-5000, 0, 200), False, True)
    await asyncio.sleep(4.0); noter('dehors')
    await marcher(3.0, unreal.Vector(-1, 0, 0)); noter('pas_herbe')
    jeu.call_method('Transformer'); await asyncio.sleep(4.0); noter('chauve')
    jeu.call_method('Transformer'); await asyncio.sleep(2.0); noter('retour')
    unreal.AudioMixerLibrary.stop_recording_output(monde, unreal.AudioRecordingExportType.WAV_FILE, 'essai_sons', 'glencairn')
    await asyncio.sleep(2.0)
finally:
    unreal.SystemLibrary.execute_console_command(monde, 'au.DisableAppVolume 0')
    niveau.editor_request_end_play()
res
