# La forêt vivante : les animaux errent et fuient, les deux meutes chassent, les chasseurs patrouillent, repèrent le
# Comte et tirent. Règles de src/faune.js et src/chasseurs.js. python3 BP_Faune.py > BP_Faune.dsl
# Distances en centimètres, caps en degrés (repère d'Unreal). Les personnages regardent vers +Y : lacet = cap - 90.
# Les vitesses de fuite et de poursuite sont ramenées à celle du Comte (400 cm/s), sans quoi on ne pourrait ni
# rattraper un cerf ni semer un chasseur.
import re

from commun import E, nommer_cibles

JEU = '/Game/Glencairn/Jeu/BP_Jeu'
NB_BETES, NB_CHASSEURS, NB_TRAITS = 19, 4, 8
# les deux cartes du monde (outils/unreal/faune_creer.py les remplit avec les mêmes nombres)
X0, Y0, CASE, NX, NY = -11300, -12000, 100, 226, 226   # 0 libre, 1 on n'y marche pas, 2 en plus on n'y voit pas au travers
PAS_SOL, HX, HY = 200, 114, 114                          # hauteurs du sol

graphes, entrees = [], []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')
def mettre(var, val):
    return f'(set `self.{var}` {val})'
def lire(v):
    return f'(`{JEU}.{v}` $Maitre)'
def poser(v, val):
    return f'(set `{JEU}.{v}` $Maitre {val})'
def dire(texte, duree):
    return f'(`{JEU}.Dire` {texte} {duree} :`self` $Maitre)'
def blesser(n, texte):
    return f'(`{JEU}.Blesser` {n} "{texte}" :`self` $Maitre)'
def son(s, ou, volume, vitesse='(%hasard 0.94 1.06)'):
    return (f'(`GameplayStatics.PlaySoundAtLocation` :`Sound` {s} :`Location` {ou} :`VolumeMultiplier` {volume} '
            f':`PitchMultiplier` {vitesse} :`AttenuationSettings` $Portee)')
def alea(n=1.0, a=0.0):
    return f'(%hasard {a} {n})'
def ajout(tab, i, val):
    return f'(%set ${tab} {i} {val})'
def borne(v, a, b):
    return f'(%clamp {v} {a} {b})'
def entier(v):
    return f'(`KismetMathLibrary.FTrunc` {v})'
def bornei(v, a, b):
    return f'(`KismetMathLibrary.Clamp` {v} {a} {b})'
def d2(a, b):
    return f'(%d2 {a} {b})'
def cap_vers(dx, dy):
    return f'(%atan2 {dy} {dx})'
def vec(x, y, z):
    return f'(%vec {x} {y} {z})'
def direction(cap, long):
    return vec(f'(* (%cos {cap}) {long})', f'(* (%sin {cap}) {long})', '0.0')
def instance(comp, i, lieu, rot, taille):
    return (f'(`InstancedStaticMeshComponent.UpdateInstanceTransform` {i} (`KismetMathLibrary.MakeTransform` {lieu} {rot} {taille}) '
            f'true true true :`self` ${comp})')
def cache(comp, i):
    return instance(comp, i, '(%vec 0.0 0.0 -9000.0)', '(%rot :`Yaw` 0.0)', '(0.0 0.0 0.0)')
def corps(acteur):
    return f'(`SkeletalMeshActor.SkeletalMeshComponent` (cast `SkeletalMeshActor` {acteur}))'

# ---------------------------------------------------------------- les cartes
ev('Tester', f'''(bind cx {bornei(entier(f"(/ (- x {X0}.0) {CASE}.0)"), 0, NX - 1)})
  (bind cy {bornei(entier(f"(/ (- y {Y0}.0) {CASE}.0)"), 0, NY - 1)})
  {mettre("Case", f"$Grille[(+ (* cy {NX}) cx)]")}''', '(x :type Float) (y :type Float)')

ev('Sol', f'''(bind u {borne(f"(/ (- x {X0}.0) {PAS_SOL}.0)", "0.0", f"{HX - 1.01}")})
  (bind v {borne(f"(/ (- y {Y0}.0) {PAS_SOL}.0)", "0.0", f"{HY - 1.01}")})
  (bind i {entier("u")})
  (bind j {entier("v")})
  (bind fu (- u (`KismetMathLibrary.Conv_IntToDouble` i)))
  (bind fv (- v (`KismetMathLibrary.Conv_IntToDouble` j)))
  (bind k (+ (* j {HX}) i))
  (bind bas (+ $Haut[k] (* (- $Haut[(+ k 1)] $Haut[k]) fu)))
  (bind dessus (+ $Haut[(+ k {HX})] (* (- $Haut[(+ k {HX + 1})] $Haut[(+ k {HX})]) fu)))
  {mettre("Z", "(+ bas (* (- dessus bas) fv))")}''', '(x :type Float) (y :type Float)')

# ---------------------------------------------------------------- les animaux
# 0 repos, 1 marche, 2 galop, 3 broute, 4 mort
ev('Animer', f'''(if (!= $Anim[i] code)
    (%set $Anim i code)
    (bind m {corps("$Betes[i]")})
    (if (== code 1)
      (`SkeletalMeshComponent.PlayAnimation` $AWalk[i] true :`self` m)
      (elif (== code 2)
        (`SkeletalMeshComponent.PlayAnimation` $AGallop[i] true :`self` m)
        (elif (== code 3)
          (`SkeletalMeshComponent.PlayAnimation` $AEat[i] true :`self` m)
          (elif (== code 4)
            (`SkeletalMeshComponent.PlayAnimation` $ADeath[i] false :`self` m)
            (else
              (`SkeletalMeshComponent.PlayAnimation` $AIdle[i] true :`self` m)))))))
  (`SkeletalMeshComponent.SetPlayRate` allure :`self` {corps("$Betes[i]")})''', '(i :type Integer) (code :type Integer) (allure :type Float)')

ev('Tourner', f'''(if (<= $Detour[i] 0.0)
    (%set $Cap i (+ $Cap[i] {borne("(%norm (- cible $Cap[i]))", "(- 0.0 (* vit dt))", "(* vit dt)")})))''',
   '(i :type Integer) (cible :type Float) (vit :type Float) (dt :type Float)')

ev('Avancer', f'''(bind p (%pos $Betes[i]))
  (`self.Tester` (.x p) (.y p))
  (bind coince (>= $Case 1))
  (bind nx (+ (.x p) (* (%cos $Cap[i]) long)))
  (bind ny (+ (.y p) (* (%sin $Cap[i]) long)))
  (`self.Tester` nx ny)
  (if (and (>= $Case 1) (not coince))
    (if (== $Sens[i] 0.0)
      (%set $Sens i (select `bool` (< {alea()} 0.5) :`false` 1.0 :`true` -1.0)))
    (%set $Cap i (+ $Cap[i] (* $Sens[i] {alea("69.0", "29.0")})))
    (%set $Detour i 0.5)
    (else
      (%goto $Betes[i] (%vec nx ny (.z p)))
      (if (<= $Detour[i] 0.0)
        (%set $Sens i 0.0))))''', '(i :type Integer) (long :type Float)')

ev('Rompre', f'''(%set $MChasse m false)
  (%set $MT m (+ duree 8.0))
  (for l (range {NB_BETES})
    (if (and (== $Meute[l] m) (not $Mort[l]))
      (%set $Bond l 0)
      (%set $Fuir l duree)))''', '(m :type Integer) (duree :type Float)')

ev('MajMeute', f'''{mettre("Vivants", "0")}
  {mettre("Pres", "999999.0")}
  {mettre("Charge", "false")}
  (for l (range {NB_BETES})
    (if (and (== $Meute[l] m) (not $Mort[l]))
      {mettre("Vivants", "(+ $Vivants 1)")}
      {mettre("Pres", f"(%min $Pres {d2('(%pos $Betes[l])', '$PJ')})")}
      {mettre("Premier", "l")}
      (if (!= $Bond[l] 0)
        {mettre("Charge", "true")})))
  (%set $MT m (- $MT[m] dt))
  (if (not $MChasse[m])
    (bind flair (select `bool` (> $Vit 10.0) :`false` 600.0 :`true` 1100.0))
    (if (and (> $Vivants 0) (and $Dehors (and (<= $Treve 0.0) (and (<= $MT[m] 0.0) (and (< $Hauteur 300.0) (< $Pres flair))))))
      (%set $MChasse m true)
      (%set $MT m 28.0)
      (%set $MDelai m 2.4)
      (for l (range {NB_BETES})
        (if (== $Meute[l] m)
          (%set $Fuir l 0.0)
          (%set $Bond l 0)))
      {son("$SonLoup", "(%pos $Betes[$Premier])", "1.0")}
      {son("$SonGrogne", "(%pos $Betes[$Premier])", "1.0")}
      {dire('(select `bool` $Prevenu :`false` "Une meute vous encercle ! Mordez (E) le loup qui bondit, ou envolez-vous (F)." :`true` "La meute vous a flairé !")', 4.0)}
      {mettre("Prevenu", "true")})
    (else
      (if (or (== $Vivants 0) (or (not $Dehors) (or (> $Hauteur 400.0) (or (<= $MT[m] 0.0) (> $Pres 3400.0)))))
        (`self.Rompre` m 2.0)
        (else
          (%set $MDelai m (- $MDelai[m] dt))
          (if (and (<= $MDelai[m] 0.0) (not $Charge))
            {mettre("Choisi", "-1")}
            (bind d0 (%hasardi 0 {NB_BETES - 1}))
            (for k (range {NB_BETES})
              (bind w (`KismetMathLibrary.Percent_IntInt` (+ d0 k) {NB_BETES}))
              (if (and (< $Choisi 0) (and (== $Meute[w] m) (and (not $Mort[w]) (< {d2("(%pos $Betes[w])", "$PJ")} 1000.0))))
                {mettre("Choisi", "w")}))
            (if (>= $Choisi 0)
              (%set $Bond $Choisi 1)
              (%set $TBond $Choisi 2.6)
              {son("$SonGrogne", "(%pos $Betes[$Choisi])", "1.0")}))))))''', '(m :type Integer) (dt :type Float)')

# un loup en chasse : il tourne autour de sa proie, bondit, mord, se dérobe
ev('MajLoup', f'''(bind p (%pos $Betes[i]))
  (bind d {d2("p", "$PJ")})
  (bind vers {cap_vers("(- (.x $PJ) (.x p))", "(- (.y $PJ) (.y p))")})
  (bind m $Meute[i])
  (if (== $Bond[i] 1)
    (%set $TBond i (- $TBond[i] dt))
    (`self.Tourner` i vers 515.0 dt)
    {mettre("V", "640.0")}
    (if (and (< d 150.0) (< $Hauteur 160.0))
      {blesser(8.0, "Un loup vous mord !")}
      {son("$SonMorsure", "p", "0.9")}
      {son("$SonAboie", "p", "0.9")})
    (if (or (< d 150.0) (<= $TBond[i] 0.0))
      (%set $Bond i 2)
      (%set $TBond i 1.1)
      (%set $MDelai m {alea("3.4", "1.9")}))
    (elif (== $Bond[i] 2)
      (%set $TBond i (- $TBond[i] dt))
      (`self.Tourner` i (+ vers 137.0) 400.0 dt)
      {mettre("V", "450.0")}
      (if (<= $TBond[i] 0.0)
        (%set $Bond i 0))
      (elif (> d 800.0)
        (`self.Tourner` i (+ vers (* (`KismetMathLibrary.Conv_IntToDouble` (- (`KismetMathLibrary.Percent_IntInt` i 3) 1)) 23.0)) 340.0 dt)
        {mettre("V", "520.0")}
        (else
          (`self.Tourner` i (+ vers (* $Ronde[i] (select `bool` (< d 500.0) :`false` 77.0 :`true` 109.0))) 285.0 dt)
          {mettre("V", "240.0")}))))
  (`self.Animer` i (select `bool` (> $V 350.0) :`false` 1 :`true` 2) (select `bool` (> $V 350.0) :`false` 1.6 :`true` (/ $V 550.0)))''',
   '(i :type Integer) (dt :type Float)')

ev('Placer', f'''{mettre("Trouve", "false")}
  {mettre("Chef", "-1")}
  (if (>= $Meute[i] 0)
    (for l (range {NB_BETES})
      (if (and (!= l i) (and (== $Meute[l] $Meute[i]) (not $Mort[l])))
        {mettre("Chef", "l")})))
  (for k (range 30)
    (if (not $Trouve)
      {mettre("EssaiX", alea("10000.0", "-10000.0"))}
      {mettre("EssaiY", alea("9400.0", "-10800.0"))}
      (if (and (>= $Chef 0) (< k 15))
        {mettre("EssaiX", f"(+ (.x (%pos $Betes[$Chef])) {alea('700.0', '-700.0')})")}
        {mettre("EssaiY", f"(+ (.y (%pos $Betes[$Chef])) {alea('700.0', '-700.0')})")})
      (`self.Tester` $EssaiX $EssaiY)
      (bind ou (%vec $EssaiX $EssaiY 0.0))
      (bind portes (and (>= $Meute[i] 0) (or (< {d2("ou", "(0 2100 0)")} 3800.0) (< {d2("ou", "(-3000 0 0)")} 3800.0))))
      (if (and (== $Case 0) (and (>= {d2("ou", "$PJ")} 4500.0) (not portes)))
        {mettre("Trouve", "true")}
        (`self.Sol` $EssaiX $EssaiY)
        (%goto $Betes[i] (%vec $EssaiX $EssaiY $Z)))))
  (if $Trouve
    (%set $Mort i false)
    (%set $Fuir i 0.0)
    (%set $Bond i 0)
    (%set $Souffle i 5.0)
    (%set $Temps i 0.0)
    (`Actor.SetActorScale3D` (%vec $Taille[i] $Taille[i] $Taille[i]) :`self` $Betes[i])
    (`self.Animer` i 0 1.0)
    (else
      (%set $Temps i 3.0)))''', '(i :type Integer)')

ev('MajBete', f'''(bind p (%pos $Betes[i]))
  (bind d {d2("p", "$PJ")})
  (%set $Temps i (- $Temps[i] dt))
  (if $Mort[i]
    (if (< $Temps[i] 2.0)
      (bind e (* $Taille[i] (%max 0.01 (* $Temps[i] 0.5))))
      (`Actor.SetActorScale3D` (%vec e e e) :`self` $Betes[i]))
    (if (<= $Temps[i] 0.0)
      (`self.Placer` i))
    (else
      {mettre("V", "0.0")}
      (bind portee (select `bool` $Chauve :`false` (select `bool` (> $Vit 10.0) :`false` 300.0 :`true` 800.0) :`true` (select `bool` (> $Hauteur 400.0) :`false` 500.0 :`true` 0.0)))
      (if (and (< $Meute[i] 0) (< d portee))
        (%set $Fuir i 3.0))
      (if (> $Fuir[i] 0.0)
        (%set $Fuir i (- $Fuir[i] dt))
        (%set $Souffle i (%max 0.0 (- $Souffle[i] dt)))
        (bind vise (+ {cap_vers("(- (.x p) (.x $PJ))", "(- (.y p) (.y $PJ))")} (* (%sin (+ (* (.x p) 0.17) (* (.y p) 0.11))) 28.0)))
        (`self.Tourner` i vise 290.0 dt)
        {mettre("V", "(* $Fuite[i] (select `bool` (> $Souffle[i] 0.0) :`false` 0.62 :`true` 1.0))")}
        (`self.Animer` i 2 (/ $V $Foulee[i]))
        (elif (and (>= $Meute[i] 0) $MChasse[(`KismetMathLibrary.Max` 0 $Meute[i])])
          (`self.MajLoup` i dt)
          (else
            (%set $Souffle i (%min 5.0 (+ $Souffle[i] (* dt 0.6))))
            (if (or (<= $Temps[i] 0.0) (== $Etat[i] 2))
              (bind r (%hasardi 0 4))
              (%set $Etat i (select `bool` (< r 2) :`false` (select `bool` (< r 3) :`false` 1 :`true` 0) :`true` 3))
              (%set $Temps i {alea("8.0", "3.0")})
              (if (== $Etat[i] 1)
                (%set $Cap i (+ $Cap[i] {alea("92.0", "-92.0")})))
              (if (>= $Meute[i] 0)
                {mettre("Chef", "-1")}
                (for l (range {NB_BETES})
                  (if (and (< $Chef 0) (and (== $Meute[l] $Meute[i]) (not $Mort[l])))
                    {mettre("Chef", "l")}))
                (if (and (>= $Chef 0) (!= $Chef i))
                  (bind c (%pos $Betes[(`KismetMathLibrary.Max` 0 $Chef)]))
                  (if (> {d2("c", "p")} 700.0)
                    (%set $Etat i 1)
                    (%set $Cap i {cap_vers("(- (.x c) (.x p))", "(- (.y c) (.y p))")})))))
            (if (== $Etat[i] 1)
              {mettre("V", "$Pas[i]")})
            (`self.Animer` i $Etat[i] 1.0))))
      (%set $Detour i (- $Detour[i] dt))
      (if (> $V 0.0)
        (`self.Avancer` i (* $V dt)))
      (bind q (%pos $Betes[i]))
      (`self.Sol` (.x q) (.y q))
      (bind lacet (.yaw (`Actor.K2_GetActorRotation` :`self` $Betes[i])))
      (`Actor.K2_SetActorLocationAndRotation` (%vec (.x q) (.y q) $Z) (%rot :`Yaw` (+ lacet (* (%norm (- (- $Cap[i] 90.0) lacet)) (%min 1.0 (* dt 9.0))))) false true :`self` $Betes[i])))''',
   '(i :type Integer) (dt :type Float)')

# l'anneau des loups en chasse : orange, blanc quand celui-là charge
ev('MajAnneau', f'''(bind n (- i 14))
  (bind m $Meute[i])
  (if (and (not $Mort[i]) $MChasse[(`KismetMathLibrary.Max` 0 m)])
    (bind lieu (+ (%pos $Betes[i]) (%vec 0.0 0.0 12.0)))
    (if (== $Bond[i] 1)
      {instance("AnneauBlanc", "n", "lieu", "(%rot :`Roll` 90.0)", "(1.0 1.0 1.0)")}
      {cache("AnneauOrange", "n")}
      (else
        {instance("AnneauOrange", "n", "lieu", "(%rot :`Roll` 90.0)", "(0.9 0.9 0.9)")}
        {cache("AnneauBlanc", "n")}))
    (else
      {cache("AnneauOrange", "n")}
      {cache("AnneauBlanc", "n")}))''', '(i :type Integer)')

# ---------------------------------------------------------------- les chasseurs
# 0 repos, 1 marche, 2 course, 3 coup, 4 mort
ev('AnimerH', f'''(if (!= $HAnim[h] code)
    (%set $HAnim h code)
    (bind m {corps("$Chasseurs[h]")})
    (if (== code 1)
      (`SkeletalMeshComponent.PlayAnimation` $HWalk true :`self` m)
      (elif (== code 2)
        (`SkeletalMeshComponent.PlayAnimation` $HRun true :`self` m)
        (elif (== code 3)
          (`SkeletalMeshComponent.PlayAnimation` $HPunch false :`self` m)
          (elif (== code 4)
            (`SkeletalMeshComponent.PlayAnimation` $HDeath false :`self` m)
            (else
              (`SkeletalMeshComponent.PlayAnimation` $HIdle true :`self` m)))))))
  (`SkeletalMeshComponent.SetPlayRate` allure :`self` {corps("$Chasseurs[h]")})''', '(h :type Integer) (code :type Integer) (allure :type Float)')

# le Comte est-il visible depuis ce point ? (murs et troncs de la carte)
ev('Regarder', f'''{mettre("Libre", "true")}
  (bind n {entier("(/ (%d2 (%pos $Chasseurs[h]) $PJ) 100.0)")})
  (for k (range 28)
    (if (and $Libre (and (> k 1) (< k (- n 1))))
      (bind t (/ (`KismetMathLibrary.Conv_IntToDouble` k) (`KismetMathLibrary.Conv_IntToDouble` n)))
      (`self.Tester` (+ (.x (%pos $Chasseurs[h])) (* (- (.x $PJ) (.x (%pos $Chasseurs[h]))) t)) (+ (.y (%pos $Chasseurs[h])) (* (- (.y $PJ) (.y (%pos $Chasseurs[h]))) t)))
      (if (>= $Case 2)
        {mettre("Libre", "false")})))''', '(h :type Integer)')

ev('Aller', f'''(bind p (%pos $Chasseurs[h]))
  (bind but (%vec bx by 0.0))
  {mettre("Reste", d2("p", "but"))}
  (%set $HDetour h (- $HDetour[h] dt))
  (if (<= $HDetour[h] 0.0)
    (%set $HCap h (+ $HCap[h] {borne("(%norm (- " + cap_vers("(- (.x but) (.x p))", "(- (.y but) (.y p))") + " $HCap[h]))", "(* -290.0 dt)", "(* 290.0 dt)")})))
  (bind long (%min (* v dt) $Reste))
  (`self.Tester` (.x p) (.y p))
  (bind coince (>= $Case 1))
  (bind nx (+ (.x p) (* (%cos $HCap[h]) long)))
  (bind ny (+ (.y p) (* (%sin $HCap[h]) long)))
  (`self.Tester` nx ny)
  (if (and (>= $Case 1) (not coince))
    (if (== $HCote[h] 0.0)
      (%set $HCote h (select `bool` (< {alea()} 0.5) :`false` 1.0 :`true` -1.0)))
    (%set $HCap h (+ $HCap[h] (* $HCote[h] 29.0)))
    (%set $HDetour h 0.45)
    (else
      (%goto $Chasseurs[h] (%vec nx ny (.z p)))
      (if (< $HDetour[h] -1.5)
        (%set $HCote h 0.0))))''', '(h :type Integer) (bx :type Float) (by :type Float) (v :type Float) (dt :type Float)')

ev('Alerte', f'''(if (!= $HEtat[h] 2)
    (%set $HEtat h 2)
    (%set $HPerdu h 0.0)
    (%set $HRecharge h 0.4)
    (%set $HBut h $PJ)
    {son("$SonCor", "(%pos $Chasseurs[h])", "0.9", "1.0")}
    {dire('"Un chasseur vous a repéré ! Semez-le entre les arbres, envolez-vous, ou regagnez le château."', 4.0)}
    (for a (range {NB_CHASSEURS})
      (if (and (!= a h) (and (not $HMort[a]) (and (!= $HEtat[a] 2) (< {d2("(%pos $Chasseurs[a])", "(%pos $Chasseurs[h])")} 4500.0))))
        (%set $HEtat a 1)
        (%set $HBut a $PJ)
        (%set $HPerdu a 0.0))))''', '(h :type Integer)')

ev('Tirer', f'''(bind p (%pos $Chasseurs[h]))
  (bind depart (+ p (%vec (* (%cos $HCap[h]) 60.0) (* (%sin $HCap[h]) 60.0) 135.0)))
  (bind vers (`KismetMathLibrary.Normal` (- $PJ depart)))
  (%set $BPos $Prochain depart)
  (%set $BVit $Prochain (* vers 2100.0))
  (%set $BVie $Prochain 1.5)
  {mettre("Prochain", f"(`KismetMathLibrary.Percent_IntInt` (+ $Prochain 1) {NB_TRAITS})")}
  {son("$SonBois", "p", "1.0")}
  {son("$SonSiffle", "p", "1.0")}''', '(h :type Integer)')

ev('MajTraits', f'''(for b (range {NB_TRAITS})
    (if (> $BVie[b] 0.0)
      (%set $BVie b (- $BVie[b] dt))
      (bind avant $BPos[b])
      (bind apres (+ avant (* $BVit[b] dt)))
      (%set $BPos b apres)
      (`self.Tester` (.x apres) (.y apres))
      (`self.Sol` (.x apres) (.y apres))
      (if (< (`KismetMathLibrary.Vector_Distance` (`KismetMathLibrary.FindClosestPointOnSegment` $PJ avant apres) $PJ) 75.0)
        (%set $BVie b 0.0)
        {blesser(12.0, "Un carreau d’arbalète vous transperce !")}
        (elif (or (< (.z apres) $Z) (>= $Case 2))
          (%set $BVie b 0.0)
          {son("$SonBois", "apres", "0.6")}))
      {instance("Carreaux", "b", "apres", "(`KismetMathLibrary.MakeRotFromX` $BVit[b])", "(0.55 0.025 0.025)")}
      (if (<= $BVie[b] 0.0)
        {cache("Carreaux", "b")})))''', '(dt :type Float)')

# la torche, l'arbalète, le cône de vue et la marque au-dessus de la tête
ev('Tenir', f'''(bind a $Chasseurs[h])
  (bind p (%pos a))
  (if (or $HMort[h] (> {d2("p", "$PJ")} 9000.0))
    {cache("Manches", "h")}
    {cache("Flammes", "h")}
    {cache("Arbaletes", "h")}
    {cache("Arcs", "h")}
    {cache("Vision", "h")}
    {cache("VisionVu", "h")}
    {cache("SigneJaune", "h")}
    {cache("SigneRouge", "h")}
    (`SceneComponent.SetVisibility` false false :`self` $HLumiere[h])
    (else
      (bind lacet (- $HCap[h] 90.0))
      (bind avant {direction("$HCap[h]", "1.0")})
      (bind g (`SceneComponent.GetSocketLocation` "LeftHand" :`self` {corps("a")}))
      (bind r (`SceneComponent.GetSocketLocation` "RightHand" :`self` {corps("a")}))
      (bind haut (+ g (+ (* avant 14.0) (%vec 0.0 0.0 42.0))))
      {instance("Manches", "h", "(+ g (+ (* avant 7.0) (%vec 0.0 0.0 20.0)))", "(%rot :`Pitch` -18.0 :`Yaw` $HCap[h])", "(0.045 0.045 0.55)")}
      {instance("Flammes", "h", "haut", "(%rot :`Yaw` $HCap[h])", "(%vec 0.11 0.11 (+ 0.22 (* (%sin (+ (* $Horloge 900.0) (* h 97))) 0.04)))")}
      (`SceneComponent.SetVisibility` true false :`self` $HLumiere[h])
      (`SceneComponent.K2_SetWorldLocation` (+ haut (+ (* avant 25.0) (%vec 0.0 0.0 25.0))) false false :`self` $HLumiere[h])
      {instance("Arbaletes", "h", "(+ r (* avant 14.0))", "(%rot :`Yaw` $HCap[h])", "(0.62 0.05 0.07)")}
      {instance("Arcs", "h", "(+ r (* avant 40.0))", "(%rot :`Yaw` $HCap[h])", "(0.04 0.64 0.04)")}
      (bind pres (and (< {d2("p", "$PJ")} 4500.0) (!= $HEtat[h] 2)))
      (bind alerte (> $HSoupcon[h] 0.3))
      (bind sol (+ p (%vec 0.0 0.0 25.0)))
      (if (and pres (not alerte))
        {instance("Vision", "h", "sol", "(%rot :`Yaw` $HCap[h])", "(2.0 2.0 1.0)")}
        {cache("VisionVu", "h")}
        (elif (and pres alerte)
          {instance("VisionVu", "h", "sol", "(%rot :`Yaw` $HCap[h])", "(2.0 2.0 1.0)")}
          {cache("Vision", "h")}
          (else
            {cache("Vision", "h")}
            {cache("VisionVu", "h")})))
      (bind tete (+ p (%vec 0.0 0.0 (+ 225.0 (* (%sin (* $Horloge 290.0)) 5.0)))))
      (bind tourne (%rot :`Pitch` 45.0 :`Yaw` (* $Horloge 170.0) :`Roll` 45.0))
      (if (== $HEtat[h] 2)
        {instance("SigneRouge", "h", "tete", "tourne", "(0.16 0.16 0.16)")}
        {cache("SigneJaune", "h")}
        (elif (or (== $HEtat[h] 1) (> $HSoupcon[h] 0.05))
          (bind t (select `bool` (== $HEtat[h] 1) :`false` (+ 0.06 (* $HSoupcon[h] 0.13)) :`true` 0.16))
          {instance("SigneJaune", "h", "tete", "tourne", "(%vec t t t)")}
          {cache("SigneRouge", "h")}
          (else
            {cache("SigneJaune", "h")}
            {cache("SigneRouge", "h")})))))''', '(h :type Integer)')

ev('MajChasseur', f'''(bind a $Chasseurs[h])
  (bind p (%pos a))
  (bind d {d2("p", "$PJ")})
  (bind debut $RouteDebut[h])
  (bind nb $RouteNb[h])
  (if $HMort[h]
    (%set $HT h (- $HT[h] dt))
    (if (< $HT[h] 2.0)
      (bind e (%max 0.01 (* $HT[h] 0.5)))
      (`Actor.SetActorScale3D` (%vec e e e) :`self` a))
    (if (<= $HT[h] 0.0)
      {mettre("Loin", "0.0")}
      {mettre("Retour", "0")}
      (for k (range 4)
        (if (< k nb)
          (bind qk $Route[(+ debut k)])
          (if (> {d2("qk", "$PJ")} $Loin)
            {mettre("Loin", d2("qk", "$PJ"))}
            {mettre("Retour", "k")})))
      (if (> $Loin 3500.0)
        (bind qr $Route[(+ debut $Retour)])
        (`self.Sol` (.x qr) (.y qr))
        (%goto a (%vec (.x qr) (.y qr) $Z))
        (`Actor.SetActorScale3D` (1 1 1) :`self` a)
        (%set $HMort h false)
        (%set $HEtat h 0)
        (%set $HSoupcon h 0.0)
        (%set $HI h $Retour)
        (%set $HPause h 0.0)
        (else
          (%set $HT h 5.0))))
    (else
      (bind vers {cap_vers("(- (.x $PJ) (.x p))", "(- (.y $PJ) (.y p))")})
      (bind angle (%abs (%norm (- vers $HCap[h]))))
      (bind cache (or (not $Dehors) (or (> $Treve 0.0) (> $Hauteur 700.0))))
      {mettre("Libre", "false")}
      (if (and (not cache) (< d 2800.0))
        (`self.Regarder` h))
      (bind voit (and $Libre (select `bool` (== $HEtat[h] 2) :`false` (or (and (< d 1400.0) (< angle 34.0)) (< d (select `bool` (> $Vit 450.0) :`false` 160.0 :`true` 600.0))) :`true` (< d 2800.0))))
      {mettre("V", "0.0")}
      (if (== $HEtat[h] 2)
        (if voit
          (%set $HBut h $PJ)
          (%set $HPerdu h 0.0)
          (else
            (%set $HPerdu h (+ $HPerdu[h] dt))))
        (%set $HRecharge h (- $HRecharge[h] dt))
        (%set $HCoup h (- $HCoup[h] dt))
        (if (or (not $Dehors) (> $HPerdu[h] 3.5))
          (%set $HEtat h (select `bool` $Dehors :`false` 0 :`true` 1))
          (%set $HPerdu h 0.0)
          (%set $HSoupcon h 0.0)
          (%set $HVisee h 0.0)
          (if $Dehors
            {dire('"Il a perdu votre trace…"', 2.5)})
          (elif (> $HVisee[h] 0.0)
            (%set $HVisee h (- $HVisee[h] dt))
            (%set $HCap h (+ $HCap[h] (* (%norm (- vers $HCap[h])) (%min 1.0 (* dt 8.0)))))
            (if (and (<= $HVisee[h] 0.0) voit)
              (`self.Tirer` h)
              (%set $HRecharge h 3.4))
            (elif (and voit (and (< d 170.0) (< $Hauteur 200.0)))
              (%set $HCap h (+ $HCap[h] (* (%norm (- vers $HCap[h])) (%min 1.0 (* dt 10.0)))))
              (if (<= $HCoup[h] 0.0)
                (%set $HCoup h 2.0)
                {son("$SonLame", "p", "1.0")}
                {blesser(13.0, "Le chasseur vous frappe de son pieu !")})
              (elif (and voit (and (<= $HRecharge[h] 0.0) (and (> d 500.0) (< d 2000.0))))
                (%set $HVisee h 0.75)
                {son("$SonLame", "p", "1.0")}
                (else
                  {mettre("V", "360.0")}
                  (`self.Aller` h (.x $HBut[h]) (.y $HBut[h]) $V dt)
                  (if (< $Reste 60.0)
                    {mettre("V", "0.0")}))))))
        (if (> $HCoup[h] 1.3)
          (`self.AnimerH` h 3 1.4)
          (elif (> $V 0.0)
            (`self.AnimerH` h 2 0.85)
            (else
              (`self.AnimerH` h 0 1.0))))
        (else
          (%set $HSoupcon h {borne("(+ $HSoupcon[h] (* (select `bool` voit :`false` -0.5 :`true` (select `bool` (< d 600.0) :`false` 1.3 :`true` 2.6)) dt))", "0.0", "1.0")})
          (if (>= $HSoupcon[h] 1.0)
            (`self.Alerte` h)
            (elif (and voit (> $HSoupcon[h] 0.3))
              (%set $HCap h (+ $HCap[h] (* (%norm (- vers $HCap[h])) (%min 1.0 (* dt 3.0)))))
              (elif (== $HEtat[h] 1)
                (if (== $HPerdu[h] 0.0)
                  (`self.Aller` h (.x $HBut[h]) (.y $HBut[h]) 300.0 dt)
                  (%set $HLass h (+ $HLass[h] dt))
                  (if (or (< $Reste 120.0) (> $HLass[h] 14.0))
                    (%set $HPerdu h 0.01)
                    (else
                      {mettre("V", "300.0")}))
                  (else
                    (%set $HPerdu h (+ $HPerdu[h] dt))
                    (%set $HLass h 0.0)
                    (%set $HCap h (+ $HCap[h] (* (%sin (* $HPerdu[h] 75.0)) (* 86.0 dt))))
                    (if (> $HPerdu[h] 7.0)
                      (%set $HEtat h 0)
                      (%set $HSoupcon h 0.0))))
                (elif (> $HPause[h] 0.0)
                  (%set $HPause h (- $HPause[h] dt))
                  (%set $HCap h (+ $HCap[h] (* (%sin (* $HPause[h] 103.0)) (* 46.0 dt))))
                  (else
                    {mettre("V", "170.0")}
                    (bind qc $Route[(+ debut $HI[h])])
                    (`self.Aller` h (.x qc) (.y qc) $V dt)
                    (if (< $Reste 150.0)
                      (if (or (< (+ $HI[h] $HSens[h]) 0) (>= (+ $HI[h] $HSens[h]) nb))
                        (%set $HSens h (- 0 $HSens[h])))
                      (%set $HI h (+ $HI[h] $HSens[h]))
                      (%set $HPause h 2.5)))))))
          (if (> $V 250.0)
            (`self.AnimerH` h 2 0.75)
            (elif (> $V 0.0)
              (`self.AnimerH` h 1 1.12)
              (else
                (`self.AnimerH` h 0 1.0))))))
      (bind qa (%pos a))
      (`self.Sol` (.x qa) (.y qa))
      (bind lacet (.yaw (`Actor.K2_GetActorRotation` :`self` a)))
      (`Actor.K2_SetActorLocationAndRotation` (%vec (.x qa) (.y qa) $Z) (%rot :`Yaw` (+ lacet (* (%norm (- (- $HCap[h] 90.0) lacet)) (%min 1.0 (* dt 10.0))))) false true :`self` a)))''',
   '(h :type Integer) (dt :type Float)')

# ---------------------------------------------------------------- la morsure (touche E)
ev('Mordre', f'''(if (and (not $Chauve) (not {lire("Presentation")}) (not {lire("EnDefi")}))
    {mettre("Choisi", "-1")}
    (for h (range {NB_CHASSEURS})
      (if (and (< $Choisi 0) (and (not $HMort[h]) (< {d2("(%pos $Chasseurs[h])", "$PJ")} 220.0)))
        {mettre("Choisi", "h")}))
    (if (and (>= $Choisi 0) (< $EnCours 0))
      (bind p (%pos $Chasseurs[(`KismetMathLibrary.Max` 0 $Choisi)]))
      (bind face (< (%abs (%norm (- {cap_vers("(- (.x $PJ) (.x p))", "(- (.y $PJ) (.y p))")} $HCap[(`KismetMathLibrary.Max` 0 $Choisi)]))) 86.0))
      (if (and face (or (!= $HEtat[(`KismetMathLibrary.Max` 0 $Choisi)] 0) (> $HSoupcon[(`KismetMathLibrary.Max` 0 $Choisi)] 0.2)))
        {dire('"Il vous fait face : semez-le, puis surprenez-le par derrière."', 3.0)}
        (else
          {mettre("EnCours", "$Choisi")}
          {mettre("TEnCours", "0.0")}
          {poser("Mordu", "$Chasseurs[(`KismetMathLibrary.Max` 0 $Choisi)]")}))
      (elif (< $Choisi 0)
        {mettre("Pres", "240.0")}
        (for i (range {NB_BETES})
          (bind q (%pos $Betes[i]))
          (if (and (not $Mort[i]) (and (< {d2("q", "$PJ")} $Pres) (< (%abs (- (.z q) (- (.z $PJ) 95.0))) 200.0)))
            {mettre("Pres", d2("q", "$PJ"))}
            {mettre("Choisi", "i")}))
        (if (>= $Choisi 0)
          (%set $Mort $Choisi true)
          (%set $Temps $Choisi 14.0)
          (%set $Bond $Choisi 0)
          (`self.Animer` $Choisi 4 1.2)
          {son("$SonMorsure", "(%pos $Betes[$Choisi])", "1.0")}
          {poser("Sang", f"(%min 100.0 (+ {lire('Sang')} $Sang[$Choisi]))")}
          {dire("$Phrase[$Choisi]", 2.5)}
          (bind m $Meute[$Choisi])
          (if (>= m 0)
            {mettre("Vivants", "0")}
            (for l (range {NB_BETES})
              (if (and (== $Meute[l] m) (not $Mort[l]))
                {mettre("Vivants", "(+ $Vivants 1)")}))
            (if (< $Vivants 2)
              (`self.Rompre` m 6.0)
              (else
                (%set $MDelai m 3.0)
                (for l (range {NB_BETES})
                  (if (and (== $Meute[l] m) (not $Mort[l]))
                    (%set $Fuir l 0.9))))))))))''')

# la mise en scène terminée (ou passée), le chasseur mordu s'effondre
ev('Achever', f'''(if (>= $EnCours 0)
    {mettre("TEnCours", "(+ $TEnCours dt)")}
    (if (and (> $TEnCours 0.5) (not {lire("Presentation")}))
      (%set $HMort $EnCours true)
      (%set $HT $EnCours 50.0)
      (%set $HSoupcon $EnCours 0.0)
      (%set $HEtat $EnCours 0)
      (`self.AnimerH` $EnCours 4 1.3)
      {poser("Sang", f"(%min 100.0 (+ {lire('Sang')} 40.0))")}
      {dire('"Le chasseur devient la proie (+40)."', 2.5)}
      {mettre("EnCours", "-1")}))''', '(dt :type Float)')

# ---------------------------------------------------------------- à chaque image
ev('Vivre', f'''{mettre("Horloge", "(+ $Horloge dt)")}
  (bind j (`Actor.K2_GetActorLocation` :`self` $Joueur))
  {mettre("PJ", "j")}
  {mettre("Vit", "(`KismetMathLibrary.VSizeXY` (`Actor.GetVelocity` :`self` $Joueur))")}
  {mettre("Chauve", lire("Chauve"))}
  {mettre("Dehors", "(or (> (%abs (.x j)) 3100.0) (< (.y j) -2800.0) (> (.y j) 2200.0))")}
  (`self.Sol` (.x j) (.y j))
  {mettre("Hauteur", "(- (- (.z j) 95.0) $Z)")}
  {mettre("Treve", "(- $Treve dt)")}
  (if (not $Dehors)
    {mettre("Treve", "(%max $Treve 3.0)")})
  (`self.Achever` dt)
  (if (not {lire("Presentation")})
    (`self.MajMeute` 0 dt)
    (`self.MajMeute` 1 dt)
    (for i (range {NB_BETES})
      (`self.MajBete` i dt))
    (for h (range {NB_CHASSEURS})
      (`self.MajChasseur` h dt))
    (`self.MajTraits` dt))
  (for i (range 14 {NB_BETES})
    (`self.MajAnneau` i))
  (for h (range {NB_CHASSEURS})
    (`self.Tenir` h))
  {mettre("DTorche", "9000.0")}
  {mettre("Traque", "(or $MChasse[0] $MChasse[1])")}
  (for h (range {NB_CHASSEURS})
    (if (not $HMort[h])
      {mettre("DTorche", f"(%min $DTorche {d2('(%pos $Chasseurs[h])', '$PJ')})")}
      (if (== $HEtat[h] 2)
        {mettre("Traque", "true")})))''', '(dt :type Float)')

zero = '(`KismetMathLibrary.MakeTransform` (%vec 0.0 0.0 -9000.0) (%rot :`Yaw` 0.0) (0.0 0.0 0.0))'
depart = ''.join(f'\n  (for k (range {n})\n    (`InstancedStaticMeshComponent.AddInstance` {zero} false :`self` ${c}))'
                 for c, n in (('Manches', 4), ('Flammes', 4), ('Arbaletes', 4), ('Arcs', 4), ('Vision', 4), ('VisionVu', 4), ('SigneJaune', 4),
                              ('SigneRouge', 4), ('AnneauOrange', 5), ('AnneauBlanc', 5), ('Carreaux', NB_TRAITS)))
depart += '\n  (%clear $HLumiere)' + ''.join(f'\n  (%add $HLumiere $TLum{h})' for h in range(NB_CHASSEURS))
entrees.append(E(f'''(event `self.ReceiveBeginPlay`{depart}
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("Treve", "6.0")}
  {mettre("EnCours", "-1")}
  (for i (range {NB_BETES})
    (%set $Cap i (+ (.yaw (`Actor.K2_GetActorRotation` :`self` $Betes[i])) 90.0))
    (%set $Temps i {alea("6.0", "0.5")})
    (%set $Souffle i 5.0)
    (%set $Anim i -1)
    (%set $Taille i (.x (`Actor.GetActorScale3D` :`self` $Betes[i])))
    (`self.Animer` i 0 1.0)
    (bind depart (%pos $Betes[i]))
    (`self.Tester` (.x depart) (.y depart))
    (if (>= $Case 1)
      (`self.Placer` i)))
  (for h (range {NB_CHASSEURS})
    (bind q $Route[$RouteDebut[h]])
    (bind s $Route[(+ $RouteDebut[h] 1)])
    (`self.Sol` (.x q) (.y q))
    (%goto $Chasseurs[h] (%vec (.x q) (.y q) $Z))
    (%set $HCap h {cap_vers("(- (.x s) (.x q))", "(- (.y s) (.y q))")})
    (%set $HI h 1)
    (%set $HSens h 1)
    (%set $HRecharge h 2.0)
    (%set $HAnim h -1)
    (`self.AnimerH` h 0 1.0)))'''))
entrees.append(E(f'''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre))
    (if (not {lire("EnDefi")})
      (`self.Vivre` (%min DeltaSeconds 0.05)))))'''))
entrees.append('(event `Key|E` :consume false (:`Pressed` (`self.Mordre`)))')

def distincts(texte):
    nu = re.sub(r'"[^"]*"|`[^`]*`', lambda m: '_' * len(m.group()), texte)
    vus, rang = {}, 0
    while True:
        m = re.compile(r'\(for (\w+) ').search(nu, rang)
        if not m:
            return texte
        nom, prof, fin = m.group(1), 0, m.start()
        while True:
            prof += {'(': 1, ')': -1}.get(nu[fin], 0)
            fin += 1
            if prof == 0:
                break
        vus[nom] = vus.get(nom, 0) + 1
        if vus[nom] > 1:
            neuf = f'{nom}{vus[nom]}'
            places = [x.start() for x in re.finditer(rf'(?<![\w.:]){nom}(?![\w.])', nu[m.start():fin])]
            for p in reversed(places):
                p += m.start()
                texte = texte[:p] + neuf + texte[p + len(nom):]
                nu = nu[:p] + neuf + nu[p + len(nom):]
        rang = m.start() + 4

print(nommer_cibles('\n\n'.join([distincts(E(g)) for g in graphes] + [distincts(e) for e in entrees])))
