# À lancer dans l'éditeur, après sons_creer.py : les cartes de la forêt, les matières des marques, la course et le coup
# des chasseurs, et le Blueprint BP_Faune (composants, variables). Relançable.
# Ensuite : bp_ecrire.py (écrit le graphe), puis faune_poser.py.
import asyncio, json, math
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL, ME = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary, unreal.MaterialEditingLibrary
D, F = '/Game/Glencairn/Jeu', '/Game/Glencairn/Faune'
outils = unreal.AssetToolsHelpers.get_asset_tools()
X0, Y0, CASE, NX, NY, PAS_SOL, HX, HY = -11300, -12000, 100, 226, 226, 200, 114, 114  # les mêmes que dans BP_Faune.py

# ---- la carte : 0 libre, 1 on n'y marche pas, 2 en plus on n'y voit pas au travers
grille = [0] * (NX * NY)
def marquer(i, j, v):
    if 0 <= i < NX and 0 <= j < NY and grille[j * NX + i] < v:
        grille[j * NX + i] = v
def zone(x1, y1, x2, y2, v):
    for j in range(int((y1 - Y0) // CASE), int((y2 - Y0) // CASE) + 1):
        for i in range(int((x1 - X0) // CASE), int((x2 - X0) // CASE) + 1):
            marquer(i, j, v)
for j in range(NY):
    for i in range(NX):
        x, y = X0 + (i + 0.5) * CASE, Y0 + (j + 0.5) * CASE
        if x < -11200 or x > 11200 or y < -11900 or y > 10500:  # bord du domaine
            marquer(i, j, 1)
for r in ((-3400, -3100, 3400, 2500), (4400, 3200, 9600, 7600), (-9000, 4800, -5800, 7800)):  # château, village, camp
    zone(*r, 1)
zone(-3000, -2800, 3000, 2200, 2)
troncs = 0
foret = json.load(open('C:/UnrealProjects/source_jeu/foret.json', encoding='utf-8'))
RAYONS = {'F00': 36, 'F02': 28, 'F04': 34, 'F10': 35, 'F11': 35}  # troncs, arbres morts, stèles (en cm, avant leur taille)
for sorte in foret['sortes']:
    if sorte['nom'] not in RAYONS:
        continue
    for p in sorte['places']:
        x, y, r = p[0] * 100, p[2] * 100, RAYONS[sorte['nom']] * p[7]
        troncs += 1
        for j in range(int((y - r - 45 - Y0) // CASE), int((y + r + 45 - Y0) // CASE) + 1):
            for i in range(int((x - r - 45 - X0) // CASE), int((x + r + 45 - X0) // CASE) + 1):
                if math.hypot(X0 + (i + 0.5) * CASE - x, Y0 + (j + 0.5) * CASE - y) < r + 45:
                    marquer(i, j, 1)
        if sorte['nom'] in ('F00', 'F02', 'F04'):
            marquer(int((x - X0) // CASE), int((y - Y0) // CASE), 2)

# ---- les hauteurs du sol, relevées sur le terrain du niveau
terrain = next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label() == 'T_terrain')
sol = terrain.get_components_by_class(unreal.StaticMeshComponent)[0]
haut, manques = [], 0
for j in range(HY):
    for i in range(HX):
        x, y = X0 + i * PAS_SOL, Y0 + j * PAS_SOL
        t = sol.line_trace_component(unreal.Vector(x, y, 6000), unreal.Vector(x, y, -6000), True, False, False)
        if t is None:
            manques += 1
        haut.append(0.0 if t is None else float(t[0].z))

# ---- le loch : sa nappe (44 x 36 m, à 40 cm) se voit partout où le sol passe dessous ; personne n'y va
for j in range(NY):
    for i in range(NX):
        x, y = X0 + (i + 0.5) * CASE, Y0 + (j + 0.5) * CASE
        if abs(x + 7400) < 2300 and abs(y + 4200) < 1900:
            u, v = (x - X0) / PAS_SOL, (y - Y0) / PAS_SOL
            a, b = int(u), int(v)
            coins = [haut[(b + q) * HX + a + p] for p in (0, 1) for q in (0, 1)]
            if min(coins) < 45:
                marquer(i, j, 1)

# ---- matières des marques (unies et lumineuses)
def actif(nom, dossier, classe, usine):
    chemin = f'{dossier}/{nom}'
    return unreal.load_asset(chemin) if lib.does_asset_exist(chemin) else outils.create_asset(nom, dossier, classe, usine)
marque = actif('M_Marque', F, unreal.Material, unreal.MaterialFactoryNew())
ME.delete_all_material_expressions(marque)
marque.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
marque.set_editor_property('used_with_instanced_static_meshes', True)
couleur = ME.create_material_expression(marque, unreal.MaterialExpressionVectorParameter, -300, 0)
couleur.set_editor_property('parameter_name', 'Couleur')
ME.connect_material_property(couleur, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
ME.recompile_material(marque)
lib.save_loaded_asset(marque, False)
def teinte(nom, rvb):
    mi = actif(f'MI_{nom}', F, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ME.set_material_instance_parent(mi, marque)
    ME.set_material_instance_vector_parameter_value(mi, 'Couleur', unreal.LinearColor(*rvb, 1.0))
    lib.save_loaded_asset(mi, False)
    return mi
teintes = {n: teinte(n, c) for n, c in (('orange', (3.0, 0.45, 0.02)), ('blanc', (6.0, 6.0, 6.0)), ('jaune', (3.0, 1.4, 0.05)),
                                       ('rouge', (4.0, 0.06, 0.03)), ('bois', (0.018, 0.009, 0.004)), ('fer', (0.06, 0.065, 0.075)))}
# les matières déjà là doivent accepter les copies multiples
matieres = {}
for n in ('M_Cone_Calme', 'M_Cone_Vu', 'M_Flamme_R'):
    m = unreal.load_asset(f'{D}/Matieres/{n}')
    if not m.get_editor_property('used_with_instanced_static_meshes'):
        m.set_editor_property('used_with_instanced_static_meshes', True)
        ME.recompile_material(m)
        lib.save_loaded_asset(m, False)
    matieres[n] = m

# ---- la course et le coup des chasseurs, repris des mouvements du Comte (même squelette, bassin plus haut)
P = unreal.AnimPoseExtensions
CHASSEUR, COMTE = '/Game/Glencairn/Persos/chasseur/chasseur/SkeletalMeshes/chasseur', '/Game/Glencairn/Comte/comte/SkeletalMeshes/comte'
maille = unreal.load_asset(CHASSEUR)
pose = P.get_anim_pose_at_time(unreal.load_asset(CHASSEUR + 'Idle'), 0.0, unreal.AnimPoseEvaluationOptions())
noms = [str(n) for n in P.get_bone_names(pose)]
def emprunter(nom):
    source = unreal.load_asset(COMTE + nom)
    duree = source.get_play_length()
    images = max(2, int(round(duree * 30)) + 1)
    pistes = {n: ([], [], []) for n in noms}
    for k in range(images):
        p = P.get_anim_pose_at_time(source, min(duree, k / 30), unreal.AnimPoseEvaluationOptions())
        connus = {str(n) for n in P.get_bone_names(p)}
        for n in noms:
            ref = P.get_ref_bone_pose(pose, n, unreal.AnimPoseSpaces.LOCAL)
            t = P.get_bone_pose(p, n, unreal.AnimPoseSpaces.LOCAL) if n in connus else ref
            q, rp = t.rotation, ref.translation
            if n == noms[0]:
                v, s = unreal.Vector(t.translation.x * 1.093, t.translation.y * 1.093, t.translation.z * 1.093), unreal.Vector(1, 1, 1)
            else:
                v, s = unreal.Vector(rp.x, rp.y, rp.z), ref.scale3d
            pistes[n][0].append(v)
            pistes[n][1].append(unreal.Quat(q.x, q.y, q.z, q.w))
            pistes[n][2].append(unreal.Vector(s.x, s.y, s.z))
    chemin = f'{F}/chasseur{nom}'
    if lib.does_asset_exist(chemin):
        anim = unreal.load_asset(chemin)
    else:
        f = unreal.AnimSequenceFactory()
        f.set_editor_property('target_skeleton', maille.get_editor_property('skeleton'))
        anim = outils.create_asset(f'chasseur{nom}', F, unreal.AnimSequence, f)
    c = anim.controller
    c.open_bracket(unreal.Text(nom), False)
    c.remove_all_bone_tracks(False)
    c.set_frame_rate(unreal.FrameRate(30, 1), False)
    c.set_number_of_frames(unreal.FrameNumber(images - 1), False)
    rates = [n for n in noms if not c.add_bone_curve(n, False) or not c.set_bone_track_keys(n, pistes[n][0], pistes[n][1], pistes[n][2], False)]
    c.close_bracket(False)
    lib.save_loaded_asset(anim, False)
    return rates
rates_anim = emprunter('Run') + emprunter('Punch')
await asyncio.sleep(0)

# ---- le Blueprint
T, ref, liste = BEL.get_basic_type_by_name, BEL.get_object_reference_type, BEL.get_array_type
struct = BEL.get_struct_type(unreal.Vector.static_struct())
jeu = unreal.load_asset(f'{D}/BP_Jeu')
chemin = f'{D}/BP_Faune'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Faune', D, unreal.Blueprint, f)

sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
bfl = unreal.SubobjectDataBlueprintFunctionLibrary
def composants():
    res = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = bfl.get_data(h)
        res[str(bfl.get_variable_name(d))] = (h, bfl.get_object(d))
    return res
def composant(nom, classe, **props):
    deja = composants()
    if nom not in deja:
        h, raison = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=deja['DefaultSceneRoot'][0], new_class=classe, blueprint_context=bp))
        assert bfl.get_object(bfl.get_data(h)) is not None, str(raison)
        sds.rename_subobject(h, unreal.Text(nom))
    o = composants()[nom][1]
    for k, v in props.items():
        o.set_editor_property(k, v)
    return o
forme = lambda n: unreal.load_asset(f'/Engine/BasicShapes/{n}')
anneau, cone = unreal.load_asset(f'{D}/Formes/formes/StaticMeshes/anneau'), unreal.load_asset(f'{D}/Formes/formes/StaticMeshes/cone')
for nom, m, mat in (('Manches', forme('Cylinder'), teintes['bois']), ('Flammes', forme('Sphere'), matieres['M_Flamme_R']),
                    ('Arbaletes', forme('Cube'), teintes['bois']), ('Arcs', forme('Cube'), teintes['fer']), ('Carreaux', forme('Cube'), teintes['fer']),
                    ('Vision', cone, matieres['M_Cone_Calme']), ('VisionVu', cone, matieres['M_Cone_Vu']),
                    ('SigneJaune', forme('Cube'), teintes['jaune']), ('SigneRouge', forme('Cube'), teintes['rouge']),
                    ('AnneauOrange', anneau, teintes['orange']), ('AnneauBlanc', anneau, teintes['blanc'])):
    o = composant(nom, unreal.InstancedStaticMeshComponent, static_mesh=m, override_materials=[mat])
    o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    o.set_editor_property('cast_shadow', False)
for h in range(4):
    composant(f'TLum{h}', unreal.PointLightComponent, intensity_units=unreal.LightUnits.CANDELAS, intensity=14.0, attenuation_radius=1100.0,
              light_color=unreal.Color(r=255, g=150, b=60, a=255), cast_shadows=False)

anim, son = ref(unreal.AnimationAsset), ref(unreal.SoundBase)
acteur = ref(unreal.Actor)
reel, entier, bool_ = T('real'), T('int'), T('bool')
simples = {'Joueur': ref(unreal.Character), 'Maitre': ref(jeu.generated_class()), 'Portee': ref(unreal.SoundAttenuation), 'PJ': struct,
           'HIdle': anim, 'HWalk': anim, 'HRun': anim, 'HPunch': anim, 'HDeath': anim,
           'SonLoup': son, 'SonGrogne': son, 'SonMorsure': son, 'SonAboie': son, 'SonCor': son, 'SonBois': son, 'SonSiffle': son, 'SonLame': son,
           'Z': reel, 'V': reel, 'Vit': reel, 'Hauteur': reel, 'Treve': reel, 'Horloge': reel, 'Pres': reel, 'EssaiX': reel, 'EssaiY': reel,
           'Reste': reel, 'Loin': reel, 'TEnCours': reel, 'DTorche': reel,
           'Case': entier, 'Vivants': entier, 'Premier': entier, 'Choisi': entier, 'Chef': entier, 'Prochain': entier, 'Retour': entier, 'EnCours': entier,
           'Charge': bool_, 'Trouve': bool_, 'Libre': bool_, 'Chauve': bool_, 'Dehors': bool_, 'Prevenu': bool_, 'Traque': bool_}
B, H, K = 19, 4, 8
listes = {  # nom : (type, valeurs de départ)
    'Grille': (entier, grille), 'Haut': (reel, haut), 'HLumiere': (ref(unreal.PointLightComponent), []),
    'Betes': (acteur, []), 'Chasseurs': (acteur, []), 'Meute': (entier, [-1] * B), 'Sang': (reel, [0.0] * B), 'Fuite': (reel, [0.0] * B),
    'Pas': (reel, [0.0] * B), 'Foulee': (reel, [1.0] * B), 'Phrase': (T('string'), [''] * B),
    'AIdle': (anim, []), 'AWalk': (anim, []), 'AGallop': (anim, []), 'AEat': (anim, []), 'ADeath': (anim, []),
    'Cap': (reel, [0.0] * B), 'Temps': (reel, [0.0] * B), 'Fuir': (reel, [0.0] * B), 'Souffle': (reel, [5.0] * B), 'Detour': (reel, [0.0] * B),
    'Sens': (reel, [0.0] * B), 'Etat': (entier, [0] * B), 'Anim': (entier, [-1] * B), 'Mort': (bool_, [False] * B), 'Bond': (entier, [0] * B),
    'TBond': (reel, [0.0] * B), 'Ronde': (reel, [1.0 if i % 2 else -1.0 for i in range(B)]),
    'Taille': (reel, [1.0] * B),
    'MChasse': (bool_, [False] * 2), 'MT': (reel, [0.0] * 2), 'MDelai': (reel, [0.0] * 2),
    'HCap': (reel, [0.0] * H), 'HI': (entier, [1] * H), 'HSens': (entier, [1] * H), 'HEtat': (entier, [0] * H), 'HSoupcon': (reel, [0.0] * H),
    'HPause': (reel, [0.0] * H), 'HPerdu': (reel, [0.0] * H), 'HRecharge': (reel, [2.0] * H), 'HVisee': (reel, [0.0] * H), 'HCoup': (reel, [0.0] * H),
    'HMort': (bool_, [False] * H), 'HT': (reel, [0.0] * H), 'HDetour': (reel, [0.0] * H), 'HCote': (reel, [0.0] * H), 'HBut': (struct, [unreal.Vector()] * H),
    'HLass': (reel, [0.0] * H), 'HAnim': (entier, [-1] * H), 'Route': (struct, []), 'RouteDebut': (entier, [0, 4, 7, 10]), 'RouteNb': (entier, [4, 3, 3, 3]),
    'BPos': (struct, [unreal.Vector()] * K), 'BVit': (struct, [unreal.Vector()] * K), 'BVie': (reel, [0.0] * K),
}
voulues = dict(simples)
voulues.update({n: liste(t) for n, (t, v) in listes.items()})
deja = [str(n) for n in BEL.list_member_variable_names(bp)]
rates = [n for n, t in voulues.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]
# ce que faune_poser.py règle sur l'acteur posé dans le niveau
for n in ('Betes', 'Chasseurs', 'Meute', 'Sang', 'Fuite', 'Pas', 'Foulee', 'Phrase', 'AIdle', 'AWalk', 'AGallop', 'AEat', 'ADeath'):
    BEL.set_blueprint_variable_instance_editable(bp, n, True)
BEL.compile_blueprint(bp)

# les rondes des chasseurs (sentiers de la forêt) ; un point pris dans un obstacle glisse jusqu'à la case libre la plus proche
def libre(x, y):
    return grille[int((y - Y0) // CASE) * NX + int((x - X0) // CASE)] == 0
def degager(x, y):
    for r in range(0, 1500, 50):
        for a in range(0, 360, 20):
            u, v = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
            if libre(u, v):
                return unreal.Vector(u, v, 0)
    return unreal.Vector(x, y, 0)
RONDES = [(-44, 30), (-46, 6), (-46, -34), (-24, -42), (22, 48), (30, 78), (14, 98), (34, -42), (52, -20), (50, 14), (-62, -5), (-70, -8), (-98, 4)]
listes['Route'] = (struct, [degager(x * 100, z * 100) for x, z in RONDES])

cdo = unreal.get_default_object(bp.generated_class())
for n, (t, v) in listes.items():
    if v:
        cdo.set_editor_property(n, v)
persos = '/Game/Glencairn/Persos/chasseur/chasseur/SkeletalMeshes/chasseur'
for n, a in (('HIdle', persos + 'Idle'), ('HWalk', persos + 'Walk'), ('HDeath', persos + 'Death__fall_backward_'), ('HRun', f'{F}/chasseurRun'), ('HPunch', f'{F}/chasseurPunch')):
    cdo.set_editor_property(n, unreal.load_asset(a))
S = '/Game/Glencairn/Sons'
for n, f in (('SonLoup', 'loup0'), ('SonGrogne', 'grogne0'), ('SonMorsure', 'morsure0'), ('SonAboie', 'aboie0'), ('SonCor', 'cor'), ('SonBois', 'bois'),
             ('SonSiffle', 'siffle'), ('SonLame', 'lame'), ('Portee', 'SA_Lointain')):
    a = unreal.load_asset(f'{S}/{f}')
    assert a, f
    cdo.set_editor_property(n, a)
cdo.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(bp, False)
{'troncs': troncs, 'cases_bloquees': sum(1 for v in grille if v), 'sol': [round(min(haut)), round(max(haut)), manques], 'variables_rates': rates, 'anims_rates': rates_anim[:5]}
