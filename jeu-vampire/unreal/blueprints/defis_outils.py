# Outils des épreuves des lots 2 et 3 : grilles, flammes, cercles, fumées, foules, témoins, question du baron,
# chauve-souris et ménage. Exécuté par BP_Defis.py, qui fournit les aides (ev, mettre, placer, rayon...).

hypnose = {}
NB_HERSES, NB_BARREAUX, NB_FLAMMES, NB_RONDS, NB_RONDS_B, NB_NUAGES, NB_BOUFFEES = 5, 20, 40, 12, 8, 4, 7
RESERVES_PLUS = [('IHerse', NB_HERSES * NB_BARREAUX), ('IFlamme', NB_FLAMMES), ('IRond', NB_RONDS),
                 ('IRondB', NB_RONDS_B), ('IFumee', NB_NUAGES * NB_BOUFFEES)]
# les points de promenade du village (première version), loin des murs
PLACE = [(62, 52), (67, 51.4), (73, 51.4), (78, 52), (80.6, 57), (77, 61.4), (70, 60), (63, 61.4), (61.5, 56.5),
         (66.5, 56.8), (74, 56.8), (60, 49), (80.4, 47.6)]
NUL = '(%vec 0.0 0.0 -9000.0)'
ROT0 = '(%rot :`Yaw` 0.0)'
T_SCENE = '(+ $T $TIntro)'

def ET(*c):
    return c[0] if len(c) == 1 else f'(and {c[0]} {ET(*c[1:])})'
def OU(*c):
    return c[0] if len(c) == 1 else f'(or {c[0]} {OU(*c[1:])})'
def plus(a, x=0.0, y=0.0, z=0.0):
    return f'(+ {a} (%vec {x} {y} {z}))'
def vers_joueur(p):
    # l'angle (en degrés) qui regarde le Comte depuis le point p
    return f'(%atan2 (- (.y (%pos $Joueur)) (.y {p})) (- (.x (%pos $Joueur)) (.x {p})))'
def poste(i, x, y, z, c, vue=0.0, demi=34.0, mord=False, marque=0, facile=False):
    s = placer(i, x, y, z, c, vue, demi)
    if not mord:
        s += f'\n(%set $FMord {i} false)'
    if marque:
        s += f'\n(%set $FMarque {i} {marque})'
    if facile:
        s += f'\n(%set $FFacile {i} true)'
    return s
def groupe(liste):
    return '(%clear $Groupe)\n' + '\n'.join(f'(%add $Groupe {i})' for i in liste)
def pour_groupe(corps_):
    return f'(for k (range (%len $Groupe))\n (bind i $Groupe[k])\n {corps_})'
def point(x, y, z):
    return mettre('ArgP', P(x, y, z))
def rond(k, x, y, z, r=1.0, bleu=False):
    return maj_instance('IRondB' if bleu else 'IRond', k, plus(P(x, y, z), z=12.0), '(%rot :`Roll` 90.0)', f'(%vec {r} 1.0 {r})')
def sans_rond(k, bleu=False):
    return cacher_instance('IRondB' if bleu else 'IRond', k)
def flamme(k, lieu, t):
    return f'(%set $FlaPos {k} {lieu})\n(%set $FlaT {k} {t})'
def eteindre(k):
    return f'(%set $FlaT {k} 0.0)\n{cacher_instance("IFlamme", k)}'
def herse(k, x, y, z, largeur, selon_y=False):
    return f'{point(x, y, z)}\n(`self.PoserHerse` {k} {largeur * 100:.1f} {"true" if selon_y else "false"})'
def meteo(m):
    return f'(set `{CIEL}.Meteo` $Ciel {m})'
def heure(h):
    return f'(set `{CIEL}.Heure` $Ciel {h})'
LEVER = f'(`|GetArrayItem` (`{CIEL}.Levers` $Ciel) (`{CIEL}.Saison` $Ciel))'
COUCHER = f'(`|GetArrayItem` (`{CIEL}.Couchers` $Ciel) (`{CIEL}.Saison` $Ciel))'
AVANT = '(`Actor.GetActorForwardVector` :`self` $Joueur)'
def face_a(p):
    # vrai si le Comte est tourné vers le point p
    return (f'(> (`KismetMathLibrary.Dot_VectorVector` {AVANT} (`KismetMathLibrary.Normal` '
            f'(- {p} (%pos $Joueur)))) 0.25)')

# ---- grilles
ev('PoserHerse', f'''(for b (range {NB_BARREAUX})
    (bind k (+ (* h {NB_BARREAUX}) b))
    (bind u (- (* b 30.0) (* larg 0.5)))
    (if (<= (* b 30.0) larg)
      (%set $HersePos k (+ $ArgP (%vec (select `bool` selonY :`false` u :`true` 0.0) (select `bool` selonY :`false` 0.0 :`true` u) 150.0)))
      {maj_instance("IHerse", "k", "$HersePos[k]", ROT0, "(%vec 0.06 0.06 3.0)")}
      (else
        (%set $HersePos k {NUL})
        {cacher_instance("IHerse", "k")})))
  (%set $HerseH h 0.0)
  (%set $HerseOuv h false)
  (%set $HersePosee h true)
  (%set $HerseTire h 0)''', '(h :type Integer) (larg :type Float) (selonY :type Boolean)')
ev('OuvrirHerse', f'''(if (and $HersePosee[h] (not $HerseOuv[h]))
    (%set $HerseOuv h true)
    {son("Grille", 1.0, 1.0)})''', '(h :type Integer)')

# ---- fumées : quatre nuages de sept bouffées
ev('Nuage', f'''(bind n (mod $NProchain {NB_NUAGES}))
  (%set $NPos n $ArgP)
  (%set $NR n r)
  (%set $NVie n vie)
  {mettre("NProchain", "(+ $NProchain 1)")}''', '(r :type Float) (vie :type Float)')

# ---- décor, flammes, grilles, fumées et vol en chauve-souris, à chaque image
ev('MajAmbiance', f'''(for h (range {NB_HERSES})
    (if (and $HerseOuv[h] (< $HerseH[h] 300.0))
      (%set $HerseH h (+ $HerseH[h] (* 220.0 dt)))
      (for b (range {NB_BARREAUX})
        (bind k (+ (* h {NB_BARREAUX}) b))
        {maj_instance("IHerse", "k", "(+ $HersePos[k] (%vec 0.0 0.0 $HerseH[h]))", ROT0, "(%vec 0.06 0.06 3.0)")})))
  (for f (range {NB_FLAMMES})
    (if (> $FlaT[f] 0.0)
      (bind e (* $FlaT[f] (+ 1.0 (* (%sin (+ (* {T_SCENE} 900.0) (* f 57.0))) 0.18))))
      {maj_instance("IFlamme", "f", "$FlaPos[f]", ROT0, "(%vec (* e 0.6) (* e 0.6) e)")}))
  (for n (range {NB_NUAGES})
    (if (> $NVie[n] 0.0)
      (%set $NVie n (- $NVie[n] dt))
      (for b (range {NB_BOUFFEES})
        (bind k (+ (* n {NB_BOUFFEES}) b))
        (bind a (+ (* b 51.0) (* {T_SCENE} 23.0)))
        (bind lieu (+ $NPos[n] (%vec (* (%cos a) (* $NR[n] 0.6)) (* (%sin a) (* $NR[n] 0.6)) (+ 40.0 (* (mod b 3) 55.0)))))
        (bind s (* (/ $NR[n] 100.0) (%min 1.6 (%max 0.0 $NVie[n]))))
        {maj_instance("IFumee", "k", "lieu", ROT0, "(%vec s s s)")})
      (if (<= $NVie[n] 0.0)
        (for b (range {NB_BOUFFEES})
          {cacher_instance("IFumee", f"(+ (* n {NB_BOUFFEES}) b)")}))))
  (if (and (== $Phase 2) (and (not $PauseOuverte) {lire("Chauve")}))
    (`{JEU}.MajChauve` :`self` $Maitre))''', '(dt :type Float)')

ev('ViderPlus', f'''(if {lire("Chauve")}
    (`{JEU}.Transformer` :`self` $Maitre))
  (if $RatsSortis
    (`{JEU}.CacherRats` :`self` $Maitre)
    {mettre("RatsSortis", "false")})
  (`InstancedStaticMeshComponent.ClearInstances` $IHuile)
  (`InstancedStaticMeshComponent.ClearInstances` $IHerbe)
  (`InstancedStaticMeshComponent.ClearInstances` $IAura)
  (`InstancedStaticMeshComponent.ClearInstances` $IEau)
  (`InstancedStaticMeshComponent.ClearInstances` $IOr)
  (for h (range {NB_HERSES})
    (%set $HersePosee h false)
    (%set $HerseOuv h false)
    (%set $HerseH h 0.0)
    (for b (range {NB_BARREAUX})
      {cacher_instance("IHerse", f"(+ (* h {NB_BARREAUX}) b)")}))
  (for f (range {NB_FLAMMES})
    {eteindre("f")})
  (for q (range {NB_RONDS})
    {sans_rond("q")})
  (for q2 (range {NB_RONDS_B})
    {sans_rond("q2", True)})
  (for n (range {NB_NUAGES})
    (%set $NVie n 0.0))
  (for n2 (range {NB_NUAGES * NB_BOUFFEES})
    {cacher_instance("IFumee", "n2")})
  (`SceneComponent.SetVisibility` false false :`self` $LumFeu)
  (%clear $Groupe)
  (for i (range {N})
    (%set $FBool i false)
    (%set $FX i 0.0)
    (%set $FY i 0.0)
    (%set $FCp i 0.0))''' + ''.join(f'\n  {mettre(v, "0")}' for v in ('Heurts', 'Vague', 'QNum', 'IR', 'NProchain'))
   + ''.join(f'\n  {mettre(v, "false")}' for v in ('Dedans', 'Vole', 'Cle', 'Cachee', 'Traine', 'Accule', 'Saute'))
   + ''.join(f'\n  {mettre(v, "0.0")}' for v in ('Doute', 'TFixe', 'THeurt', 'Frenesie', 'Pic', 'Vanne', 'Noir', 'TCape', 'TVague', 'TFumi',
                                                  'TFoudre', 'TGriffe', 'TTir', 'Fuite', 'TVal'))
   + f'\n  {mettre("Volonte", "1.0")}')

# retour à la partie libre : les rats de la cave et le temps qu'il faisait
ev('Ranger', f'''(set `{JEU}.CaveActive` $Maitre false)
  (set `{CIEL}.Meteo` $Ciel $AvantMeteo)
  (set `{CIEL}.TMeteo` $Ciel 2.0)''')

# ---- la question posée au Comte (bal) : réponses 1, 2, 3
ev('Demander', f'''{mettre("QOuvert", "true")}
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})''')

# ---- foules et témoins
ev('Flaner', f'''(if (and (<= $FSom[i] 0.0) (<= $FEtou[i] 0.0))
    (if (> $FPause[i] 0.0)
      (%set $FPause i (- $FPause[i] dt))
      (`self.Animer` i 0 1.0)
      (else
        (%set $FHalte i (- $FHalte[i] dt))
        {mettre("ArgP", "$FDepart[i]")}
        (`self.Aller` i 110.0 dt)
        (if (or (< $Reste 80.0) (< $FHalte[i] 0.0))
          (%set $FDepart i $Place[(%hasardi 0 {len(PLACE) - 1})])
          (%set $FHalte i 14.0)
          (%set $FPause i (%hasard 0.5 3.5))))))''', '(i :type Integer) (dt :type Float)')

# le figurant voit-il le point ArgP ? (distance, cône, murs ; brume et cachettes ne comptent pas) -> $Vu
ev('VoirPoint', f'''{mettre("Vu", "false")}
  (if (and (not $FM[i]) (and (<= $FSom[i] 0.0) (<= $FEtou[i] 0.0)))
    (bind p (%pos $Figs[i]))
    (bind d (%d2 p $ArgP))
    (bind a (%abs (%norm (- (%atan2 (- (.y $ArgP) (.y p)) (- (.x $ArgP) (.x p))) $FCap[i]))))
    (if (and (< d portee) (and (< (%abs (- (.z $ArgP) (.z p))) 300.0) (< a $FDemi[i])))
      (bind (choc mur) {rayon("(+ p (%vec 0.0 0.0 160.0))", "(+ $ArgP (%vec 0.0 0.0 60.0))", "$Figs[i]")})
      {mettre("Vu", "(not mur)")}))''', '(i :type Integer) (portee :type Float)')

# la chauve-souris n'est permise que pour « Sans invitation »
ev('ToucheF', f'''(if (and (== $Defi 7) (and (== $Phase 2) (and (< $PriseFig 0) (not $PauseOuverte))))
    (`{JEU}.Transformer` :`self` $Maitre)
    (elif (and (> $Defi 0) (== $Phase 2))
      {dire("Pas d’envol pour ce défi.", 2.0)}))''')
