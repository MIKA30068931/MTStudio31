# La carte à l'écran (comme dessinerCarte dans src/jeu.js) : ajoute à BP_HUD.dsl les évènements qui la dessinent.
# python3 BP_HUD_carte.py   (réécrit BP_HUD.dsl ; on peut le relancer)
import re
from commun import E, nommer_cibles

D = '/Game/Glencairn/Jeu'
JEU, DEFIS, FAUNE, PARTIE = (f'{D}/BP_{n}' for n in ('Jeu', 'Defis', 'Faune', 'Partie'))
FICHIER = 'BP_HUD.dsl'
NOMS = ('CartePoint', 'CarteTrait', 'CarteRegard', 'CarteSalle', 'CarteGardes', 'CarteBois', 'CarteFigurants', 'DessinerCarte')
APPEL = '(`self.DessinerCarte` larg haut)'
graphes = []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')
def acteur(classe):
    return f'(cast `{classe}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{classe}.{classe.split("/")[-1]}_C"))'
def v(classe, nom, obj):
    return f'(`{classe}.{nom}` {obj})'
def coul(r, g, b, a=1.0):
    return f'(`KismetMathLibrary.MakeColor` {r} {g} {b} {a})'
def rect(c, x, y, l, h):
    return f'(`HUD.DrawRect` :`RectColor` {c} :`ScreenX` {x} :`ScreenY` {y} :`ScreenW` {l} :`ScreenH` {h})'
def ligne(c, x0, y0, x1, y1, ep):
    return f'(`HUD.DrawLine` :`StartScreenX` {x0} :`StartScreenY` {y0} :`EndScreenX` {x1} :`EndScreenY` {y1} :`LineColor` {c} :`LineThickness` {ep})'
def texte(t, x, y, taille, c):
    return f'(`HUD.DrawText` :`Text` {t} :`TextColor` {c} :`ScreenX` {x} :`ScreenY` {y} :`Font` "/Engine/EngineFonts/Roboto.Roboto" :`Scale` {taille})'
def image(nom, ou):
    x, y, l, h, u, w = ou
    t = f'"/Game/Glencairn/Carte/{nom}.{nom}"'
    return (f'(`HUD.DrawTexture` :`Texture` {t} :`ScreenX` {x} :`ScreenY` {y} :`ScreenW` {l} :`ScreenH` {h} '
            f':`TextureU` {u[0]} :`TextureV` {u[1]} :`TextureUWidth` {w} :`TextureVHeight` {w} :`BlendMode` "BLEND_Translucent")')

# du monde (cm) à l'écran : la carte affiche la fenêtre (U0, V0, UW) d'une image couvrant SX × SY cm
def ex(x):
    return f'(+ $MX (* (/ (- (/ (+ {x} $OX) $SX) $U0) $UW) $MW))'
def ey(y):
    return f'(+ $MY (* (/ (- (/ (+ {y} $OY) $SY) $V0) $UW) $MH))'
def dedans_carte(x, y):
    return f'(and (and (>= {x} $MX) (<= {x} (+ $MX $MW))) (and (>= {y} $MY) (<= {y} (+ $MY $MH))))'
def borne_x(x):
    return f'(%clamp {x} $MX (+ $MX $MW))'
def borne_y(y):
    return f'(%clamp {y} $MY (+ $MY $MH))'
VEC_C = '(`KismetMathLibrary.MakeColor` r g b 1.0)'
COUL_PARAMS = '(r :type Float) (g :type Float) (b :type Float)'

ev('CartePoint', f'''(bind sx {ex("x")})
(bind sy {ey("y")})
(if {dedans_carte("sx", "sy")}
  {rect(VEC_C, "(- sx (* 0.5 t))", "(- sy (* 0.5 t))", "t", "t")})''', f'(x :type Float) (y :type Float) (t :type Float) {COUL_PARAMS}')

ev('CarteTrait', f'''(bind sx {ex("x")})
(bind sy {ey("y")})
(if {dedans_carte("sx", "sy")}
  {ligne(VEC_C, "sx", "sy", borne_x(ex("(+ x (* (%cos cap) long))")), borne_y(ey("(+ y (* (%sin cap) long))")), "1.0")})''',
   f'(x :type Float) (y :type Float) (cap :type Float) (long :type Float) {COUL_PARAMS}')

ev('CarteRegard', '''(`self.CarteTrait` x y (- cap demi) long r g b)
(`self.CarteTrait` x y (+ cap demi) long r g b)''',
   f'(x :type Float) (y :type Float) (cap :type Float) (demi :type Float) (long :type Float) {COUL_PARAMS}')

# une salle à sceau : dorée quand le sceau est pris, un point doré tant qu'il reste à prendre
ev('CarteSalle', f'''(if pris
  (bind ax {borne_x(ex("x0"))})
  (bind ay {borne_y(ey("y0"))})
  {rect(coul(0.55, 0.36, 0.04, 0.34), "ax", "ay", f"(- {borne_x(ex('x1'))} ax)", f"(- {borne_y(ey('y1'))} ay)")}
  (else
    (`self.CartePoint` (* 0.5 (+ x0 x1)) (+ (* 0.5 (+ y0 y1)) 250.0) (* 2.0 $TP) 0.95 0.68 0.12)))''',
   '(x0 :type Float) (y0 :type Float) (x1 :type Float) (y1 :type Float) (pris :type Boolean)')

SALLES = [(-3000, -2700, -1200, -900), (-3000, -900, -1200, 900), (-1200, -2700, 1200, -900), (1200, -900, 3000, 900), (1200, -2700, 3000, -900)]
ev('CarteGardes', '\n'.join(
    [f'(bind jeu {acteur(JEU)})'] +
    [f'(`self.CarteSalle` {a}.0 {b}.0 {c}.0 {d}.0 (`|GetArrayItem` {v(JEU, "Sceaux", "jeu")} {i}))' for i, (a, b, c, d) in enumerate(SALLES)] +
    [f'''(for g (range 3)
  (if (not (`|GetArrayItem` {v(JEU, "GMort", "jeu")} g))
    (bind p (%pos (`|GetArrayItem` {v(JEU, "Gardes", "jeu")} g)))
    (bind c (`|GetArrayItem` {v(JEU, "GCap", "jeu")} g))
    (`self.CarteRegard` (.x p) (.y p) c 35.0 700.0 0.9 0.35 0.2)
    (`self.CartePoint` (.x p) (.y p) (* 1.5 $TP) 1.0 0.1 0.08)))''']))

ev('CarteBois', f'''(bind f {acteur(FAUNE)})
(for i (range 19)
  (bind m (`|GetArrayItem` {v(FAUNE, "Meute", "f")} i))
  (if (not (`|GetArrayItem` {v(FAUNE, "Mort", "f")} i))
    (bind p (%pos (`|GetArrayItem` {v(FAUNE, "Betes", "f")} i)))
    (if (and (>= m 0) (`|GetArrayItem` {v(FAUNE, "MChasse", "f")} (`KismetMathLibrary.Max` 0 m)))
      (`self.CartePoint` (.x p) (.y p) (* 1.2 $TP) 1.0 0.05 0.03)
      (elif (> (`|GetArrayItem` {v(FAUNE, "Fuir", "f")} i) 0.0)
        (`self.CartePoint` (.x p) (.y p) $TP 1.0 0.65 0.12)
        (elif (>= m 0)
          (`self.CartePoint` (.x p) (.y p) $TP 0.48 0.4 1.0)
          (else
            (`self.CartePoint` (.x p) (.y p) $TP 0.2 0.8 0.22)))))))
(for h (range 4)
  (if (not (`|GetArrayItem` {v(FAUNE, "HMort", "f")} h))
    (bind q (%pos (`|GetArrayItem` {v(FAUNE, "Chasseurs", "f")} h)))
    (bind c (`|GetArrayItem` {v(FAUNE, "HCap", "f")} h))
    (bind alerte (== (`|GetArrayItem` {v(FAUNE, "HEtat", "f")} h) 2))
    (`self.CarteRegard` (.x q) (.y q) c 34.0 1400.0 1.0 (`KismetMathLibrary.SelectFloat` 0.05 0.55 alerte) 0.1)
    (`self.CartePoint` (.x q) (.y q) (* 1.5 $TP) 1.0 (`KismetMathLibrary.SelectFloat` 0.05 0.55 alerte) 0.1)))''')

ev('CarteFigurants', f'''(bind d {acteur(DEFIS)})
(if (== {v(DEFIS, "Phase", "d")} 2)
  (for i (range 28)
    (if (and (`|GetArrayItem` {v(DEFIS, "FA", "d")} i) (not (`|GetArrayItem` {v(DEFIS, "FM", "d")} i)))
      (bind p (%pos (`|GetArrayItem` {v(DEFIS, "Figs", "d")} i)))
      (if (< (%abs (- (.z p) z)) 300.0)
        (bind vue (`|GetArrayItem` {v(DEFIS, "FVue", "d")} i))
        (if (> vue 0.0)
          (`self.CarteRegard` (.x p) (.y p) (`|GetArrayItem` {v(DEFIS, "FCap", "d")} i) (`|GetArrayItem` {v(DEFIS, "FDemi", "d")} i) vue 0.9 0.55 0.9))
        (`self.CartePoint` (.x p) (.y p) $TP 0.85 0.45 1.0)))))''', '(z :type Float)')

CARTE = ('$MX', '$MY', '$MW', '$MH', ('$U0', '$V0'), '$UW')
ev('DessinerCarte', f'''(bind partie {acteur(PARTIE)})
(bind mode {v(PARTIE, "MapMode", "partie")})
(if (!= mode 2)
  (bind jeu {acteur(JEU)})
  (bind joueur (`GameplayStatics.GetPlayerCharacter` 0))
  (bind p (%pos joueur))
  (bind corps (and (<= (%abs (.x p)) 3040.0) (and (>= (.y p) -2740.0) (<= (.y p) 900.0))))
  (bind aile (and (<= (%abs (.x p)) 1940.0) (and (> (.y p) 900.0) (<= (.y p) 2140.0))))
  (set `self.Dedans` (and (and (not {v(JEU, "Chauve", "jeu")}) (< (.z p) 1100.0)) (or corps aile)))
  (set `self.Grand` (== mode 1))
  (set `self.OX` (`KismetMathLibrary.SelectFloat` 3200.0 12800.0 $Dedans))
  (set `self.SX` (`KismetMathLibrary.SelectFloat` 6400.0 25600.0 $Dedans))
  (set `self.OY` (`KismetMathLibrary.SelectFloat` 2900.0 13500.0 $Dedans))
  (set `self.SY` (`KismetMathLibrary.SelectFloat` 5200.0 25600.0 $Dedans))
  (set `self.UW` (`KismetMathLibrary.SelectFloat` 0.5 1.0 (and (not $Dedans) (not $Grand))))
  (set `self.U0` (%clamp (- (/ (+ (.x p) $OX) $SX) (* 0.5 $UW)) 0.0 (- 1.0 $UW)))
  (set `self.V0` (%clamp (- (/ (+ (.y p) $OY) $SY) (* 0.5 $UW)) 0.0 (- 1.0 $UW)))
  (set `self.MH` (* haut (`KismetMathLibrary.SelectFloat` 0.86 0.27 $Grand)))
  (set `self.MW` (* $MH (`KismetMathLibrary.SelectFloat` 1.2307692 1.0 $Dedans)))
  (set `self.MX` (`KismetMathLibrary.SelectFloat` (* 0.5 (- larg $MW)) (- larg (+ $MW 12.0)) $Grand))
  (set `self.MY` (`KismetMathLibrary.SelectFloat` (* 0.5 (- haut $MH)) 142.0 $Grand))
  (set `self.TP` (%max 4.0 (* $MH 0.014)))
  (if (not $Dedans)
    {image("T_carte_domaine", CARTE)}
    (elif (> (.z p) 400.0)
      {image("T_carte_etage", CARTE)}
      (else
        {image("T_carte_rez", CARTE)})))
  (if (not {v(JEU, "EnDefi", "jeu")})
    (if $Dedans
      (if (<= (.z p) 400.0)
        (`self.CarteGardes`))
      (else
        (`self.CarteBois`))))
  (`self.CarteFigurants` (.z p))
  (bind cap (.yaw (`Actor.K2_GetActorRotation` :`self` joueur)))
  (bind px {ex("(.x p)")})
  (bind py {ey("(.y p)")})
  (bind s (* 2.2 $TP))
  (bind ax (+ px (* (%cos cap) s)))
  (bind ay (+ py (* (%sin cap) s)))
  (bind bx (+ px (* (%cos (+ cap 140.0)) s)))
  (bind by (+ py (* (%sin (+ cap 140.0)) s)))
  (bind cx (+ px (* (%cos (- cap 140.0)) s)))
  (bind cy (+ py (* (%sin (- cap 140.0)) s)))
  (if {dedans_carte("px", "py")}
    {ligne(coul(1.0, 0.12, 0.08), "ax", "ay", "bx", "by", "3.0")}
    {ligne(coul(1.0, 0.12, 0.08), "bx", "by", "px", "py", "3.0")}
    {ligne(coul(1.0, 0.12, 0.08), "px", "py", "cx", "cy", "3.0")}
    {ligne(coul(1.0, 0.12, 0.08), "cx", "cy", "ax", "ay", "3.0")})
  {texte('"Tab : carte"', "$MX", "(+ $MY (+ $MH 4.0))", "0.9", coul(0.6, 0.6, 0.6))})''', '(larg :type Float) (haut :type Float)')

# --- réécriture de BP_HUD.dsl ---
dsl = open(FICHIER, encoding='utf-8').read().rstrip()
blocs = [b for b in re.split(r'\n\n(?=\(event )', dsl) if not any(b.startswith(f'(event `{n}`') for n in NOMS)]
dessin = '\n\n'.join(blocs).replace('  ' + APPEL + '\n', '')
repere = '  (if (> (`/Game/Glencairn/Jeu/BP_Jeu.TMsg` jeu) 0.0)'
assert dessin.count(repere) == 1
dessin = dessin.replace(repere, '  ' + APPEL + '\n' + repere)
nouveau = nommer_cibles('\n\n'.join(E(g) for g in graphes))
open(FICHIER, 'w', encoding='utf-8').write(nouveau + '\n\n' + dessin + '\n')
print('BP_HUD.dsl mis à jour')
