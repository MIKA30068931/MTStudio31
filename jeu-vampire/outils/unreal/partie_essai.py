# Essai en jeu de la carte, de la sauvegarde et de la caméra « guet » du défi 11. Images aux moments clés.
# Arrête les parties qu'il a lancées. Attention : il écrit une sauvegarde puis l'efface (« nouvelle partie ») ;
# mettre de côté Saved/SaveGames avant, le remettre après.
import asyncio
niveau = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert not niveau.is_in_play_in_editor(), 'une partie est deja en cours'
assert not unreal.GameplayStatics.does_save_game_exist('Glencairn_Partie', 0), 'une sauvegarde existe déjà'
res = {}

def monde():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
def une(n):
    return unreal.GameplayStatics.get_actor_of_class(monde(), unreal.load_asset(f'/Game/Glencairn/Jeu/{n}').generated_class())
def comte():
    return unreal.GameplayStatics.get_player_character(monde(), 0)
def xyz(q):
    return [round(q.x), round(q.y), round(q.z)]
def camera():
    return xyz(unreal.GameplayStatics.get_player_camera_manager(monde(), 0).get_camera_location())
def lire(o, *noms):
    return {n: o.get_editor_property(n) for n in noms}
async def image():
    unreal.SystemLibrary.execute_console_command(monde(), 'Shot showui')
    await asyncio.sleep(0.6)
async def calme(limite=40.0):
    # passe les présentations de salle et attend la fin des cinématiques
    suite = 0
    for _ in range(int(limite / 0.1)):
        jeu, pr = une('BP_Jeu'), une('BP_Presentations')
        if jeu.get_editor_property('Presentation'):
            pr.call_method('Passer')
            suite = 0
        elif jeu.get_editor_property('Film'):
            suite = 0
        else:
            suite += 1
            if suite > 25:
                return True
        await asyncio.sleep(0.1)
    return False
async def aller(x, y, z):
    comte().set_actor_location(unreal.Vector(x, y, z), False, True)
    await asyncio.sleep(0.3)
    await calme()
async def lancer_partie():
    niveau.editor_request_begin_play()
    for _ in range(300):
        if niveau.is_in_play_in_editor() and monde():
            break
        await asyncio.sleep(0.1)
    await asyncio.sleep(1.5)
    await calme()
async def finir_partie():
    niveau.editor_request_end_play()
    for _ in range(100):
        if not niveau.is_in_play_in_editor():
            break
        await asyncio.sleep(0.1)
    await asyncio.sleep(1.0)

try:
    await lancer_partie()
    p = une('BP_Partie')
    res['depart'] = {'comte': xyz(comte().get_actor_location()), **lire(p, 'Pret', 'MapMode')}
    await image()
    p.call_method('Basculer')
    await aller(0.0, -1600.0, 100.0)
    await image()
    p.call_method('Basculer')
    p.call_method('Basculer')
    await aller(-600.0, 4200.0, 250.0)
    await image()
    p.call_method('Basculer')
    await image()
    p.call_method('Basculer')
    p.call_method('Basculer')
    await aller(-2100.0, -450.0, 640.0)
    await image()

    jeu = une('BP_Jeu')
    jeu.call_method('Gagner', args=(0,))
    jeu.call_method('Gagner', args=(2,))
    jeu.set_editor_property('Sang', 77.0)
    await asyncio.sleep(1.5)
    p.call_method('Sauver')
    res['sauve'] = {'existe': unreal.GameplayStatics.does_save_game_exist('Glencairn_Partie', 0),
                    'pos': xyz(p.get_editor_property('Pos')), **lire(p, 'PosOk', 'Lacet')}
    await finir_partie()

    await lancer_partie()
    p, jeu = une('BP_Partie'), une('BP_Jeu')
    res['retour'] = {'comte': xyz(comte().get_actor_location()), 'sceaux': list(jeu.get_editor_property('Sceaux')),
                     'nb': jeu.get_editor_property('NbSceaux'), 'sang': round(jeu.get_editor_property('Sang')),
                     'gardes_a_terre': list(jeu.get_editor_property('GMort')), 'msg': jeu.get_editor_property('Msg'),
                     'vues': list(une('BP_Presentations').get_editor_property('Vu')).count(True)}
    await image()

    d = une('BP_Defis')
    d.call_method('Lancer', args=(11,))
    await asyncio.sleep(2.0)
    d.call_method('Commencer')
    await asyncio.sleep(1.5)
    res['guet'] = {'comte': xyz(comte().get_actor_location()), 'camera': camera(), 'phase': d.get_editor_property('Phase')}
    await image()
    d.call_method('Hypnose')
    await asyncio.sleep(2.5)
    await image()
    d.call_method('Quitter')
    await asyncio.sleep(1.5)
    res['apres_defi'] = {'comte': xyz(comte().get_actor_location()), 'camera': camera()}

    p.call_method('Nouvelle')
    await asyncio.sleep(0.3)
    res['premier_n'] = {'msg': jeu.get_editor_property('Msg'), 'existe': unreal.GameplayStatics.does_save_game_exist('Glencairn_Partie', 0)}
    p.call_method('Nouvelle')
    await asyncio.sleep(4.0)
    await calme()
    jeu = une('BP_Jeu')
    res['nouvelle'] = {'nb': jeu.get_editor_property('NbSceaux'), 'comte': xyz(comte().get_actor_location()),
                       'existe': unreal.GameplayStatics.does_save_game_exist('Glencairn_Partie', 0)}
finally:
    await finir_partie()
res
