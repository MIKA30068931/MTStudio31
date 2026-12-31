# Défis 12 (le bal), 5 (l'aube), 6 (zéro brûlure) et 7 (sans invitation). Règles de src/epreuves1.js et epreuves2.js.

# ------------------------------------------------------------------ 12. Le Bal des Masques
COUPLES = [(8, 1), (9, 2)]
GROUPES = [(-9.4, -16.6, 10, 3), (9.4, -16.2, 12, 4), (-9.2, -10.9, 13, 5)]
BAVARDAGES = ['« Le baron ne parle plus que de son cheval, Tempête. Il a gagné à Perth ! »',
              '« Surtout, ne lui parlez pas de sa femme. Elle est partie avec un évêque. »',
              '« Le mot de passe du salon privé ? “Lune d’argent”, voyons. »']
QUESTIONS = [('« Monsieur ! Nous connaissons-nous ? Vous me regardez comme un acheteur. »',
              ['On ne parle que de Tempête, baron. Quelle victoire à Perth !', 'Je voulais surtout saluer la baronne.', 'Je vous trouve très… appétissant.'], 1),
             ('« Ha ! Un connaisseur ! Et… avez-vous une épouse, vous-même ? »',
              ['Comme vous, baron : elle préfère les évêques.', 'Parlons plutôt de chevaux, c’est moins dangereux.', 'J’en ai trois. Elles dorment.'], 2),
             ('« Vous me plaisez. Il y a un salon privé… si l’on connaît le mot. »', ['Sang et velours.', 'Tempête.', 'Lune d’argent.'], 3)]
CHEMIN_LORD = [(8, -9.9), (-4.6, -10.2), (-4.6, -22.8), (-11.6, -22.6), (-15.6, -22.8), (-20.4, -21.4)]
LUSTRES = [(-11 + (i % 6) * 4.4, -14 if i < 6 else -20) for i in range(12)]

installer[12] = '\n'.join([
    depart(0, ETAGE, -10.2, PI, 100), plan((-9, 9.4, -11), (8, 8.6, -12), (0, 6, -17)),
    '\n'.join(poste(a, -2 + 4 * c, ETAGE, -17, 0) + '\n' + poste(b, -2 + 4 * c, ETAGE, -16.4, 0) for c, (a, b) in enumerate(COUPLES)),
    '\n'.join(poste(a, x - 0.5, ETAGE, z, PI / 2) + '\n' + poste(b, x + 0.55, ETAGE, z, -PI / 2) for x, z, a, b in GROUPES),
    '\n'.join(rond(k, x, ETAGE, z, 1.7, True) for k, (x, z, a, b) in enumerate(GROUPES)),
    poste(6, 2.6, ETAGE, -12.4, PI),
    poste(0, 9.6, ETAGE, -20.2, -PI / 2), poste(7, 9.3, ETAGE, -11, -2),
    poste(21, -9.6, ETAGE, -23.2, 0.8), poste(22, -8, ETAGE, -24, 0.4), poste(23, 9.6, ETAGE, -23.4, -0.8),
    poste(15, -11, ETAGE, -20.4, PI / 2), poste(16, 11, ETAGE, -14.6, -PI / 2),
    # la fontaine de champagne et les bougies
    boite('IBois', 1.5, 0.9, 1.5, 9.4, ETAGE + 0.45, -12.3),
    '\n'.join(instance('IOr', P(9.4, ETAGE + h, -12.3), 0.0, (r * 2, r * 2, 0.12)) for r, h in ((0.7, 1.0), (0.45, 1.4), (0.24, 1.75))),
    '\n'.join(flamme(k, P(x, ETAGE + 3.9 - 0.7 * abs(math.sin(k * 0.9)), z), 0.22) for k, (x, z) in enumerate(LUSTRES)),
    '\n'.join(f'(%set $FX {k} 0.0)' for k in range(3)),
    '\n'.join(f'(%add $Route {P(x, ETAGE, z)})' for x, z in CHEMIN_LORD),
    mettre('PasB', 'true'), mettre('Limite', '210.0'), mettre('Tard', '"La valse s’achève. On compte les danseurs : il en manque un, et ce n’est pas Lord Ravensworth."'),
    mettre('Compte', '0'), mettre('TVal', '0.0'), '(`self.Valse` 0.0)',
    objectif('Conversations écoutées : 0/3.'),
])

# les couples tournent au milieu de la salle
ev('Valse', f'''{mettre("TVal", "(+ $TVal dt)")}
''' + '\n'.join(f'''(bind t{c} (+ {c * 180.0} (* $TVal 19.48)))
  (bind cx{c} (* (%sin t{c}) 310.0))
  (bind cy{c} (+ -1700.0 (* (%cos t{c}) 430.0)))
  (bind s{c} (+ (* $TVal 108.9) {c * 540.0}))
  (%goto $Figs[{a}] (%vec (+ cx{c} (* (%sin s{c}) 36.0)) (+ cy{c} (* (%cos s{c}) 36.0)) {ETAGE * 100:.1f}))
  (%goto $Figs[{b}] (%vec (- cx{c} (* (%sin s{c}) 36.0)) (- cy{c} (* (%cos s{c}) 36.0)) {ETAGE * 100:.1f}))
  (`self.Cap` {a} (- -90.0 s{c}))
  (`self.Cap` {b} (- 90.0 s{c}))
  (`self.Animer` {a} 1 0.8)
  (`self.Animer` {b} 1 0.8)''' for c, (a, b) in enumerate(COUPLES)), '(dt :type Float)')

def parler(q):
    texte, choix, _ = QUESTIONS[q]
    return '\n'.join([mettre('QNum', q), mettre('QTitre', '"Le baron de Strathmore"'), mettre('QTexte', f'"{texte}"'),
                      mettre('QA', f'"1 : {choix[0]}"'), mettre('QB', f'"2 : {choix[1]}"'), mettre('QC', f'"3 : {choix[2]}"'), '(`self.Demander`)'])
ev('Parler', '\n'.join(f'(if (== q {q})\n{parler(q)})' for q in range(3)), '(q :type Integer)')

ev('Repondre', f'''(if $QOuvert
    {mettre("QOuvert", "false")}
    (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})
    (bind bon (+ $QNum 1))
    (if (!= n bon)
      {mettre("Doute", "(+ $Doute 0.3)")}
      {dire("Le baron fronce les sourcils…", 2.0)}
      (if (< $Doute 1.0)
        (`self.Parler` $QNum))
      (else
        {son("Cor", 0.4, 1.6)}
        (if (< $QNum 2)
          (`self.Parler` (+ $QNum 1))
          (else
            {mettre("Etape", "2")}
            (%set $FMarque 0 0)
            (%set $FMarque 7 2)
            {mettre("IR", "0")}
            {dire("Il vous glisse la clé du salon. Et Lord Ravensworth s’y rend justement…", 4.0)}
            {objectif("Suivez Lord Ravensworth jusqu’au laboratoire, à l’ouest, et mordez-le sans témoin.")})))))''', '(n :type Integer)')

ecoute = []
for k, (x, z, a, b) in enumerate(GROUPES):
    ecoute.append(f'''(if (and (== $Etape 0) (and (< $FX[{k}] 4.0) (< (%d2 (%pos $Joueur) {P(x, 0, z)}) 230.0)))
  (%set $FX {k} (+ $FX[{k}] dt))
  {jauge(1, "Vous écoutez…", f"(/ $FX[{k}] 4.0)")}
  (if (>= $FX[{k}] 4.0)
    {sans_rond(k, True)}
    {son("Cor", 0.3, 1.8)}
    {dire(BAVARDAGES[k], 6.5)}
    {mettre("Compte", "(+ $Compte 1)")}
    {objectif('(%cat "Conversations écoutées : " (%cat (%str $Compte) "/3."))')}
    (if (>= $Compte 3)
      {mettre("Etape", "1")}
      (%set $FMarque 0 1)
      {objectif("Flattez le baron, près du trône de droite (E). Servez-vous de ce que vous avez entendu.")})))''')
ecoutant = OU(*[ET(f'(< $FX[{k}] 4.0)', f'(< (%d2 (%pos $Joueur) {P(x, 0, z)}) 230.0)') for k, (x, z, a, b) in enumerate(GROUPES)])

maj[12] = '\n'.join([
    '(`self.Valse` dt)',
    '(bind j (%pos $Joueur))',
    f'(bind salle (and (< (.y j) -900.0) (and (< (%abs (.x j)) 1200.0) (> (- (.z j) 95.0) {ETAGE * 100 - 100:.1f}))))',
    '(bind vit (`KismetMathLibrary.VSizeXY` (`Actor.GetVelocity` :`self` $Joueur)))',
    mettre('Fait', 'false'), mettre('Pris', 'false'),
    f'''(for i (range {N})
  (if (and salle (and (and $FA[i] (not $FM[i])) (not (and (== i 7) (>= $Etape 2)))))
    (bind p (%pos $Figs[i]))
    (bind d (%d2 p (%pos $Joueur)))
    (if (< (%abs (- (- (.z (%pos $Joueur)) 95.0) (.z p))) 150.0)
      (if (< d 75.0)
        {mettre("Fait", "true")})
      (if (and (< d 300.0) (and (< vit 40.0) (> (`KismetMathLibrary.Dot_VectorVector` {AVANT} (`KismetMathLibrary.Normal` (- p (%pos $Joueur)))) 0.93)))
        {mettre("Pris", "true")}))))''',
    mettre('TFixe', '(select `bool` $Pris :`false` 0.0 :`true` (+ $TFixe dt))'),
    f'(if (and (> $TFixe 2.2) (not (and (< $TFixe 6.0) {ecoutant})))\n  {mettre("Doute", "(+ $Doute (* dt 0.12))")})',
    mettre('THeurt', '(- $THeurt dt)'),
    f'(if (and $Fait (<= $THeurt 0.0))\n  {mettre("THeurt", "1.2")}\n  {mettre("Doute", "(+ $Doute 0.15)")}\n  {dire("« Monsieur ! Un peu de tenue ! »", 1.6)})',
    f'''(if (and salle (> vit 520.0))
  {mettre("Doute", "(+ $Doute (* dt 0.2))")}
  (elif (and salle (> vit 300.0))
    {mettre("Doute", "(+ $Doute (* dt 0.05))")}
    (else
      {mettre("Doute", "(%max 0.0 (- $Doute (* dt 0.022)))")})))''',
    '\n'.join(ecoute),
    f'''(if (and (== $Etape 2) (not $FM[7]))
  (%set $FSom 7 0.0)
  (if (< $IR {len(CHEMIN_LORD)})
    {mettre("ArgP", "$Route[$IR]")}
    (`self.Aller` 7 150.0 dt)
    (if (< $Reste 60.0)
      {mettre("IR", "(+ $IR 1)")})
    (else
      (`self.Animer` 7 0 1.0)
      (`self.Cap` 7 180.0))))''',
    '(if (== $Etape 3)\n  (`self.Cendres` 3.0))',
    jauge(2, 'Soupçon des invités', '$Doute'),
    '(if (>= $Doute 1.0)\n  (`self.Echouer` "L’orchestre s’arrête. Tous les masques sont tournés vers vous."))',
])

agir[12] = '\n'.join([
    mettre('Fait', 'true'),
    '(bind j (%pos $Joueur))',
    f'''(if (and (== $Etape 1) (< (%d2 (%pos $Figs[0]) j) 220.0))
  (`self.Parler` 0)
  (elif (and (== $Etape 2) (and (not $FM[7]) (< (%d2 (%pos $Figs[7]) j) 190.0)))
    {mettre("Pris", "false")}
    (for i (range {N})
      (if (and (!= i 7) (and (and $FA[i] (not $FM[i])) (< (%d2 (%pos $Figs[i]) (%pos $Figs[7])) 900.0)))
        (bind (choc mur) {rayon("(+ (%pos $Figs[i]) (%vec 0.0 0.0 160.0))", "(+ (%pos $Joueur) (%vec 0.0 0.0 30.0))", "$Figs[i]")})
        (if (not mur)
          {mettre("Pris", "true")})))
    (if $Pris
      {mettre("Doute", "(+ $Doute 0.45)")}
      {dire("Pas ici ! Attendez qu’il soit seul.", 2.0)}
      (else
        (`self.Mordre` 7 0)))
    (elif (and (== $Etape 3) (< (%d2 (%pos $Figs[11]) j) 220.0))
      (`self.Animer` 11 1 0.6)
      (`self.Reussir` "Vous dansez les dernières mesures. On cherchera Lord Ravensworth demain ; ce soir, tout le monde vous a vu valser."))))''',
])

apresmort[12] = '\n'.join([
    '(`self.Boire` 20.0)', mettre('Etape', '3'),
    poste(11, 0, ETAGE, -19.4, 0, marque=1), repere(0, ETAGE, -18.4),
    objectif('Retournez au bal et invitez la dame en or à danser (E), avant la fin du morceau.'),
])
hypnose[12] = '\n'.join([
    mettre('Fait', 'true'), mettre('CdH', '1.4'), mettre('Doute', '(+ $Doute 0.35)'),
    poser('Sang', f"(- {lire('Sang')} 8.0)"), dire('Vos yeux ont lui. On chuchote…', 2.0),
])

# ------------------------------------------------------------------ 5. Danse avec l'aube
TOIT = 10.7
ABRIS = [(25, 3, 1.6, 2.6, 'c'), (22, -1.5, 2, 2.4, 'c'), (17.5, -5.5, 1.8, 2.6, 'a'), (15.7, -8.2, 1.8, 2.4, 'c'), (9, -12, 2.2, 2.8, 'a'),
         (4.5, -15.5, 1.6, 2.6, 'c'), (-0.5, -13, 2.2, 2.4, 'a'), (-5, -16.5, 1.7, 2.7, 'c'), (-9.5, -12.5, 1.8, 2.4, 'c'), (-14.5, -9.5, 2.2, 2.8, 'a'),
         (-18, -5, 1.6, 2.5, 'c'), (-21.5, -1, 1.8, 2.4, 'c'), (-24.5, 3, 1.8, 2.6, 'a'), (-13, -17.5, 1.8, 2.6, 'c'), (-6, -21.5, 2, 2.6, 'a'), (0.4, -24, 1.7, 2.6, 'c')]
def abri(x, z, l, h, sorte):
    if sorte == 'c':  # une cheminée de pierre et ses pots
        return '\n'.join([boite('IPierre', 1.1, h, l * 1.5, x, TOIT + h / 2, z), boite('IPierre', 1.3, 0.25, l * 1.5 + 0.25, x, TOIT + h, z)]
                         + [boite('IBois', 0.4, 0.5, 0.4, x, TOIT + h + 0.35, z + s * l, 23.0) for s in (-0.4, 0.4)])
    # un auvent de toile rouge sur ses mâts
    return '\n'.join([boite('IRideau', 0.08, h * 0.95, l * 1.7, x, TOIT + h * 0.62, z, -43.0)]
                     + [boite('IBois', 0.1, h, 0.1, x + 0.7, TOIT + h / 2, z + s * l * 0.8) for s in (-1, 1)])

installer[5] = '\n'.join([
    depart(27.5, TOIT, 6.5, PI, 100), plan((-31, 16, -2), (-25, 13.4, -16), (6, 12, -15), (22, 13.5, -12)),
    '\n'.join(abri(*a) for a in ABRIS),
    '\n'.join(boite('IBois', 0.5, 0.1, 5, 9.9 + i * 0.54, TOIT + 0.3, -9.5) for i in range(9)),
    boite('IBois', 1.6, 0.1, 1.6, -27, TOIT + 0.05, 6.2), boite('IBois', 1.6, 0.1, 1.6, -2, TOIT + 0.05, -24),
    repere(-27, TOIT, 6.2, 1.0),
    mettre('PasH', 'true'), mettre('PasB', 'true'), mettre('Limite', '44.0'),
    mettre('Tard', '"Le soleil est haut. Il ne reste qu’un peu de cendre sur l’ardoise."'),
    mettre('MortTexte', '"La lumière vous a réduit en cendres."'),
    heure(f'(+ {LEVER} 0.001)'),
    objectif('La lucarne, au bout des toits de l’ouest.'),
])
maj[5] = '\n'.join([
    mettre('TVal', '(%max 0.0 (- $T 5.0))'),
    # la vraie lumière du soleil : on avance l'heure pour qu'il monte de 5° à 33°
    '(bind haut (+ 5.16 (* $TVal 0.716)))',
    heure(f'(+ {LEVER} (* (/ (`KismetMathLibrary.DegAsin` (/ (- haut 4.0) 40.0)) 180.0) (- {COUCHER} {LEVER})))'),
    '(bind j (%pos $Joueur))',
    '(bind tete (+ j (%vec 0.0 0.0 60.0)))',
    f'(bind vers (* (`Actor.GetActorForwardVector` :`self` (`{CIEL}.Astre` $Ciel)) -1.0))',
    f'(bind (choc ombre) {rayon("tete", "(+ tete (* vers 6000.0))", "self")})',
    '(bind front (> (.x j) (* (- 32.0 (* (%min 1.0 (/ $TVal 3.0)) 64.0)) 100.0)))',
    '(bind brule (and (> $TVal 0.0) (and front (and (not ombre) (> (.z j) 1000.0)))))',
    f'''(if brule
  {poser("Sang", f"(- {lire('Sang')} (* 34.0 dt))")}
  {poser("Voile", "0.25")}
  {jauge(2, "LE SOLEIL VOUS BRÛLE", "1.0")}
  {mettre("TCape", "(- $TCape dt)")}
  (if (<= $TCape 0.0)
    {mettre("TCape", "0.35")}
    {son("Brule", 0.8, 1.0)})
  (else
    {poser("Voile", "0.0")}
    {jauge(2, "À l’ombre", "0.15")}))''',
    f'(if (< (.z j) 1045.0)\n  (`self.Echouer` "Vous avez quitté les toits : la cour est déjà baignée de soleil."))',
    f'''(if $ButActif
  (set `self.ArgP` $But)
  (`self.Sur` 160.0)
  (if (and $Vu (== $Etape 0))
    {mettre("Etape", "1")}
    {son("Bois", 1.2, 0.8)}
    {boite("IBois", 1.9, 0.08, 0.28, -27, TOIT + 0.16, 6.2, 29.0)}
    {boite("IBois", 1.9, 0.08, 0.28, -27, TOIT + 0.18, 6.2, -23.0)}
    {repere(-2, TOIT, -24, 1.0)}
    {dire("Clouée ! Les chasseurs sont passés par là. L’autre lucarne, au nord-est, vite !", 3.5)}
    {objectif("La lucarne du nord, face au soleil.")}
    (elif (and $Vu (== $Etape 1))
      {son("Grille", 1.0, 1.0)}
      (`self.Reussir` "Le volet claque derrière vous. Un dernier rai de lumière, puis l’obscurité fraîche de la crypte."))))''',
])

# ------------------------------------------------------------------ 6. Zéro brûlure
PILIERS = [(4.2, 14.3), (1.4, 15.4), (-1.6, 14.2)]
HUILES = [(3, 15.4), (0, 14.2), (-3.4, 15.2), (-9.6, 14), (-10.2, 17.6), (-14.6, 12.4), (-16.8, 15.2)]
ECLUSE = (-15, 10.7)

installer[6] = '\n'.join([
    depart(13.9, 0, 14.9, -PI / 2, 100), plan((5.6, 3.3, 10.8), (1.5, 2.2, 12.6), (-5.6, 1.4, 15)),
    poste(21, 11.5, 0, 14.6, 0), ronde(21, 0, [(11.9, 14.4), (8.6, 14.4)], 1.7, 0.8),
    poste(22, 9.8, 0, 11.6, 0), ronde(22, 0, [(8.6, 15.4), (11.9, 15.4)], 1.7, 0.8),
    poste(15, -5.6, 0, 14.6, PI / 2), poste(16, -5.6, 0, 15.5, PI / 2), '(%set $FY 15 1.2)', '(%set $FY 16 2.2)',
    '\n'.join(boite('IPierre', 0.9, 1.9, 1.1, x, 0.95, z) + '\n' + boite('IPierre', 1.1, 0.15, 1.3, x, 1.95, z) for x, z in PILIERS),
    '\n'.join(instance('IHuile', P(x, 0.03, z), 0.0, (1.7, 1.7, 0.02)) + f'\n(%set $Huiles {h} {P(x, 0, z)})\n(%set $HFeu {h} 0.0)'
              for h, (x, z) in enumerate(HUILES)),
    poste(27, -10, 0, 12.6, 0), ronde(27, 0, [(-17, 12.6), (-10, 12.6), (-10, 17.4), (-17, 17.4)], 1.75, 0.35),
    instance('IOr', P(-15, 1.3, 10), 0.0, (1.0, 0.14, 1.0)), rond(0, ECLUSE[0], 0, ECLUSE[1], 1.0, True),
    mettre('PasB', 'true'),
    objectif('Traversez les cachots vers l’ouest.'),
])

def allumer(p, r):
    # met le feu aux flaques proches du point p
    return f'''(for h (range {len(HUILES)})
  (if (and (<= $HFeu[h] 0.0) (< (%d2 $Huiles[h] {p}) {r}))
    (%set $HFeu h 3.5)
    {son("Brule", 0.9, 1.0)}))'''

maj[6] = '\n'.join([
    mettre('TCape', '(- $TCape dt)'),
    '(bind j (%pos $Joueur))',
    # les porteurs de torche
    '\n'.join(f'''(if (> $FX[{i}] 0.0)
  (%set $FX {i} (- $FX[{i}] dt))
  {eteindre(21 + k)}
  (else
    {flamme(21 + k, plus(f"(%pos $Figs[{i}])", z=190.0), 0.4)}
    (if (and (< (%d2 (%pos $Figs[{i}]) j) 105.0) (<= $TEsquive 0.0))
      (`self.Echouer` "Brûlé ! La torche a léché votre cape."))))
(if (<= $FX[{i}] 0.0)
  (`self.Patrouiller` {i} dt)
  (else
    (`self.Animer` {i} 0 1.0)))''' for k, i in enumerate((21, 22))),
    # les archers aux flèches enflammées
    '\n'.join(f'''(%set $FY {i} (- $FY[{i}] dt))
(if (and (< (.x j) 720.0) (and (> (.x j) -500.0) (<= $FY[{i}] 0.0)))
  (%set $FY {i} 2.1)
  {mettre("ArgP", plus(f"(%pos $Figs[{i}])", x=70.0, z=130.0))}
  {mettre("ArgQ", "(+ $ArgP (%vec 2000.0 0.0 0.0))")}
  (`self.Trait` 9.0 -1)
  (bind n (mod (+ $Prochain {NB_TRAITS - 1}) {NB_TRAITS}))
  (%set $TVit n (* $TVit[n] 0.55))
  (%set $TVie n 3.0))''' for i in (15, 16)),
    f'''(for b (range {NB_TRAITS})
  (if (> $TVie[b] 0.0)
    {flamme("(+ b 24)", "$TPos[b]", 0.3)}
    {allumer("$TPos[b]", 70.0)}
    (else
      {eteindre("(+ b 24)")})))''',
    # le bourreau et son fléau
    '(`self.Patrouiller` 27 dt)',
    flamme(23, plus('(%pos $Figs[27])', z=130.0), 0.55),
    allumer('(%pos $Figs[27])', 90.0),
    f'(if (and (< (%d2 (%pos $Figs[27]) j) 170.0) (<= $TEsquive 0.0))\n  (`self.Echouer` "Brûlé ! Le fléau ardent du bourreau."))',
    # l'huile en feu
    f'''(for o (range {len(HUILES)})
  (if (> $HFeu[o] 0.0)
    (%set $HFeu o (- $HFeu[o] dt))
    {flamme("o", "(+ $Huiles[o] (%vec 0.0 0.0 40.0))", 0.9)}
    (if (and (> $HFeu[o] 0.2) (and (< (%d2 $Huiles[o] (%pos $Joueur)) 95.0) (and (< (- (.z (%pos $Joueur)) 95.0) 80.0) (<= $TEsquive 0.0))))
      (`self.Echouer` "Brûlé ! L’huile en feu."))
    (else
      {eteindre("o")})))''',
    f'(if (and (== $Etape 0) (< (.x j) 680.0))\n  {mettre("Etape", "1")}\n  {objectif("Le couloir des archers : de pilier en pilier, sans toucher l’huile enflammée.")})',
    f'(if (and (== $Etape 1) (< (.x j) -760.0))\n  {mettre("Etape", "2")}\n  {objectif("Le bourreau rôde. Atteignez l’écluse, au nord, et tenez E.")})',
    f'''(if (< (%d2 j {P(ECLUSE[0], 0, ECLUSE[1])}) 150.0)
  {mettre("Vanne", "(%max 0.0 (+ $Vanne (select `bool` $EBas :`false` (- 0.0 dt) :`true` dt)))")}
  {jauge(1, "Tenez E : le verrou de l’écluse", "(/ $Vanne 2.6)")}
  (if (> $Vanne 2.6)
    (for f (range {NB_FLAMMES})
      {eteindre("f")})
    {instance("IEau", P(0, 0.3, 15), 0.0, (38.0, 11.5, 0.2))}
    {son("Souffle", 1.5, 0.35)}
    (`self.Reussir` "Un torrent glacé envahit les cachots. Toutes les flammes meurent d’un coup, et votre cape n’a pas une trace.")))''',
])

agir[6] = f'''{mettre("Fait", "true")}
(bind j (%pos $Joueur))
(if (and (>= (%d2 j {P(ECLUSE[0], 0, ECLUSE[1])}) 160.0) (<= $TCape 0.0))
  {mettre("TCape", "2.2")}
  {son("Ailes", 1.0, 1.0)}''' + ''.join(f'''
  (if (< (%d2 (%pos $Figs[{i}]) j) 340.0)
    (%set $FX {i} 7.0)
    {dire("La torche s’éteint. Passez !", 1.6)})''' for i in (21, 22)) + f'''
  (for o (range {len(HUILES)})
    (if (and (> $HFeu[o] 0.0) (< (%d2 $Huiles[o] (%pos $Joueur)) 300.0))
      (%set $HFeu o 0.0)
      {eteindre("o")})))'''

# ------------------------------------------------------------------ 7. Sans invitation
AURAS = [(0, 21.2, 3.2, 0), (-30.3, 0, 3.2, 1), (0, -49.2, 4, 0)]
ACCES = [((-24, TOIT, -3), (-16.4, ETAGE, -2.4), 'le conduit de la cheminée'), ((21.8, 0, 15), (16.6, 0, 14.6), 'la grille rouillée de l’égout')]
BUREAU = (17, -5.7)
RONDE7 = [3, 15, 16, 6]

installer[7] = '\n'.join([
    depart(0, 0, 37, PI, 100), plan((14, 9, 44), (-12, 12, 40), (0, 4, 18), (0, 7, 12)),
    '\n'.join(instance('IAura', P(x, 2.2, z), 90.0 if t else 0.0, (l + 0.6, 0.04, 4.4)) for x, z, l, t in AURAS),
    '\n'.join(rond(k, a[0], a[1], a[2]) for k, (a, _, _) in enumerate(ACCES)), rond(2, 15.2, ETAGE, 10.4),
    boite('IPierre', 1.6, 2.4, 1.6, -24, 11.9, -1.2), boite('IPierre', 1.9, 0.2, 1.9, -24, 13.1, -1.2),
    boite('IVelours', 2.6, 0.02, 17, 0, 0.02, 0),
    poste(3, -8, ETAGE, -6.8, PI / 2, 700, 28.6, True), ronde(3, ETAGE, [(-8, -6.8), (8, -6.8)]),
    poste(15, 26, ETAGE, -4, -PI / 2, 700, 28.6, True), ronde(15, ETAGE, [(27, -4), (15, -4)]),
    poste(16, 5, 0, 6.4, PI, 700, 28.6, True), ronde(16, 0, [(4, -6), (4, 5.4)]),
    poste(6, 21, ETAGE, 6, -PI / 2, 500, 28.6, True), ronde(6, ETAGE, [(25, 6.4), (16, 6.4)]),
    groupe(RONDE7),
    boite('IBois', 1.7, 0.12, 0.9, 17, ETAGE + 0.85, -6.8),
    '\n'.join(boite('IBois', 0.1, 0.8, 0.1, 17 + a, ETAGE + 0.4, -6.8 + b) for a in (-0.75, 0.75) for b in (-0.35, 0.35)),
    instance('IOr', P(17, ETAGE + 0.94, -6.8), 17.0, (0.35, 0.5, 0.03)),
    repere(BUREAU[0], ETAGE, BUREAU[1], 0.7),
    mettre('Morsure', '2'),
    objectif('Trouvez une entrée que nul humain n’emprunte. F : chauve-souris.'),
])
maj[7] = '\n'.join([
    '(bind j (%pos $Joueur))',
    '(bind sol (- (.z j) 95.0))',
    '\n'.join(f'(if (and (< sol 400.0) (< (%d2 j {P(x, 0, z)}) 190.0))\n  (`self.Echouer` "L’aura vous foudroie : un vampire n’entre pas sans invitation."))' for x, z, l, t in AURAS),
    f'''(if (and (not $Dedans) (and (< (%abs (.x j)) 3000.0) (and (> (.y j) -2700.0) (and (< (.y j) 900.0) (< sol 1000.0)))))
  {mettre("Dedans", "true")}
  {dire("Le parquet craque sous vos pas. Le majordome veille.", 3.0)})''',
    f'(if (and $Dedans (not $Vole))\n  {objectif("L’acte est sur le bureau de la Galerie des Portraits, à l’étage, à l’est.")})',
    f'''(if (and (< sol 60.0) (and (< (%abs (.x j)) 130.0) (and (< (%abs (.y j)) 850.0) (and (<= $TEsquive 0.0) (not {lire("Chauve")})))))
  (`self.Echouer` "Le tapis de l’entrée, béni lui aussi, s’embrase sous vos pas."))''',
    surveiller(RONDE7),
    '(if $Pris\n  (`self.Echouer` "On vous a vu. Le château se réveille."))',
    jauge(2, 'Vigilance', '$Mefiance'),
    f'''(if (and $Vole (and {lire("Chauve")} (or (> (.y j) 2300.0) (> (.z j) 1400.0))))
  (`self.Reussir` "Entré sans invitation, sorti par les airs. L’acte de propriété est à vous, et aucune porte n’a tourné."))''',
])
entree = []
for k, (a, vers, nom) in enumerate(ACCES):
    entree.append(f'''(if (and (not $Fait) (and (< (%d2 j {P(*a)}) 180.0) (< (%abs (- (- (.z j) 95.0) {a[1] * 100:.1f})) 160.0)))
  {mettre("Fait", "true")}
  {mettre("Dedans", "true")}
  (`Actor.K2_SetActorLocationAndRotation` (+ {P(*vers)} (%vec 0.0 0.0 98.0)) (`Actor.K2_GetActorRotation` :`self` $Joueur) false true :`self` $Joueur)
  {son("Souffle", 0.9, 0.6)}
  {dire(f"Vous vous glissez par {nom}.", 3.0)})''')
agir[7] = '\n'.join([
    mettre('Fait', lire('Chauve')),
    '(bind j (%pos $Joueur))',
    '\n'.join(entree),
    f'''(if (and (not $Fait) (and (not $Vole) (and (< (%d2 j {P(BUREAU[0], 0, BUREAU[1])}) 190.0) (< (%abs (- (- (.z j) 95.0) {ETAGE * 100:.1f})) 160.0))))
  {mettre("Fait", "true")}
  {mettre("Vole", "true")}
  (`InstancedStaticMeshComponent.ClearInstances` $IOr)
  {sans_rond(2)}
  {son("Cor", 0.5, 1.5)}
  {repere(0, ETAGE, 19.2)}
  {objectif("L’acte est à vous. Gagnez la terrasse et envolez-vous (F) au-dessus de la forêt.")})''',
])
apresmort[7] = '(`self.Echouer` "Un cadavre au matin, et tout le comté saura. Il fallait passer sans laisser de trace.")'
