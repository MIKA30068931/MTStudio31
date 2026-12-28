# La Grande Salle : banquet, escaliers jumeaux et balcon. Exécuté par construire_chateau.py (mêmes outils, mêmes repères).
CRISTAL = mat("cristal", (120, 10, 20), 0.05, 0, 0.5)
OS = mat("os", (206, 196, 168), 0.7)
TOILE_D = mat("drap", (150, 140, 132), 0.95)
PARQUET = mat("bois_parquet", (74, 44, 28), 0.55)


def dalle_etage(x0, z0, x1, z1, bas=5.0, haut=5.4, m=None):
    """Plancher ou toit : visible d'en dessous, on marche dessus, la chauve-souris ne le traverse pas."""
    garde, globals()["DY"] = DY, 0.0
    boite((x0 + x1) / 2, (bas + haut) / 2 - 0.01, (z0 + z1) / 2, x1 - x0, haut - bas - 0.02, z1 - z0, m or PIERRES[3])
    DALLES_.append([x0, z0, x1, z1, bas, haut])
    globals()["DY"] = garde


def poutres(x0, z0, x1, z1, y, pas=2.6, sens="x", ep=0.34):
    """Plafond à la française : grosses poutres portées par des corbeaux de pierre."""
    a, b = (z0, z1) if sens == "x" else (x0, x1)
    n = max(1, round((b - a) / pas))
    for i in range(n):
        c = a + (i + 0.5) * (b - a) / n
        if sens == "x":
            boite((x0 + x1) / 2, y - ep / 2, c, x1 - x0, ep, ep * 0.8, BOIS_F, biseau=0.03)
            bouts = [(x0 + 0.2, c), (x1 - 0.2, c)]
        else:
            boite(c, y - ep / 2, (z0 + z1) / 2, ep * 0.8, ep, z1 - z0, BOIS_F, biseau=0.03)
            bouts = [(c, z0 + 0.2), (c, z1 - 0.2)]
        for bx, bz in bouts:
            boite(bx, y - ep - 0.16, bz, 0.42, 0.32, 0.42, PIERRES[2], biseau=0.09)


def balustre(x, y, z, h=0.86):
    boite(x, y + 0.05, z, 0.15, 0.1, 0.15, PIERRES[2])
    cyl(x, y + h * 0.3, z, 0.045, h * 0.4, PIERRES[1], r2=0.085, seg=8)
    cyl(x, y + h * 0.68, z, 0.085, h * 0.36, PIERRES[1], r2=0.04, seg=8)
    boite(x, y + h - 0.05, z, 0.14, 0.1, 0.14, PIERRES[2])


def balustrade(ax, az, bx, bz, y=0.0):
    """Garde-corps de pierre entre deux points alignés."""
    long, horiz = abs(bx - ax) + abs(bz - az), az == bz
    cx, cz = (ax + bx) / 2, (az + bz) / 2
    boite(cx, y + 0.04, cz, long if horiz else 0.26, 0.08, 0.26 if horiz else long, PIERRES[2], biseau=0.02)
    boite(cx, y + 1.0, cz, long if horiz else 0.3, 0.13, 0.3 if horiz else long, PIERRES[2], biseau=0.04)
    n = max(1, round(long / 0.34))
    for i in range(n):
        t = (i + 0.5) / n
        balustre(ax + (bx - ax) * t, y + 0.08, az + (bz - az) * t)
    obstacle(cx, cz, max(0.3, long if horiz else 0), max(0.3, 0 if horiz else long), 1.1)


def poteau(x, z, y=0.0, feu=True, h=1.3):
    """Pilastre de départ, coiffé d'une vasque enflammée."""
    boite(x, y + h / 2, z, 0.46, h, 0.46, PIERRES[1], biseau=0.05)
    boite(x, y + h + 0.05, z, 0.6, 0.12, 0.6, PIERRES[2], biseau=0.04)
    if feu:
        cyl(x, y + h + 0.2, z, 0.1, 0.18, FER, r2=0.24, seg=12)
        flamme(x, y + h + 0.26, z, 0.6)
        TORCHES.append([x, round(y + h + 0.6 + DY, 2), z])


# ---------- escaliers : deux volées symétriques, du sud vers le balcon
ESCALIERS = []
MARCHES, Z_BAS, Z_HAUT = 30, 6.9, -0.35
GIRON, CONTRE = (Z_BAS - Z_HAUT) / MARCHES, ETAGE / MARCHES
for s in (-1, 1):
    X0, X1 = sorted((s * 11.6, s * 8.9))
    XM, INT = (X0 + X1) / 2, s * 8.9
    ESCALIERS.append([X0, Z_HAUT, X1, Z_BAS])
    for i in range(MARCHES):
        z, y = Z_BAS - (i + 0.5) * GIRON, (i + 1) * CONTRE
        boite(XM, y - 0.05, z + 0.02, X1 - X0, 0.1, GIRON + 0.05, PIERRES[1 + i % 2], biseau=0.015)
        boite(XM, y - CONTRE / 2 - 0.04, z + GIRON / 2 - 0.02, X1 - X0, CONTRE, 0.05, PIERRES[3])
        boite(XM, y + 0.008, z + 0.015, 1.5, 0.02, GIRON + 0.07, TAPIS)          # tapis
        boite(XM, y - CONTRE / 2, z + GIRON / 2 + 0.045, 1.5, CONTRE + 0.02, 0.02, TAPIS)
        boite(XM, y - CONTRE + 0.03, z + GIRON / 2 + 0.06, 1.7, 0.025, 0.025, OR)  # tringle
    # massif de pierre sous la volée, ouvert en haut pour laisser passer la porte
    contour = [(Z_BAS, 0), (Z_BAS, 0.1), (Z_HAUT, ETAGE - 0.1), (Z_HAUT, ETAGE - 0.42), (2.0, 3.23), (2.0, 0)]
    prisme(contour, lambda u, v, d: (d, v, u), X0, X1, MOELLON)
    for k in range(6):  # lambris de pierre sur la face visible
        zc = 5.7 - k * 0.7
        hh = (Z_BAS - zc) / GIRON * CONTRE - 0.75
        if hh > 0.35:
            boite(INT - s * 0.02, hh / 2 + 0.2, zc, 0.1, hh, 0.5, PIERRES[1 + k % 2], biseau=0.04)
    # rampe : main courante inclinée et balustres
    pente = ETAGE / (Z_BAS - Z_HAUT)
    for bas, ep, lg in ((1.0, 0.13, 0.3), (0.06, 0.1, 0.26)):
        rail = [(Z_BAS, bas), (Z_BAS, bas + ep), (Z_HAUT, ETAGE + bas + ep), (Z_HAUT, ETAGE + bas)]
        prisme(rail, lambda u, v, d, x=INT + s * 0.13: (x + d, v, u), -lg / 2, lg / 2, PIERRES[2])
    for i in range(1, MARCHES * 2 - 1, 2):
        z = Z_BAS - i * GIRON / 2
        balustre(INT + s * 0.13, (Z_BAS - z) * pente + 0.1, z)
    poteau(INT + s * 0.05, Z_BAS + 0.12, 0.0)
    obstacle(INT + s * 0.05, Z_BAS + 0.12, 0.46, 0.4, 1.3)
    obstacle(INT + s * 0.13, 4.4, 0.24, 4.7, 4.2)  # rampe

    # galerie latérale, au bout de l'escalier
    dalle_etage(X0 - (0.4 if s < 0 else 0), -4.6, X1 + (0.4 if s > 0 else 0), Z_HAUT)
    pilier(s * 9.1, -2.75)


# ---------- le balcon, au nord, face à l'arrivée du visiteur
dalle_etage(-12, -9, 12, -4.6)
for x in range(-8, 9, 2):  # consoles sculptées sous le balcon
    boite(x, 4.78, -4.75, 0.34, 0.42, 0.7, PIERRES[2], biseau=0.1)
    boule(x, 4.5, -4.62, 0.13, PIERRES[1], sub=1)
DY = ETAGE
balustrade(-8.9, -4.72, -0.9, -4.72); balustrade(0.9, -4.72, 8.9, -4.72)
balustrade(-0.9, -4.45, 0.9, -4.45)  # avancée centrale : on domine la table
boite(0, -0.2, -4.45, 2.2, 0.36, 0.6, PIERRES[2], biseau=0.05)
for s in (-1, 1):
    balustrade(s * 8.9, -4.6, s * 8.9, Z_HAUT)
    poteau(s * 8.9, -4.72); poteau(s * 0.95, -4.62, feu=False)
    boule(s * 0.95, 1.55, -4.62, 0.2, PIERRES[1])
boite(0, 0.012, -6.7, 17.4, 0.024, 2.2, TAPIS)
for z in (-7.72, -5.68):
    boite(0, 0.014, z, 17.4, 0.026, 0.08, GALON)
for s in (-1, 1):
    boite(s * 10.25, 0.012, -4.1, 1.5, 0.024, 7.2, TAPIS)
    torche(s * 4.5, -8.6, 0, 1); torche(s * 11.6, 5.5, -s, 0, y=2.9); torche(s * 11.6, -7.4, -s, 0)
    objet3d("GothicCommode_01", s * 7.4, 0, -8.15, 0, 1.1, (1.4, 0.8, 1.3))
    objet3d("marble_bust_01", s * 7.4, 1.33, -8.15, 0, 1.3)
    banniere(s * 2.9, -8.52)
    TABLEAUX.append([s * 11.52, 2.3 + ETAGE, 2.6, -s * PI_ / 2, 1.7, 2.3])
DY = 0.0

# ---------- mur sud : trois grandes verrières percées, le clair de lune tombe sur la table
def verriere(m, fixe, demi, seuil, naissance, montee, haut):
    """Vraie ouverture (la lumière passe), vitrail au centre, encadrement des deux côtés."""
    arc, _ = arc_brise(demi, montee, 10)
    boite(m, (5.4 + seuil) / 2, fixe, demi * 2, seuil - 5.4, E, MOELLON)
    contour = ([(-u, naissance + v) for u, v in arc] + [(u, naissance + v) for u, v in arc[-2::-1]] + [(demi, haut), (-demi, haut)])
    prisme(contour, lambda u, v, p: (m + u, v, fixe + p), -E / 2, E / 2, MOELLON)
    claveaux(lambda u, v, p: (m + u, v, fixe + p), demi, naissance, montee, 0.3, -E / 2 - 0.06, E / 2 + 0.06, PIERRES[2])
    vitre = [(-demi, seuil), (demi, seuil)] + [(u, naissance + v) for u, v in arc] + [(-u, naissance + v) for u, v in arc[-2::-1]]
    poly([(m + u, v, fixe) for u, v in vitre], LUEUR)
    boite(m, seuil - 0.06, fixe, demi * 2 + 0.5, 0.18, E + 0.3, PIERRES[1], biseau=0.04)
    for u in (-demi / 3, demi / 3):
        boite(m + u, (seuil + naissance + montee * 0.55) / 2, fixe, 0.07, naissance + montee * 0.55 - seuil, 0.16, RESEAU)
    y = seuil + 0.75
    while y < naissance + 0.4:
        boite(m, y, fixe, demi * 2, 0.05, 0.12, RESEAU)
        y += 0.75


LUEUR = mat("verre_rouge", (230, 34, 30), 0.25, 0, 1.7)
RESEAU = mat("reseau", (38, 30, 40), 0.7)
bords = []
for m, demi in ((-7.6, 1.3), (0, 1.9), (7.6, 1.3)):
    verriere(m, 9, demi, 6.0, 7.7, 2.1 if demi < 1.5 else 2.3, 10.4)
    bords += [m - demi, m + demi]
bords = [-12.4] + bords + [12.4]
for a, b in zip(bords[::2], bords[1::2]):
    boite((a + b) / 2, 7.9, 9, b - a, 5.0, E, MOELLON)
OBSTACLES.append([-12.4, 8.6, 12.4, 9.4, 10.6, 5.0])
for x in (-4.4, 4.4):  # demi-colonnes entre les verrières, avec tentures
    cyl(x, 7.7, 8.5, 0.32, 5.2, PIERRES[1], seg=12)
    for s in (-1, 1):
        for k in range(5):
            cyl(x + s * (0.55 + k * 0.15), 7.8, 8.5 + 0.05 * (k % 2), 0.1, 4.6, TENTURE, r2=0.07, seg=6)
    boite(x, 10.05, 8.45, 3.0, 0.1, 0.1, OR)

# ---------- charpente
dalle_etage(-12.4, -9.4, 12.4, 9.4, 10.4, 10.7, BOIS_F)
for z in (-6.5, -1.5, 3.5, 7.4):
    boite(0, 10.05, z, 23.4, 0.5, 0.42, BOIS_F, biseau=0.05)
    for s in (-1, 1):
        l = boite(s * 10.3, 9.2, z, 3.0, 0.3, 0.3, BOIS_F, biseau=0.04)
        l.rotation_euler.y = -s * 0.75
        boite(s * 11.4, 8.0, z, 0.4, 0.5, 0.5, PIERRES[2], biseau=0.1)
for x in (-7, 0, 7):
    boite(x, 10.25, 0, 0.3, 0.34, 17.4, BOIS_F, biseau=0.03)
for x, z, y in ((0, 1, 6.6), (-5.2, -0.6, 7.3), (5.2, -0.6, 7.3)):
    objet3d("Chandelier_03", x, y + 1.9, z, 0, 2.7 if x == 0 else 2.0)
    cyl(x, (y + 1.9 + 10.2) / 2, z, 0.03, 10.2 - y - 1.9, FER, seg=6)

# ---------- le banquet
def crane(x, y, z, ry=0.0, r=0.11):
    c, n = math.cos(ry), math.sin(ry)
    def p(u, d):
        return x + u * c + d * n, z - u * n + d * c
    boule(x, y + r, z, r, OS, (0.86, 0.95, 1.08))
    a, b = p(0, r * 0.62)
    boite(a, y + r * 0.42, b, r * 0.95, r * 0.5, r * 0.8, OS, rz=ry, biseau=0.012)
    for u in (-0.38, 0.38):
        a, b = p(u * r, r * 0.93)
        boule(a, y + r * 1.02, b, r * 0.27, NOIR, sub=1)


def trone(x, z, ry=0.0, ech=1.0):
    """Trône gothique à haut dossier, ailes de chauve-souris et pommeaux en crâne ; regarde vers +z si ry = 0."""
    c, n = math.cos(ry), math.sin(ry)
    def b(u, y, d, lu, ly, ld, m, bi=0.03):
        boite(x + (u * c + d * n) * ech, y * ech, z + (-u * n + d * c) * ech, lu * ech, ly * ech, ld * ech, m, rz=ry, biseau=bi * ech)
    b(0, 0.28, 0, 1.0, 0.56, 0.9, BOIS_F); b(0, 0.62, 0.04, 0.84, 0.14, 0.78, ROUGE, 0.05)
    b(0, 1.45, -0.38, 0.98, 2.0, 0.14, BOIS_F); b(0, 1.42, -0.29, 0.72, 1.5, 0.08, ROUGE, 0.03)
    for s in (-1, 1):
        b(s * 0.48, 1.55, -0.38, 0.12, 2.5, 0.16, BOIS_F); b(s * 0.47, 0.95, 0.02, 0.13, 0.1, 0.8, BOIS_F)
        b(s * 0.47, 0.75, 0.38, 0.12, 0.4, 0.12, BOIS_F)
        crane(x + (s * 0.47 * c + 0.38 * n) * ech, 1.0 * ech, z + (-s * 0.47 * n + 0.38 * c) * ech, ry, 0.085 * ech)
        def aile(u, v, d, s=s):
            return x + (s * u * c + d * n) * ech, v * ech, z + (-s * u * n + d * c) * ech
        prisme([(0.05, 2.35), (0.3, 2.95), (0.72, 3.2), (0.66, 2.8), (0.95, 2.72), (0.7, 2.5), (0.8, 2.25), (0.5, 2.4), (0.4, 2.2)], aile, -0.42, -0.36, BRONZE)
    b(0, 2.55, -0.38, 0.5, 0.3, 0.16, BRONZE); crane(x + -0.3 * n * ech, 2.5 * ech, z + -0.3 * c * ech, ry, 0.12 * ech)
    obstacle(x, z, 1.1 * ech, 1.1 * ech, 1.5)


def bougies(x, y, z, n=5, r=0.16):
    for i in range(n):
        a, d = random.uniform(0, 6.28), r * math.sqrt(random.random())
        h = random.uniform(0.07, 0.24)
        cyl(x + math.cos(a) * d, y + h / 2, z + math.sin(a) * d, 0.028, h, CIRE, seg=7)
        if i < 3:
            flamme(x + math.cos(a) * d, y + h, z + math.sin(a) * d, 0.13)


T0, T1 = -3.1, 5.1
boite(0, 0.95, (T0 + T1) / 2, 1.8, 0.14, T1 - T0, BOIS, biseau=0.03)
for z in (T0 + 0.5, 1.0, T1 - 0.5):  # tréteaux sculptés
    boite(0, 0.45, z, 1.3, 0.12, 0.2, BOIS_F, biseau=0.03); boite(0, 0.06, z, 1.5, 0.12, 0.34, BOIS_F, biseau=0.03)
    for s in (-1, 1):
        cyl(s * 0.5, 0.47, z, 0.1, 0.86, BOIS_F, r2=0.14, seg=10)
boite(0, 1.03, (T0 + T1) / 2, 0.9, 0.02, T1 - T0 + 0.02, TAPIS)
for z in (T0 - 0.02, T1 + 0.02):  # chemin de table qui retombe
    boite(0, 0.78, z, 0.9, 0.5, 0.025, TAPIS); boite(0, 0.52, z, 0.9, 0.05, 0.03, GALON)
for s in (-1, 1):
    boite(s * 0.42, 1.042, (T0 + T1) / 2, 0.05, 0.02, T1 - T0, GALON)
places = [T0 + 0.75 + i * 1.12 for i in range(7)]
for i, z in enumerate(places):
    for s in (-1, 1):
        objet3d("dining_chair_02", s * (1.35 + 0.12 * ((i * 7 + s) % 3)), 0, z, -s * PI_ / 2 + 0.12 * ((i * 5 + s) % 3 - 1), 1.35)
        cyl(s * 0.66, 1.035, z, 0.15, 0.02, ACIER, seg=16); cyl(s * 0.66, 1.05, z, 0.1, 0.012, SANG_F if (i + s) % 3 == 0 else ACIER, seg=14)
        for d in (-0.2, 0.2):
            boite(s * 0.66, 1.035, z + d, 0.2, 0.012, 0.02, ACIER)
        cyl(s * 0.42, 1.09, z + 0.2, 0.03, 0.1, CRISTAL, r2=0.012, seg=8); cyl(s * 0.42, 1.19, z + 0.2, 0.022, 0.12, CRISTAL, r2=0.05, seg=10)
for z in (-1.9, 1.0, 3.9):
    objet3d("brass_candleholders", 0, 1.045, z, PI_ / 2, 0.95)
    for dx in (-0.05, 0.12):
        flamme(dx, 1.42, z + 0.05, 0.12)
    TORCHES.append([0, 1.9, z])
objet3d("brass_goblets", 0.1, 1.045, -0.5, 0.4, 1.3); objet3d("brass_goblets", -0.1, 1.045, 2.6, 2.6, 1.3)
crane(0.05, 1.05, 0.25, 0.4, 0.13); crane(-0.2, 1.05, 3.1, -2.2, 0.12); crane(0.22, 1.05, -2.6, 1.8, 0.12)
bougies(0.2, 1.05, 0.55, 6); bougies(-0.16, 1.05, 2.0, 6); bougies(0.18, 1.05, 4.6, 5); bougies(-0.2, 1.05, -1.1, 6)
cyl(0, 1.06, 1.62, 0.36, 0.03, ACIER, seg=20)  # grand plat : un coeur servi sur son lit de roses noires
boule(0, 1.17, 1.62, 0.13, SANG_F, (1.1, 0.95, 1.25)); cyl(0.04, 1.31, 1.6, 0.03, 0.1, ROUGE, seg=7)
for k in range(11):
    a = k / 11 * 6.283
    boule(0.27 * math.cos(a), 1.1, 1.62 + 0.27 * math.sin(a), 0.055, NOIR if k % 2 else ROUGE, (1, 0.8, 1), sub=1)
cyl(0.55, 1.026, 3.35, 0.24, 0.006, SANG_F, seg=14); cyl(0.78, 1.026, 3.5, 0.13, 0.006, SANG_F, seg=12); cyl(0.95, 0.012, 3.5, 0.3, 0.01, SANG_F, seg=14)
for k in range(4):
    cyl(0.905, 0.9 - 0.02 * k, 3.38 + 0.08 * k, 0.012, 0.22 + 0.09 * (k % 3), SANG_F, seg=5)
trone(0, T0 - 0.95, 0.0, 1.05)
obstacle(0, (T0 + T1) / 2, 1.9, T1 - T0, 1.1)
for s in (-1, 1):
    obstacle(s * 1.35, (T0 + T1) / 2, 0.75, T1 - T0 - 0.4, 1.1)
# grands candélabres sur pied
def candelabre(x, z, y=0.0):
    cyl(x, y + 0.05, z, 0.26, 0.1, FER, seg=10); cyl(x, y + 0.95, z, 0.03, 1.8, FER, seg=8)
    for k in range(5):
        a = k / 5 * 6.283
        dx, dz = (0.27 * math.cos(a), 0.27 * math.sin(a)) if k else (0, 0)
        if k:
            boite(x + dx / 2, y + 1.62, z + dz / 2, 0.27, 0.03, 0.03, FER, rz=-a)
        cyl(x + dx, y + (1.96 if not k else 1.76), z + dz, 0.032, 0.24, CIRE, seg=7)
        flamme(x + dx, y + (2.08 if not k else 1.88), z + dz, 0.17)
    obstacle(x, z, 0.5, 0.5, 2.0)


for x, z in ((-4.6, -3.6), (4.6, -3.6), (-4.6, 6.2), (4.6, 6.2)):
    candelabre(x, z)
