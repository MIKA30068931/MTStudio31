"""Le morceau joué par le Comte : début de la Toccata en ré mineur de Bach (BWV 565, domaine public),
synthétisé ici (aucun enregistrement), puis une cadence écrite pour le jeu.
Sorties : unreal/export/orgue.wav et unreal/export/orgue.json (les notes, pour animer les mains).
    python3 orgue.py
"""
import json, os, wave
import numpy as np

SR = 32000
ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'unreal', 'export')
NOTES = []  # (début, durée, note MIDI, voix : 'd' main droite, 'g' main gauche, 'p' pédalier)


def note(t, duree, midi, voix):
    NOTES.append((round(t, 3), round(duree, 3), midi, voix))


def phrase(t, octave, suite):
    """Joue (note, durée) en octaves aux deux mains ; renvoie l'instant de fin."""
    for midi, duree in suite:
        if midi is not None:
            note(t, duree * 0.96, midi + octave, 'd')
            note(t, duree * 0.96, midi + octave - 12, 'g')
        t += duree
    return t


# Adagio : les trois appels, chacun une octave plus bas (la3 = 69)
mordant = [(69, .09), (67, .09), (69, 1.15), (None, .35)]
t = 0.4
t = phrase(t, 12, mordant + [(67, .13), (65, .13), (64, .13), (62, .13), (61, .55), (62, 1.35), (None, .55)])
t = phrase(t, 0, mordant + [(64, .34), (65, .34), (61, .55), (62, 1.35), (None, .55)])
t = phrase(t, -12, mordant + [(67, .13), (65, .13), (64, .13), (62, .13), (61, .55), (62, 1.5), (None, .5)])

# pédale de ré, puis l'accord de septième diminuée qui se construit note à note
fin_accord = t + 5.0
note(t, 8.2, 38, 'p')
for k, midi in enumerate((49, 52, 55, 58, 61, 64)):
    d = t + 0.45 + k * 0.34
    note(d, fin_accord - d, midi, 'g' if midi < 57 else 'd')
# résolution en ré majeur
for midi in (50, 54):
    note(fin_accord, 3.1, midi, 'g')
for midi in (57, 62, 66):
    note(fin_accord, 3.1, midi, 'd')
t = fin_accord + 3.6

# traits de triolets descendants (gamme de ré mineur), aux deux mains
gamme = [81, 79, 77, 76, 74, 73, 74]
for depart, octave in ((0, 0), (1, 0), (0, -12)):
    for k in range(depart, len(gamme)):
        m = gamme[k] + octave
        for i, (n, d) in enumerate(((m, .11), (m + (2 if m % 12 in (2, 4, 7, 9) else 1), .11), (m, .11))):
            note(t + i * d, d * 0.95, n, 'd')
            note(t + i * d, d * 0.95, n - 12, 'g')
        t += .33
    t += .25

# cadence finale : sol mineur, la septième, ré mineur
for pedale, accord, duree in ((43, (55, 58, 62, 67, 70), 1.5), (45, (57, 61, 64, 67, 73), 1.6), (38, (50, 57, 62, 65, 69, 74), 4.6)):
    note(t, duree * 0.97, pedale, 'p')
    for midi in accord:
        note(t, duree * 0.97, midi, 'g' if midi < 62 else 'd')
    t += duree
duree_totale = t + 3.0

# ---------------------------------------------------------------- synthèse : tuyaux additifs
signal = np.zeros((int(duree_totale * SR), 2))
rng = np.random.default_rng(31)
JEUX = {'d': ((1, 1.0), (2, .62), (3, .26), (4, .34), (6, .12), (8, .10)),
        'g': ((1, 1.0), (2, .55), (3, .20), (4, .24), (6, .07)),
        'p': ((.5, .7), (1, 1.0), (2, .5), (3, .18), (4, .12))}
for debut, duree, midi, voix in NOTES:
    f = 440.0 * 2 ** ((midi - 69) / 12)
    n = int((duree + 0.16) * SR)
    x = np.arange(n) / SR
    env = np.minimum(1, x / (0.06 if voix == 'p' else 0.022)) * np.clip((duree + 0.16 - x) / 0.16, 0, 1)
    for cote, cents in ((0, -1.6), (1, 1.6)):  # deux rangs de tuyaux à peine désaccordés
        onde = np.zeros(n)
        for h, a in JEUX[voix]:
            fh = f * h * 2 ** (cents / 1200)
            if fh < SR * 0.45:
                onde += a * np.sin(2 * np.pi * fh * x + rng.uniform(0, 6.28))
        i = int(debut * SR)
        gain = 0.20 if voix == 'p' else 0.11
        signal[i:i + n, cote] += onde[:len(signal) - i] * env[:len(signal) - i] * gain

# écho de la salle : bruit qui décroît, assourdi dans les aigus
m = int(3.2 * SR)
xr = np.arange(m) / SR
sortie = np.zeros_like(signal)
for c in range(2):
    ir = rng.standard_normal(m) * np.exp(-xr * 2.1)
    ir = np.convolve(ir, np.ones(6) / 6, mode='same')
    ir[:int(0.018 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    taille = 1 << int(np.ceil(np.log2(len(signal) + m)))
    mouille = np.fft.irfft(np.fft.rfft(signal[:, c], taille) * np.fft.rfft(ir, taille), taille)[:len(signal)]
    sortie[:, c] = signal[:, c] * 0.8 + mouille * 0.55
sortie *= 0.82 / np.abs(sortie).max()
fondu = int(1.2 * SR)
sortie[-fondu:] *= np.linspace(1, 0, fondu)[:, None]

with wave.open(os.path.join(ICI, 'orgue.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((sortie * 32767).astype('<i2').tobytes())
with open(os.path.join(ICI, 'orgue.json'), 'w') as f:
    json.dump({'duree': round(duree_totale, 3), 'notes': sorted(NOTES)}, f, separators=(',', ':'))
rms = [float(np.sqrt(np.mean(sortie[i:i + 2 * SR] ** 2))) for i in range(0, len(sortie), 2 * SR)]
print(f'{duree_totale:.1f} s, {len(NOTES)} notes, niveau par tranche de 2 s :', ' '.join(f'{v:.2f}' for v in rms))
