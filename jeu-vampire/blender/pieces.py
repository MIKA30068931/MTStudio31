# Les autres pièces du château : plafonds, cuisine, cachots, puis tout l'étage. Exécuté par construire_chateau.py.
VERRES = [mat(f"fiole{i}", c, 0.08, 0, 1.4) for i, c in enumerate([(30, 190, 70), (190, 10, 30), (120, 50, 210), (220, 130, 20)])]
VITRAUX2 = VITRAUX
PAILLE = mat("paille", (120, 98, 52), 1)
CUIVRE = mat("cuivre", (150, 78, 44), 0.35, 0.9)
EMAIL = mat("marbre_noir", (30, 26, 32), 0.2)


def tapis(x, z, lx, lz, m=TAPIS):
    boite(x, 0.012, z, lx, 0.024, lz, m)
    for s in (-1, 1):
        boite(x + s * (lx / 2 - 0.12), 0.015, z, 0.06, 0.024, lz - 0.18, GALON); boite(x, 0.015, z + s * (lz / 2 - 0.12), lx - 0.18, 0.024, 0.06, GALON)


def tentures(x, z, larg, haut, axe="x", y=0.0, m=TENTURE, ouvert=0.0):
    """Rideau plissé suspendu à une tringle dorée ; ouvert = largeur laissée libre au milieu."""
    n = round(larg / 0.17)
    for i in range(n):
        u = -larg / 2 + (i + 0.5) * larg / n
        if abs(u) < ouvert / 2:
            continue
        d = 0.055 * (1 if i % 2 else -1)
        cyl(x + (u if axe == "x" else d), y + haut / 2, z + (d if axe == "x" else u), 0.105, haut, m, r2=0.075, seg=6)
    boite(x, y + haut + 0.04, z, larg + 0.3 if axe == "x" else 0.06, 0.06, 0.06 if axe == "x" else larg + 0.3, OR)


def cercueil(x, z, y=0.0, couche=True, ouvert=False, ry=0.0, m=None):
    c, n = math.cos(ry), math.sin(ry)
    contour = [(-0.35, -1.15), (0.35, -1.15), (0.55, -0.5), (0.32, 1.15), (-0.32, 1.15), (-0.55, -0.5)]
    def pose(u, v, d, dx=0.0):
        return (x + (u + dx) * c + v * n, y + d, z - (u + dx) * n + v * c)
    prisme(contour, pose, 0.0, 0.52, m or BOIS_F)
    if ouvert:
        prisme([(a * 0.86, b * 0.92) for a, b in contour], pose, 0.5, 0.56, ROUGE)
        prisme(contour, lambda u, v, d: pose(u, v, d, 0.95), 0.0, 0.1, m or BOIS_F)
        boite(x - 0.78 * n, y + 0.62, z - 0.78 * c, 0.5, 0.14, 0.3, TOILE_D, rz=ry, biseau=0.05)
    else:
        prisme(contour, pose, 0.52, 0.62, m or BOIS_F)
        prisme([(-0.04, -0.9), (0.04, -0.9), (0.04, 0.5), (-0.04, 0.5)], pose, 0.62, 0.65, OR); prisme([(-0.2, -0.55), (0.2, -0.55), (0.2, -0.47), (-0.2, -0.47)], pose, 0.62, 0.65, OR)
    larg = 1.2 if abs(c) > 0.7 else 2.4
    obstacle(x, z, larg, 3.6 - larg, 0.7)


def chaine(x, z, y0, y1):
    n = round((y1 - y0) / 0.13)
    for i in range(n):
        boite(x, y0 + (i + 0.5) * (y1 - y0) / n, z, 0.055 if i % 2 else 0.018, 0.14, 0.018 if i % 2 else 0.055, FER)


def squelette(x, z, ry=0.0):
    """Assis contre un mur, tête penchée ; le dos est du côté -z si ry = 0."""
    c, n = math.cos(ry), math.sin(ry)
    def p(u, d):
        return x + u * c + d * n, z - u * n + d * c
    def os_(u0, y0, d0, u1, y1, d1, r=0.022):
        (a, b), (e, f) = p(u0, d0), p(u1, d1)
        A, B = P(a, y0, b), P(e, y1, f)
        o = cyl(0, 0, 0, r, (B - A).length, OS, seg=6)
        o.location, o.rotation_euler = (A + B) / 2, (B - A).to_track_quat("Z", "Y").to_euler()
    os_(0, 0.1, 0.1, 0, 0.72, -0.02, 0.035)
    for k in range(5):
        for s in (-1, 1):
            os_(0, 0.62 - k * 0.075, 0.0, s * (0.15 - k * 0.008), 0.58 - k * 0.08, 0.1, 0.012); os_(s * (0.15 - k * 0.008), 0.58 - k * 0.08, 0.1, s * 0.03, 0.55 - k * 0.075, 0.2, 0.012)
    for s in (-1, 1):
        os_(0, 0.7, 0, s * 0.2, 0.68, 0.02); os_(s * 0.2, 0.68, 0.02, s * 0.3, 0.38, 0.05); os_(s * 0.3, 0.38, 0.05, s * 0.2, 0.06, 0.3)
        os_(s * 0.08, 0.1, 0.1, s * 0.17, 0.34, 0.45, 0.028); os_(s * 0.17, 0.34, 0.45, s * 0.2, 0.04, 0.85, 0.025); os_(s * 0.2, 0.04, 0.85, s * 0.22, 0.05, 1.0)
    a, b = p(0.04, 0.05)
    crane(a, 0.72, b, ry + 0.3, 0.1)


def brasero(x, z, r=0.42):
    cyl(x, 0.85, z, r * 0.45, 0.3, FER, r2=r, seg=14)
    cyl(x, 1.0, z, r * 0.93, 0.05, BRAISE, seg=12)
    for k in range(3):
        a = k / 3 * 6.283
        cyl(x + math.cos(a) * r * 0.5, 0.4, z + math.sin(a) * r * 0.5, 0.025, 0.82, FER, seg=6)
    for dx, h in ((-0.12, 0.6), (0.1, 0.85), (0.0, 0.55)):
        flamme(x + dx, 0.98, z + dx * 0.7, h)
    TORCHES.append([x, round(1.6 + DY, 2), z])
    obstacle(x, z, 0.8, 0.8, 1.2)


def toile_araignee(x, y, z, sx, sz, r=1.1):
    """Coin poussiéreux : fils tendus entre deux murs (sx, sz = vers l'intérieur de la pièce)."""
    fils = [(k / 5 * math.pi / 2) for k in range(6)]
    pt = lambda a, d: (x + sx * math.cos(a) * d, y - 0.45 * d * math.sin(2 * a), z + sz * math.sin(a) * d)
    for a in fils:
        poly([pt(a, 0), pt(a, r), tuple(v + 0.008 for v in pt(a, r))], SOIE)
    for d in (0.3, 0.5, 0.7, 0.9):
        for a, b in zip(fils, fils[1:]):
            m = tuple((p + q) / 2 * 1.0 for p, q in zip(pt(a, d * r), pt(b, d * r * 0.93)))
            m = (m[0] - sx * 0.02, m[1] + 0.02, m[2] - sz * 0.02)
            for q0, q1 in ((pt(a, d * r), m), (m, pt(b, d * r))):
                poly([q0, q1, (q1[0], q1[1] - 0.009, q1[2]), (q0[0], q0[1] - 0.009, q0[2])], SOIE)


SOIE = mat("soie", (190, 190, 200), 0.6)
STEELE = PIERRES[2]

# ---------------------------------------------------------------- PLAFONDS DU REZ-DE-CHAUSSÉE
DY = 0.0
poutres(-29.6, -8.6, -12.4, 8.6, 5.0, 2.9, "z"); clore("biblio2")
poutres(-29.6, -26.6, -12.4, -9.4, 5.0, 2.9, "z"); clore("cave2")
poutres(-11.6, -26.6, 11.6, -9.4, 5.0, 2.9); clore("gardes2")
for x in (14.6, 17.6, 20.6, 23.6, 26.6):  # nervures de la chapelle, en arc brisé
    arc = [(8.6 * math.cos(i * math.pi / 20), 2.6 * math.sin(i * math.pi / 20)) for i in range(11)]  # surbaissé : reste sous le plancher de l'étage
    for s in (-1, 1):
        for (u0, v0), (u1, v1) in zip(arc, arc[1:]):
            prisme([(s * u0, 2.35 + v0), (s * u1, 2.35 + v1), (s * u1, min(2.75 + v1, 5.0)), (s * u0, min(2.75 + v0, 5.0))],
                   lambda u, v, d, x=x: (x + d, v, u), -0.16, 0.16, PIERRES[2])
        boite(x, 2.2, s * 8.4, 0.5, 0.36, 0.5, PIERRES[1], biseau=0.1)
clore("chapelle2")
poutres(-6.6, 9.4, 6.6, 20.6, 5.0, 2.8); clore("crypte2")

# ---------------------------------------------------------------- CUISINE (sud-ouest, sous la terrasse)
cheminee(-9.9, 9.4)
cyl(-9.9, 0.72, 10.05, 0.36, 0.5, FER, r2=0.42, seg=16); cyl(-9.9, 0.96, 10.05, 0.38, 0.02, SANG_F, seg=16); chaine(-9.9, 10.05, 1.0, 2.2)
boite(-13, 0.92, 15, 4.6, 0.16, 1.5, BOIS, biseau=0.03)  # billot
for dx in (-2, 2):
    for dz in (-0.55, 0.55):
        boite(-13 + dx, 0.42, 15 + dz, 0.2, 0.84, 0.2, BOIS_F)
obstacle(-13, 15, 4.7, 1.6, 1.05)
cyl(-13.6, 1.006, 15.1, 0.42, 0.012, SANG_F, seg=16); cyl(-13.1, 1.006, 14.8, 0.2, 0.012, SANG_F, seg=12)
boule(-13.6, 1.1, 15.1, 0.16, CHAIR, (1.6, 0.7, 0.9)); boite(-12.7, 1.02, 15.2, 0.34, 0.012, 0.12, ACIER, rz=0.5); boite(-12.95, 1.025, 15.34, 0.2, 0.035, 0.04, BOIS_F, rz=0.5)
crane(-11.4, 1.0, 14.8, 0.6, 0.12); bougies(-11.8, 1.0, 15.3, 6); bougies(-14.8, 1.0, 14.6, 5)
objet3d("brass_goblets", -14.3, 1.0, 15.2, 0.4, 1.2)
for i, x in enumerate((-15, -14.1, -13.2, -12.3, -11.4)):  # crochets et chaudrons suspendus
    chaine(x, 15, 3.0, 4.7)
    if i % 2:
        cyl(x, 2.85, 15, 0.14, 0.26, CUIVRE, r2=0.2, seg=12)
    else:
        boule(x, 2.72, 15, 0.17, CHAIR, (0.8, 1.9, 0.8)); cyl(x, 2.36, 15, 0.03, 0.2, OS, seg=6)
for z in (12.2, 17.8):  # étagères à bocaux de sang
    for y in (1.2, 1.9, 2.6):
        boite(-18.35, y, z, 0.42, 0.06, 2.6, BOIS_F)
        for k in range(7):
            h = random.uniform(0.2, 0.36)
            cyl(-18.35 + random.uniform(-0.06, 0.06), y + 0.03 + h / 2, z - 1.1 + k * 0.36, random.uniform(0.07, 0.12), h, random.choice([VERRES[1], VERRES[1], CRISTAL, CUIVRE]), seg=10)
    obstacle(-18.35, z, 0.6, 2.7, 3)
for x, z in ((-8.2, 19.9), (-9.5, 19.9), (-17.9, 20.0), (-16.6, 20.0)):
    tonneau(x, z)
objet3d("wooden_crate_02", -14.4, 0, 19.8, 0.2, (2.2, 2.4, 1.0)); obstacle(-14.4, 19.8, 1.2, 1.2, 1.1)
torche(-18.6, 15, 1, 0); torche(-12.6, 20.6, 0, -1); torche(-7.4, 18.3, -1, 0)
poutres(-18.6, 9.4, -7.4, 20.6, 5.0, 2.8); toile_araignee(-18.58, 4.9, 20.58, 1, -1)
clore("cuisine")

# ---------------------------------------------------------------- CACHOTS (sud-est)
for zc in (11.3, 15, 18.7):  # trois cellules contre le mur est
    for k in range(13):
        if zc == 15 and 4 < k < 9:
            continue  # grille ouverte
        cyl(15, 1.5, zc - 1.7 + k * 0.28, 0.03, 3.0, FER, seg=6)
    for y in (0.08, 1.5, 2.95):
        boite(15, y, zc, 0.09, 0.09, 3.6, FER)
    boite(16.9, 0.04, zc + 0.3, 2.4, 0.08, 1.9, PAILLE, rz=0.1, biseau=0.03)
    if zc != 15:
        obstacle(15, zc, 0.3, 3.6, 3)
for z in (13.15, 16.85):
    boite(16.8, 1.6, z, 3.7, 3.2, 0.3, MOELLON); obstacle(16.8, z, 3.7, 0.3, 3.2)
squelette(18.35, 11.0, -PI_ / 2); squelette(18.35, 15.2, -PI_ / 2); squelette(18.35, 19.0, -PI_ / 2)
for z in (10.6, 11.5, 14.8, 15.7, 18.5, 19.4):
    chaine(18.5, z, 0.95, 1.9); cyl(18.45, 0.92, z, 0.06, 0.05, FER, seg=8)
# vierge de fer entrouverte
cyl(9.0, 1.05, 10.0, 0.46, 2.0, FER, r2=0.36, seg=12); boule(9.0, 2.2, 10.0, 0.27, FER); boite(9.62, 1.05, 10.45, 0.5, 1.9, 0.1, FER, rz=-0.9, biseau=0.03)
for k in range(6):
    cyl(9.45, 0.5 + k * 0.26, 10.35, 0.0, 0.2, ACIER, r2=0.02, seg=5).rotation_euler = (1.3, 0, 0.7)
obstacle(9.2, 10.1, 1.3, 1.1, 2.4)
# chevalet, cage suspendue, billot
boite(10.6, 0.75, 17.2, 0.9, 0.12, 2.6, BOIS, biseau=0.03)
for dz in (-1.1, 1.1):
    for dx in (-0.35, 0.35):
        boite(10.6 + dx, 0.36, 17.2 + dz, 0.14, 0.72, 0.14, BOIS_F)
    r_ = cyl(10.6, 0.95, 17.2 + dz * 1.12, 0.09, 1.3, BOIS_F, seg=10); r_.rotation_euler.y = PI_ / 2
obstacle(10.6, 17.2, 1.2, 2.9, 1)
cyl(10.55, 0.816, 17.0, 0.3, 0.01, SANG_F, seg=14)
for k in range(10):
    a = k / 10 * 6.283
    cyl(12.4 + 0.42 * math.cos(a), 2.9, 14.2 + 0.42 * math.sin(a), 0.018, 1.3, FER, seg=5)
for y in (2.25, 2.9, 3.55):
    cyl(12.4, y, 14.2, 0.45, 0.04, FER, seg=14)
chaine(12.4, 14.2, 3.6, 4.7); crane(12.4, 2.28, 14.25, 0.5, 0.12)
boite(8.2, 0.35, 19.8, 0.7, 0.7, 0.7, BOIS_F, biseau=0.06); boite(8.2, 1.0, 19.8, 0.05, 0.6, 0.05, BOIS); boite(8.3, 1.25, 19.8, 0.34, 0.3, 0.03, ACIER)
obstacle(8.2, 19.8, 0.9, 0.9, 1)
brasero(11.6, 11.4); torche(7.4, 18.0, 1, 0); torche(13, 20.6, 0, -1); torche(14.3, 9.4, 0, 1)
poutres(7.4, 9.4, 18.6, 20.6, 5.0, 2.8); toile_araignee(7.42, 4.9, 9.42, 1, 1)
clore("cachots")

# ================================================================ L'ÉTAGE
DY = ETAGE
MERLONS = True
mur(-30, -27, -12, -27); mur(-12, -27, 12, -27); mur(-30, -27, -30, -9); mur(-30, -9, -30, 9)
mur(-30, 9, -19, 9); mur(-19, 9, -12, 9, True); mur(12, 9, 19, 9, True); mur(19, 9, 30, 9)
mur(30, -9, 30, 9); mur(12, -9, 30, -9); mur(12, -27, 12, -9)
MERLONS = False
mur(-12, -9, 12, -9, True)
mur(-12, -27, -12, -18, True); mur(-12, -18, -12, -9)
for x in (-12, 12):
    mur(x, -9, x, 0, True); mur(x, 0, x, 9)
mur(-30, -9, -12, -9, True); mur(-30, -18, -12, -18, True)
mur(-30, 1.5, -12, 1.5, True); mur(12, 1.5, 30, 1.5, True)
for r in ([-30.4, -27.4, -11.6, 9.4], [11.6, -9.4, 30.4, 9.4], [-11.6, -27.4, 12.4, -9]):
    dalle_etage(*r)
    dalle_etage(*r, 10.4, 10.7)
dalle_etage(-19.4, 9, 19.4, 21.4)
clore("dalles")
prisme([(-12.4, 5.3), (12.4, 5.3), (0, 12.2)], lambda u, v, d: (u, v, d), -9.2, 9.2, ARDOISE)  # grand comble d'ardoise
for z in (-9.2, 9.2):
    ogive(0, 6.2, z + (0.05 if z > 0 else -0.05), 1.8, 3.8, sens=1 if z > 0 else -1)
OBSTACLES.append([-12.4, -9.2, 12.4, 9.2, 17.6, 10.7])
for x in (-24, 24):  # souches de cheminée
    boite(x, 6.6, -3, 1.3, 2.6, 1.3, MOELLON); boite(x, 7.95, -3, 1.6, 0.2, 1.6, PIERRES[2], biseau=0.05)
# fenêtres allumées sur les façades
for x, z, axe, s in ([(x, 9.44, "z", 1) for x in (-27, -22.5, 22.5, 27)] + [(x, -27.44, "z", -1) for x in (-26, -16, -8, -3, 3, 8)] +
                     [(-30.44, z, "x", -1) for z in (-22.5, -13.5, -4, 5)] + [(30.44, z, "x", 1) for z in (-5, 0, 5)] + [(x, -9.44, "z", -1) for x in (16, 21, 26)] + [(12.44, z, "x", 1) for z in (-23, -14)]):
    ogive(x, 1.2, z, 1.3, 3.0, axe, s, pierre=ENCADREMENT)
clore("toits")


def sol_bois(x0, z0, x1, z1):
    boite((x0 + x1) / 2, -0.01, (z0 + z1) / 2, x1 - x0, 0.04, z1 - z0, PARQUET)


def fenetre(x, z, axe, s, larg=1.4, haut=3.0, rideau=True):
    ogive(x, 1.2, z, larg, haut, axe, s)
    if rideau:
        tentures(x + (0.32 * s if axe == "x" else 0), z + (0 if axe == "x" else 0.32 * s), larg + 1.5, 4.3, "z" if axe == "x" else "x", ouvert=larg + 0.3)


# ---------------------------------------------------------------- SALLE DU TRÔNE (24 x 18, au-dessus des gardes)
dallage(-11.6, -26.6, 11.6, -9.4, 1.9)
for k, (l, p_, h) in enumerate(((8, 4.6, 0.2), (6.4, 3.6, 0.4), (4.8, 2.6, 0.6))):
    boite(0, h / 2, -26.6 + p_ / 2, l, h, p_, PIERRES[1 + k % 2], biseau=0.03)
    obstacle(0, -26.6 + p_ / 2, l, p_, h)
boite(0, 0.61, -25.4, 2.2, 0.02, 2.5, TAPIS)
DY = ETAGE + 0.6
trone(0, -25.6, 0.0, 1.55)
for s in (-1, 1):
    candelabre(s * 1.9, -25.2)
DY = ETAGE
for s in (-1, 1):
    trone(s * 5.6, -25.6, 0.0, 1.05)
tentures(0, -26.5, 7.4, 4.7, "x")
tapis(0, -15.8, 2.6, 12.2)
for x in (-6.5, 6.5):
    for z in (-22, -17.6, -13.2):
        pilier(x, z)
    for z in (-19.8, -15.4):
        armure(x * 1.62, z, -PI_ / 2 if x > 0 else PI_ / 2)
    for z in (-24.3, -11):
        candelabre(x, z)
for x in (-9.3, 9.3):
    ogive(x, 1.2, -26.57, 1.5, 3.1)
fenetre(11.57, -23, "x", -1); fenetre(11.57, -14, "x", -1)
for x in (-7.6, -4.2, 4.2, 7.6):
    banniere(x, -9.48)
for z in (-20.6, -15.4):
    banniere(-11.52, z, horiz=False)
torche(-9.8, -9.4, 0, -1); torche(9.8, -9.4, 0, -1); torche(-11.6, -13, 1, 0); torche(11.6, -18.5, -1, 0)
lustre(0, -20); lustre(0, -13.4)
poutres(-11.6, -26.6, 11.6, -9.4, 5.0, 2.9)
clore("trone")

# ---------------------------------------------------------------- CHAMBRE DU COMTE
sol_bois(-29.6, -8.6, -12.4, 1.1)
tapis(-22.6, -2.4, 6.4, 4.4)
LX, LZ = -27.6, -2.6
boite(LX, 0.3, LZ, 3.6, 0.5, 2.9, BOIS_F, biseau=0.05); boite(LX + 0.05, 0.68, LZ, 3.3, 0.32, 2.6, ROUGE, biseau=0.12)
boite(LX - 1.75, 1.35, LZ, 0.16, 2.0, 2.9, BOIS_F, biseau=0.04)
for dz in (-0.65, 0.65):
    boite(LX - 1.25, 0.95, LZ + dz, 0.6, 0.22, 0.95, TOILE_D, biseau=0.09)
boite(LX + 0.75, 0.86, LZ, 1.7, 0.06, 2.75, NOIR, biseau=0.02)
for dx in (-1.7, 1.7):
    for dz in (-1.38, 1.38):
        cyl(LX + dx, 1.7, LZ + dz, 0.09, 3.4, BOIS_F, r2=0.07, seg=10); boule(LX + dx, 3.55, LZ + dz, 0.13, OR, sub=1)
boite(LX, 3.36, LZ, 3.7, 0.16, 3.05, BOIS_F, biseau=0.04)
for s in (-1, 1):  # courtines
    tentures(LX - 1.1, LZ + s * 1.42, 1.3, 3.1, "x", 0.2); tentures(LX + 1.35, LZ + s * 1.42, 0.6, 3.1, "x", 0.2)
    boite(LX, 3.2, LZ + s * 1.5, 3.6, 0.34, 0.04, TENTURE)
boite(LX + 1.85, 3.2, LZ, 0.04, 0.34, 3.0, TENTURE)
obstacle(LX, LZ, 3.9, 3.1, 1.3)
cercueil(-24.2, 0.0 - 6.4, ouvert=True, ry=PI_ / 2)
cheminee(-16.4, -8.6)
trone(-17.6, -4.9, PI_ + 0.5, 0.85); trone(-15.0, -4.9, PI_ - 0.5, 0.85)
boite(-16.3, 0.55, -4.6, 0.7, 0.08, 0.7, BOIS, biseau=0.03); cyl(-16.3, 0.27, -4.6, 0.06, 0.54, BOIS_F, seg=8); objet3d("brass_goblets", -16.3, 0.6, -4.6, 1, 1.1)
objet3d("GothicCommode_01", -27.2, 0, 0.75, PI_, 1.1, (1.4, 0.8, 1.3)); objet3d("brass_candleholders", -27.2, 1.34, 0.7, PI_, 0.9)
objet3d("GothicCabinet_01", -15.2, 0, 0.65, PI_, 1.2, (2.4, 1.2, 2.8)); objet3d("ornate_mirror_01", -24.4, 2.2, 1.02, PI_, 2.4)
objet3d("vintage_grandfather_clock_01", -12.75, 0, -1.4, -PI_ / 2, 1.2, (0.7, 1.0, 2.6))
candelabre(-25.1, -0.3); candelabre(-13.3, -7.9)
fenetre(-29.57, -6.8, "x", 1); torche(-29.6, 0.2, 1, 0); torche(-12.4, -7.4, -1, 0); torche(-18.3, 1.1, 0, -1)
TABLEAUX.append([-16.4, 4.0 + ETAGE, -8.45, 0, 1.2, 1.5])
lustre(-21, -4); poutres(-29.6, -8.6, -12.4, 1.1, 5.0, 2.9, "z"); toile_araignee(-29.58, 4.9, -8.58, 1, 1)
clore("chambre")

# ---------------------------------------------------------------- BAIN DE SANG_F
dallage(-29.6, 1.9, -12.4, 8.6, 1.7)
def ovale(lx, lz, n=28):
    return [(lx * math.cos(i / n * 6.283), lz * math.sin(i / n * 6.283)) for i in range(n)]


BX, BZ = -24.6, 5.4
for k, (e, h0, h1) in enumerate(((1.28, 0, 0.18), (1.14, 0.18, 0.36))):
    prisme(ovale(2.3 * e, 1.5 * e), lambda u, v, d: (BX + u, d, BZ + v), h0, h1, PIERRES[1 + k])
for i in range(28):  # margelle de la vasque
    a0, a1 = i / 28 * 6.283, (i + 1) / 28 * 6.283
    prisme([(2.3 * math.cos(a0), 1.5 * math.sin(a0)), (2.3 * math.cos(a1), 1.5 * math.sin(a1)), (2.05 * math.cos(a1), 1.27 * math.sin(a1)), (2.05 * math.cos(a0), 1.27 * math.sin(a0))],
           lambda u, v, d: (BX + u, d, BZ + v), 0.36, 1.0, EMAIL)
prisme(ovale(2.07, 1.29), lambda u, v, d: (BX + u, d, BZ + v), 0.36, 0.82, SANG_F)
for dx, dz in ((0.6, 0.3), (-0.8, -0.35), (-0.2, 0.6), (1.2, -0.3), (-1.3, 0.35)):
    boule(BX + dx, 0.85, BZ + dz, 0.08, ROUGE, (1, 0.5, 1), sub=1)
obstacle(BX, BZ, 5.0, 3.3, 1.0)
objet3d("lion_head", BX, 1.55, 8.45, PI_, 2.2); boite(BX, 1.35, 8.52, 1.2, 1.5, 0.16, PIERRES[2], biseau=0.08)
for dx, h in ((-0.07, 0.8), (0, 0.9), (0.07, 0.78)):  # filet de sang qui coule de la gueule du lion
    cyl(BX + dx, 1.35 - h / 2 + 0.1, 8.02, 0.03, h, SANG_F, seg=7)
cyl(BX, 0.83, 7.6, 0.35, 0.02, SANG_F, seg=14)
for x in (-28.7, -20.6):
    for z in (2.8, 8.0):
        cyl(x, 0.35, z, 0.16, 0.7, PIERRES[1], r2=0.12, seg=12); cyl(x, 0.75, z, 0.24, 0.1, PIERRES[2], seg=12); bougies(x, 0.8, z, 6, 0.17); obstacle(x, z, 0.5, 0.5, 1)
boite(-18.2, 0.45, 8.1, 2.4, 0.12, 0.6, EMAIL, biseau=0.03); boite(-19.1, 0.2, 8.1, 0.2, 0.4, 0.5, EMAIL); boite(-17.6, 0.2, 8.1, 0.2, 0.4, 0.5, EMAIL); obstacle(-18.2, 8.1, 2.4, 0.7, 0.6)
boite(-18.4, 0.56, 8.1, 0.7, 0.1, 0.45, TOILE_D, biseau=0.04); objet3d("ornate_mirror_01", -12.52, 2.2, 5.2, -PI_ / 2, 2.6)
objet3d("GothicCommode_01", -12.8, 0, 5.2, -PI_ / 2, 1.1, (0.8, 1.4, 1.3)); objet3d("brass_goblets", -12.8, 1.33, 5.2, 0, 1.2)
tapis(-17.4, 4.6, 3.6, 2.4)
fenetre(-29.57, 5, "x", 1); torche(-27.5, 8.6, 0, -1); torche(-21.5, 8.6, 0, -1); torche(-14.6, 1.9, 0, 1)
lustre(BX, BZ); poutres(-29.6, 1.9, -12.4, 8.6, 5.0, 2.9, "z")
clore("bain")

# ---------------------------------------------------------------- CHAMBRE DES FIANCÉES
sol_bois(-29.6, -17.6, -12.4, -9.4)
tapis(-20.6, -13.5, 9.0, 3.2)
for i, z in enumerate((-15.9, -13.5, -11.1)):
    cercueil(-27.4, z, y=0.3, ouvert=i != 1, ry=PI_ / 2, m=EMAIL); boite(-27.4, 0.15, z, 2.7, 0.3, 1.3, PIERRES[1], biseau=0.05)
    bougies(-29.1, 0.0, z + 1.1, 5, 0.15)
boite(-14.0, 0.45, -11.2, 2.2, 0.36, 0.95, ROUGE, biseau=0.12); boite(-14.0, 0.95, -10.75, 2.2, 0.8, 0.2, ROUGE, biseau=0.08); boite(-14.0, 0.15, -11.2, 2.1, 0.2, 0.85, BOIS_F)
obstacle(-14.0, -11.1, 2.3, 1.2, 1.2)
objet3d("ornate_mirror_01", -12.52, 2.2, -14.6, -PI_ / 2, 2.8); objet3d("GothicCommode_01", -12.8, 0, -14.6, -PI_ / 2, 1.1, (0.8, 1.4, 1.3)); objet3d("brass_candleholders", -12.8, 1.33, -14.6, 0, 0.9)
objet3d("GothicCabinet_01", -16.8, 0, -17.2, 0, 1.2, (2.4, 1.2, 2.8))
for x in (-28.6, -24.2):  # voiles tombant du plafond
    for z in (-14.7, -12.3):
        tentures(x, z, 1.5, 4.5, "x", m=TOILE_D)
fenetre(-29.57, -13.5, "x", 1); candelabre(-24.6, -10.1); candelabre(-24.6, -16.9)
torche(-17.5, -9.4, 0, -1); torche(-12.4, -11.6, -1, 0); torche(-25.4, -17.6, 0, 1)
lustre(-20.6, -13.5); poutres(-29.6, -17.6, -12.4, -9.4, 5.0, 2.9, "z"); toile_araignee(-12.42, 4.9, -17.58, -1, 1)
clore("fiancees")

# ---------------------------------------------------------------- LABORATOIRE D'ALCHIMIE
dallage(-29.6, -26.6, -12.4, -18.4, 1.7)
for rr in (1.9, 1.7):  # cercle d'invocation
    for i in range(36):
        a0, a1 = i / 36 * 6.283, (i + 1) / 36 * 6.283
        prisme([(rr * math.cos(a0), rr * math.sin(a0)), (rr * math.cos(a1), rr * math.sin(a1)), ((rr - 0.05) * math.cos(a1), (rr - 0.05) * math.sin(a1)), ((rr - 0.05) * math.cos(a0), (rr - 0.05) * math.sin(a0))],
               lambda u, v, d: (-20.5 + u, d, -22.4 + v), 0.012, 0.03, SANG_F)
for i in range(5):
    a0, a1 = math.pi / 2 + i * 1.2566, math.pi / 2 + (i + 2) * 1.2566
    x0, z0, x1, z1 = 1.7 * math.cos(a0), 1.7 * math.sin(a0), 1.7 * math.cos(a1), 1.7 * math.sin(a1)
    boite(-20.5 + (x0 + x1) / 2, 0.022, -22.4 + (z0 + z1) / 2, math.hypot(x1 - x0, z1 - z0), 0.018, 0.05, SANG_F, rz=-math.atan2(z1 - z0, x1 - x0))
    bougies(-20.5 + 1.8 * math.cos(a0), 0.02, -22.4 + 1.8 * math.sin(a0), 3, 0.07)
for x0, z, lg in ((-24.6, -25.9, 5.6), (-15.4, -25.9, 4.2)):  # paillasses
    boite(x0, 0.95, z, lg, 0.12, 1.1, BOIS, biseau=0.03)
    for dx in (-lg / 2 + 0.15, 0, lg / 2 - 0.15):
        boite(x0 + dx, 0.45, z, 0.16, 0.9, 0.9, BOIS_F)
    obstacle(x0, z, lg, 1.2, 1.1)
    u = -lg / 2 + 0.35
    k = 0
    while u < lg / 2 - 0.3:
        v = VERRES[k % 4]
        g = random.uniform(0.09, 0.17)
        if k % 3 == 2:
            cyl(x0 + u, 1.01 + 0.17, z, 0.06, 0.34, v, seg=10)
        else:
            boule(x0 + u, 1.03 + g, z + 0.1, g, v); cyl(x0 + u, 1.03 + g * 2.3, z + 0.1, 0.03, g * 1.4, v, seg=8)
            cyl(x0 + u, 1.03, z + 0.1, g * 0.6, 0.05, FER, seg=8)
        u += random.uniform(0.38, 0.6)
        k += 1
    for h in (1.9, 2.55):
        boite(x0, h, -26.45, lg, 0.05, 0.34, BOIS_F)
        for i in range(int(lg / 0.34)):
            hh = random.uniform(0.16, 0.34)
            cyl(x0 - lg / 2 + 0.2 + i * 0.34, h + 0.03 + hh / 2, -26.45, random.uniform(0.05, 0.1), hh, random.choice(VERRES + [CUIVRE, OS]), seg=8)
# alambic de cuivre
cyl(-28.6, 0.55, -20.4, 0.5, 0.7, PIERRES[2], seg=14); boule(-28.6, 1.35, -20.4, 0.52, CUIVRE); cyl(-28.6, 1.95, -20.4, 0.16, 0.5, CUIVRE, r2=0.08, seg=12)
col = cyl(-28.1, 2.0, -20.4, 0.05, 1.2, CUIVRE, seg=8); col.rotation_euler.y = 1.9
cyl(-27.5, 0.8, -20.4, 0.2, 1.6, CUIVRE, seg=12); flamme(-28.6, 0.2, -19.9, 0.4); obstacle(-28.2, -20.4, 1.9, 1.2, 2)
TORCHES.append([-28.4, ETAGE + 1.0, -19.6])
# table de dissection
boite(-15.2, 0.82, -21.4, 0.95, 0.14, 2.3, PIERRES[1], biseau=0.04); boite(-15.2, 0.38, -21.4, 0.6, 0.76, 1.5, PIERRES[2], biseau=0.05); obstacle(-15.2, -21.4, 1.1, 2.4, 1)
boite(-15.2, 0.96, -21.35, 0.62, 0.16, 1.9, TOILE_D, biseau=0.07); boule(-15.2, 1.02, -20.3, 0.14, TOILE_D); cyl(-15.1, 1.05, -21.6, 0.16, 0.012, SANG_F, seg=10)
bibliotheque(-26.8, -18.85, True, 3.0); squelette(-29.2, -24.0, PI_ / 2)
fenetre(-29.57, -22.5, "x", 1, rideau=False); torche(-12.4, -19.4, -1, 0); torche(-18.2, -18.4, 0, -1); torche(-20.4, -26.6, 0, 1)
crane(-13.6, 1.01, -25.7, 0.3, 0.13); bougies(-26.9, 1.01, -25.6, 4); poutres(-29.6, -26.6, -12.4, -18.4, 5.0, 2.9, "z"); toile_araignee(-29.58, 4.9, -26.58, 1, 1); toile_araignee(-12.42, 4.9, -26.58, -1, 1)
clore("labo")

# ---------------------------------------------------------------- GALERIE DES PORTRAITS
sol_bois(12.4, -8.6, 29.6, 1.1)
tapis(20.8, -3.8, 15.6, 2.6)
for i, x in enumerate((14.6, 18.4, 23.6, 27.4)):
    TABLEAUX.append([x, 2.5 + ETAGE, -8.45, 0, 1.6, 2.1])
for x in (14.8, 27.2):
    TABLEAUX.append([x, 2.5 + ETAGE, 0.95, PI_, 1.6, 2.1])
ogive(21, 1.2, -8.57, 1.5, 3.1)
for x in (16.5, 25.5):
    boite(x, 0.5, -8.0, 0.6, 1.0, 0.6, PIERRES[1], biseau=0.05); objet3d("marble_bust_01", x, 1.0, -8.0, 0, 1.4); obstacle(x, -8.0, 0.7, 0.7, 1.7)
for x in (17.4, 24.4):
    armure(x, 0.4, PI_)
fenetre(29.57, -5, "x", -1); fenetre(29.57, -0.6, "x", -1, rideau=False)
boite(21, 0.45, -1.2, 2.4, 0.3, 0.7, ROUGE, biseau=0.08); boite(21, 0.15, -1.2, 2.2, 0.3, 0.5, BOIS_F); obstacle(21, -1.2, 2.5, 0.8, 0.6)
for x in (12.9, 29.0):
    candelabre(x, -8.0)
torche(12.4, -7.4, 1, 0); torche(19.4, -8.6, 0, 1); torche(22.7, -8.6, 0, 1); torche(18.9, 1.1, 0, -1); torche(23.1, 1.1, 0, -1)
lustre(16.8, -3.8); lustre(25, -3.8); poutres(12.4, -8.6, 29.6, 1.1, 5.0, 2.9, "z")
clore("portraits")

# ---------------------------------------------------------------- SALON DE MUSIQUE : le grand orgue
sol_bois(12.4, 1.9, 29.6, 8.6)
tapis(22.4, 5.2, 7.4, 3.6)
OX = 28.8
boite(OX, 0.7, 5.2, 1.4, 1.4, 4.6, BOIS_F, biseau=0.05); boite(OX - 0.95, 0.95, 5.2, 0.6, 0.12, 2.0, BOIS_F, biseau=0.03)
for k, y in enumerate((1.02, 1.14)):
    boite(OX - 0.98 + k * 0.17, y, 5.2, 0.2, 0.04, 1.7, OS)
    for i in range(16):
        if i % 7 not in (2, 6):
            boite(OX - 0.94 + k * 0.17, y + 0.03, 5.2 - 0.78 + i * 0.105, 0.11, 0.025, 0.045, NOIR)
for i in range(23):  # tuyaux en mitre
    u = (i - 11) / 11
    h = 1.3 + 1.9 * abs(math.cos(u * 4.4)) * (1 - 0.25 * abs(u))
    zt = 5.2 + u * 2.1
    cyl(OX - 0.4, 1.4 + h / 2, zt, 0.085, h, OR, seg=10); cyl(OX - 0.4, 1.4 + h + 0.03, zt, 0.095, 0.06, OR, seg=10); boite(OX - 0.49, 1.66, zt, 0.03, 0.1, 0.09, NOIR)
for s in (-1, 1):
    boite(OX, 2.6, 5.2 + s * 2.4, 1.3, 3.9, 0.22, BOIS_F, biseau=0.04)
obstacle(OX - 0.2, 5.2, 1.9, 5.0, 4.7)
boite(OX - 1.75, 0.5, 5.2, 0.45, 0.1, 1.2, BOIS_F, biseau=0.03); boite(OX - 1.75, 0.24, 5.2, 0.3, 0.46, 0.9, BOIS_F); obstacle(OX - 1.75, 5.2, 0.5, 1.2, 0.6)
bougies(OX - 0.75, 1.42, 3.4, 4, 0.12); bougies(OX - 0.75, 1.42, 7.0, 4, 0.12)
# clavecin
prisme([(-0.75, -0.6), (0.75, -0.6), (0.75, 0.3), (0.25, 1.5), (-0.4, 1.9), (-0.75, 1.9)], lambda u, v, d: (18.6 + v, d, 4.0 + u), 0.72, 1.0, EMAIL)
cou = prisme([(-0.75, -0.2), (0.75, -0.2), (0.75, 0.3), (0.25, 1.5), (-0.4, 1.9), (-0.75, 1.9)], lambda u, v, d: (18.6 + v, d, 4.0 + u), 0.0, 0.04, EMAIL)
cou.location.z = 1.02
boite(17.85, 0.92, 4.0, 0.3, 0.05, 1.3, OS)
for du, dv in ((-0.6, -0.4), (0.6, -0.4), (-0.6, 1.6), (0.2, 1.2)):
    cyl(18.6 + dv, 0.36, 4.0 + du, 0.05, 0.72, OR, r2=0.08, seg=8)
obstacle(19.2, 4.0, 2.7, 1.6, 1.1)
objet3d("dining_chair_02", 17.2, 0, 4.0, PI_ / 2, 1.3)
for i, (x, z, a) in enumerate(((22.6, 7.2, PI_), (24.2, 7.2, PI_), (22.6, 3.0, 0), (24.2, 3.0, 0))):
    objet3d("dining_chair_02", x, 0, z, a + 0.2 * (i % 2), 1.3)
objet3d("vintage_grandfather_clock_01", 21.0, 0, 8.25, PI_, 1.2, (1.0, 0.7, 2.6)); candelabre(26.2, 7.7); candelabre(26.2, 2.6)
torche(13.2, 1.9, 0, 1); torche(18.2, 8.6, 0, -1); torche(24, 8.6, 0, -1)
lustre(23, 5.2); poutres(12.4, 1.9, 29.6, 8.6, 5.0, 2.9, "z"); toile_araignee(29.58, 4.9, 1.92, -1, 1)
clore("musique")

# ---------------------------------------------------------------- TERRASSE
dallage(-19, 9.4, 19, 21, 1.9)
for a, b in ((-19.1, -10), (-10, 0), (0, 10), (10, 19.1)):
    balustrade(a, 21.1, b, 21.1)
for x in (-19.1, 19.1):
    balustrade(x, 9.4, x, 21.1)
for x in (-14.3, -4.8, 4.8, 14.3):
    boite(x, 0.6, 20.7, 1.1, 1.2, 1.1, PIERRES[1], biseau=0.05); objet3d("gothic_statue", x, 1.2, 20.7, 0, 0.8); obstacle(x, 20.7, 1.2, 1.2, 3)
for x in (-9.5, 0, 9.5):
    brasero(x, 18.4)
for x in (-2.4, 2.4):
    boite(x, 0.45, 13.2, 2.4, 0.12, 0.7, PIERRES[1], biseau=0.03); boite(x - 0.8, 0.2, 13.2, 0.25, 0.4, 0.6, PIERRES[2]); boite(x + 0.8, 0.2, 13.2, 0.25, 0.4, 0.6, PIERRES[2]); obstacle(x, 13.2, 2.4, 0.8, 0.6)
torche(-17.4, 9.4, 0, 1); torche(17.4, 9.4, 0, 1)
clore("terrasse")
DY = 0.0
