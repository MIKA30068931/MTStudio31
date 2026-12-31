# Essai en jeu du Livre des Défis : ouvre le Livre, lance les quatre premières épreuves, mord les trois nobles,
# essaie les griffes et la domination, puis quitte. Images aux moments clés. Arrête la partie qu'il a lancée.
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
jeu, pr, d = une('BP_Jeu'), une('BP_Presentations'), une('BP_Defis')
comte = unreal.GameplayStatics.get_player_character(monde, 0)
res = {}
v = lambda n: d.get_editor_property(n)
def xyz(a):
    q = a.get_actor_location()
    return [round(q.x), round(q.y), round(q.z)]
def etat():
    return {'defi': v('Defi'), 'phase': v('Phase'), 'sang': round(jeu.get_editor_property('Sang')), 'obj': v('HObj'),
            'msg': jeu.get_editor_property('Msg'), 'res': v('ResTexte') if v('Phase') == 3 else ''}
def image(interface=True):
    unreal.SystemLibrary.execute_console_command(monde, 'Shot showui' if interface else 'Shot')
async def jusque(cond, limite=12.0):
    for _ in range(int(limite / 0.05)):
        if cond():
            return True
        await asyncio.sleep(0.05)
    return False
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
async def lancer(n):
    d.call_method('Lancer', args=(n,))
    await asyncio.sleep(2.0)
    image()
    await asyncio.sleep(0.4)
    d.call_method('Commencer')
    await asyncio.sleep(1.2)
    image()
    await asyncio.sleep(0.3)
def derriere(i, recul=90.0):
    q = v('Figs')[i].get_actor_location()
    a = math.radians(v('FCap')[i])
    comte.set_actor_location(unreal.Vector(q.x - math.cos(a) * recul, q.y - math.sin(a) * recul, q.z + 97), False, True)
try:
    await passer()
    res['depart'] = {'jouables': v('Jouables'), 'ou': xyz(comte)}
    d.call_method('ToucheL')
    await asyncio.sleep(0.5)
    image()
    await asyncio.sleep(0.4)
    d.call_method('FermerLivre')

    # 2. Sangs nobles
    await lancer(2)
    avant = [xyz(v('Figs')[i]) for i in (0, 1, 2, 15)]
    await asyncio.sleep(2.0)
    res['nobles'] = {'etat': etat(), 'comte': xyz(comte), 'avant': avant, 'apres': [xyz(v('Figs')[i]) for i in (0, 1, 2, 15)]}
    for k, i in enumerate((2, 0, 1)):
        jeu.set_editor_property('Sang', 70.0)
        derriere(i)
        await asyncio.sleep(0.12)
        d.call_method('ToucheE')
        pris = v('PriseFig')
        await asyncio.sleep(1.2)
        if k == 0:
            image()
        await jusque(lambda: v('PriseFig') < 0, 5.0)
        res[f'morsure{i}'] = {'pris': pris, 'mort': v('FM')[i], 'compte': v('Compte'), 'phase': v('Phase'), 'res': v('ResTexte')}
        if v('Phase') != 2:
            break
        await asyncio.sleep(0.6)
    if v('Phase') == 2 and v('ButActif'):
        b = v('But')
        comte.set_actor_location(unreal.Vector(b.x, b.y, b.z + 98), False, True)
        await jusque(lambda: v('Phase') == 3, 3.0)
    await asyncio.sleep(0.5)
    res['fin_nobles'] = etat()
    image()
    await asyncio.sleep(0.4)

    # 8. Pur jus
    await lancer(8)
    boss = v('Figs')[27]
    res['corvin'] = {'etat': etat(), 'comte': xyz(comte), 'boss': xyz(boss)}
    suite = []
    for k in range(16):
        jeu.set_editor_property('Sang', 100.0)
        if k >= 8:
            derriere(27, 180.0)
        await asyncio.sleep(0.45)
        d.call_method('ToucheE')
        suite.append([v('BMode'), xyz(boss), round(v('FPv')[27]), round(v('FEtou')[27], 1)])
        if k == 9:
            image()
    res['combat'] = suite
    res['apres_combat'] = etat()

    # 11. Domination
    await lancer(11)
    res['garnison'] = {'etat': etat(), 'comte': xyz(comte), 'hommes': [xyz(v('Figs')[i]) for i in range(14, 22)]}
    d.call_method('Hypnose')
    await asyncio.sleep(0.4)
    res['domine'] = {'hyp': [round(v('FHyp')[i], 1) for i in range(14, 22)], 'msg': jeu.get_editor_property('Msg')}
    await asyncio.sleep(3.0)
    image()
    await asyncio.sleep(5.0)
    res['melee'] = {'etat': etat(), 'morts': [v('FM')[i] for i in range(14, 22)], 'pv': [round(v('FPv')[i]) for i in range(14, 22)],
                    'cible': [v('FCible')[i] for i in range(14, 22)], 'hommes': [xyz(v('Figs')[i]) for i in range(14, 22)]}
    image()
    await asyncio.sleep(0.4)

    # 15. Le pieu
    await lancer(15)
    avant = [xyz(v('Figs')[i]) for i in (15, 16, 17, 18, 19, 21)]
    await asyncio.sleep(5.0)
    res['pieu'] = {'etat': etat(), 'comte': xyz(comte), 'avant': avant, 'apres': [xyz(v('Figs')[i]) for i in (15, 16, 17, 18, 19, 21)]}
    b = v('But')
    comte.set_actor_location(unreal.Vector(b.x, b.y, b.z + 98), False, True)
    await asyncio.sleep(1.0)
    res['fin_pieu'] = etat()

    d.call_method('Quitter')
    await asyncio.sleep(1.0)
    res['quitte'] = {'ou': xyz(comte), 'sang': round(jeu.get_editor_property('Sang')), 'en_defi': jeu.get_editor_property('EnDefi'),
                     'defi': v('Defi'), 'figurant_cache': v('Figs')[0].is_hidden() if hasattr(v('Figs')[0], 'is_hidden') else None}
    image()
    await asyncio.sleep(0.5)
finally:
    niveau.editor_request_end_play()
res
