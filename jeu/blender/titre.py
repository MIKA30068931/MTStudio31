"""Logo « Nitro Quartier » : lettres extrudées, tubes néon qui suivent leur contour, filets de vitesse.

    python titre.py [police.otf]     (police utilisée : Inter ExtraBold Italic, licence OFL)
"""
import math
import sys
from pathlib import Path

import bpy

SORTIE = Path(__file__).resolve().parent.parent / "assets"
POLICE = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/fonts/opentype/inter/Inter-ExtraBoldItalic.otf"

bpy.ops.wm.read_factory_settings(use_empty=True)
police = bpy.data.fonts.load(POLICE)


def matiere(nom):
    m = bpy.data.materials.new(nom)     # les vrais matériaux sont posés par enseigne.js
    m.use_nodes = True
    return m


def ligne(mot, taille, z, tube):
    """Une ligne du logo : la masse des lettres, puis leur tube en façade."""
    for genre in ("lettres", "tube"):
        c = bpy.data.curves.new(f"{mot}_{genre}", "FONT")
        c.body, c.font, c.size, c.align_x, c.space_character = mot, police, taille, "CENTER", 1.06
        if genre == "lettres":
            c.resolution_u, c.extrude, c.bevel_depth, c.bevel_resolution = 5, .13, .022, 2
        else:                           # contour rentré, sans remplissage
            c.resolution_u, c.fill_mode, c.offset, c.bevel_depth, c.bevel_resolution = 5, "NONE", -.03, tube, 2
        o = bpy.data.objects.new(f"{mot}_{genre}", c)
        o.location, o.rotation_euler = (0, 0 if genre == "lettres" else -.185, z), (math.pi / 2, 0, 0)
        c.materials.append(matiere(o.name))
        bpy.context.collection.objects.link(o)


def filet(nom, points, rayon):
    c = bpy.data.curves.new(nom, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", rayon, 2, True
    s = c.splines.new("POLY")
    s.points.add(len(points) - 1)
    for p, (x, z) in zip(s.points, points):
        p.co = (x, -.1, z, 1)
    o = bpy.data.objects.new(nom, c)
    c.materials.append(matiere(nom))
    bpy.context.collection.objects.link(o)


ligne("NITRO", 2.4, 1.42, .024)
ligne("QUARTIER", 1.5, .3, .019)
# filets de vitesse : un long trait brisé sous le nom, des échos de chaque côté
filet("filet_bas", [(-3.45, .02), (1.3, .02), (1.52, .15), (3.45, .15)], .024)
filet("filet_gauche", [(-3.75, 2.0), (-3.05, 2.0)], .018)
filet("filet_gauche_2", [(-3.6, 2.3), (-2.95, 2.3)], .018)
filet("filet_droite", [(3.1, 2.65), (3.75, 2.65)], .018)
filet("filet_droite_2", [(3.0, 2.35), (3.65, 2.35)], .018)
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in bpy.context.scene.objects:
    print(o.name, [round(v, 2) for v in o.dimensions], len(o.data.polygons))
bpy.ops.export_scene.gltf(filepath=str(SORTIE / "titre.glb"), export_format="GLB", export_apply=True, export_yup=True)
