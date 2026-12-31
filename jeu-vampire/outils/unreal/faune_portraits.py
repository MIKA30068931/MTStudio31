# Photos en jeu des bêtes, le Comte caché : pour juger leur taille et leur pelage. Arrête la partie qu'il a lancée.
import asyncio, math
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
jeu, pr, faune = une('BP_Jeu'), une('BP_Presentations'), une('BP_Faune')
comte = unreal.GameplayStatics.get_player_character(monde, 0)
pc = unreal.GameplayStatics.get_player_controller(monde, 0)
def libre(x, y):
    faune.call_method('Tester', args=(float(x), float(y)))
    return faune.get_editor_property('Case') == 0
res = []
try:
    # une bête restée sur une case interdite au lever de rideau : on essaie de la déplacer, et on dit pourquoi pas
    for i, b in enumerate(faune.get_editor_property('Betes')):
        p = b.get_actor_location()
        faune.call_method('Tester', args=(p.x, p.y))
        case = faune.get_editor_property('Case')
        if case:
            faune.call_method('Placer', args=(i,))
            q = b.get_actor_location()
            res.append(('deplacee', b.get_actor_label(), 'case', case, 'trouve', faune.get_editor_property('Trouve'),
                        [round(p.x), round(p.y)], [round(q.x), round(q.y)]))
    calme = 0
    for _ in range(300):
        if jeu.get_editor_property('Presentation'):
            calme = 0
            pr.call_method('Passer')
        else:
            calme += 1
            if calme > 15:
                break
        await asyncio.sleep(0.1)
    betes = faune.get_editor_property('Betes')
    comte.set_actor_hidden_in_game(True)
    for i, d in ((0, 420), (4, 380), (10, 330), (14, 350)):
        p = betes[i].get_actor_location()
        for angle in range(0, 360, 20):
            dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            if all(libre(p.x + r * dx, p.y + r * dy) for r in range(80, d + 250, 60)):
                break
        comte.set_actor_location(unreal.Vector(p.x + d * dx, p.y + d * dy, p.z + 100), False, True)
        pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-14, yaw=math.degrees(math.atan2(-dy, -dx))))
        await asyncio.sleep(0.7)
        unreal.SystemLibrary.execute_console_command(monde, 'Shot')
        await asyncio.sleep(0.3)
        res.append((betes[i].get_actor_label(), round(p.x), round(p.y), round(p.z)))
    comte.set_actor_hidden_in_game(False)
    eau = []
    for b in betes:
        p = b.get_actor_location()
        faune.call_method('Tester', args=(p.x, p.y))
        if faune.get_editor_property('Case'):
            eau.append(b.get_actor_label())
    res.append(('sur une case interdite', eau))
finally:
    niveau.editor_request_end_play()
res
