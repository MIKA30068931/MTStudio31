# À lancer dans l'éditeur, avant bp_ecrire.py : les matières des défis, les teintes des costumes et le Blueprint
# BP_Defis (composants, variables). Ajoute aussi BP_Jeu.EnDefi. Relançable.
import asyncio
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
lib, BEL, ME = unreal.EditorAssetLibrary, unreal.BlueprintEditorLibrary, unreal.MaterialEditingLibrary
D, F = '/Game/Glencairn/Jeu', '/Game/Glencairn/Defis'
outils = unreal.AssetToolsHelpers.get_asset_tools()
N = 28

def actif(nom, dossier, classe, usine):
    chemin = f'{dossier}/{nom}'
    return unreal.load_asset(chemin) if lib.does_asset_exist(chemin) else outils.create_asset(nom, dossier, classe, usine)

# ---- matières : une pleine (éclairée) pour le décor, une lumineuse pour les marques
plein = actif('M_Defi_Uni', F, unreal.Material, unreal.MaterialFactoryNew())
ME.delete_all_material_expressions(plein)
plein.set_editor_property('used_with_instanced_static_meshes', True)
coul = ME.create_material_expression(plein, unreal.MaterialExpressionVectorParameter, -300, 0)
coul.set_editor_property('parameter_name', 'Couleur')
rug = ME.create_material_expression(plein, unreal.MaterialExpressionScalarParameter, -300, 200)
rug.set_editor_property('parameter_name', 'Rugosite')
rug.set_editor_property('default_value', 0.9)
ME.connect_material_property(coul, '', unreal.MaterialProperty.MP_BASE_COLOR)
ME.connect_material_property(rug, '', unreal.MaterialProperty.MP_ROUGHNESS)
ME.recompile_material(plein)
lib.save_loaded_asset(plein, False)

def instance_de(nom, parent, couleur, param='Couleur'):
    mi = actif(nom, F, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ME.set_material_instance_parent(mi, parent)
    ME.set_material_instance_vector_parameter_value(mi, param, unreal.LinearColor(*couleur, 1.0))
    lib.save_loaded_asset(mi, False)
    return mi

matieres = {n: instance_de(f'MI_{n}', plein, c) for n, c in (
    ('bois', (0.05, 0.024, 0.01)), ('pierre', (0.12, 0.11, 0.12)), ('fer', (0.05, 0.055, 0.065)), ('rideau', (0.09, 0.004, 0.01)),
    ('velours', (0.12, 0.006, 0.014)), ('vase', (0.03, 0.08, 0.2)), ('huile', (0.012, 0.008, 0.004)), ('herbe', (0.045, 0.09, 0.02)),
    ('or', (0.6, 0.38, 0.06)))}
# les auras des portes et l'eau de l'écluse : lumineuses et transparentes
voile = actif('M_Aura', F, unreal.Material, unreal.MaterialFactoryNew())
ME.delete_all_material_expressions(voile)
voile.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
voile.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
voile.set_editor_property('two_sided', True)
voile.set_editor_property('used_with_instanced_static_meshes', True)
teinte_voile = ME.create_material_expression(voile, unreal.MaterialExpressionVectorParameter, -300, 0)
teinte_voile.set_editor_property('parameter_name', 'Couleur')
opacite = ME.create_material_expression(voile, unreal.MaterialExpressionScalarParameter, -300, 200)
opacite.set_editor_property('parameter_name', 'Opacite')
opacite.set_editor_property('default_value', 0.28)
ME.connect_material_property(teinte_voile, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
ME.connect_material_property(opacite, '', unreal.MaterialProperty.MP_OPACITY)
ME.recompile_material(voile)
lib.save_loaded_asset(voile, False)
marque = unreal.load_asset('/Game/Glencairn/Jeu/BP_Jeu') and unreal.load_asset('/Game/Glencairn/Faune/M_Marque')
lumi = {n: instance_de(f'MI_marque_{n}', marque, c) for n, c in (
    ('or', (4.0, 1.9, 0.15)), ('rouge', (4.0, 0.08, 0.04)), ('violet', (2.2, 0.25, 4.0)), ('jaune', (3.0, 1.4, 0.05)),
    ('bleu', (0.4, 1.4, 4.0)), ('os', (0.7, 0.65, 0.55)), ('repere', (3.0, 1.2, 0.08)))}
aura_or, eau = instance_de('MI_aura_or', voile, (2.4, 1.6, 0.25)), instance_de('MI_eau', voile, (0.06, 0.22, 0.38))

# ---- les costumes teints : une instance par couleur de la matière d'origine
PERSOS = '/Game/Glencairn/Persos'
def teinte(perso, matiere, nom, couleur):
    parent = unreal.load_asset(f'{PERSOS}/{perso}/{perso}/Materials/{matiere}')
    assert parent, (perso, matiere)
    return instance_de(f'T_{nom}_{matiere}', parent, couleur, 'BaseColorFactor')
HABITS = {'duc': (0.015, 0.03, 0.22), 'alchimiste': (0.012, 0.12, 0.05), 'inquisiteur': (0.55, 0.5, 0.4), 'noir': (0.012, 0.012, 0.016),
          'lie': (0.16, 0.008, 0.03), 'prune': (0.07, 0.03, 0.11), 'ocre': (0.22, 0.11, 0.02), 'canard': (0.008, 0.08, 0.1)}
for nom, c in HABITS.items():
    teinte('noble', 'Habit', nom, c)
ROBES = {'rouge': (0.18, 0.006, 0.013), 'bleue': (0.012, 0.03, 0.2), 'verte': (0.01, 0.1, 0.045), 'or': (0.45, 0.25, 0.03), 'violette': (0.09, 0.015, 0.15), 'noire': (0.012, 0.01, 0.014)}
for nom, c in ROBES.items():
    teinte('dame', 'Robe', nom, c)
GILETS = {'capitaine': (2.6, 1.5, 0.35), 'soldat': (1.6, 0.12, 0.1), 'milice': (0.2, 0.35, 1.3), 'pillard': (0.55, 0.42, 0.28)}
for nom, c in GILETS.items():
    teinte('chasseur', 'Cuir_de_gilet', nom, c)

# ---- la variable qui met le jeu libre en pause
T, ref, liste = BEL.get_basic_type_by_name, BEL.get_object_reference_type, BEL.get_array_type
jeu = unreal.load_asset(f'{D}/BP_Jeu')
if 'EnDefi' not in [str(n) for n in BEL.list_member_variable_names(jeu)]:
    assert BEL.add_member_variable(jeu, 'EnDefi', T('bool'))
    BEL.compile_blueprint(jeu)
    lib.save_loaded_asset(jeu, False)
await asyncio.sleep(0)

# ---- le Blueprint
chemin = f'{D}/BP_Defis'
if lib.does_asset_exist(chemin):
    bp = unreal.load_asset(chemin)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', unreal.Actor)
    bp = outils.create_asset('BP_Defis', D, unreal.Blueprint, f)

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
calme, vu = unreal.load_asset(f'{D}/Matieres/M_Cone_Calme'), unreal.load_asset(f'{D}/Matieres/M_Cone_Vu')
brume = unreal.load_asset('/Game/Glencairn/Bain/M_Vapeur')
assert brume, 'M_Vapeur'
if not brume.get_editor_property('used_with_instanced_static_meshes'):
    brume.set_editor_property('used_with_instanced_static_meshes', True)
    ME.recompile_material(brume)
    lib.save_loaded_asset(brume, False)
flambe = unreal.load_asset('/Game/Maps/Materials/M_Flamme')
assert flambe, 'M_Flamme'
if not flambe.get_editor_property('used_with_instanced_static_meshes'):
    flambe.set_editor_property('used_with_instanced_static_meshes', True)
    ME.recompile_material(flambe)
    lib.save_loaded_asset(flambe, False)
AUCUNE, BLOQUE, VUE = 'aucune', 'bloque', 'vue'
for nom, maille, mat, collision, ombre in (
        ('IBois', forme('Cube'), matieres['bois'], BLOQUE, True), ('IPierre', forme('Cube'), matieres['pierre'], BLOQUE, True),
        ('IFer', forme('Cube'), matieres['fer'], BLOQUE, True), ('IRideau', forme('Cube'), matieres['rideau'], VUE, True),
        ('IVelours', forme('Cube'), matieres['velours'], AUCUNE, False), ('IVase', forme('Cylinder'), matieres['vase'], AUCUNE, True),
        ('IColonne', forme('Cylinder'), matieres['pierre'], BLOQUE, True),
        ('ICone', cone, calme, AUCUNE, False), ('IConeVu', cone, vu, AUCUNE, False), ('ISigne', forme('Cube'), lumi['jaune'], AUCUNE, False),
        ('IDort', forme('Sphere'), lumi['bleu'], AUCUNE, False), ('IGemOr', forme('Cube'), lumi['or'], AUCUNE, False),
        ('IGemRouge', forme('Cube'), lumi['rouge'], AUCUNE, False), ('IGemViolet', forme('Cube'), lumi['violet'], AUCUNE, False),
        ('IRepere', anneau, lumi['repere'], AUCUNE, False), ('ITraits', forme('Cube'), lumi['os'], AUCUNE, False),
        ('IBrume', forme('Sphere'), brume, AUCUNE, False), ('IHerse', forme('Cube'), matieres['fer'], BLOQUE, True),
        ('IFlamme', forme('Sphere'), flambe, AUCUNE, False), ('IAura', forme('Cube'), aura_or, AUCUNE, False),
        ('IEau', forme('Cube'), eau, AUCUNE, False), ('IHuile', forme('Cylinder'), matieres['huile'], AUCUNE, False),
        ('IRond', anneau, lumi['violet'], AUCUNE, False), ('IRondB', anneau, lumi['bleu'], AUCUNE, False),
        ('IHerbe', cone, matieres['herbe'], AUCUNE, False), ('IFumee', forme('Sphere'), brume, AUCUNE, False),
        ('IOr', forme('Cylinder'), matieres['or'], AUCUNE, False)):
    o = composant(nom, unreal.InstancedStaticMeshComponent, static_mesh=maille, override_materials=[mat])
    o.set_editor_property('cast_shadow', ombre)
    if collision == AUCUNE:
        o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    elif collision == BLOQUE:
        o.set_collision_profile_name('BlockAll')
    else:  # les rideaux cachent aux regards mais on les traverse
        o.set_collision_profile_name('Custom')
        o.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
        o.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
        o.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)
composant('LumRepere', unreal.PointLightComponent, intensity_units=unreal.LightUnits.CANDELAS, intensity=10.0, attenuation_radius=450.0,
          light_color=unreal.Color(r=255, g=190, b=80, a=255), cast_shadows=False, visible=False)
composant('LumFeu', unreal.PointLightComponent, intensity_units=unreal.LightUnits.CANDELAS, intensity=40.0, attenuation_radius=900.0,
          light_color=unreal.Color(r=255, g=140, b=50, a=255), cast_shadows=False, visible=False)
comte = unreal.load_asset('/Game/Glencairn/Comte/comte/SkeletalMeshes/comte')
for nom in ('MordComte', 'MordVictime'):
    o = composant(nom, unreal.SkeletalMeshComponent, skeletal_mesh_asset=comte, visible=False)
    o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
await asyncio.sleep(0)

# ---- les variables
anim, son, acteur = ref(unreal.AnimationAsset), ref(unreal.SoundBase), ref(unreal.Actor)
reel, entier, bool_, texte = T('real'), T('int'), T('bool'), T('string')
vecteur = BEL.get_struct_type(unreal.Vector.static_struct())
rotation = BEL.get_struct_type(unreal.Rotator.static_struct())
ciel = unreal.load_asset(f'{D}/BP_Ciel')
simples = {}
def ajouter(type_, noms):
    for n in noms.split():
        simples[n] = type_
ajouter(entier, 'Defi Phase Sel Jouables Choisi Prochain PriseFig PriseMode Etape Compte Vivants Proche BMode Hypnotises Morsure DebutRoute Coup Interdit')
ajouter(bool_, 'LivreOuvert PauseOuverte Gagne Court Cache EBas Marche Courir Vu Alerte Fait Pris ButActif Final Charge Touche ColA ColB')
ajouter(reel, 'T TIntro CdH CdB CdS TBrume TEsquive TPare TCoeur PriseT AvantSang AvantHeure AvantVitesse DepartCap DepartSang Gain Limite '
              'Reste D DP Mefiance VaseT BT GrifT HV1 HV2')
ajouter(vecteur, 'AvantPos Depart But PlanA PlanB PlanC PlanD VaseBut ArgP ArgQ')
ajouter(rotation, 'AvantRot')
ajouter(texte, 'HObj HJ1 HJ2 ResTitre ResTexte')
ajouter(entier, 'Serie Heurts Vague QNum IR AvantMeteo NProchain')
ajouter(bool_, 'PasH PasB QOuvert Dedans Vole Cle Cachee Traine Accule RatsSortis Saute')
ajouter(reel, 'Frein Soif BondF BondH TSuite SerieSang Doute TFixe THeurt Frenesie Volonte Pic Vanne Noir TCape TVague TFumi TFoudre '
              'TGriffe TTir Fuite TVal SautX SautZ')
ajouter(texte, 'Tard MortTexte QTitre QTexte QA QB QC')
ajouter(acteur, 'CamDefi')
ajouter(son, 'SonMorsure SonCor SonLame SonSiffle SonBois SonCoeur SonGrille SonGlas SonTonnerre SonBrule SonNote SonSouffle SonAiles')
simples.update(Joueur=ref(unreal.Character), Maitre=ref(jeu.generated_class()), Ciel=ref(ciel.generated_class()))

vec0 = unreal.Vector()
listes = {}  # nom : (type, valeurs de départ)
def serie(type_, taille, valeur, noms):
    for n in noms.split():
        listes[n] = (type_, [valeur] * taille)
serie(bool_, N, False, 'FA FM FMord FFacile')
serie(entier, N, 0, 'FMode FRD FRN FI FMarque FAnim FRole')
serie(entier, N, -1, 'FCible')
serie(reel, N, 0.0, 'FCap FPause FHalte FV FVue FDemi FSoup FSom FEtou FPv FT FElan FHyp FMortA FSang FColere FDetour FCote')
serie(vecteur, N, vec0, 'FDepart')
serie(anim, 0, None, 'AIdle AWalk ARun APunch ADeath AMordV AMordC')
serie(acteur, 0, None, 'Figs Decors')
serie(vecteur, 0, vec0, 'Route Ombres')
serie(vecteur, 8, vec0, 'TPos TVit')
serie(reel, 8, 0.0, 'TVie TDeg')
serie(entier, 8, -1, 'TCib')
serie(texte, 0, '', 'Titres Lieux Scenes Consignes LignesLivre ResumeLivre')
serie(entier, 0, 0, 'NumLivre')
serie(bool_, 0, False, 'Faits')
serie(entier, 0, 0, 'Groupe')
serie(vecteur, 0, vec0, 'Place')
serie(bool_, N, False, 'FBool')
serie(reel, N, 0.0, 'FX FY FCp')
serie(vecteur, N, vec0, 'FBut')
serie(vecteur, 100, vec0, 'HersePos')
serie(reel, 5, 0.0, 'HerseH')
serie(bool_, 5, False, 'HerseOuv HersePosee')
serie(entier, 5, 0, 'HerseTire')
serie(vecteur, 40, vec0, 'FlaPos')
serie(reel, 40, 0.0, 'FlaT')
serie(vecteur, 4, vec0, 'NPos')
serie(reel, 4, 0.0, 'NR NVie')
serie(vecteur, 7, vec0, 'Huiles')
serie(reel, 7, 0.0, 'HFeu')
serie(vecteur, 3, vec0, 'MPos')
serie(reel, 3, 0.0, 'MFeu')
serie(vecteur, 6, vec0, 'RatPos')
serie(reel, 6, 0.0, 'RatCap RatT')
serie(bool_, 6, False, 'RatVif')

voulues = dict(simples)
voulues.update({n: liste(t) for n, (t, v) in listes.items()})
deja = [str(n) for n in BEL.list_member_variable_names(bp)]
rates = [n for n, t in voulues.items() if n not in deja and not BEL.add_member_variable(bp, n, t)]
for n in ('Figs', 'Decors', 'AIdle', 'AWalk', 'ARun', 'APunch', 'ADeath', 'AMordV', 'AMordC', 'CamDefi'):
    BEL.set_blueprint_variable_instance_editable(bp, n, True)
BEL.compile_blueprint(bp)
await asyncio.sleep(0)

cdo = unreal.get_default_object(bp.generated_class())
for n, (t, v) in listes.items():
    if v:
        cdo.set_editor_property(n, v)
S = '/Game/Glencairn/Sons'
for n, chemin_son in (('SonMorsure', f'{S}/morsure0'), ('SonCor', f'{S}/cor'), ('SonLame', f'{S}/lame'), ('SonSiffle', f'{S}/siffle'),
                      ('SonBois', f'{S}/bois'), ('SonCoeur', f'{S}/coeur0'), ('SonGrille', f'{S}/grille'), ('SonGlas', f'{S}/glas'),
                      ('SonTonnerre', f'{S}/tonnerre'), ('SonBrule', f'{S}/brule'), ('SonNote', f'{S}/note0'), ('SonSouffle', f'{S}/souffle0'),
                      ('SonAiles', f'{S}/ailes')):
    a = unreal.load_asset(chemin_son) if lib.does_asset_exist(chemin_son) else None
    if a is None:  # à défaut, le premier son du même nom
        noms = [str(x) for x in lib.list_assets('/Game/Glencairn', True) if str(x).split('.')[-1].startswith(chemin_son.split('/')[-1][:4])]
        a = unreal.load_asset(noms[0].split('.')[0]) if noms else None
    assert a, chemin_son
    cdo.set_editor_property(n, a)
cdo.set_editor_property('auto_receive_input', unreal.AutoReceiveInput.PLAYER0)
lib.save_loaded_asset(bp, False)
{'variables_rates': rates, 'sons': [str(cdo.get_editor_property(n).get_name()) for n, t in simples.items() if t == son]}
