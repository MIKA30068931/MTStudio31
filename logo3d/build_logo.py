"""Logo MT Studio en 3D : vectorise logo.jpg, extrude dans Blender (bpy), rend avec Cycles.

Usage : python build_logo.py logo.jpg sortie_dossier [largeur hauteur samples]
Produit : logo_mt_studio.blend, render_hero.png (et render_alt.png)
"""
import sys, os, math, json
import cv2, numpy as np
import bpy
from mathutils import Vector

SRC = sys.argv[1]
OUT = sys.argv[2]
RES_X = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
RES_Y = int(sys.argv[4]) if len(sys.argv) > 4 else 1080
SAMPLES = int(sys.argv[5]) if len(sys.argv) > 5 else 96
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- 1. vectorisation
im = cv2.imread(SRC)
S = 4
big = cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
big = cv2.GaussianBlur(big, (0, 0), 1.2)
H, W = big.shape[:2]
b, g, r = [big[:, :, i].astype(int) for i in range(3)]
white = (r > 185) & (g > 185) & (b > 185)
cyan = (b > 170) & (r < 110) & (g > 110) & (b - r > 90)
blue = (b > 70) & (b < 135) & (r > 25) & (r < 95) & (g > 35) & (g < 110) & (b - r > 25) & ~cyan & ~white


def clean(m, k=5):
    m = (m * 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))


m_white, m_cyan, m_blue = clean(white), clean(cyan), clean(blue, 7)
TEXT_Y = int(H * 0.80)  # tout ce qui est sous cette ligne = « STUDIO »
m_text = m_white.copy(); m_text[:TEXT_Y] = 0
m_white_icons = m_white.copy(); m_white_icons[TEXT_Y:] = 0
m_cyan[TEXT_Y:] = 0; m_blue[TEXT_Y:] = 0


def drop_glows():
    """Retire les lueurs de l'image source (fentes sur le M et le T, ellipse en haut à droite, éclats autour du bouton lecture)."""
    global m_cyan, m_white_icons, m_blue
    for m in (m_cyan, m_white_icons):
        n, lab, st, cen = cv2.connectedComponentsWithStats(m)
        for i in range(1, n):
            x, y, w, h, a = st[i]; px, py = cen[i]
            fx, fy = px / W, py / H
            slit = fx < 0.25 or (fx > 0.68 and 0.40 < fy < 0.75)
            topright = fy < 0.14 and fx > 0.75
            playglow = m is m_cyan and 0.43 < fx < 0.57 and 0.38 < fy < 0.58
            if slit or topright or playglow:
                m[lab == i] = 0
                if slit:  # on rebouche la fente dans la lettre
                    cv2.rectangle(m_blue, (x, y), (x + w, y + h), 255, -1)
                    x0, y0, x1, y1 = max(x - 30, 0), max(y - 30, 0), min(x + w + 30, W), min(y + h + 30, H)
                    roi = m_blue[y0:y1, x0:x1]
                    m_blue[y0:y1, x0:x1] = cv2.morphologyEx(roi, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))


drop_glows()
silhouette = cv2.morphologyEx(((m_blue > 0) | (m_white_icons > 0) | (m_cyan > 0)).astype(np.uint8) * 255,
                              cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))


def contours(mask, min_area, eps=1.6, external=False):
    mode = cv2.RETR_EXTERNAL if external else cv2.RETR_CCOMP
    cs, _ = cv2.findContours(mask, mode, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cs:
        if cv2.contourArea(c) < min_area:
            continue
        c = cv2.approxPolyDP(c, eps, True)[:, 0, :]
        if len(c) >= 3:
            out.append(c)
    return out


U = 400.0  # pixels (x4) par unité Blender
cx, cy = W / 2, H / 2


def to_xy(p):
    return ((p[0] - cx) / U, -(p[1] - cy) / U)


# ---------------------------------------------------------------- 2. scène
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, color, metallic=0.0, rough=0.4, emission=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = rough
    if coat: p.inputs['Coat Weight'].default_value = coat
    if emission:
        p.inputs['Emission Color'].default_value = (*emission, 1)
        p.inputs['Emission Strength'].default_value = strength
    return m


def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = lambda v: ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92
    return tuple(lin(v) for v in c)


M_BLUE = mat('Bleu logo', hexc('#2d6cc0'), metallic=0.8, rough=0.28, coat=0.6)
M_BASE = mat('Fond sombre', hexc('#070d1a'), metallic=0.2, rough=0.35, coat=0.4)
M_WHITE = mat('Blanc', hexc('#f4f8ff'), rough=0.2, emission=hexc('#ffffff'), strength=0.35, coat=0.5)
M_CYAN = mat('Turquoise', hexc('#06EFFC'), rough=0.3, emission=hexc('#06EFFC'), strength=3.2)
M_FLOOR = mat('Sol', hexc('#050a14'), metallic=0.6, rough=0.12)


def make(name, cnts, z0, depth, material, bevel=0.012, parent=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'; cu.extrude = depth / 2; cu.bevel_depth = 0
    for c in cnts:
        sp = cu.splines.new('POLY'); sp.use_cyclic_u = True
        sp.points.add(len(c) - 1)
        for i, p in enumerate(c):
            x, y = to_xy(p); sp.points[i].co = (x, y, 0, 1)
    ob = bpy.data.objects.new(name, cu); scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    ob.location.z = z0 + depth / 2
    ob.data.materials.append(material)
    if bevel:
        bm = ob.modifiers.new('bevel', 'BEVEL'); bm.width = bevel; bm.segments = 3
        bm.limit_method = 'ANGLE'; bm.angle_limit = math.radians(35)
    for p in ob.data.polygons: p.use_smooth = True
    ob.select_set(False)
    if parent: ob.parent = parent
    return ob


rig = bpy.data.objects.new('Logo', None); scene.collection.objects.link(rig)
rig.rotation_euler = (math.radians(90), 0, 0)  # se dresse face à la caméra (-Y)

c_base = contours(silhouette, 4000, eps=1.8, external=True)
c_blue = contours(m_blue, 3000, eps=1.6)
c_white = contours(m_white_icons, 120, eps=1.0)
c_cyan = contours(m_cyan, 60, eps=1.0)
c_text = contours(m_text, 100, eps=0.9)
print('contours base/blue/white/cyan/text:', len(c_base), len(c_blue), len(c_white), len(c_cyan), len(c_text))

make('Socle', c_base, 0.0, 0.12, M_BASE, 0.01, rig)
make('Lettres', c_blue, 0.12, 0.42, M_BLUE, 0.018, rig)
make('Blanc', c_white, 0.12, 0.30, M_WHITE, 0.008, rig)
make('Turquoise', c_cyan, 0.12, 0.24, M_CYAN, 0.005, rig)
make('STUDIO', c_text, 0.0, 0.22, M_WHITE, 0.006, rig)

# sol réfléchissant, juste sous le logo
ymin = min(to_xy(p)[1] for c in c_text for p in c) - 0.02
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, ymin))
floor = bpy.context.object; floor.data.materials.append(M_FLOOR)

# ---------------------------------------------------------------- 3. lumières / caméra / monde
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (*hexc('#0A0F1A'), 1); bg.inputs['Strength'].default_value = 0.6


def area(name, loc, color, power, size, target=Vector((0, 0, 0.9))):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld); ob.location = loc; scene.collection.objects.link(ob)
    d = target - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


area('Key', (-3.5, -4.5, 4.5), (1.0, 0.96, 0.9), 1700, 4.5)
area('Rim turquoise', (4.5, 1.5, 2.5), hexc('#06EFFC'), 700, 2.5)
area('Fill bleu', (3.5, -4.0, 1.0), hexc('#4a86ff'), 700, 5)
area('Contre-jour', (-4, 3.5, 3), hexc('#2a5acb'), 500, 3)

cam_d = bpy.data.cameras.new('Cam'); cam_d.lens = 60
cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 11.0; cam_d.dof.aperture_fstop = 11
cam = bpy.data.objects.new('Cam', cam_d); scene.collection.objects.link(cam); scene.camera = cam


def aim(loc, target=(0, 0, -0.25)):
    cam.location = loc
    cam_d.dof.focus_distance = (Vector(target) - Vector(loc)).length
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'; scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8; scene.cycles.glossy_bounces = 6
scene.render.resolution_x, scene.render.resolution_y = RES_X, RES_Y
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Filmic' if 'Filmic' in [v.identifier for v in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'AgX'
scene.view_settings.look = 'None'


def shot(path, loc, rot_z):
    rig.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    aim(loc)
    scene.render.filepath = os.path.join(OUT, path)
    bpy.ops.render.render(write_still=True)


bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'logo_mt_studio.blend'))
shot('render_hero.png', (-4.0, -11.9, 1.2), -14)
shot('render_alt.png', (4.2, -11.5, 0.5), 17)
print('OK')
