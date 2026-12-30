# Essai dans l'éditeur : joue l'orgue, photographie les plans, se relève, vérifie que tout est rendu. Arrête la partie qu'il a lancée.
import glob
niveau = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not niveau.is_in_play_in_editor(), 'une partie est deja en cours'
niveau.editor_request_begin_play()
for _ in range(300):
    if niveau.is_in_play_in_editor():
        break
    await asyncio.sleep(0.1)
await asyncio.sleep(3)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
perso = unreal.GameplayStatics.get_player_character(monde, 0)
pc = unreal.GameplayStatics.get_player_controller(monde, 0)
une = lambda n: unreal.GameplayStatics.get_actor_of_class(monde, unreal.load_asset(f'/Game/Glencairn/Jeu/{n}').generated_class())
m, c, pr, org = une('BP_Jeu'), une('BP_Ciel'), une('BP_Presentations'), une('BP_Orgue')
mouv = perso.get_component_by_class(unreal.CharacterMovementComponent)
corps = perso.get_component_by_class(unreal.SkeletalMeshComponent)
dossier = unreal.Paths.convert_relative_path_to_full(unreal.Paths.screen_shot_dir())
res = {}

def etat():
    p = perso.get_actor_location()
    son = org.get_editor_property('Son') if org else None
    return {'carte': str(m.get_editor_property('CarteNom')), 'cinema': m.get_editor_property('Presentation'), 'vue': pc.get_view_target().get_actor_label(),
            'position': [round(p.x), round(p.y), round(p.z)], 'marche': str(mouv.get_editor_property('movement_mode')).split('.')[-1][:12],
            'animation': str(corps.get_editor_property('animation_mode')).split('.')[-1][:20], 'son': bool(son and son.is_playing())}

async def photo():
    avant = set(glob.glob(dossier + '**/*.png', recursive=True))
    unreal.SystemLibrary.execute_console_command(monde, 'Shot showui')
    for _ in range(40):
        await asyncio.sleep(0.1)
        neuves = set(glob.glob(dossier + '**/*.png', recursive=True)) - avant
        if neuves:
            return sorted(neuves)[-1].replace('\\', '/').split('/')[-1]

async def jusqua(t):
    for _ in range(900):
        if org.get_editor_property('T') >= t or not org.get_editor_property('Joue'):
            return
        await asyncio.sleep(0.05)

try:
    c.set_editor_property('Heure', 23.0)
    pr.call_method('Passer')
    pr.call_method('Basculer')
    perso.set_actor_location(unreal.Vector(2560, 560, 635), False, True)
    await asyncio.sleep(1.5)
    res['pres_de_l_orgue'] = etat()
    res['photo_invite'] = await photo()
    org.call_method('Appui')
    res['debut'] = etat()
    for t in (3.0, 9.0, 17.0, 26.0, 34.0):
        await jusqua(t)
        res[f'photo_{int(t)}s'] = await photo()
    res['pendant'] = etat()
    org.call_method('Appui')
    await asyncio.sleep(1.2)
    res['releve'] = etat()
    org.call_method('Appui')
    await jusqua(2.0)
    res['reprise'] = etat()
    for _ in range(1000):
        if not org.get_editor_property('Joue'):
            break
        await asyncio.sleep(0.05)
    await asyncio.sleep(1.2)
    res['fin_seule'] = etat()
except Exception as e:
    res['ERREUR'] = str(e)[:500]
niveau.editor_request_end_play()
res
