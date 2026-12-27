"""Compose et enregistre la musique du jeu avec de vrais instruments échantillonnés (VSCO-2-CE, CC0).

Usage : python -I outils/composer_musique.py <dossier contenant les échantillons .wav> <dossier de sortie>
Produit nuit.mp3 (exploration), traque.mp3 (poursuite), cor.mp3 (appel des chasseurs) et note0-3.mp3 (grimoire).
"""
import glob, os, re, subprocess, sys
import numpy as np

SR = 32000
SRC, DST = sys.argv[1:3]
NOTES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
hasard = np.random.default_rng(7)


def lire(f):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    s = np.frombuffer(b, "f4").copy()
    fort = np.flatnonzero(np.abs(s) > 0.02 * np.abs(s).max())
    return s[max(0, fort[0] - 200):]


def hauteur(s, bas=30, haut=1200):
    """Hauteur réelle, par autocorrélation : la numérotation des octaves varie selon les instruments."""
    m = s[int(0.3 * SR):int(0.3 * SR) + 16384]
    if len(m) < 4000: m = s[:16384]
    m = m - m.mean()
    r = np.fft.irfft(np.abs(np.fft.rfft(m * np.hanning(len(m)), 65536)) ** 2)
    a, b = SR // haut, SR // bas
    k = r[a:b] / r[0]
    p = next((i for i in range(1, len(k) - 1) if k[i] > 0.88 * k.max() and k[i] >= k[i - 1] and k[i] >= k[i + 1]), int(k.argmax()))
    return 69 + 12 * np.log2(SR / (a + p) / 440)


class Instrument:
    def __init__(self, motif, force=None):
        self.ech = []
        fichiers = [f for f in sorted(glob.glob(f"{SRC}/**/*.wav", recursive=True)) if re.search(motif, f) and (not force or re.search(force, os.path.basename(f)))]
        ecarts = []
        for f in fichiers:
            s = lire(f)
            n = re.search(r"_([A-G]#?)(\d)_", os.path.basename(f))
            nom = NOTES[n[1]] + 12 * int(n[2]) if n else None
            h = hauteur(s)
            if nom is not None: ecarts.append(round((h - nom) / 12) * 12)
            self.ech.append([nom, h, s / np.sqrt(np.mean(s[:SR] ** 2)) * 0.1])
        if ecarts:
            d = int(np.median(ecarts))
            for e in self.ech: e[1] = e[0] + d
        print(motif, len(self.ech), "échantillons, de", min(e[1] for e in self.ech), "à", max(e[1] for e in self.ech))

    def note(self, midi, duree, vol=1.0, attaque=0.0, chute=0.6):
        choix = sorted(self.ech, key=lambda e: abs(e[1] - midi))
        proches = [e for e in choix if abs(abs(e[1] - midi) - abs(choix[0][1] - midi)) < 0.01]
        _, h, s = proches[hasard.integers(len(proches))]
        pas = 2 ** ((midi - h) / 12)
        n = int((duree + chute) * SR)
        pos = np.arange(n) * pas
        utile = len(s) - 1
        if pos[-1] >= utile and utile > 2.2 * SR:  # prolonger la tenue par recouvrement
            debut, fin = 0.8 * SR, utile - 0.5 * SR
            L = fin - debut
            y = np.zeros(n)
            q = pos.copy(); hors = q > fin
            q[hors] = debut + (q[hors] - fin) % L
            y = np.interp(q, np.arange(len(s)), s)
            dans_fondu = hors & (q < debut + 0.4 * SR)
            k = (q[dans_fondu] - debut) / (0.4 * SR)
            y[dans_fondu] = y[dans_fondu] * np.sqrt(k) + np.interp(fin + q[dans_fondu] - debut, np.arange(len(s)), s) * np.sqrt(1 - k)
        else:
            y = np.interp(pos, np.arange(len(s)), s, right=0)
        env = np.ones(n)
        if attaque: env[:int(attaque * SR)] = np.linspace(0, 1, int(attaque * SR)) ** 1.5
        c = int(chute * SR)
        env[-c:] *= np.linspace(1, 0, c) ** 2
        return y * env * vol


class Piste:
    def __init__(self, duree, queue=5):
        self.duree = duree
        self.s = np.zeros((2, int((duree + queue) * SR)))

    def poser(self, t, y, pan=0.0):
        i = int((t + hasard.uniform(0, 0.012)) * SR)
        y = y[:self.s.shape[1] - i]
        a = (pan + 1) * np.pi / 4
        self.s[0, i:i + len(y)] += y * np.cos(a) * 1.4
        self.s[1, i:i + len(y)] += y * np.sin(a) * 1.4

    def finir(self, fichier, salle=2.6, humide=0.35, debit="72k", pic=0.85):
        n = int(salle * SR)
        t = np.arange(n) / SR
        for c in range(2):
            ir = hasard.standard_normal(n) * np.exp(-t * 6.9 / salle)
            ir = np.convolve(ir, np.ones(6) / 6, "same"); ir[:int(0.012 * SR)] = 0
            ir /= np.sqrt(np.sum(ir ** 2))
            m = len(self.s[c]) + n
            w = np.fft.irfft(np.fft.rfft(self.s[c], m) * np.fft.rfft(ir, m), m)[:len(self.s[c])]
            self.s[c] = self.s[c] * (1 - humide * 0.5) + w * humide
        f = int(1.5 * SR); self.s[:, -f:] *= np.linspace(1, 0, f)
        x = np.tanh(self.s / np.abs(self.s).max() * 1.15) * pic / np.tanh(1.15)
        enc = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-b:a", debit, "-joint_stereo", "1", f"{DST}/{fichier}"],
                             input=x.T.astype("f4").tobytes())
        assert enc.returncode == 0
        print(fichier, round(self.s.shape[1] / SR, 1), "s, reprise à", self.duree, "s,", os.path.getsize(f"{DST}/{fichier}") >> 10, "Ko")


celli = Instrument(r"Cello Section/susvib/(?!susvib_C1)", r"_v1_")  # le do grave sonne majeur : harmonique 5 trop forte
celli_f = Instrument(r"Cello Section/susvib", r"_v3_")
spic = Instrument(r"Cello Section/spic", r"_v2_")
violons = Instrument(r"Violin Section", r"_v1")
violons_f = Instrument(r"Violin Section", r"_v2")
cor = Instrument(r"F Horn", r"_v2_")
trombone = Instrument(r"Tenor Trombone", r"_v2_")
tuba = Instrument(r"Tuba", r"_v2_")
piano = Instrument(r"Upright Piano")
for i, e in enumerate(piano.ech): e[1] = 21 + 4 * i  # un échantillon toutes les quatre touches, depuis le la grave
timb = Instrument(r"Timpani")
caisse = [lire(f) for f in sorted(glob.glob(f"{SRC}/**/bdrum_ff_1.wav", recursive=True))]
caisse = [c / np.abs(c).max() * 0.5 for c in caisse]
print("piano", [round(e[1], 1) for e in piano.ech]); print("timbales", [round(e[1], 1) for e in timb.ech])

# ------------------------------------------------ La nuit sur Glencairn (ré mineur, 20 mesures, 60 à la noire)
B = 4.0
nuit = Piste(20 * B)
#            basse, accord
grille = [(38, (57, 62, 65)), (38, (57, 62, 65)), (34, (58, 62, 65)), (34, (58, 62, 65)), (43, (58, 62, 67)), (43, (58, 62, 67)),
          (45, (57, 61, 64)), (45, (57, 61, 64)), (38, (57, 62, 65)), (41, (57, 60, 65)), (36, (55, 60, 64)), (43, (58, 62, 67)),
          (34, (58, 62, 65)), (40, (55, 58, 62)), (45, (57, 62, 64)), (45, (57, 61, 64)), (38, (57, 62, 65)), (34, (58, 62, 65)), (45, (55, 61, 64)), (38, (57, 62, 65))]
for m, (b, acc) in enumerate(grille):
    t = m * B
    nuit.poser(t, celli.note(b, B, 0.95, 0.5, 1.4), -0.25)
    if 2 <= m: nuit.poser(t, celli.note(b + 12, B, 0.4, 0.8, 1.4), 0.25)
    if m >= 4 and m != 19:
        for k, n in enumerate(acc): nuit.poser(t + 0.05 * k, violons.note(n, B - 0.1, 0.30, 0.9, 1.6), -0.4 + 0.35 * k)
    # piano clairsemé, comme une boîte à musique
    motif = [(0, 2, 12), (1, 1, 12), (2, 0, 12), (2.5, 1, 12), (3, 2, 12)] if m % 2 == 0 else [(0, 0, 24), (1.5, 2, 12), (3, 1, 12)]
    if m not in (4, 5, 12, 13):
        for d, i, o in motif: nuit.poser(t + d, piano.note(acc[i] + o, 1.6, 0.30 * hasard.uniform(0.7, 1), 0, 1.2), 0.35)
theme = [(8, 69, 3), (11, 67, 1), (12, 65, 2), (14, 64, 2), (16, 62, 3), (19, 65, 1), (20, 67, 4), (24, 69, 2), (26, 73, 2), (28, 69, 4)]
for d, n, l in theme: nuit.poser(32 - 8 + d, violons.note(n + 12 if n < 64 else n, l, 0.55, 0.25, 1.2), -0.15)
for d, n, l in [(48, 58, 3), (51, 60, 1), (52, 62, 3), (55, 64, 1), (56, 62, 4), (60, 61, 3.5), (64, 62, 4), (68, 65, 3), (71, 64, 1), (72, 61, 3.5)]:
    nuit.poser(d, cor.note(n, l, 0.5, 0.15, 1.0), 0.3)
for d in (0, 32, 48, 64): nuit.poser(d, timb.note(38, 2, 0.5, 0, 1.5), 0)
nuit.finir("nuit.mp3")

# ------------------------------------------------ La traque (144 à la noire, 16 mesures)
b = 60 / 144
traque = Piste(16 * 4 * b, 3)
ost = [38, 38, 41, 38, 39, 38, 37, 38]
for m in range(16):
    haut = [0, 0, 0, 0, 3, 3, -1, -1][m % 8] if m < 8 else [5, 5, 3, 3, 1, 1, -1, -1][m % 8]
    for i, n in enumerate(ost):
        t = (m * 4 + i / 2) * b
        traque.poser(t, spic.note(n + haut, 0.22, 1.0 if i % 4 == 0 else 0.62, 0, 0.12), -0.3)
        if m >= 4: traque.poser(t, spic.note(n + haut + 12, 0.2, 0.55 if i % 2 == 0 else 0.35, 0, 0.12), 0.35)
    for k in (0, 1.5, 3) if m % 2 else (0, 2.5): traque.poser((m * 4 + k) * b, caisse[0][:int(1.2 * SR)] * (0.9 if k == 0 else 0.6), 0)
    traque.poser(m * 4 * b, timb.note(38 + haut, 0.8, 0.8, 0, 0.6), 0.1)
    if m % 4 == 2: # poussée des cuivres
        for n in (38 + haut, 45 + haut, 50 + haut): traque.poser(m * 4 * b, trombone.note(n, 7.5 * b, 0.5, 1.4, 0.3), 0.2)
        traque.poser(m * 4 * b, tuba.note(26 + 12 + haut, 7.5 * b, 0.6, 1.0, 0.3), 0)
    if m >= 8:
        for k, n in enumerate([(74, 73), (77, 74), (75, 74), (73, 69)][(m // 2) % 4]):
            traque.poser((m * 4 + 2 * k) * b, violons_f.note(n, 1.9 * b, 0.5, 0.05, 0.25), -0.1)
traque.finir("traque.mp3", salle=1.4, humide=0.22)

appel = Piste(1.6, 1.6)
for d, n, l in [(0, 57, 0.28), (0.32, 57, 0.2), (0.55, 62, 1.0)]: appel.poser(d, cor.note(n, l, 0.8, 0.02, 0.35), 0)
appel.finir("cor.mp3", salle=2.2, humide=0.5, debit="56k")
for i, n in enumerate((62, 66, 69, 74)):
    p = Piste(0.9, 0.9); p.poser(0, piano.note(n, 0.7, 0.8, 0, 0.8), 0); p.poser(0, violons.note(n, 0.6, 0.3, 0.05, 0.7), 0)
    p.finir(f"note{i}.mp3", salle=1.5, humide=0.4, debit="48k")
