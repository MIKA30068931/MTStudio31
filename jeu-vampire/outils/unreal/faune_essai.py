# Essai en jeu de la forêt vivante : errance, fuite, morsure, meute, chasseurs. Prend des images et arrête la partie
# qu'il a lancée.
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
jeu, pr, faune, sons = une('BP_Jeu'), une('BP_Presentations'), une('BP_Faune'), une('BP_Sons')
comte = unreal.GameplayStatics.get_player_character(monde, 0)
pc = unreal.GameplayStatics.get_player_controller(monde, 0)
lire = faune.get_editor_property
res = {}

def pos(a):
    p = a.get_actor_location()
    return [round(p.x), round(p.y), round(p.z)]
def sol(x, y):
    faune.call_method('Sol', args=(float(x), float(y)))
    return lire('Z')
def aller(x, y, vers=None):
    comte.set_actor_location(unreal.Vector(x, y, sol(x, y) + 100), False, True)
    if vers:
        cap = math.degrees(math.atan2(vers[1] - y, vers[0] - x))
        comte.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=cap), True)
        pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-12, yaw=cap))
def photo():
    unreal.SystemLibrary.execute_console_command(monde, 'Shot')
async def portrait(a, d):
    # le Comte caché, la caméra regarde la bête par le côté, là où aucun tronc ne la masque
    p = a.get_actor_location()
    for angle in range(0, 360, 20):
        dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        if all(libre(p.x + r * dx, p.y + r * dy) for r in range(80, d + 250, 60)):
            break
    comte.set_actor_hidden_in_game(True)
    aller(p.x + d * dx, p.y + d * dy, (p.x, p.y))
    await asyncio.sleep(0.5)
    photo()
    await asyncio.sleep(0.3)
    comte.set_actor_hidden_in_game(False)
async def attendre(d, soigner=True):
    for _ in range(int(d * 10)):
        if soigner and jeu.get_editor_property('Sang') < 50:
            jeu.set_editor_property('Sang', 90.0)
        await asyncio.sleep(0.1)
def libre(x, y):
    faune.call_method('Tester', args=(float(x), float(y)))
    return lire('Case') == 0

try:
    calme = 0
    for _ in range(300):  # la vidéo du réveil puis la présentation de la pièce d'abord
        if jeu.get_editor_property('Presentation'):
            calme = 0
            pr.call_method('Passer')
        else:
            calme += 1
            if calme > 15:
                break
        await asyncio.sleep(0.1)
    betes, chasseurs = lire('Betes'), lire('Chasseurs')
    # 1. au loin, chacun vit sa vie
    avant_b, avant_h = [pos(a) for a in betes], [pos(a) for a in chasseurs]
    await attendre(14.0)
    res['errance'] = {'betes_qui_bougent': sum(1 for a, p in zip(betes, avant_b) if math.dist(pos(a)[:2], p[:2]) > 30),
                      'chasseurs_qui_bougent': sum(1 for a, p in zip(chasseurs, avant_h) if math.dist(pos(a)[:2], p[:2]) > 100),
                      'etats': list(lire('Etat')), 'ecart_sol': [round(pos(a)[2] - sol(*pos(a)[:2])) for a in betes[:6]]}
    await portrait(betes[0], 250)
    await portrait(betes[4], 250)
    await portrait(betes[10], 200)
    await portrait(betes[14], 250)
    await portrait(chasseurs[1], 300)
    await attendre(1.0)
    # 2. un cerf : on marche vers lui, il fuit
    cerf = betes[0]
    c = pos(cerf)
    for d, a in ((700, a) for a in range(0, 360, 30)):
        x, y = c[0] + d * math.cos(math.radians(a)), c[1] + d * math.sin(math.radians(a))
        if libre(x, y):
            break
    aller(x, y, c)
    await attendre(0.6)
    d0 = math.dist(pos(cerf)[:2], pos(comte)[:2])
    for i in range(200):
        p, q = cerf.get_actor_location(), comte.get_actor_location()
        comte.add_movement_input(unreal.Vector(p.x - q.x, p.y - q.y, 0).normal(), 1.0, False)
        await asyncio.sleep(0.01)
    photo()
    res['cerf'] = {'distance_avant': round(d0), 'apres_2s': round(math.dist(pos(cerf)[:2], pos(comte)[:2])), 'fuit': round(lire('Fuir')[0], 1)}
    # 3. morsure d'une biche
    biche = betes[4]
    b = pos(biche)
    aller(b[0] - 150, b[1], b)
    jeu.set_editor_property('Sang', 40.0)
    await asyncio.sleep(0.1)
    faune.call_method('Mordre')
    await attendre(0.8, False)
    photo()
    res['morsure'] = {'morte': lire('Mort')[4], 'sang': round(jeu.get_editor_property('Sang')), 'message': jeu.get_editor_property('Msg')}
    # 4. la meute
    jeu.set_editor_property('Sang', 100.0)
    loup = betes[14]
    l = pos(loup)
    for a in range(0, 360, 30):
        x, y = l[0] + 450 * math.cos(math.radians(a)), l[1] + 450 * math.sin(math.radians(a))
        if libre(x, y):
            break
    aller(x, y, l)
    await attendre(1.5, False)
    res['meute'] = {'en_chasse': list(lire('MChasse')), 'distances': [round(math.dist(pos(a)[:2], pos(comte)[:2])) for a in betes[14:17]]}
    photo()
    sang, bonds = jeu.get_editor_property('Sang'), 0
    for i in range(80):
        await asyncio.sleep(0.1)
        if 1 in list(lire('Bond'))[14:17]:
            bonds += 1
        if i in (25, 55):
            photo()
    res['meute'].update({'traque': lire('Traque'), 'bonds_vus': bonds, 'sang_perdu': round(sang - jeu.get_editor_property('Sang')),
                         'musique': round(sons.get_editor_property('VTraque'), 2)})
    # on les mord un à un
    jeu.set_editor_property('Sang', 60.0)
    for i in (14, 15):
        w = pos(betes[i])
        aller(w[0] - 120, w[1], w)
        await asyncio.sleep(0.1)
        faune.call_method('Mordre')
        await attendre(0.3, False)
    res['meute'].update({'morts': list(lire('Mort'))[14:17], 'chasse_apres': list(lire('MChasse'))})
    # 5. un chasseur : de face, il repère, donne l'alerte et tire
    jeu.set_editor_property('Sang', 100.0)
    h = chasseurs[0]
    q, cap = pos(h), lire('HCap')[0]
    for d, ecart in ((d, e) for d in (900, 700, 500) for e in (0, 20, -20)):
        x, y = q[0] + d * math.cos(math.radians(cap + ecart)), q[1] + d * math.sin(math.radians(cap + ecart))
        if libre(x, y):
            break
    aller(x, y, q)
    await attendre(0.4)
    photo()
    res['chasseur'] = {'soupcon': round(lire('HSoupcon')[0], 2), 'libre': lire('Libre')}
    tirs, sang = 0, jeu.get_editor_property('Sang')
    for i in range(70):
        await asyncio.sleep(0.1)
        tirs += any(v > 0 for v in lire('BVie'))
        if i in (8, 20, 45):
            pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-10, yaw=math.degrees(math.atan2(pos(h)[1] - y, pos(h)[0] - x))))
            photo()
    res['chasseur'].update({'etat': list(lire('HEtat')), 'anim': list(lire('HAnim')), 'traits_en_vol': tirs, 'sang_perdu': round(sang - jeu.get_editor_property('Sang')),
                            'distance': round(math.dist(pos(h)[:2], pos(comte)[:2])), 'musique': round(sons.get_editor_property('VTraque'), 2)})
    # 6. rentré au château, il perd la trace
    comte.set_actor_location(unreal.Vector(0, 1500, 100), False, True)
    await attendre(3.0)
    res['abri'] = {'etat': list(lire('HEtat')), 'traque': lire('Traque')}
    # 7. surpris de dos : la morsure mise en scène
    h = chasseurs[2]
    q, cap = pos(h), lire('HCap')[2]
    aller(q[0] - 140 * math.cos(math.radians(cap)), q[1] - 140 * math.sin(math.radians(cap)), q)
    jeu.set_editor_property('Sang', 50.0)
    await asyncio.sleep(0.05)  # le temps que la forêt voie où l'on est
    faune.call_method('Mordre')
    await attendre(3.0, False)
    photo()
    res['de_dos'] = {'mise_en_scene': jeu.get_editor_property('Presentation'), 'en_cours': lire('EnCours')}
    for _ in range(300):
        if lire('EnCours') < 0:
            break
        await asyncio.sleep(0.1)
    await attendre(2.5, False)
    photo()
    res['de_dos'].update({'mort': lire('HMort')[2], 'sang': round(jeu.get_editor_property('Sang')), 'message': jeu.get_editor_property('Msg')})
    await asyncio.sleep(1.0)
finally:
    niveau.editor_request_end_play()
res
