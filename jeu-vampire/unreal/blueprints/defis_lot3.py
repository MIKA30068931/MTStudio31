# Défis 1 (régime), 3 (pont), 4 (frénésie), 9 (invisible), 10 (duel), 13 (bétail), 14 (témoin) et 17 (le retour au
# tombeau, dernière nuit de « Sans repos »). Règles de src/epreuves1.js et epreuves2.js.

def place_liste():
    return '(%clear $Place)\n' + '\n'.join(f'(%add $Place {P(x, 0, z)})' for x, z in PLACE)
def foule(liste, vue=0.0, demi=34.0):
    s = []
    for n, i in enumerate(liste):
        x, z = PLACE[n % len(PLACE)]
        s.append(poste(i, x + ((n % 3) - 1) * 0.6, 0, z + ((n % 2) - 0.5) * 0.8, n * 1.3, vue, demi))
    return '\n'.join(s)
def lanternes(debut, lieux, h=2.6):
    return '\n'.join(flamme(debut + k, P(x, h, z), 0.28) for k, (x, z) in enumerate(lieux))
def frappe_et_fuit(i, v, portee, degats, texte, elan=0.6, repos=1.3):
    # le figurant i poursuit le Comte et frappe
    return f'''(bind p{i} (%pos $Figs[{i}]))
    (if (and (> (%d2 p{i} (%pos $Joueur)) 150.0) (<= $FElan[{i}] 0.0))
      {mettre("ArgP", f"(%vec (.x (%pos $Joueur)) (.y (%pos $Joueur)) (.z p{i}))")}
      (`self.Aller` {i} {v} dt)
      (else
        (`self.Cap` {i} {vers_joueur(f"(%pos $Figs[{i}])")})))
    (`self.Frapper` {i} dt {portee} {degats} {elan} {repos} "{texte}")'''

# ------------------------------------------------------------------ 1. Le Régime strict
RONDES1 = [(21, (48.3, 60), [(48.3, 63), (48.3, 46)]), (22, (61.5, 51.6), [(61.5, 51.6), (78, 51.6), (78, 57), (61.5, 57)]),
           (23, (83.3, 62), [(83.3, 62), (83.3, 47.5)]), (24, (77, 63.2), [(77, 63.2), (62, 63.2)])]
GRILLES = [(58.6, 52.4), (82, 56), (70.4, 65.4), (61, 45), (80, 45.4), (70.4, 47.2)]
RATS = '(`' + JEU + '.Rats` $Maitre)'
def rat(i):
    return f'(`|GetArrayItem` {RATS} {i})'

installer[1] = '\n'.join([
    depart(48.3, 0, 37, 0, 45), plan((62.5, 6.4, 62.5), (65.5, 3.4, 60.5), (70, 1.5, 54), (74, 1.4, 51)),
    '\n'.join(poste(i, x, 0, z, 0, 800, 31.5, True) + '\n' + ronde(i, 0, pts) for i, (x, z), pts in RONDES1),
    poste(15, 70.6, 0, 71.9, PI, 750, 31.5, True),
    groupe([21, 22, 23, 24, 15]),
    herse(0, 70, 0, 74, 5),
    '\n'.join(f'''(%set $RatPos {k} {P(x, 0.02, z)})
(%set $RatCap {k} {k * 57.0})
(%set $RatT {k} 0.5)
(%set $RatVif {k} true)
(%cacher {rat(k)} false)
(%goto {rat(k)} $RatPos[{k}])''' for k, (x, z) in enumerate(GRILLES)),
    mettre('RatsSortis', 'true'),
    mettre('Soif', '1.5'), mettre('Morsure', '2'), mettre('MortTexte', '"La faim vous a terrassé avant la porte."'),
    objectif('Rejoignez la porte du sud. Trouvez la clé du portier.'),
])
maj[1] = '\n'.join([
    f'''(for r (range {len(GRILLES)})
  (if $RatVif[r]
    (%set $RatT r (- $RatT[r] dt))
    (if (<= $RatT[r] 0.0)
      (%set $RatT r (%hasard 0.5 1.6))
      (%set $RatCap r (%hasard -180.0 180.0)))
    (bind p $RatPos[r])
    (bind d (%d2 p (%pos $Joueur)))
    (bind v (* (select `bool` (< d 300.0) :`false` 140.0 :`true` 300.0) dt))
    (%set $RatPos r (+ p (%vec (* (%cos $RatCap[r]) v) (* (%sin $RatCap[r]) v) 0.0)))
    (`Actor.K2_SetActorLocationAndRotation` (`|GetArrayItem` {RATS} r) $RatPos[r] (%rot :`Yaw` (- $RatCap[r] 90.0)) false true)))''',
    # chaque rat reste autour de sa grille
    '\n'.join(f'(if (> (%d2 $RatPos[{k}] {P(x, 0, z)}) 180.0)\n  (%set $RatCap {k} (%atan2 (- {z * 100:.1f} (.y $RatPos[{k}])) (- {x * 100:.1f} (.x $RatPos[{k}]))))\n  (%set $RatT {k} 0.6))' for k, (x, z) in enumerate(GRILLES)),
    surveiller([21, 22, 23, 24, 15]),
    '(if $Pris\n  (`self.Echouer` "La milice vous a reconnu : la cloche sonne, le quartier s’éveille."))',
    f'''(if (and (not $Cle) (and (> $FSom[15] 0.0) (and (< $PriseFig 0) (< (%d2 (%pos $Figs[15]) (%pos $Joueur)) 170.0))))
  {mettre("Cle", "true")}
  {son("Cor", 0.5, 1.5)}
  {dire("Vous cueillez la clé à sa ceinture.", 2.5)})''',
    f'''(if (and $Cle (not $HerseOuv[0]))
  (`self.OuvrirHerse` 0)
  {repere(70, 0, 77, 2.0)}
  {objectif("La porte est ouverte. Quittez le quartier, les mains propres.")})''',
    jauge(2, 'Soupçon de la milice', '$Mefiance'),
    f'''(if (and $Cle $ButActif)
  (set `self.ArgP` $But)
  (`self.Sur` 240.0)
  (if $Vu
    {son("Glas", 0.7, 0.95)}
    (`self.Reussir` "L’allée est déserte, la cloche sonne doucement. Aucun mort cette nuit : seulement quelques hommes un peu pâles.")))''',
])
agir[1] = f'''(bind j (%pos $Joueur))
(for r (range {len(GRILLES)})
  (if (and (not $Fait) (and $RatVif[r] (< (%d2 $RatPos[r] (%pos $Joueur)) 170.0)))
    {mettre("Fait", "true")}
    (%set $RatVif r false)
    (%cacher (`|GetArrayItem` {RATS} r) true)
    {son("Morsure", 0.7, 1.6)}
    (`self.Boire` 16.0)
    {dire("Un rat. Sang médiocre, mains propres (+16).", 2.0)}))'''
apresmort[1] = '(`self.Echouer` "Un homme est mort. Le régime strict ne pardonne pas la dernière goutte.")'
apresgorgee[1] = f'''(if (== i 15)
  {mettre("Cle", "true")}
  {dire("Il titube… et la clé change de poche.", 2.5)})'''

# ------------------------------------------------------------------ 4. Résistance à la frénésie
MARCHE = [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13]
ETALS = [(64, 58.8), (70.4, 59.8), (76, 58.4), (72, 48.6)]

installer[4] = '\n'.join([
    depart(48.4, 0, 54, PI / 2, 9), plan((61, 6, 62), (66, 3.4, 60), (70, 1.4, 54), (76, 1.4, 52)),
    place_liste(), foule(MARCHE), groupe(MARCHE),
    poste(6, 70.4, 0, 58.4, PI),
    '\n'.join('\n'.join([boite('IBois', 2.0, 0.9, 0.9, x, 0.45, z), boite('IRideau', 2.3, 0.08, 1.4, x, 2.45, z),
                         boite('IBois', 0.1, 2.4, 0.1, x - 1.05, 1.2, z + 0.6), boite('IBois', 0.1, 2.4, 0.1, x + 1.05, 1.2, z + 0.6)]) for x, z in ETALS),
    lanternes(0, [(x + 1.05, z + 0.6) for x, z in ETALS] + [(x - 1.05, z + 0.6) for x, z in ETALS]),
    repere(80.5, 0, 70.6, 1.0),
    mettre('Frenesie', '0.25'), mettre('PasH', 'true'), mettre('PasB', 'true'),
    objectif('Traversez la place jusqu’à la ruelle calme, au sud-est.'),
])
maj[4] = '\n'.join([
    '(bind tenu (and $EBas (> $Volonte 0.0)))',
    mettre('Volonte', '(%clamp (+ $Volonte (* dt (select `bool` tenu :`false` 0.12 :`true` -0.17))) 0.0 1.0)'),
    pour_groupe('(`self.Flaner` i (select `bool` (> $Pic 0.0) :`false` dt :`true` (* dt 0.2)))'),
    mettre('D', '999999.0'), mettre('Proche', '6'),
    f'''(for k2 (range (%len $Groupe))
  (bind i2 $Groupe[k2])
  (if (< (%d2 (%pos $Figs[i2]) (%pos $Joueur)) $D)
    {mettre("D", "(%d2 (%pos $Figs[i2]) (%pos $Joueur))")}
    {mettre("Proche", "i2")}))''',
    f'(if (< (%d2 (%pos $Figs[6]) (%pos $Joueur)) $D)\n  {mettre("D", "(%d2 (%pos $Figs[6]) (%pos $Joueur))")}\n  {mettre("Proche", "6")})',
    mettre('Frenesie', '(%max 0.0 (+ $Frenesie (* dt (+ (select `bool` (< $D 320.0) :`false` -0.03 :`true` (+ (* 0.13 (- 1.0 (/ $D 320.0))) 0.03)) '
                       '(+ (select `bool` tenu :`false` 0.0 :`true` -0.12) (select `bool` $Court :`false` 0.0 :`true` 0.12))))))'),
    # l'appel du sang tire le Comte vers le cou le plus proche
    f'''(if (< $D 360.0)
  (bind appel (* (%max 0.0 (- $Frenesie 0.15)) (select `bool` tenu :`false` 1.0 :`true` 0.15)))
  (`Pawn.AddMovementInput` $Joueur (`KismetMathLibrary.Normal` (- (%pos $Figs[$Proche]) (%pos $Joueur))) (* appel 0.65)))''',
    mettre('THeurt', '(- $THeurt dt)'),
    f'''(if (and (< $D 72.0) (<= $THeurt 0.0))
  {mettre("THeurt", "1.6")}
  {mettre("Heurts", "(+ $Heurts 1)")}
  {mettre("Frenesie", "(+ $Frenesie 0.14)")}
  {son("Bois", 0.6, 0.5)}
  {dire('(select `bool` (== $Heurts 1) :`false` (select `bool` (== $Heurts 2) :`false` "« Ces yeux… Seigneur ! »" :`true` "« Vos mains sont glacées, monsieur… »") :`true` "« Hé ! Regardez où vous allez ! »")', 2.0)}
  (`self.Cap` $Proche (+ {vers_joueur("(%pos $Figs[$Proche])")} 180.0))
  (%set $FPause $Proche 2.0))''',
    mettre('TCape', '(- $TCape dt)'),
    f'(if (<= $TCape 0.0)\n  {mettre("TCape", "(- 1.1 (* 0.6 (%min 1.0 $Frenesie)))")}\n  {son("Coeur", "(+ 0.6 $Frenesie)", 1.0)})',
    # le marchand s'entaille le doigt
    f'''(if (and (== $Etape 0) (< (%d2 (%pos $Figs[6]) (%pos $Joueur)) 500.0))
  {mettre("Etape", "1")}
  {mettre("Pic", "3.4")}
  {mettre("Frenesie", "(%max $Frenesie 0.45)")}
  (%set $FMarque 6 2)
  {son("Lame", 0.8, 1.6)}
  {dire("Le marchand s’entaille le doigt. DÉTOURNEZ LE REGARD et tenez E !", 3.4)})''',
    f'''(if (> $Pic 0.0)
  {mettre("Pic", "(- $Pic dt)")}
  {mettre("Frein", "0.55")}
  {mettre("Frenesie", "(%max 0.0 (+ $Frenesie (* dt (select `bool` " + face_a("(%pos $Figs[6])") + " :`false` (select `bool` tenu :`false` 0.1 :`true` -0.05) :`true` 0.3))))")}
  (if (<= $Pic 0.0)
    {mettre("Frein", "1.0")}
    (%set $FMarque 6 0)
    {dire("Vous avez tenu. La ruelle est derrière lui.", 2.5)}))''',
    poser('Voile', '(%clamp (* (- $Frenesie 0.3) 0.4) 0.0 0.28)'),
    jauge(1, 'Frénésie', '$Frenesie'),
    jauge(2, '(%cat "Volonté (tenez E) — bousculades " (%cat (%str $Heurts) "/3"))', '$Volonte'),
    f'(if (>= $Frenesie 1.0)\n  {son("Morsure", 1.0, 1.0)}\n  (`self.Echouer` "Vos crocs ont décidé pour vous. Le marché hurle."))',
    '(if (>= $Heurts 3)\n  (`self.Echouer` "Trop de regards sur ce passant livide et brutal. On crie au vampire."))',
    f'''(if $ButActif
  (set `self.ArgP` $But)
  (`self.Sur` 130.0)
  (if $Vu
    {son("Souffle", 1.0, 0.7)}
    (`self.Reussir` "Derrière les échoppes, le silence. Vous soufflez enfin : personne n’a rien vu, personne n’a saigné… par vous.")))''',
])
agir[4] = mettre('Fait', 'true')

# ------------------------------------------------------------------ 9. Invisible de bout en bout
CAMP9 = [(15, (-78, 59.6), [(-78, 59.6), (-70.4, 60.6), (-70.6, 65.4), (-77.6, 66.6)]), (16, (-70.6, 65.4), [(-70.6, 65.4), (-70.4, 60.6), (-78, 59.6), (-77.6, 66.6)]),
         (17, (-83, 63), [(-83, 60.6), (-83, 65.8)]), (18, (-65, 61), [(-65, 61), (-65, 66)]), (19, (-74, 65), None), (20, (-73.8, 57.6), [(-78.6, 57.8), (-70.4, 57)])]
HERBES = [(-85.5, 53, 2.2), (-85, 72, 2.4), (-63.5, 72.5, 2.4), (-70, 52, 2.2), (-63, 53.5, 2)]
FEU = (-74, 63)
CAMPIONS = [c[0] for c in CAMP9]

def touffes(x, z, r):
    s = []
    for k in range(16):
        a, d = k * 2.39996, r * 0.82 * ((k + 1) / 16) ** 0.5
        s.append(instance('IHerbe', P(x + math.cos(a) * d, 0.45, z + math.sin(a) * d), round(k * 37.0 % 360, 1), (0.55, 0.55, 1.0)))
    return '\n'.join(s)

installer[9] = '\n'.join([
    depart(-91.5, 0, 63, PI / 2, 90), plan((-94, 7, 50), (-84, 9, 46), (-74, 1, 63)),
    '\n'.join(poste(i, x, 0, z, PI, 900 if i == 20 else 800, 28.6 if i == 20 else 31.5, True) + ('\n' + ronde(i, 0, pts) if pts else '') for i, (x, z), pts in CAMP9),
    groupe(CAMPIONS),
    flamme(0, P(FEU[0], 0.7, FEU[1]), 1.1), flamme(1, P(FEU[0] + 0.25, 0.45, FEU[1] + 0.15), 0.7), flamme(2, P(FEU[0] - 0.2, 0.4, FEU[1] - 0.2), 0.6),
    f'(`SceneComponent.K2_SetWorldLocation` {P(FEU[0], 1.6, FEU[1])} false false :`self` $LumFeu)',
    '(`SceneComponent.SetVisibility` true false :`self` $LumFeu)',
    '\n'.join(touffes(*h) + '\n' + ombre(*h) for h in HERBES),
    objectif('Sentinelles : 6. Les hautes herbes vous cachent.'),
])
maj[9] = '\n'.join([
    f'''(if (> $Noir 0.0)
  {mettre("Noir", "(- $Noir dt)")}
  (if (<= $Noir 0.0)
    {flamme(0, P(FEU[0], 0.7, FEU[1]), 1.1)}
    {flamme(1, P(FEU[0] + 0.25, 0.45, FEU[1] + 0.15), 0.7)}
    {flamme(2, P(FEU[0] - 0.2, 0.4, FEU[1] - 0.2), 0.6)}
    (`SceneComponent.SetVisibility` true false :`self` $LumFeu)
    {dire("Quelqu’un a rallumé le feu.", 2.5)}))''',
    # ce que chacun voit dépend du feu
    pour_groupe('''(%set $FVue i (select `bool` (> $Noir 0.0) :`false` (select `bool` (== i 20) :`false` 800.0 :`true` 900.0) :`true` 260.0))
 (%set $FV i (select `bool` (> $Noir 0.0) :`false` 150.0 :`true` 90.0))'''),
    surveiller(CAMPIONS),
    '(if $Pris\n  (`self.Echouer` "Le cor sonne dans la nuit. Le camp est debout."))',
    # un corps vu par un camarade
    mettre('Pris', 'false'),
    '\n'.join(f'''(if (and $FA[{c}] (and $FM[{c}] (< (- $T $FMortA[{c}]) 4.5)))''' + ''.join(f'''
  (if (and (not $FM[{g}]) (!= {g} {c}))
    {mettre("ArgP", f"(%pos $Figs[{c}])")}
    (`self.VoirPoint` {g} (+ $FVue[{g}] 100.0))
    (if $Vu
      {mettre("Pris", "true")}))''' for g in CAMPIONS) + ')' for c in CAMPIONS),
    f'(if $Pris\n  {son("Cor", 1.0, 1.0)}\n  (`self.Echouer` "Un corps, à la vue de tous. Le cor sonne."))',
    '(`self.Cendres` 4.5)',
    mettre('Vivants', '0'), mettre('Compte', '0'),
    pour_groupe(f'''(if (not $FM[i])
   {mettre("Vivants", "(+ $Vivants 1)")})
 (if (and $FA[i] $FM[i])
   {mettre("Compte", "(+ $Compte 1)")})'''),
    objectif('(%cat "Sentinelles : " (%cat (%str $Vivants) (select `bool` (> $Noir 0.0) :`false` ". Les corps se changent en cendres en quelques secondes." :`true` ". Le noir est à vous.")))'),
    jauge(2, 'Alerte', '$Mefiance'),
    '(if (and (== $Vivants 0) (== $Compte 0))\n  (`self.Reussir` "Le camp est plongé dans un silence de mort. Aucun cri, aucune alerte. Au matin, on trouvera six manteaux vides."))',
])
agir[9] = f'''(bind j (%pos $Joueur))
{mettre("Pris", "false")}
(for k (range (%len $Groupe))
  (bind i $Groupe[k])
  (if (and (not $FM[i]) (< (%d2 (%pos $Figs[i]) (%pos $Joueur)) 190.0))
    {mettre("Pris", "true")}))
(if (and (<= $Noir 0.0) (and (not $Pris) (< (%d2 j {P(FEU[0], 0, FEU[1])}) 300.0)))
  {mettre("Fait", "true")}
  {mettre("Noir", "26.0")}
  {eteindre(0)}
  {eteindre(1)}
  {eteindre(2)}
  (`SceneComponent.SetVisibility` false false :`self` $LumFeu)
  {son("Souffle", 1.4, 0.5)}
  {dire("« Qui a éteint le feu ? » — « Tais-toi… j’ai entendu quelque chose. »", 4.0)})'''

# ------------------------------------------------------------------ 10. Le Duel au sol
ROUTE10 = [(60.3, 60.6), (60.3, 63.4), (60.3, 72.6), (70.5, 72.6), (70.6, 64), (80.6, 63.4), (83.4, 57), (83.4, 46.4), (80.3, 44),
           (80.3, 35.7), (70.4, 35.7), (70.4, 45.4), (61.4, 46.6), (60.6, 52), (48.4, 54.4), (48.4, 64), (48.4, 72.5)]
HERSES10 = [(60.3, 66.5, 3), (70.5, 67.4, 5), (80.3, 39.6, 10), (70.4, 39.6, 12)]
R = 3

installer[10] = '\n'.join([
    depart(66.6, 0, 51.4, -PI / 2, 100), plan((63, 5.4, 60.5), (64, 3.6, 58), (60.6, 1.4, 52), (60.3, 1.2, 66)),
    poste(R, 62, 0, 53, 0, marque=3), f'(%set $FPv {R} 5.0)', f'(%set $FEtou {R} 0.0)',
    '\n'.join(f'(%add $Route {P(x, 0, z)})' for x, z in ROUTE10),
    mettre('PasH', 'true'), mettre('Limite', '100.0'), mettre('TFumi', '5.0'),
    mettre('Tard', '"Le renégat s’est évanoui dans la brume."'), mettre('MortTexte', '"La dague du renégat était trempée d’argent."'),
    meteo(1),
    objectif('Rattrapez le renégat.'),
])
maj[10] = '\n'.join([
    mettre('TGriffe', '(- $TGriffe dt)'),
    # dans ses fumigènes, le Comte patauge
    mettre('Frein', '1.0'),
    f'''(for n (range {NB_NUAGES})
  (if (and (> $NVie[n] 0.0) (< (%d2 (%pos $Joueur) $NPos[n]) (+ $NR[n] 50.0)))
    {mettre("Frein", "0.42")}))''',
    poser('Voile', '(select `bool` (< $Frein 1.0) :`false` 0.0 :`true` 0.2)'),
    f'(bind r (%pos $Figs[{R}]))',
    '(bind d (%d2 r (%pos $Joueur)))',
    f'''(if (not $Accule)
  {mettre("Fuite", "(%max 0.0 (- $Fuite dt))")}
  (bind v (select `bool` (> $Fuite 0.0) :`false` (select `bool` (< d 500.0) :`false` (select `bool` (< d 1400.0) :`false` 400.0 :`true` 500.0) :`true` 570.0) :`true` 750.0))
  (if (<= $FEtou[{R}] 0.0)
    {mettre("ArgP", "$Route[$IR]")}
    (`self.Aller` {R} v dt)
    (if (< $Reste 90.0)
''' + '\n'.join(f'''      (if (and (== $IR {i}) (and (not $HersePosee[{h}]) (> d 240.0)))
        {herse(h, x, 0, z, 2.6)})''' for h, (x, z, i) in enumerate(HERSES10)) + f'''
      {mettre("IR", "(+ $IR 1)")}
      (if (>= $IR {len(ROUTE10)})
        {mettre("Accule", "true")}
        (%set $FPv {R} (%max 3.0 $FPv[{R}]))
        (%set $FAnim {R} -1)
        {objectif("Une impasse ! Il tire sa dague. Finissez-en (E, bond : C).")}
        {dire("« Alors viens, sangsue ! »", 2.5)})))
  {mettre("TFumi", "(- $TFumi dt)")}
  (if (and (< $TFumi 0.0) (< d 1200.0))
    {mettre("TFumi", "6.5")}
    {mettre("ArgP", f"(%pos $Figs[{R}])")}
    (`self.Nuage` 190.0 6.0)
    {son("Brule", 0.6, 0.6)})
  (elif (and (not $FM[{R}]) (<= $FEtou[{R}] 0.0))
    {frappe_et_fuit(R, 340.0, 180.0, 15.0, "L’argent de la dague vous mord.", 0.5, 1.1)}))''',
    jauge(2, 'Le renégat', f'(/ $FPv[{R}] 5.0)'),
])
agir[10] = '\n'.join([
    mettre('Fait', 'true'),
    '(bind j (%pos $Joueur))',
    mettre('Pris', 'false'),
    '\n'.join(f'''(if (and (not $Pris) (and $HersePosee[{h}] (and (not $HerseOuv[{h}]) (< (%d2 j {P(x, 0, z)}) 200.0))))
  {mettre("Pris", "true")}
  (%set $HerseTire {h} (+ $HerseTire[{h}] 1))
  {son("Grille", 0.7, 1.3)}
  (if (>= $HerseTire[{h}] 3)
    (`self.OuvrirHerse` {h})
    {dire("Vous arrachez la herse de ses gonds.", 1.5)}))''' for h, (x, z, i) in enumerate(HERSES10)),
    f'''(if (and (not $Pris) (<= $TGriffe 0.0))
  {mettre("TGriffe", "0.45")}
  {son("Siffle", 0.8, 1.4)}
  (if (< (%d2 (%pos $Figs[{R}]) j) 220.0)
    (if (and (> $FElan[{R}] 0.0) (< $FElan[{R}] 0.3))
      {mettre("TPare", "0.4")}
      (elif (or $Accule (<= $Fuite 0.0))
        (%set $FPv {R} (%max (select `bool` $Accule :`false` 3.0 :`true` 0.0) (- $FPv[{R}] 1.0)))
        (if $Accule
          (%set $FEtou {R} 0.3))
        {son("Morsure", 0.6, 1.4)}
        (if (<= $FPv[{R}] 0.0)
          (`self.Tuer` {R})
          (`self.Reussir` "Au fond de l’impasse, le silence revient. Vous n’avez pas quitté le pavé une seule fois.")
          (elif (not $Accule)
            {mettre("ArgP", f"(%pos $Figs[{R}])")}
            (`self.Nuage` 170.0 5.0)
            {mettre("Fuite", "2.0")}
            {dire("Il vous échappe dans la fumée !", 1.6)}))))))''',
])

# ------------------------------------------------------------------ 13. Protéger le bétail
MAISONS = [(55.6, 44.4, 'au nord-ouest'), (76, 63.6, 'au sud'), (83.6, 48.6, 'à l’est')]
PORTES = [(8, (65.4, 44.4), 0), (9, (55.6, 63.6), PI), (6, (85.6, 63.4), PI)]
VAGUES = [[25, 26], [21, 22, 23], [24, 15, 16]]
CHASSEURS = [i for v in VAGUES for i in v]
def maison_feu(k):
    x, z, _ = MAISONS[k]
    return P(x, 2.4, z - 0.8 if z < 50 else z + 0.8)

def une_vague(n):
    s = []
    for k, i in enumerate(VAGUES[n]):
        x, z = (69.4 + k * 0.8, 71 + k * 0.7) if n == 1 else (47.4, 52.6 + k * 1.3)
        s.append(poste(i, x, 0, z, 0, 600, 31.5, True))
        s.append(f'(%set $FRole {i} {(k + n + 1) % 3})')
    messages = ['Deux torches à la porte de l’ouest !', 'Trois autres, par le sud !', 'Dernière vague. Ils se séparent !']
    s += [dire(messages[n], 3.0), son('Cor', 0.6, 1.0)]
    return '\n'.join(s)
ev('LancerVague', '\n'.join(f'(if (== $Vague {n})\n{une_vague(n)})' for n in range(3)) + f'\n{mettre("Vague", "(+ $Vague 1)")}')

installer[13] = '\n'.join([
    depart(62, 0, 53, -PI / 2, 80), plan((63, 6, 61), (58.5, 3.2, 55.5), (47, 1.6, 54)),
    '\n'.join(f'(%set $MPos {k} {P(x, 0, z)})\n(%set $MFeu {k} 0.0)' for k, (x, z, _) in enumerate(MAISONS)),
    '\n'.join(f'(%set $FBut {i} {P(x, 0, z)})\n(%set $FCp {i} {cap(c)})\n(%set $FY {i} {9 + k * 7}.0)\n(%set $FX {i} 0.0)' for k, (i, (x, z), c) in enumerate(PORTES)),
    mettre('Gain', '12.0'), mettre('TVague', '3.0'),
    mettre('MortTexte', '"Les chasseurs brandissent votre cape. Le village brûle."'),
    meteo(3),
    '(`self.LancerVague`)',
])

def villageois(i):
    # il sort sur le perron avec sa lanterne, puis rentre
    lanterne = 11 + PORTES_I.index(i)
    return f'''(%set $FY {i} (- $FY[{i}] dt))
(if (<= $FX[{i}] 0.0)
  (if (<= $FY[{i}] 0.0)
    (%set $FX {i} 6.5)
    {mettre("ArgP", f"$FBut[{i}]")}
    (`self.Placer` {i} $FCp[{i}] 900.0 37.0)
    (%set $FMord {i} false)
    {son("Grille", 0.4, 1.5)}
    {dire("Une porte s’ouvre : un villageois sort avec sa lanterne !", 2.2)})
  (else
    (%set $FX {i} (- $FX[{i}] dt))
    (`self.Cap` {i} (+ $FCp[{i}] (* (%sin (* $FX[{i}] 57.3)) 34.0)))
    {flamme(lanterne, plus(f"(%pos $Figs[{i}])", x=25.0, z=120.0), 0.22)}
    (if (and (or (>= $PriseFig 0) (> $TBrume 2.4)) (not $Cache))
      {mettre("ArgP", "(%pos $Joueur)")}
      (`self.VoirPoint` {i} 900.0)
      (if $Vu
        {mettre("Doute", "(+ $Doute (* dt 1.6))")}))''' + ''.join(f'''
    (if (and $FA[{c}] $FM[{c}])
      {mettre("ArgP", f"(%pos $Figs[{c}])")}
      (`self.VoirPoint` {i} 1000.0)
      (if $Vu
        {mettre("Doute", "(+ $Doute (* dt 0.9))")}))''' for c in CHASSEURS) + f'''
    (if (<= $FX[{i}] 0.0)
      (%set $FY {i} (%hasard 11.0 19.0))
      (%cacher $Figs[{i}] true)
      (%set $FA {i} false)
      {eteindre(lanterne)})))'''
PORTES_I = [i for i, _, _ in PORTES]

def chasseur(i):
    torche = 3 + CHASSEURS.index(i)
    return f'''(if (and $FA[{i}] (not $FM[{i}]))
  {flamme(torche, plus(f"(%pos $Figs[{i}])", z=190.0), 0.4)}
  {mettre("Vivants", "(+ $Vivants 1)")}
  (if (and (<= $FSom[{i}] 0.0) (<= $FEtou[{i}] 0.0))
    (`self.Voit` {i})
    (%set $FSoup {i} (%clamp (+ $FSoup[{i}] (* dt (select `bool` $Vu :`false` -0.25 :`true` 1.4))) 0.0 1.0))
    (if (>= $FSoup[{i}] 1.0)
      (%set $FColere {i} 6.0))
    (if (> $FColere[{i}] 0.0)
      (%set $FColere {i} (- $FColere[{i}] dt))
      {frappe_et_fuit(i, 400.0, 180.0, 14.0, "Une torche en plein visage !")}
      (else
''' + '\n'.join(f'''        (if (and (== $FRole[{i}] {m}) (>= $MFeu[{m}] 1.0))
          (%set $FRole {i} {(m + 1) % 3}))''' for m in range(3)) + f'''
        {mettre("ArgP", f"(+ $MPos[$FRole[{i}]] (%vec {((CHASSEURS.index(i) % 3) - 1) * 70.0} 0.0 0.0))")}
        (if (< (%d2 (%pos $Figs[{i}]) $ArgP) 150.0)
          (`self.Animer` {i} 0 1.0)
          (%set $MFeu $FRole[{i}] (+ $MFeu[$FRole[{i}]] (/ dt 17.0)))
          (else
            (`self.Aller` {i} 210.0 dt))))))
  (else
    {eteindre(torche)}))'''

maj[13] = '\n'.join([
    mettre('Vivants', '0'),
    '\n'.join(chasseur(i) for i in CHASSEURS),
    # les maisons : le feu gagne, ou retombe quand on les laisse en paix
    '\n'.join(f'''{mettre("Fait", "false")}
''' + '\n'.join(f'(if (and $FA[{i}] (and (not $FM[{i}]) (< (%d2 (%pos $Figs[{i}]) $MPos[{m}]) 220.0)))\n  {mettre("Fait", "true")})' for i in CHASSEURS) + f'''
(if (not $Fait)
  (%set $MFeu {m} (%max 0.0 (- $MFeu[{m}] (/ dt 40.0)))))
(if (> $MFeu[{m}] 0.03)
  {flamme(34 + m, maison_feu(m), f"(* (+ 0.3 $MFeu[{m}]) 1.7)")}
  (else
    {eteindre(34 + m)}))''' for m in range(3)),
    '\n'.join(villageois(i) for i in PORTES_I),
    '(`self.Cendres` 3.0)',
    mettre('D', '(%max $MFeu[0] (%max $MFeu[1] $MFeu[2]))'),
    objectif('(%cat "Vague " (%cat (%str $Vague) (%cat "/3 — chasseurs : " (%cat (%str $Vivants) (select `bool` (> $D 0.05) :`false` "" :`true` " — une maison brûle !")))))'),
    jauge(1, 'Incendie', '$D'), jauge(2, 'Doute des villageois', '$Doute'),
    '(if (>= $D 1.0)\n  (`self.Echouer` "Une maison s’effondre. Vos réserves fuient dans la forêt."))',
    '(if (>= $Doute 1.0)\n  (`self.Echouer` "« C’est LUI, le monstre ! » Vous avez sauvé un village qui, désormais, vous traquera."))',
    f'''(if (== $Vivants 0)
  (if (< $Vague 3)
    {mettre("TVague", "(- $TVague dt)")}
    (if (< $TVague 0.0)
      {mettre("TVague", "3.0")}
      (`self.LancerVague`))
    (else
      {mettre("Compte", "0")}
      (for o (range {N})
        (if (and $FA[o] $FM[o])
          {mettre("Compte", "(+ $Compte 1)")}))
      (if (== $Compte 0)
        (for o2 (range {NB_FLAMMES})
          {eteindre("o2")})
        (`self.Reussir` "Au matin, ils chantent leur « miracle » autour du puits. Depuis la lisière, vous les comptez, un par un, avec tendresse.")))))''',
])

# ------------------------------------------------------------------ 14. Zéro témoin
TEMOINS = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13]
ISSUES = [(46.4, 54), (70.4, 74.6), (80.3, 35.6), (60.4, 35.6)]
CACHES = [(60.3, 65.4), (70.5, 65.2), (70.4, 43.9), (80.3, 43.4)]
RONDE_BAILLI = [(72.6, 55.6), (72.6, 52.2), (78, 52.2), (78, 60.6)]

installer[14] = '\n'.join([
    depart(62, 0, 57, 2, 95), plan((79, 7, 62), (64, 5, 63), (70, 1.4, 54)),
    place_liste(), foule(TEMOINS), groupe(TEMOINS),
    poste(0, 78, 0, 61, 0, marque=2, mord=True, facile=True), ronde(0, 0, RONDE_BAILLI, 1.2, 2.0),
    objectif('Suivez le bailli. Choisissez votre instant.'),
])
refuser[14] = f'(if (!= i 0)\n  {mettre("Fait", "true")})'
agir[14] = f'''(if (or (> $Limite 0.0) (>= (%d2 (%pos $Figs[0]) (%pos $Joueur)) 190.0))
  {mettre("Fait", "true")})'''
# la sortie la plus proche, avec un peu de hasard
def fuir(i):
    s = mettre('D', '999999.0')
    for x, z in ISSUES:
        s += f'''
 {mettre("DP", f"(+ (%d2 (%pos $Figs[{i}]) {P(x, 0, z)}) (%hasard 0.0 900.0))")}
 (if (< $DP $D)
   {mettre("D", "$DP")}
   (%set $FBut {i} {P(x, 0, z)}))'''
    return s
apresmort[14] = '\n'.join([
    mettre('Limite', '(+ $T 30.0)'), son('Glas', 1.0, 1.1),
    f'''(for k (range (%len $Groupe))
 (bind g $Groupe[k])
 (%set $FBool g true)
 (%set $FMarque g 1)
 (%set $FVue g 900.0)
 (%set $FDemi g 51.0)
 {fuir("g")}
 (%set $FY g (%hasard 0.4 2.2)))''',
    '\n'.join(rond(k, x, 0, z, 0.9) for k, (x, z) in enumerate(CACHES)),
    mettre('Tard', '"Trente secondes. La rumeur court, ou quelqu’un trébuche sur le corps du bailli."'),
    dire('La foule hurle ! H : onde d’oubli. E : traîner le corps.', 3.5),
])
hypnose[14] = f'''(if (> $Limite 0.0)
  {mettre("Fait", "true")}
  {mettre("CdH", "1.4")}
  {poser("Sang", f"(- {lire('Sang')} 8.0)")}
  {son("Note", 1.0, 0.5)}
  {mettre("Compte", "0")}
  (for k (range (%len $Groupe))
    (bind i $Groupe[k])
    (if (and $FBool[i] (< (%d2 (%pos $Figs[i]) (%pos $Joueur)) 950.0))
      (%set $FBool i false)
      (%set $FMarque i 0)
      (%set $FEtou i 2.5)
      (`self.Animer` i 0 0.3)
      {mettre("Compte", "(+ $Compte 1)")}))
  {dire('(%cat "Mémoires effacées : " (%str $Compte))', 1.4)})'''
maj[14] = '\n'.join([
    '(bind j (%pos $Joueur))',
    f'''(if (<= $Limite 0.0)
  (for k (range (%len $Groupe))
    (bind i $Groupe[k])
    (`self.Flaner` i dt))
  (`self.Patrouiller` 0 dt)
  (else
    (for k3 (range (%len $Groupe))
      (bind g $Groupe[k3])
      (if (<= $FEtou[g] 0.0)
        (if (not $FBool[g])
          (`self.Flaner` g dt)
          (if (and $Traine (not $Cachee))
            {mettre("ArgP", "(%pos $Figs[0])")}
            (`self.VoirPoint` g 450.0)
            (if $Vu
              (%set $FBool g true)
              (%set $FMarque g 1)
              {fuir("g")}
              (%set $FY g 1.0)))
          (elif (> $FY[g] 0.0)
            (%set $FY g (- $FY[g] dt))
            (`self.Cap` g (+ $FCap[g] (* dt 286.0)))
            (`self.Animer` g 0 1.6)
            (else
              {mettre("ArgP", "$FBut[g]")}
              (`self.Aller` g 330.0 dt)
              (if (< $Reste 160.0)
                (`self.Echouer` "Un témoin a quitté la place. Au matin, tout le comté connaîtra votre visage.")))))))
    {mettre("Traine", "(and (not $Cachee) (and $EBas (< (%d2 (%pos $Figs[0]) (%pos $Joueur)) 230.0)))")}
    {mettre("Frein", "(select `bool` $Traine :`false` 1.0 :`true` 0.62)")}
    (if $Traine
      (bind b (%pos $Figs[0]))
      (bind vers (`KismetMathLibrary.Normal` (%vec (- (.x b) (.x (%pos $Joueur))) (- (.y b) (.y (%pos $Joueur))) 0.0)))
      (%goto $Figs[0] (%vec (+ (.x (%pos $Joueur)) (* (.x vers) 110.0)) (+ (.y (%pos $Joueur)) (* (.y vers) 110.0)) (.z b))))''',
    '\n'.join(f'''    (if (and (not $Cachee) (< (%d2 (%pos $Figs[0]) {P(x, 0, z)}) 160.0))
      {mettre("Cachee", "true")}
      {mettre("Frein", "1.0")}
      {mettre("ArgP", "(%pos $Figs[0])")}
      (`self.Nuage` 100.0 3.0)
      (%cacher $Figs[0] true)
      {sans_rond(0)}
      {sans_rond(1)}
      {sans_rond(2)}
      {sans_rond(3)}
      {son("Cor", 0.4, 1.6)}
      {dire("Le corps disparaît dans l’ombre.", 1.5)})''' for x, z in CACHES) + f'''
    {mettre("Compte", "0")}
    (for k4 (range (%len $Groupe))
      (bind t $Groupe[k4])
      (if $FBool[t]
        {mettre("Compte", "(+ $Compte 1)")}))
    {objectif('(%cat "Témoins : " (%cat (%str $Compte) (select `bool` $Cachee :`false` " — traînez le corps (tenez E) vers un cercle violet" :`true` " — corps caché")))')}
    (if (and (== $Compte 0) $Cachee)
      (`self.Reussir` "La foule reprend sa promenade, comme si rien ne s’était jamais passé."))))''',
])

# ------------------------------------------------------------------ 3. Contre-la-montre sanguin
PONT = 3.4
PROIES = [(25, -57, 0.6), (26, -62, -1), (21, -66, 1.2), (22, -70.5, 0.2), (23, -75.5, -1), (24, -80, 0.8), (16, -84.5, 0)]
ARCHER = 19

installer[3] = '\n'.join([
    depart(-52.2, PONT, -51, -PI / 2, 56), plan((-46, PONT + 9, -36), (-70, PONT + 5, -42), (-75, PONT, -51), (-92, PONT, -51)),
    '\n'.join(poste(i, x, PONT, -51 + dz, -PI / 2, mord=True, facile=True) for i, x, dz in PROIES),
    poste(ARCHER, -91, PONT, -51, PI / 2, mord=True, marque=2, facile=True),
    rond(0, -100, 1.5, -51, 1.6),
    mettre('PasH', 'true'), mettre('Soif', '8.5'), mettre('TTir', '1.5'), mettre('TFoudre', '2.0'),
    mettre('MortTexte', '"La soif vous a rattrapé au milieu du pont."'),
    meteo(2),
    objectif('Vers l’ouest. Mordez pour rester debout.'),
])
maj[3] = '\n'.join([
    '(bind j (%pos $Joueur))',
    '(`self.MajSaut` dt)',
    mettre('TFoudre', '(- $TFoudre dt)'),
    f'(if (< $TFoudre 0.0)\n  {mettre("TFoudre", "(%hasard 2.5 6.0)")}\n  {son("Tonnerre", 1.0, 1.0)})',
    mettre('TCape', '(- $TCape dt)'),
    f'(if (< $TCape 0.0)\n  {mettre("TCape", f"(+ 0.35 (/ {lire('Sang')} 110.0))")}\n  {son("Coeur", 1.2, 1.15)})',
    # les pillards fuient en trébuchant
    '\n'.join(f'''(if (and (not $FM[{i}]) (<= $FEtou[{i}] 0.0))
  (if (and (< (%d2 (%pos $Figs[{i}]) j) 1300.0) (> (.x (%pos $Figs[{i}])) -8900.0))
    {mettre("ArgP", f"(%vec (- (.x (%pos $Figs[{i}])) 400.0) (+ -5100.0 (* (%sin (+ {k * 57.0} (* $T 57.3))) 90.0)) (.z (%pos $Figs[{i}])))")}
    (`self.Aller` {i} (select `bool` (< (%d2 (%pos $Figs[{i}]) j) 500.0) :`false` 330.0 :`true` 430.0) dt)
    (else
      (`self.Animer` {i} 0 1.0))))''' for k, (i, x, dz) in enumerate(PROIES)),
    f'''(if (not $FM[{ARCHER}])
  (bind da (%d2 (%pos $Figs[{ARCHER}]) j))
  (`self.Cap` {ARCHER} {vers_joueur(f"(%pos $Figs[{ARCHER}])")})
  {mettre("TTir", "(- $TTir dt)")}
  (if (and (< da 2200.0) (and (> da 250.0) (< $TTir 0.0)))
    {mettre("TTir", "1.9")}
    {mettre("ArgP", plus(f"(%pos $Figs[{ARCHER}])", z=145.0))}
    {mettre("ArgQ", "j")}
    (`self.Trait` 9.0 -1)))''',
    jauge(2, 'Distance parcourue', '(%min 1.0 (/ (- -5200.0 (.x j)) 4200.0))'),
    '(if (and (< (.z j) 100.0) (> (.x j) -9500.0))\n  (`self.Echouer` "Les eaux noires du loch vous engloutissent."))',
    f'''(if (and (not $Saute) (or (and (< (.x j) -9500.0) (< (.z j) 260.0)) (< (.x j) -10000.0)))
  {sans_rond(0)}
  {son("Bois", 1.4, 0.5)}
  (`self.Reussir` "Vous roulez dans la boue de l’autre rive. Le voile rouge se dissipe, votre cœur se tait enfin."))''',
])
apresmort[3] = f'''(if (== i {ARCHER})
  {mettre("Etape", "1")}
  {objectif("Le pont-levis se lève : courez et sautez (C) !")}
  {dire("Le sang de l’archer brûle dans vos jambes. SAUTEZ (C) !", 4.0)})'''
# le grand bond, une fois le sang de l'archer bu : une trajectoire guidée, sous l'arche (x −88) puis par-dessus le
# pont-levis relevé (un saut libre heurterait l'une ou l'autre)
def trajectoire(x):
    marches = ((-8400, 450, 88), (-8850, 350, 100), (-9200, 250, 100), (-9450, 200, -160), (-9650, 150, -360))
    z = '432.0'
    for depart_x, longueur, montee in marches:
        z = f'(+ {z} (* {montee:.1f} (%clamp (/ (- {depart_x:.1f} {x}) {longueur:.1f}) 0.0 1.0)))'
    return z
ev('GrandSaut', f'''(bind j (%pos $Joueur))
  (if (and (== $Etape 1) (and (not $Saute) (and (< (.x j) -8300.0) (and (> (.x j) -9350.0) (< (.x {AVANT}) -0.5)))))
    {mettre("Fait", "true")}
    {mettre("SautX", "(.x j)")}
    {mettre("SautZ", "(- " + trajectoire("(.x j)") + " (.z j))")}
    (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
    (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
    {mettre("Saute", "true")})''')
ev('MajSaut', f'''(if $Saute
    (bind j (%pos $Joueur))
    (bind nx (- (.x j) (* 1100.0 dt)))
    (bind reste (%max 0.0 (- 1.0 (/ (- $SautX nx) 150.0))))
    (bind nz (- {trajectoire("nx")} (* $SautZ reste)))
    (%goto $Joueur (%vec nx (.y j) nz))
    (if (< nx -9800.0)
      {mettre("Saute", "false")}
      (`CharacterMovementComponent.SetMovementMode` "MOVE_Falling" :`self` {MOUV})))''', '(dt :type Float)')

# ------------------------------------------------------------------ 17. Le retour au tombeau (dernière nuit)
LOUPS = [(25, 52, 80), (26, 30, 58), (21, 6, 38), (22, -3, 30)]
CERCUEIL = (0, 16.1)

installer[17] = '\n'.join([
    depart(70, 0, 80, -PI / 2, 100), plan((76, 7, 88), (62, 5, 80), (0, 4, 21)),
    '\n'.join(poste(i, x, 0, z, PI / 2, 900, 31.5, True) + '\n' + ronde(i, 0, [(x - 4, z), (x + 4, z)]) for i, x, z in LOUPS),
    repere(CERCUEIL[0], 0, CERCUEIL[1], 1.0),
    mettre('Limite', '32.0'), mettre('Soif', '0.6'), mettre('PasB', 'true'),
    mettre('Tard', '"Le soleil vous a rattrapé à quelques pas de la porte."'), mettre('MortTexte', '"Vous tombez sur le seuil, vidé."'),
    heure(f'(- {LEVER} 0.6)'),
    objectif('La porte du sud, la crypte, le cercueil.'),
])
maj[17] = '\n'.join([
    heure(f'(+ (- {LEVER} 0.6) (* (%min 1.0 (/ $T 30.0)) 0.7))'),
    '\n'.join(f'''{flamme(k, plus(f"(%pos $Figs[{i}])", z=190.0), 0.4)}
(if (and (not $FM[{i}]) (<= $FSom[{i}] 0.0))
  (`self.Garder` {i} dt)
  (if $Alerte
    (%set $FColere {i} 6.0))
  (if (> $FColere[{i}] 0.0)
    (%set $FColere {i} (- $FColere[{i}] dt))
    {frappe_et_fuit(i, 440.0, 170.0, 12.0, "Un dernier pillard vous barre la route.")}))''' for k, (i, x, z) in enumerate(LOUPS)),
])
agir[17] = f'''(bind j (%pos $Joueur))
(if (and (< (%d2 j {P(CERCUEIL[0], 0, CERCUEIL[1])}) 240.0) (< (.z j) 250.0))
  {mettre("Fait", "true")}
  {son("Grille", 1.0, 0.6)}
  (`self.Reussir` "Le couvercle se referme. Dehors, le jour se lève. Quatre nuits, aucun repos : celui-ci, vous l’avez mérité."))'''
