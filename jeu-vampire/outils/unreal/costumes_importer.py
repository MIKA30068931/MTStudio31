# À lancer dans l'éditeur Unreal : remplace les cinq personnages par leurs versions rhabillées (mêmes emplacements),
# puis reteinte les robes bleue et violette et les habits ocre et noir des invités.
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'une partie est en cours'
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert monde.get_path_name().startswith('/Game/Glencairn/Niveau_Chateau'), 'mauvais niveau'
lib, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def composants(nom):
    """Les acteurs du niveau qui portent ce personnage."""
    for a in sub.get_all_level_actors():
        for c in a.get_components_by_class(unreal.SkeletalMeshComponent):
            m = c.get_editor_property('skeletal_mesh_asset')
            if m and m.get_name() == nom:
                yield a.get_actor_label(), c


# les anciennes teintes visaient des matières qui n'existent plus
for nom in ('dame', 'noble'):
    for _, c in composants(nom):
        c.set_editor_property('override_materials', [])

DESTINATIONS = {'comte': '/Game/Glencairn/Comte'}
for nom in ('corvin', 'chasseur', 'dame', 'noble', 'comte'):
    t = unreal.AssetImportTask()
    for k, v in (('filename', f'C:/UnrealProjects/source_jeu/costumes/{nom}.glb'),
                 ('destination_path', DESTINATIONS.get(nom, f'/Game/Glencairn/Persos/{nom}')),
                 ('automated', True), ('replace_existing', True), ('save', True)):
        t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    await asyncio.sleep(0)


# Unreal importe les découpes des cheveux et des barbes en transparence (trous, aspect lisse), et sa matière glTF
# ne sait pas les découper : ces deux-là reçoivent une matière « masquée » à nous, avec les mêmes paramètres.
M_POILS = '/Game/Glencairn/Persos/M_Poils'
if lib.does_asset_exist(M_POILS):
    mere = unreal.load_asset(M_POILS)
else:
    mere = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Poils', '/Game/Glencairn/Persos', unreal.Material, unreal.MaterialFactoryNew())
    mere.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    mere.set_editor_property('two_sided', True)
    mere.set_editor_property('used_with_skeletal_mesh', True)

    def noeud(classe, y, nom=None, defaut=None):
        n = mel.create_material_expression(mere, classe, -500, y)
        if nom:
            n.set_editor_property('parameter_name', nom)
        if defaut is not None:
            n.set_editor_property('default_value', defaut)
        return n

    tex = noeud(unreal.MaterialExpressionTextureSampleParameter2D, -200, 'BaseColorTexture')
    teinte = noeud(unreal.MaterialExpressionVectorParameter, 100, 'BaseColorFactor', unreal.LinearColor(1, 1, 1, 1))
    produit = noeud(unreal.MaterialExpressionMultiply, -100)
    rugosite = noeud(unreal.MaterialExpressionScalarParameter, 300, 'RoughnessFactor', 0.65)
    mel.connect_material_expressions(tex, 'RGB', produit, 'A')
    mel.connect_material_expressions(teinte, '', produit, 'B')
    mel.connect_material_property(produit, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(tex, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.connect_material_property(rugosite, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mere)
    lib.save_loaded_asset(mere, False)

for nom in ('corvin', 'chasseur', 'dame', 'noble', 'comte'):
    m = unreal.load_asset(f'{DESTINATIONS.get(nom, "/Game/Glencairn/Persos/" + nom)}/{nom}/SkeletalMeshes/{nom}')
    for s in m.get_editor_property('materials'):
        seuil = {'Cheveux': 0.25, 'Barbe': 0.5}.get(str(s.material_slot_name))
        if seuil is None:
            continue
        mi = s.material_interface
        mi.set_editor_property('parent', mere)
        o = mi.get_editor_property('base_property_overrides')
        for k, v in (('override_blend_mode', False), ('override_two_sided', False), ('override_shading_model', False),
                     ('override_opacity_mask_clip_value', True), ('opacity_mask_clip_value', seuil)):
            o.set_editor_property(k, v)
        mi.set_editor_property('base_property_overrides', o)
        mel.update_material_instance(mi)
        lib.save_loaded_asset(mi, False)


def lin(rvb):
    return [v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rvb]


def facteur(voulu, fond):
    return unreal.LinearColor(*[min(a / b, 1.0) for a, b in zip(lin(voulu), lin((fond,) * 3))], 1.0)


# acteur : {matière : couleur}
TEINTES = {}
for acteur, teinte in (('Dame_2', (30, 46, 108)), ('Dame_3', (74, 26, 100))):
    TEINTES[acteur] = {'Robe': facteur(teinte, 205), 'Robe_galon': facteur(tuple(int(v * 0.86) for v in teinte), 170),
                       'Dentelle_sombre': facteur(tuple(int(v * 0.7) for v in teinte), 205)}
TEINTES['Noble_2'] = {'Habit': facteur((124, 88, 34), 198)}
TEINTES['Noble_3'] = {'Habit': facteur((34, 34, 40), 198)}

poses = {}
for nom in ('dame', 'noble'):
    for etiquette, c in composants(nom):
        for i, fente in enumerate(c.get_material_slot_names()):
            couleur = TEINTES.get(etiquette, {}).get(str(fente))
            if couleur is None:
                continue
            chemin = f'/Game/Glencairn/Persos/Tenues/{etiquette}_{fente}'
            mi = unreal.load_asset(chemin) if lib.does_asset_exist(chemin) else lib.duplicate_asset(c.get_material(i).get_path_name().split('.')[0], chemin)
            mel.set_material_instance_vector_parameter_value(mi, 'BaseColorFactor', couleur)
            lib.save_loaded_asset(mi, False)
            c.set_material(i, mi)
            poses.setdefault(etiquette, []).append(str(fente))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

# ce qu'on a maintenant
bilan = {'teintes': poses}
for nom in ('comte', 'corvin', 'chasseur', 'dame', 'noble'):
    dossier = '/Game/Glencairn/Comte/comte' if nom == 'comte' else f'/Game/Glencairn/Persos/{nom}'
    objets = [unreal.load_asset(p.split('.')[0]) for p in lib.list_assets(dossier, recursive=True)]
    mailles = [o for o in objets if isinstance(o, unreal.SkeletalMesh)]
    m = mailles[0]
    b = m.get_bounds()
    bilan[nom] = {
        'mailles': len(mailles),
        'matieres': [[str(s.material_slot_name), s.material_interface.get_name() if s.material_interface else None] for s in m.get_editor_property('materials')],
        'anims': {o.get_name(): [round(o.get_play_length(), 2), o.get_editor_property('skeleton').get_name()] for o in objets if isinstance(o, unreal.AnimSequence)},
        'squelette': m.get_editor_property('skeleton').get_name(),
        'hauteur': round(b.box_extent.z * 2), 'sol': round(b.origin.z - b.box_extent.z)}
orgue = unreal.load_asset('/Game/Glencairn/Comte/Comte_orgue')
bilan['orgue'] = orgue.get_editor_property('skeleton').get_name() if orgue else None
bilan
