# Le Livre des Défis : le moteur commun (figurants, regards, morsures, pouvoirs, cinéma, bilans) et les épreuves.
# Règles de src/defis.js, src/epreuves1.js et src/epreuves2.js. python3 BP_Defis.py > BP_Defis.dsl
# Les positions sont écrites en mètres dans le repère de la première version (x, z au sol, y en hauteur) et
# converties ici : X = x*100, Y = z*100, Z = y*100 ; cap d'Unreal = 90° - cap de la première version.
import math
import os
import re

from commun import E, nommer_cibles

JEU, CIEL = '/Game/Glencairn/Jeu/BP_Jeu', '/Game/Glencairn/Jeu/BP_Ciel'
N, NB_TRAITS, ETAGE = 28, 8, 5.4
PI = math.pi

graphes, entrees = [], []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')

def mettre(var, val):
    return f'(set `self.{var}` {val})'
def lire(v):
    return f'(`{JEU}.{v}` $Maitre)'
def poser(v, val):
    return f'(set `{JEU}.{v}` $Maitre {val})'
def dire(texte, duree=2.5):
    if not texte.startswith(('(', '$')):
        texte = '"' + texte + '"'
    return f'(`{JEU}.Dire` {texte} {duree} :`self` $Maitre)'
def son(nom, volume=1.0, vitesse=1.0):
    return f'(`GameplayStatics.PlaySound2D` :`Sound` $Son{nom} :`VolumeMultiplier` {volume} :`PitchMultiplier` {vitesse})'
def reel(v):
    return f'(`KismetMathLibrary.Conv_IntToDouble` {v})'
def P(x, y, z):
    # un point écrit comme dans la première version : x, hauteur, z
    return f'(%vec {x * 100:.1f} {z * 100:.1f} {y * 100:.1f})'
def cap(c):
    return round(90.0 - math.degrees(c), 1)
def instance(comp, lieu, lacet=0.0, taille=(1, 1, 1), tangage=0.0, roulis=0.0):
    t = taille if isinstance(taille, str) else f'(%vec {taille[0]:.3f} {taille[1]:.3f} {taille[2]:.3f})'
    return (f'(`InstancedStaticMeshComponent.AddInstance` (`KismetMathLibrary.MakeTransform` {lieu} '
            f'(%rot :`Pitch` {tangage} :`Yaw` {lacet} :`Roll` {roulis}) {t}) true :`self` ${comp})')
def maj_instance(comp, i, lieu, rot, taille):
    return (f'(`InstancedStaticMeshComponent.UpdateInstanceTransform` {i} (`KismetMathLibrary.MakeTransform` {lieu} {rot} {taille}) '
            f'true true true :`self` ${comp})')
def cacher_instance(comp, i):
    return maj_instance(comp, i, '(%vec 0.0 0.0 -9000.0)', '(%rot :`Yaw` 0.0)', '(0.0 0.0 0.0)')
# une boîte posée comme dans la première version : largeur (x), hauteur, profondeur (z), centre
def boite(comp, l, h, p, x, y, z, lacet=0.0):
    return instance(comp, P(x, y, z), lacet, (l, p, h))
def corps(acteur):
    return f'(`SkeletalMeshActor.SkeletalMeshComponent` (cast `SkeletalMeshActor` {acteur}))'
MOUV = '(`Character.CharacterMovement` $Joueur)'
MESH = '(`Character.Mesh` $Joueur)'
def rayon(a, b, ignorer):
    return (f'(`KismetSystemLibrary.LineTraceSingle` :`Start` {a} :`End` {b} :`TraceChannel` "TraceTypeQuery1" '
            f':`ActorsToIgnore` (`|MakeArray` {ignorer} $Joueur) :`bIgnoreSelf` true :`DrawDebugType` "None")')

# ================================================================ les figurants
ev('Animer', f'''(if (!= $FAnim[i] code)
    (%set $FAnim i code)
    (bind m {corps("$Figs[i]")})
    (if (== code 1)
      (`SkeletalMeshComponent.PlayAnimation` $AWalk[i] true :`self` m)
      (elif (== code 2)
        (`SkeletalMeshComponent.PlayAnimation` $ARun[i] true :`self` m)
        (elif (== code 3)
          (`SkeletalMeshComponent.PlayAnimation` $APunch[i] false :`self` m)
          (elif (== code 4)
            (`SkeletalMeshComponent.PlayAnimation` $ADeath[i] false :`self` m)
            (else
              (`SkeletalMeshComponent.PlayAnimation` $AIdle[i] true :`self` m)))))))
  (`SkeletalMeshComponent.SetPlayRate` allure :`self` {corps("$Figs[i]")})''', '(i :type Integer) (code :type Integer) (allure :type Float)')

ev('Cap', f'''(%set $FCap i c)
  (`Actor.K2_SetActorRotation` (%rot :`Yaw` (- c 90.0)) false :`self` $Figs[i])''', '(i :type Integer) (c :type Float)')

ev('Placer', f'''(%goto $Figs[i] $ArgP)
  (%cacher $Figs[i] false)
  (`Actor.SetActorScale3D` (1.0 1.0 1.0) :`self` $Figs[i])
  (%set $FA i true)
  (%set $FM i false)
  (%set $FMode i 0)
  (%set $FRN i 0)
  (%set $FI i 0)
  (%set $FPause i 0.0)
  (%set $FVue i vue)
  (%set $FDemi i demi)
  (%set $FSoup i 0.0)
  (%set $FSom i 0.0)
  (%set $FEtou i 0.0)
  (%set $FPv i 100.0)
  (%set $FSang i 100.0)
  (%set $FT i 1.0)
  (%set $FElan i 0.0)
  (%set $FCible i -1)
  (%set $FHyp i 0.0)
  (%set $FColere i 0.0)
  (%set $FMord i true)
  (%set $FFacile i false)
  (%set $FMarque i 0)
  (%set $FRole i 0)
  (%set $FMortA i 0.0)
  (%set $FDepart i $ArgP)
  (%set $FAnim i -1)
  (`self.Cap` i c)
  (`self.Animer` i 0 (%hasard 0.85 1.1))''', '(i :type Integer) (c :type Float) (vue :type Float) (demi :type Float)')

# la marche vers un point : on tourne, on avance, on glisse le long des obstacles ; $Reste = distance qui restait
ev('Aller', f'''(bind p (%pos $Figs[i]))
  {mettre("Reste", "(%d2 p $ArgP)")}
  (bind vise (%atan2 (- (.y $ArgP) (.y p)) (- (.x $ArgP) (.x p))))
  (%set $FDetour i (- $FDetour[i] dt))
  (if (<= $FDetour[i] 0.0)
    (%set $FCap i (+ $FCap[i] (%clamp (%norm (- vise $FCap[i])) (* -420.0 dt) (* 420.0 dt)))))
  (bind pas (%min (* v dt) $Reste))
  (bind dirv (%vec (%cos $FCap[i]) (%sin $FCap[i]) 0.0))
  (bind (choc mur) {rayon("(+ p (%vec 0.0 0.0 60.0))", "(+ (+ p (%vec 0.0 0.0 60.0)) (* dirv (+ pas 35.0)))", "$Figs[i]")})
  (if (and mur (> $Reste 80.0))
    (if (== $FCote[i] 0.0)
      (%set $FCote i (select `bool` (== (mod i 2) 0) :`false` 1.0 :`true` -1.0)))
    (%set $FCap i (+ $FCap[i] (* $FCote[i] 31.0)))
    (%set $FDetour i 0.4)
    (else
      (bind q (+ p (* dirv pas)))
      (%goto $Figs[i] (%vec (.x q) (.y q) (+ (.z p) (%clamp (- (.z $ArgP) (.z p)) (* -200.0 dt) (* 200.0 dt)))))
      (if (< $FDetour[i] -1.2)
        (%set $FCote i 0.0))))
  (`self.Cap` i $FCap[i])
  (`self.Animer` i (select `bool` (> v 300.0) :`false` 1 :`true` 2) (select `bool` (> v 300.0) :`false` (/ v 150.0) :`true` (/ v 450.0)))''', '(i :type Integer) (v :type Float) (dt :type Float)')

ev('Patrouiller', f'''(if (and (== $FMode[i] 1) (> $FRN[i] 0))
    (if (> $FPause[i] 0.0)
      (%set $FPause i (- $FPause[i] dt))
      (`self.Animer` i 0 1.0)
      (`self.Cap` i (+ $FCap[i] (* (* (%sin (* $FPause[i] 126.0)) 40.0) dt)))
      (else
        {mettre("ArgP", "$Route[(+ $FRD[i] $FI[i])]")}
        (`self.Aller` i $FV[i] dt)
        (if (< $Reste 50.0)
          (%set $FI i (mod (+ $FI[i] 1) $FRN[i]))
          (%set $FPause i $FHalte[i])
          (%set $FDetour i 0.0))))
    (else
      (`self.Animer` i 0 1.0)))''', '(i :type Integer) (dt :type Float)')

# le figurant voit-il le Comte ? (distance, cône, murs, brume, cachettes) -> $Vu
ev('Voit', f'''{mettre("Vu", "false")}
  (if (and (and (not $FM[i]) (<= $FSom[i] 0.0)) (and (<= $FEtou[i] 0.0) (and (<= $TBrume 0.0) (not $Cache))))
    (bind p (%pos $Figs[i]))
    (bind j (%pos $Joueur))
    (bind d (%d2 p j))
    (bind a (%abs (%norm (- (%atan2 (- (.y j) (.y p)) (- (.x j) (.x p))) $FCap[i]))))
    (if (and (< d $FVue[i]) (and (< (%abs (- (- (.z j) 95.0) (.z p))) 250.0) (or (< a $FDemi[i]) (< d 90.0))))
      (bind (choc mur) {rayon("(+ p (%vec 0.0 0.0 160.0))", "(+ j (%vec 0.0 0.0 30.0))", "$Figs[i]")})
      {mettre("Vu", "(not mur)")}))''', '(i :type Integer)')

# ronde et vigilance ; $Alerte vrai quand le garde est sûr de ce qu'il voit
ev('Garder', f'''{mettre("Alerte", "false")}
  (if (or $FM[i] (or (> $FSom[i] 0.0) (> $FEtou[i] 0.0)))
    (%set $FSoup i 0.0)
    (else
      (`self.Voit` i)
      (bind vu $Vu)
      (bind p (%pos $Figs[i]))
      (bind j (%pos $Joueur))
      (bind d (%d2 p j))
      (%set $FSoup i (%clamp (+ $FSoup[i] (* dt (select `bool` vu :`false` -0.4 :`true` (select `bool` (< d 300.0) :`false` (select `bool` (< d 600.0) :`false` 0.8 :`true` 1.3) :`true` 2.6)))) 0.0 1.0))
      (bind ouie (and (not vu) (and $Court (and (< d 550.0) (and (<= $TBrume 0.0) (and (> $FVue[i] 0.0) (< (%abs (- (- (.z j) 95.0) (.z p))) 200.0)))))))
      (if (or (and vu (> $FSoup[i] 0.2)) ouie)
        (`self.Cap` i (+ $FCap[i] (%clamp (%norm (- (%atan2 (- (.y j) (.y p)) (- (.x j) (.x p))) $FCap[i])) (* -140.0 dt) (* 140.0 dt))))
        (`self.Animer` i 0 1.0)
        (else
          (`self.Patrouiller` i dt)))
      {mettre("Alerte", "(>= $FSoup[i] 1.0)")}))''', '(i :type Integer) (dt :type Float)')

ev('Blesser', f'''(if (== $Phase 2)
    {poser("Sang", f"(- {lire('Sang')} n)")}
    {poser("Voile", "0.3")}
    {son("Lame", 0.9, 0.8)}
    (`{JEU}.Dire` texte 2.0 :`self` $Maitre)
    (if (== $Defi 15)
      (`self.Echouer` "Le pieu a trouvé votre cœur."))
    (if (== $Defi 6)
      (`self.Echouer` (%cat "Brûlé ! " texte))))''', '(n :type Float) (texte :type String)')

# un coup annoncé : le bras se lève, puis tombe. $Coup : 0 rien, 1 touché, 2 paré
ev('Frapper', f'''{mettre("Coup", "0")}
  (%set $FT i (- $FT[i] dt))
  (bind p (%pos $Figs[i]))
  (bind j (%pos $Joueur))
  (bind d (%d2 p j))
  (if (> $FElan[i] 0.0)
    (%set $FElan i (- $FElan[i] dt))
    (if (<= $FElan[i] 0.0)
      (%set $FT i repos)
      (%set $FAnim i -1)
      (`self.Animer` i 3 1.6)
      {son("Siffle", 0.8, 1.2)}
      (if (and (> $TPare 0.0) (< d (+ portee 60.0)))
        (%set $FEtou i 2.0)
        {son("Lame", 1.0, 1.3)}
        {mettre("Coup", "2")}
        (elif (and (< d portee) (and (<= $TEsquive 0.0) (< (%abs (- (- (.z j) 95.0) (.z p))) 150.0)))
          (`self.Blesser` degats texte)
          {mettre("Coup", "1")})))
    (elif (and (<= $FT[i] 0.0) (< d portee))
      (%set $FElan i elan)))''', '(i :type Integer) (dt :type Float) (portee :type Float) (degats :type Float) (elan :type Float) (repos :type Float) (texte :type String)')

ev('Tuer', f'''(if (not $FM[i])
    (%set $FM i true)
    (%set $FMortA i $T)
    (%set $FMarque i 0)
    (%set $FSoup i 0.0)
    (%set $FElan i 0.0)
    (%set $FAnim i -1)
    (`self.Animer` i 4 1.3))''', '(i :type Integer)')

# les corps se défont en cendres
ev('Cendres', f'''(for i (range {N})
    (if (and $FA[i] $FM[i])
      (bind age (- $T $FMortA[i]))
      (if (> age (- duree 0.6))
        (bind e (%max 0.02 (- 1.0 (/ (- age (- duree 0.6)) 1.6))))
        (`Actor.SetActorScale3D` (%vec e e e) :`self` $Figs[i]))
      (if (> age (+ duree 1.0))
        (%cacher $Figs[i] true)
        (%set $FA i false))))''', '(duree :type Float)')

# cône de vue, signe d'alerte et gemme au-dessus des têtes
ev('Habiller', f'''(bind p (%pos $Figs[i]))
  (bind vivant (and $FA[i] (and (not $FM[i]) (== $Phase 2))))
  (bind cone (and vivant (and (> $FVue[i] 0.0) (and (<= $FSom[i] 0.0) (and (<= $FEtou[i] 0.0) (< (%d2 p (%pos $Joueur)) 3500.0))))))
  (bind echx (/ $FVue[i] 700.0))
  (bind echy (* echx (/ (%sin $FDemi[i]) (* (%cos $FDemi[i]) 0.582))))
  (bind rouge (> $FSoup[i] 0.3))
  (if (and cone (not rouge))
    {maj_instance("ICone", "i", "(+ p (%vec 0.0 0.0 8.0))", "(%rot :`Yaw` $FCap[i])", "(%vec echx echy 1.0)")}
    (else {cacher_instance("ICone", "i")}))
  (if (and cone rouge)
    {maj_instance("IConeVu", "i", "(+ p (%vec 0.0 0.0 8.0))", "(%rot :`Yaw` $FCap[i])", "(%vec echx echy 1.0)")}
    (else {cacher_instance("IConeVu", "i")}))
  (bind tete (+ p (%vec 0.0 0.0 (+ 218.0 (* (%sin (* $T 290.0)) 5.0)))))
  (bind tourne (%rot :`Pitch` 45.0 :`Yaw` (* $T 170.0) :`Roll` 45.0))
  (bind dort (and vivant (> $FSom[i] 0.0)))
  (if (and vivant (> $FSoup[i] 0.05))
    (bind s (+ 0.05 (* $FSoup[i] 0.13)))
    {maj_instance("ISigne", "i", "tete", "tourne", "(%vec s s s)")}
    (else {cacher_instance("ISigne", "i")}))
  (if dort
    {maj_instance("IDort", "i", "(+ tete (%vec 0.0 0.0 (* (%sin (* $T 90.0)) 10.0)))", "tourne", "(0.1 0.1 0.1)")}
    (else {cacher_instance("IDort", "i")}))
  (bind m (select `bool` vivant :`false` 0 :`true` $FMarque[i]))
  (bind haut (+ tete (%vec 0.0 0.0 28.0)))
  (if (== m 1)
    {maj_instance("IGemOr", "i", "haut", "tourne", "(0.14 0.14 0.14)")}
    (else {cacher_instance("IGemOr", "i")}))
  (if (== m 2)
    {maj_instance("IGemRouge", "i", "haut", "tourne", "(0.14 0.14 0.14)")}
    (else {cacher_instance("IGemRouge", "i")}))
  (if (== m 3)
    {maj_instance("IGemViolet", "i", "haut", "tourne", "(0.14 0.14 0.14)")}
    (else {cacher_instance("IGemViolet", "i")}))''', '(i :type Integer)')

# ================================================================ repères et traits
ev('Repere', f'''{mettre("But", "$ArgP")}
  {mettre("ButActif", "true")}
  (`InstancedStaticMeshComponent.ClearInstances` $IRepere)
  (`InstancedStaticMeshComponent.AddInstance` (`KismetMathLibrary.MakeTransform` (+ $ArgP (%vec 0.0 0.0 12.0)) (%rot :`Roll` 90.0) (%vec r r r)) true :`self` $IRepere)
  (`SceneComponent.K2_SetWorldLocation` (+ $ArgP (%vec 0.0 0.0 130.0)) false false :`self` $LumRepere)
  (`SceneComponent.SetVisibility` true false :`self` $LumRepere)''', '(r :type Float)')

ev('SansRepere', f'''{mettre("ButActif", "false")}
  (`InstancedStaticMeshComponent.ClearInstances` $IRepere)
  (`SceneComponent.SetVisibility` false false :`self` $LumRepere)''')

# sur le repère ? -> $Vu
ev('Sur', f'''(bind j (%pos $Joueur))
  {mettre("Vu", "(and (< (%d2 j $ArgP) r) (< (%abs (- (- (.z j) 95.0) (.z $ArgP))) 160.0))")}''', '(r :type Float)')

ev('Trait', f'''(%set $TPos $Prochain $ArgP)
  (%set $TVit $Prochain (* (`KismetMathLibrary.Normal` (- $ArgQ $ArgP)) 2000.0))
  (%set $TVie $Prochain 1.6)
  (%set $TDeg $Prochain degats)
  (%set $TCib $Prochain cible)
  {mettre("Prochain", f"(mod (+ $Prochain 1) {NB_TRAITS})")}
  {son("Siffle", 0.9, 0.9)}''', '(degats :type Float) (cible :type Integer)')

ev('MajTraits', f'''(for b (range {NB_TRAITS})
    (if (> $TVie[b] 0.0)
      (%set $TVie b (- $TVie[b] dt))
      (%set $TPos b (+ $TPos[b] (* $TVit[b] dt)))
      (bind apres $TPos[b])
      (bind avant (- apres (* $TVit[b] dt)))
      (bind c $TCib[b])
      (bind vise (select `bool` (< c 0) :`false` (+ (%pos $Figs[(`KismetMathLibrary.Max` 0 c)]) (%vec 0.0 0.0 110.0)) :`true` (%pos $Joueur)))
      (if (< (`KismetMathLibrary.Vector_Distance` (`KismetMathLibrary.FindClosestPointOnSegment` vise avant apres) vise) 70.0)
        (%set $TVie b 0.0)
        (if (< c 0)
          (if (<= $TEsquive 0.0)
            (`self.Blesser` $TDeg[b] "Un trait vous transperce !"))
          (else
            (`self.Blessure` c $TDeg[b] -1)))
        (else
          (bind (choc mur) {rayon("avant", "apres", "self")})
          (if mur
            (%set $TVie b 0.0)
            {son("Bois", 0.5, 1.0)})))
      {maj_instance("ITraits", "b", "apres", "(`KismetMathLibrary.MakeRotFromX` $TVit[b])", "(0.7 0.03 0.03)")}
      (if (<= $TVie[b] 0.0)
        {cacher_instance("ITraits", "b")})))''', '(dt :type Float)')

# ================================================================ morsures (la posture des personnages de l'image)
ev('Mordre', f'''{mettre("PriseFig", "i")}
  {mettre("PriseT", "0.0")}
  {mettre("PriseMode", "mode")}
  {son("Morsure", 1.0, 1.0)}
  (bind p (%pos $Figs[i]))
  (bind j (%pos $Joueur))
  (bind lacet (- (%atan2 (- (.y p) (.y j)) (- (.x p) (.x j))) 90.0))
  (%set $FCap i (+ lacet 90.0))
  (bind vm {corps("$Figs[i]")})
  (`SkinnedMeshComponent.SetSkinnedAssetAndUpdate` (`SkinnedMeshComponent.GetSkinnedAsset` vm) true :`self` $MordVictime)
  (for k (range 20)
    (if (< k (`PrimitiveComponent.GetNumMaterials` $MordVictime))
      (`PrimitiveComponent.SetMaterial` k (`PrimitiveComponent.GetMaterial` k :`self` vm) :`self` $MordVictime)))
  (`SceneComponent.K2_SetWorldLocationAndRotation` p (%rot :`Yaw` lacet) false true :`self` $MordVictime)
  (`SceneComponent.K2_SetWorldLocationAndRotation` p (%rot :`Yaw` lacet) false true :`self` $MordComte)
  (`SkeletalMeshComponent.PlayAnimation` $AMordV[i] false :`self` $MordVictime)
  (`SkeletalMeshComponent.PlayAnimation` $AMordC[i] false :`self` $MordComte)
  (`SkeletalMeshComponent.SetPlayRate` 1.7 :`self` $MordVictime)
  (`SkeletalMeshComponent.SetPlayRate` 1.7 :`self` $MordComte)
  (`SceneComponent.SetVisibility` true false :`self` $MordVictime)
  (`SceneComponent.SetVisibility` true false :`self` $MordComte)
  (%cacher $Figs[i] true)
  (`SceneComponent.SetVisibility` false false :`self` {MESH})
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})''', '(i :type Integer) (mode :type Integer)')

ev('Rendre', f'''(`SceneComponent.SetVisibility` false false :`self` $MordVictime)
  (`SceneComponent.SetVisibility` false false :`self` $MordComte)
  (`SceneComponent.SetVisibility` true false :`self` {MESH})
  (if (not {lire("Chauve")})
    (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})
    (else
      (`SceneComponent.SetVisibility` false false :`self` {MESH})))
  (if (>= $PriseFig 0)
    (%cacher $Figs[(`KismetMathLibrary.Max` 0 $PriseFig)] false))''')

ev('Boire', f'''(bind gagne (+ {lire("Sang")} n))
  {poser("Sang", "(%min 100.0 gagne)")}''', '(n :type Float)')

ev('Achever', f'''(bind i $PriseFig)
  (`self.Rendre`)
  (`self.Tuer` i)
  (`self.ApresMort` i)
  {mettre("PriseFig", "-1")}''')

ev('MajPrise', f'''(if (>= $PriseFig 0)
    (bind i $PriseFig)
    {mettre("PriseT", "(+ $PriseT dt)")}
    (if (== $PriseMode 0)
      (if (> $PriseT 2.3)
        (`self.Achever`))
      (elif (== $PriseMode 1)
        {mettre("HJ1", '"Tenez E : le sang noble coule…"')}
        {mettre("HV1", "(%min 1.0 (/ $PriseT 2.4))")}
        (if (>= $PriseT 2.4)
          (`self.Boire` 25.0)
          (`self.Achever`)
          (elif (not $EBas)
            (`self.Rendre`)
            (%set $FSoup i 0.6)
            {dire("Relâché trop tôt : il se retourne !", 2.0)}
            {mettre("PriseFig", "-1")}))
        (else
          (%set $FSang i (- $FSang[i] (* 30.0 dt)))
          (`self.Boire` (* 15.0 dt))
          {mettre("HJ1", '(select `bool` (< $FSang[i] 45.0) :`false` "Vie de la proie — relâchez E avant le rouge" :`true` "ARRÊTEZ ! Relâchez E")')}
          {mettre("HV1", "(/ $FSang[i] 100.0)")}
          (if (<= $FSang[i] 25.0)
            (`self.Achever`)
            (elif (and (not $EBas) (> $PriseT 0.35))
              (`self.Rendre`)
              (%set $FSom i 9.0)
              (`self.Animer` i 0 0.3)
              (`self.ApresGorgee` i)
              {mettre("PriseFig", "-1")}))))))''', '(dt :type Float)')

# la morsure ordinaire (touche E) : le plus proche, par derrière, endormi ou sonné
ev('Agripper', f'''{mettre("Choisi", "-1")}
  {mettre("D", "200.0")}
  (bind j (%pos $Joueur))
  (for i (range {N})
    (if (and (and $FA[i] (not $FM[i])) $FMord[i])
      (bind p (%pos $Figs[i]))
      (bind d (%d2 p j))
      (if (and (< d $D) (< (%abs (- (- (.z j) 95.0) (.z p))) 140.0))
        {mettre("D", "d")}
        {mettre("Choisi", "i")})))
  (if (>= $Choisi 0)
    (bind c $Choisi)
    (bind q (%pos $Figs[c]))
    (bind dos (> (%abs (%norm (- (%atan2 (- (.y j) (.y q)) (- (.x j) (.x q))) $FCap[c]))) 66.0))
    (if (and (not dos) (and (not $FFacile[c]) (and (<= $FSom[c] 0.0) (<= $FEtou[c] 0.0))))
      {dire("Il vous fait face : prenez-le par derrière, ou hypnotisez-le (H).", 2.0)}
      (else
        {mettre("Fait", "false")}
        (`self.Refuser` c)
        (if (not $Fait)
          (`self.Mordre` c $Morsure)))))''')

# ================================================================ pouvoirs
ev('Hypnose', f'''(if (and (== $Phase 2) (and (< $PriseFig 0) (and (<= $CdH 0.0) (not {lire("Chauve")}))))
    {mettre("Fait", "false")}
    (`self.HypnoseDefi`)
    (if (not $Fait)
    (if (== $Interdit 1)
      {dire("Le totem boit votre magie : pas d’hypnose.", 2.0)}
      (elif $PasH
      {dire("L’hypnose ne vous sert à rien ici.", 2.0)}
      (elif (< {lire("Sang")} 9.0)
        {dire("Trop faible pour hypnotiser.", 1.5)}
        (else
          {mettre("CdH", "1.4")}
          {mettre("Choisi", "-1")}
          {mettre("D", "999999.0")}
          (bind j (%pos $Joueur))
          (bind regard (.yaw (`Controller.GetControlRotation` :`self` (`GameplayStatics.GetPlayerController` 0))))
          (bind portee (select `bool` (== $Defi 11) :`false` 750.0 :`true` 2600.0))
          (for i (range {N})
            (if (and (and $FA[i] (not $FM[i])) (<= $FSom[i] 4.0))
              (bind p (%pos $Figs[i]))
              (bind d (%d2 p j))
              (bind ecart (%abs (%norm (- (%atan2 (- (.y p) (.y j)) (- (.x p) (.x j))) regard))))
              (bind note (+ (* d 0.25) (* ecart 5.2)))
              (if (and (< d portee) (and (< ecart 70.0) (and (< (%abs (- (- (.z j) 95.0) (.z p))) 400.0) (< note $D))))
                (bind (choc mur) {rayon("(+ j (%vec 0.0 0.0 70.0))", "(+ p (%vec 0.0 0.0 150.0))", "$Figs[i]")})
                (if (not mur)
                  {mettre("D", "note")}
                  {mettre("Choisi", "i")}))))
          (if (< $Choisi 0)
            {dire("Personne à hypnotiser devant vous.", 1.5)}
            {mettre("CdH", "0.3")}
            (else
              {poser("Sang", f"(- {lire('Sang')} 8.0)")}
              {son("Cor", 0.25, 2.6)}
              (bind c $Choisi)
              (if (== $Defi 11)
                (`self.Dominer` c)
                (else
                  (%set $FSom c 14.0)
                  (%set $FSoup c 0.0)
                  (%set $FElan c 0.0)
                  (`self.Animer` c 0 0.25)
                  {dire("Il dort debout. Approchez sans crainte.", 2.0)}))))))))))''')

ev('Brume', f'''(if (and (== $Phase 2) (and (< $PriseFig 0) (and (<= $CdB 0.0) (not {lire("Chauve")}))))
    (if (or (== $Interdit 1) (or (== $Defi 11) $PasB))
      {dire("La brume est scellée pour ce défi.", 2.0)}
      (elif (< {lire("Sang")} 11.0)
        {dire("Trop faible pour vous dissoudre.", 1.5)}
        (else
          {poser("Sang", f"(- {lire('Sang')} 10.0)")}
          {mettre("CdB", "6.0")}
          {mettre("TBrume", "3.6")}
          {son("Siffle", 1.0, 0.5)}
          (`SceneComponent.SetVisibility` false false :`self` {MESH})))))''')

ev('Bond', f'''(if (and (== $Phase 2) (and (< $PriseFig 0) (and (<= $CdS 0.0) (and (not $QOuvert) (not {lire("Chauve")})))))
    (if (== $Defi 12)
      {dire("Un gentilhomme ne bondit pas.", 1.5)}
      (else
        {mettre("CdS", "0.9")}
        {mettre("TEsquive", "0.42")}
        {mettre("Fait", "false")}
        (if (== $Defi 3)
          (`self.GrandSaut`))
        (if (not $Fait)
          (bind av (`Actor.GetActorForwardVector` :`self` $Joueur))
          (`Character.LaunchCharacter` (+ (* av $BondF) (%vec 0.0 0.0 $BondH)) true true :`self` $Joueur))
        {son("Siffle", 0.7, 0.9)})))''')

ev('MajPouvoirs', f'''{mettre("CdH", "(- $CdH dt)")}
  {mettre("CdB", "(- $CdB dt)")}
  {mettre("CdS", "(- $CdS dt)")}
  {mettre("TEsquive", "(- $TEsquive dt)")}
  {mettre("TPare", "(- $TPare dt)")}
  (if (> $TBrume 0.0)
    {mettre("TBrume", "(- $TBrume dt)")}
    (bind j (%pos $Joueur))
    (for k (range 14)
      (bind a (+ (* $T 97.0) (* k 137.0)))
      (bind lieu (+ j (%vec (* (%sin a) 55.0) (* (%cos (* a 0.9)) 55.0) (+ -80.0 (* (mod k 7) 26.0)))))
      (bind s (+ 0.7 (* (%sin (+ (* $T 160.0) (* k 40.0))) 0.2)))
      {maj_instance("IBrume", "k", "lieu", "(%rot :`Yaw` 0.0)", "(%vec s s s)")})
    (if (<= $TBrume 0.0)
      (for k (range 14)
        {cacher_instance("IBrume", "k")})
      (if (< $PriseFig 0)
        (`SceneComponent.SetVisibility` true false :`self` {MESH}))))
  (bind vmax (* $Frein (select `bool` $Marche :`false` (select `bool` $Courir :`false` 340.0 :`true` 620.0) :`true` 170.0)))
  (set `CharacterMovementComponent.MaxWalkSpeed` {MOUV} vmax)
  {mettre("Court", "(> (`KismetMathLibrary.VSizeXY` (`Actor.GetVelocity` :`self` $Joueur)) 500.0)")}
  {mettre("Cache", "false")}
  (if (not $Court)
    (bind j (%pos $Joueur))
    (for o (range (%len $Ombres))
      (bind z $Ombres[o])
      (if (< (%d2 j (%vec (.x z) (.y z) 0.0)) (.z z))
        {mettre("Cache", "true")})))''', '(dt :type Float)')

# ================================================================ le Livre, l'ouverture, les bilans
ev('Vider', f'''(for i (range {N})
    (%cacher $Figs[i] true)
    (%set $FA i false)
    (%set $FM i false)
    (%set $FMarque i 0)
    (%set $FSoup i 0.0)
    (%set $FSom i 0.0))
  (for i (range {N})
    {cacher_instance("ICone", "i")}
    {cacher_instance("IConeVu", "i")}
    {cacher_instance("ISigne", "i")}
    {cacher_instance("IDort", "i")}
    {cacher_instance("IGemOr", "i")}
    {cacher_instance("IGemRouge", "i")}
    {cacher_instance("IGemViolet", "i")})
  (for b (range {NB_TRAITS})
    (%set $TVie b 0.0)
    {cacher_instance("ITraits", "b")})
  (for k (range 14)
    {cacher_instance("IBrume", "k")})
  (`InstancedStaticMeshComponent.ClearInstances` $IBois)
  (`InstancedStaticMeshComponent.ClearInstances` $IPierre)
  (`InstancedStaticMeshComponent.ClearInstances` $IFer)
  (`InstancedStaticMeshComponent.ClearInstances` $IRideau)
  (`InstancedStaticMeshComponent.ClearInstances` $IVelours)
  (`InstancedStaticMeshComponent.ClearInstances` $IVase)
  (`InstancedStaticMeshComponent.ClearInstances` $IColonne)
  (for k (range 5)
    {cacher_instance("IHerse", "(* k 20)")})
  (`self.ViderPlus`)
  (%clear $Route)
  (%clear $Ombres)
  (`self.SansRepere`)
  {mettre("TBrume", "0.0")}
  {mettre("CdH", "0.0")}
  {mettre("CdB", "0.0")}
  {mettre("CdS", "0.0")}
  {mettre("TEsquive", "0.0")}
  {mettre("TPare", "0.0")}
  {mettre("PriseFig", "-1")}
  {mettre("Etape", "0")}
  {mettre("Interdit", "0")}
  {mettre("Morsure", "0")}
  {mettre("Gain", "20.0")}
  {mettre("Limite", "0.0")}
  {mettre("Frein", "1.0")}
  {mettre("Soif", "0.0")}
  {mettre("BondF", "1100.0")}
  {mettre("BondH", "180.0")}
  {mettre("PasH", "false")}
  {mettre("PasB", "false")}
  {mettre("QOuvert", "false")}
  {mettre("Tard", '"Le temps est écoulé."')}
  {mettre("MortTexte", '"Votre sang ne coule plus."')}
  {mettre("HObj", '""')}
  {mettre("HJ1", '""')}
  {mettre("HJ2", '""')}''')

# la route d'un figurant : ses points viennent d'être ajoutés à $Route
ev('Suivre', f'''(%set $FRD i debut)
  (%set $FRN i (- (%len $Route) debut))
  (%set $FV i v)
  (%set $FHalte i halte)
  (%set $FMode i 1)''', '(i :type Integer) (debut :type Integer) (v :type Float) (halte :type Float)')

ev('Ombre', f'''(%add $Ombres (%vec x y r))''', '(x :type Float) (y :type Float) (r :type Float)')

ev('Decor', f'''(for k (range (%len $Decors))
    (%cacher $Decors[k] cache))''', '(cache :type Boolean)')

ev('OuvrirLivre', f'''{mettre("LivreOuvert", "true")}
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})''')

ev('FermerLivre', f'''{mettre("LivreOuvert", "false")}
  (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})''')

ev('Lancer', f'''(if (== $Defi 0)
    {mettre("AvantPos", "(%pos $Joueur)")}
    {mettre("AvantRot", "(`Actor.K2_GetActorRotation` :`self` $Joueur)")}
    {mettre("AvantSang", lire("Sang"))}
    {mettre("AvantHeure", f"(`{CIEL}.Heure` $Ciel)")}
    {mettre("AvantVitesse", f"(`CharacterMovementComponent.MaxWalkSpeed` {MOUV})")}
    (`self.Decor` true))
  (`self.Rendre`)
  (`self.Vider`)
  {mettre("Defi", "n")}
  {mettre("LivreOuvert", "false")}
  {mettre("PauseOuverte", "false")}
  {poser("EnDefi", "true")}
  {poser("Voile", "0.0")}
  {poser("TMsg", "0.0")}
  (set `{CIEL}.Heure` $Ciel 23.5)
  {mettre("T", "0.0")}
  {mettre("TIntro", "0.0")}
  {mettre("Phase", "1")}
  (`self.Installer` n)
  (`Actor.K2_SetActorLocationAndRotation` (+ $Depart (%vec 0.0 0.0 98.0)) (%rot :`Yaw` $DepartCap) false true :`self` $Joueur)
  (`Controller.SetControlRotation` (%rot :`Pitch` -12.0 :`Yaw` $DepartCap) :`self` (`GameplayStatics.GetPlayerController` 0))
  {poser("Sang", "$DepartSang")}
  (if (> $Serie 0)
    {poser("Sang", "(%max 30.0 (%min $SerieSang $DepartSang))")})
  (`SceneComponent.SetVisibility` true false :`self` {MESH})
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
  (bind k (- n 1))
  {poser("Presentation", "true")}
  {poser("CarteNom", "(select `bool` (> $Serie 0) :`false` $Titres[k] :`true` (%cat (%cat \"Nuit \" (%str $Serie)) (%cat \" sur 4 — \" $Titres[k])))")}
  {poser("CarteSous", "$Lieux[k]")}
  {poser("CarteTexte", "$Scenes[k]")}
  {poser("CarteAide", '"Entrée : commencer le défi"')}
  (`Actor.K2_SetActorLocationAndRotation` $PlanA (`KismetMathLibrary.FindLookAtRotation` $PlanA $PlanC) false true :`self` $CamDefi)
  (`PlayerController.SetViewTargetWithBlend` :`self` (`GameplayStatics.GetPlayerController` 0) :`NewViewTarget` $CamDefi :`BlendTime` 0.0)
  {son("Cor", 0.35, 0.6)}''', '(n :type Integer)')

ev('MajIntro', f'''{mettre("TIntro", "(+ $TIntro dt)")}
  (bind a (%clamp (/ $TIntro 6.5) 0.0 1.0))
  (bind k (* a (* a (- 3.0 (* 2.0 a)))))
  (bind oeil (+ $PlanA (* (- $PlanB $PlanA) k)))
  (bind vise (+ $PlanC (* (- $PlanD $PlanC) k)))
  (`Actor.K2_SetActorLocationAndRotation` oeil (`KismetMathLibrary.FindLookAtRotation` oeil vise) false true :`self` $CamDefi)
  (if (>= $TIntro 6.5)
    (`self.Commencer`))''', '(dt :type Float)')

ev('Guet', f'''(bind pc (`GameplayStatics.GetPlayerController` 0))
  (bind rot (`Controller.GetControlRotation` :`self` pc))
  (bind lacet (.yaw rot))
  (bind oeil (+ (%pos $Joueur) (%vec (* (%cos lacet) 135.0) (* (%sin lacet) 135.0) 105.0)))
  (`Actor.K2_SetActorLocationAndRotation` oeil (%rot :`Pitch` (%clamp (+ (* (%norm (.pitch rot)) 0.4) 4.6) -21.8 30.0) :`Yaw` lacet) false true :`self` $CamDefi)''')

ev('Commencer', f'''(if (== $Phase 1)
    {mettre("Phase", "2")}
    {mettre("T", "0.0")}
    {poser("Presentation", "false")}
    {poser("CarteNom", '""')}
    {poser("CarteSous", '""')}
    {poser("CarteTexte", '""')}
    {poser("CarteAide", '""')}
    (if (== $Defi 11)
      (`self.Guet`)
      (`PlayerController.SetViewTargetWithBlend` :`self` (`GameplayStatics.GetPlayerController` 0) :`NewViewTarget` $CamDefi :`BlendTime` 0.5)
      (else
        (`PlayerController.SetViewTargetWithBlend` :`self` (`GameplayStatics.GetPlayerController` 0) :`NewViewTarget` $Joueur :`BlendTime` 0.5)))
    (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})
    (bind k (- $Defi 1))
    {dire("$Consignes[k]", 8.0)})''')

ev('Reussir', f'''(if (== $Phase 2)
    (`self.Rendre`)
    (if (== $Defi 11)
      (`PlayerController.SetViewTargetWithBlend` :`self` (`GameplayStatics.GetPlayerController` 0) :`NewViewTarget` $Joueur :`BlendTime` 0.8))
    {mettre("PriseFig", "-1")}
    {mettre("Phase", "3")}
    {mettre("Gagne", "true")}
    {mettre("ResTitre", '"Défi accompli"')}
    {mettre("ResTexte", "texte")}
    (if (and (> $Serie 0) (< $Serie 4))
      {mettre("SerieSang", lire("Sang"))}
      {mettre("TSuite", "5.0")}
      {mettre("ResTitre", '(%cat "Nuit " (%cat (%str $Serie) " sur 4 accomplie"))')}
      {mettre("ResTexte", '"Pas de repos : la suite arrive…"')}
      (else
        (if (<= $Defi 16)
          (%set $Faits (- $Defi 1) true))
        (if (== $Serie 4)
          (%set $Faits 15 true))))
    {poser("TMsg", "0.0")}
    {son("Cor", 0.6, 1.3)})''', '(texte :type String)')

ev('Echouer', f'''(if (== $Phase 2)
    (`self.Rendre`)
    {mettre("QOuvert", "false")}
    {mettre("Frein", "1.0")}
    (if (== $Defi 11)
      (`PlayerController.SetViewTargetWithBlend` :`self` (`GameplayStatics.GetPlayerController` 0) :`NewViewTarget` $Joueur :`BlendTime` 0.8))
    {mettre("PriseFig", "-1")}
    {mettre("Phase", "3")}
    {mettre("Gagne", "false")}
    {mettre("ResTitre", '"Défi échoué"')}
    {mettre("ResTexte", "texte")}
    {poser("TMsg", "0.0")}
    {poser("Voile", "1.5")}
    (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
    (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
    {son("Morsure", 0.8, 0.5)})''', '(texte :type String)')

ev('Quitter', f'''(if (> $Defi 0)
    (`self.Rendre`)
    (`self.Vider`)
    {mettre("Defi", "0")}
    {mettre("Serie", "0")}
    {mettre("Phase", "0")}
    (`self.Ranger`)
    {mettre("PauseOuverte", "false")}
    (`self.Decor` false)
    (`{JEU}.CacherRats` :`self` $Maitre)
    {poser("EnDefi", "false")}
    {poser("Presentation", "false")}
    {poser("CarteNom", '""')}
    {poser("CarteSous", '""')}
    {poser("CarteTexte", '""')}
    {poser("CarteAide", '""')}
    {poser("Voile", "0.0")}
    {poser("TMsg", "0.0")}
    {poser("Sang", "$AvantSang")}
    (set `{CIEL}.Heure` $Ciel $AvantHeure)
    (set `CharacterMovementComponent.MaxWalkSpeed` {MOUV} $AvantVitesse)
    (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})
    (`SceneComponent.SetVisibility` true false :`self` {MESH})
    (`Actor.K2_SetActorLocationAndRotation` $AvantPos $AvantRot false true :`self` $Joueur)
    (`PlayerController.SetViewTargetWithBlend` :`self` (`GameplayStatics.GetPlayerController` 0) :`NewViewTarget` $Joueur :`BlendTime` 0.0))''')

# ================================================================ les touches
ev('ToucheE', f'''{mettre("EBas", "true")}
  (if (and (== $Phase 2) (and (< $PriseFig 0) (and (not $PauseOuverte) (and (not $QOuvert) (not {lire("Chauve")})))))
    {mettre("Fait", "false")}
    (`self.Agir`)
    (if (not $Fait)
      (`self.Agripper`)))''')
ev('ToucheL', f'''(if (== $Defi 0)
    (if $LivreOuvert
      (`self.FermerLivre`)
      (elif (and (not {lire("Presentation")}) (and (not {lire("Chauve")}) (not (`{CIEL}.Dort` $Ciel))))
        (`self.OuvrirLivre`)))
    (elif (== $Phase 2)
      {mettre("PauseOuverte", "(not $PauseOuverte)")}
      (if $PauseOuverte
        (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
        (`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
        (else
          (`CharacterMovementComponent.SetMovementMode` "MOVE_Walking" :`self` {MOUV})))))''')
ev('Choisir', f'''(if $LivreOuvert
    {mettre("Sel", "(mod (+ $Sel (+ d 16)) 16)")}
    {son("Bois", 0.4, 1.8)})''', '(d :type Integer)')
ev('Valider', f'''(if $LivreOuvert
    (if (< $Sel $Jouables)
      (`self.Choix` $NumLivre[$Sel])
      (else
        {dire("Ce défi arrive dans le prochain lot.", 2.5)}))
    (elif (== $Phase 1)
      (if (> $TIntro 0.4)
        (`self.Commencer`))))''')
# menus de fin et de pause : 1, 2, 3
ev('Menu', f'''(if $QOuvert
    (`self.Repondre` n)
    (elif (and (== $Phase 3) (and (> $Defi 0) (<= $TSuite 0.0)))
    (if (== n 1)
      (`self.Quitter`)
      (`self.OuvrirLivre`)
      (elif (== n 2)
        (`self.Rejouer`)
        (else
          (`self.Quitter`))))
    (elif $PauseOuverte
      (if (== n 1)
        (`self.ToucheL`)
        (elif (== n 2)
          (`self.Rejouer`)
          (else
            (`self.Quitter`)))))))''', '(n :type Integer)')
ev('Choix', f'''(if (== n 16)
    {mettre("Serie", "1")}
    {mettre("SerieSang", "100.0")}
    (`self.Lancer` 9)
    (else
      {mettre("Serie", "0")}
      (`self.Lancer` n)))''', '(n :type Integer)')
ev('Rejouer', f'''{mettre("TSuite", "0.0")}
  (if (> $Serie 0)
    (`self.Choix` 16)
    (else
      (`self.Choix` $Defi)))''')
ev('Suite', f'''{mettre("Serie", "(+ $Serie 1)")}
  (`self.Lancer` (select `bool` (== $Serie 2) :`false` (select `bool` (== $Serie 3) :`false` 17 :`true` 8) :`true` 10))''')

# ================================================================ les épreuves
installer, maj, agir, refuser, apresmort, apresgorgee = {}, {}, {}, {}, {}, {}

def placer(i, x, y, z, c, vue=0.0, demi=34.0):
    return f'{mettre("ArgP", P(x, y, z))}\n(`self.Placer` {i} {cap(c)} {vue} {demi})'
def ronde(i, y, points, v=1.5, halte=1.4):
    ajouts = '\n'.join(f'(%add $Route {P(x, y, z)})' for x, z in points)
    return f'{mettre("DebutRoute", "(%len $Route)")}\n{ajouts}\n(`self.Suivre` {i} $DebutRoute {v * 100:.1f} {halte})'
def depart(x, y, z, angle, sang):
    return f'{mettre("Depart", P(x, y, z))}\n{mettre("DepartCap", cap(angle))}\n{mettre("DepartSang", float(sang))}'
def plan(a, b, c, d=None):
    d = d or c
    return '\n'.join(mettre(n, P(*v)) for n, v in (('PlanA', a), ('PlanB', b), ('PlanC', c), ('PlanD', d)))
def garde(i, x, y, z, points=None, c=0.0, vue=8.0, demi=0.55, v=1.5, halte=1.4):
    s = placer(i, x, y, z, c, vue * 100, round(math.degrees(demi), 1))
    if points:
        s += '\n' + ronde(i, y, points, v, halte)
    return s
def ombre(x, z, r):
    return f'(`self.Ombre` {x * 100:.1f} {z * 100:.1f} {r * 100:.1f})'
def repere(x, y, z, r=1.0):
    return f'{mettre("ArgP", P(x, y, z))}\n(`self.Repere` {r})'
def objectif(t):
    return mettre('HObj', t if t.startswith(('(', '$')) else f'"{t}"')
def jauge(k, nom, val):
    return f'{mettre(f"HJ{k}", nom if nom.startswith("(") else chr(34) + nom + chr(34))}\n{mettre(f"HV{k}", val)}'
# garder un lot de figurants : la plus forte méfiance dans $Mefiance, $Repere vrai si l'un d'eux est sûr
def surveiller(liste, dt='dt'):
    return (f'{mettre("Mefiance", "0.0")}\n{mettre("Pris", "false")}\n' + '\n'.join(
        f'(if (not $FM[{i}])\n  (`self.Garder` {i} {dt})\n  {mettre("Mefiance", f"(%max $Mefiance $FSoup[{i}])")}\n  (if $Alerte\n    {mettre("Pris", "true")}))' for i in liste))
def plusieurs(i, liste):
    return '(or ' + ' '.join(f'(== {i} {k})' for k in liste) + ')' if len(liste) > 1 else f'(== {i} {liste[0]})'

# ------------------------------------------------------------------ 2. Sangs nobles uniquement
NOBLES, AUTRES = [2, 0, 1], [15, 16, 3, 4, 17]
VASES = [(-10.4, -6.8), (10.4, -6.8), (-10.3, -2.4), (10.3, -2.4)]
installer[2] = '\n'.join([
    depart(0, ETAGE, -6.8, 0, 70), plan((-9, 9.4, -7), (9, 8.6, -7), (0, 1, 2)),
    placer(2, -4, 0, -6, 0), ronde(2, 0, [(-4.5, -5.9), (4.5, -5.9)], 1.2, 6),
    placer(0, 3.6, 0, 3, 0), ronde(0, 0, [(3.6, 3.4), (3.6, -3.6)], 1.2, 6),
    placer(1, -3.8, 0, 2, 0), ronde(1, 0, [(-3.8, -3.6), (-3.8, 3.4)], 1.2, 6),
    '(%set $FMarque 2 1)', '(%set $FMarque 0 1)', '(%set $FMarque 1 1)',
    garde(15, 5.7, 0, -7, [(5.7, -6.8), (5.7, 3)], vue=6, demi=0.5, v=1.3),
    garde(16, -5.7, 0, 3, [(-5.7, 3), (-5.7, -6.8)], vue=6, demi=0.5, v=1.3),
    garde(3, -2.6, 0, 6.3, [(-2.6, 6.3), (2.6, 6.3)], vue=4, demi=0.5, v=1.3),
    garde(4, 2.4, 0, -7.6, c=PI, vue=3.5, demi=0.45),
    garde(17, 0, 0, 8.1, c=PI, vue=5, demi=0.4),
] + [f'{instance("IVase", P(x, 0.0, z), 0.0, (0.45, 0.45, 0.85))}\n{ombre(x * 0.98, z, 1.7)}' for x, z in VASES] + [
    mettre('Morsure', '1'), mettre('Compte', '0'), mettre('VaseT', '0.0'), objectif('Nobles : 0/3. Les recoins sous les galeries vous cachent.'),
])
maj[2] = '\n'.join([
    mettre('VaseT', '(- $VaseT dt)'),
    f'(for n (range 3)\n  (bind i (select `bool` (== n 0) :`false` (select `bool` (== n 1) :`false` 1 :`true` 0) :`true` 2))\n  (if (not $FM[i])\n    (if (> $FColere[i] 0.0)\n      (%set $FColere i (- $FColere[i] dt))\n      (set `self.ArgP` $VaseBut)\n      (`self.Aller` i 150.0 dt)\n      (if (< $Reste 40.0)\n        (`self.Animer` i 0 1.0))\n      (else\n        (`self.Patrouiller` i dt)))))',
    surveiller(AUTRES),
    '(`self.Cendres` 3.5)',
    jauge(2, 'Alerte', '$Mefiance'),
    '(if $Pris\n  (`self.Echouer` "« Le Comte ! À moi ! » Vous êtes découvert."))',
    f'(if $ButActif\n  (set `self.ArgP` $But)\n  (`self.Sur` 130.0)\n  (if $Vu\n    (`self.Reussir` "Les verrières ont rougi un instant. Trois lignées éteintes, et pas une goutte de roture.")))',
])
refuser[2] = (f'(if (not {plusieurs("i", NOBLES)})\n  {mettre("Fait", "true")}\n'
              '  (`self.Echouer` "Sang vulgaire ! Vous avez cédé à une proie facile."))')
apresmort[2] = '\n'.join([
    mettre('Compte', '(+ $Compte 1)'),
    objectif('(%cat "Nobles : " (%cat (%str $Compte) "/3."))'),
    f'(if (>= $Compte 3)\n  {objectif("Le sang des trois lignées vous traverse. Remontez au balcon : le clocher vous attend.")}\n  {repere(0, ETAGE, -7.2)}\n  {son("Cor", 0.8, 0.7)})',
])
# E près d'un vase (et pas d'un noble) : le bruit attire le plus proche
agir[2] = '\n'.join([
    mettre('Choisi', '-1'),
    '(bind j (%pos $Joueur))',
    f'(for n (range 3)\n  (bind i (select `bool` (== n 0) :`false` (select `bool` (== n 1) :`false` 1 :`true` 0) :`true` 2))\n  (if (and (not $FM[i]) (< (%d2 (%pos $Figs[i]) j) 200.0))\n    {mettre("Choisi", "i")}))',
    '(if (and (< $Choisi 0) (and (<= $VaseT 0.0) (< (- (.z j) 95.0) 100.0)))',
    '\n'.join(f'''(if (< (%d2 j {P(x, 0, z)}) 200.0)
      {mettre("Fait", "true")}
      {mettre("VaseT", "14.0")}
      {mettre("VaseBut", P(x * 0.97, 0, z))}
      {son("Bois", 1.0, 2.0)}
      {mettre("D", "999999.0")}
      (for n (range 3)
        (bind i (select `bool` (== n 0) :`false` (select `bool` (== n 1) :`false` 1 :`true` 0) :`true` 2))
        (if (and (not $FM[i]) (< (%d2 (%pos $Figs[i]) $VaseBut) $D))
          {mettre("D", "(%d2 (%pos $Figs[i]) $VaseBut)")}
          {mettre("Choisi", "i")}))
      (if (>= $Choisi 0)
        (%set $FColere $Choisi 14.0)
        {dire("Le bruit intrigue l’un d’eux. Effacez-vous…", 2.5)}))''' for x, z in VASES) + ')',
])

# ------------------------------------------------------------------ 8. Vampire « pur jus »
COLONNES = [(-8.6, 15.4), (8.6, 15.4)]
def colonne(x, z):
    return instance('IColonne', P(x, ETAGE + 1.6, z), 0.0, (1.1, 1.1, 3.2))
installer[8] = '\n'.join([
    depart(0, ETAGE, 11.4, 0, 100), plan((-13, 9, 12), (10, 8, 13), (0, 6.6, 16.5)),
    placer(27, 0, ETAGE, 17.2, PI, 0.0),
    '(%set $FMord 27 false)',
    colonne(*COLONNES[0]), colonne(*COLONNES[1]),
    boite('IBois', 0.18, 2.3, 0.18, -3.4, ETAGE + 1.15, 18.2), boite('IBois', 1.0, 0.12, 0.12, -3.4, ETAGE + 1.75, 18.2),
    mettre('ColA', 'true'), mettre('ColB', 'true'), mettre('Interdit', '1'), mettre('BMode', '0'), mettre('BT', '2.0'), mettre('Final', 'false'),
    '(%set $FT 27 0.8)',
    objectif('Brisez la garde de Maître Corvin.'),
])
# la charge contre une colonne : elle s'écroule et le sonne
def choc(k, var, x, z):
    return (f'(if (and ${var} (< (%d2 (%pos $Figs[27]) {P(x, 0, z)}) 140.0))\n  {mettre(var, "false")}\n'
            f'  {maj_instance("IColonne", k, P(x, ETAGE + 0.25, z), "(%rot :`Yaw` 20.0 :`Roll` 8.0)", "(1.2 1.2 0.5)")}\n'
            f'  (%set $FPv 27 (- $FPv[27] 18.0))\n  (%set $FEtou 27 4.2)\n  {mettre("BMode", "0")}\n  {mettre("BT", "6.0")}\n'
            f'  {son("Bois", 1.4, 0.4)}\n  {dire("La colonne s’écroule sur lui : il est sonné !", 2.5)})')
maj[8] = '\n'.join([
    mettre('BT', '(- $BT dt)'),
    '(bind b $Figs[27])',
    '(bind p (%pos b))',
    '(bind j (%pos $Joueur))',
    '(bind d (%d2 p j))',
    '(bind rage (< $FPv[27] 50.0))',
    '(bind vers (%atan2 (- (.y j) (.y p)) (- (.x j) (.x p))))',
    f'''(if (> $FEtou[27] 0.0)
  (%set $FEtou 27 (- $FEtou[27] dt))
  (%set $FElan 27 0.0)
  (`self.Animer` 27 0 0.4)
  (elif (== $BMode 2)
    (bind dirv (%vec (%cos $FCap[27]) (%sin $FCap[27]) 0.0))
    (bind q (+ p (* dirv (* 950.0 dt))))
    (bind (heurt mur) {rayon("(+ p (%vec 0.0 0.0 60.0))", "(+ (+ q (%vec 0.0 0.0 60.0)) (* dirv 40.0))", "b")})
    (`self.Animer` 27 2 1.6)
    {choc(0, "ColA", *COLONNES[0])}
    {choc(1, "ColB", *COLONNES[1])}
    (if (== $BMode 2)
      (if (or mur (<= $BT 0.0))
        {mettre("BMode", "0")}
        {mettre("BT", "2.0")}
        (else
          (%goto b q)
          (if (and (< (%d2 (%pos b) j) 110.0) (and (<= $TEsquive 0.0) (not $Touche)))
            {mettre("Touche", "true")}
            (`self.Blesser` 20.0 "Sa charge vous renverse !")))))
    (elif (== $BMode 1)
      (`self.Cap` 27 vers)
      (`self.Animer` 27 0 1.4)
      (if (<= $BT 0.0)
        (if $Charge
          {mettre("BMode", "2")}
          {mettre("BT", "1.3")}
          {mettre("Touche", "false")}
          (else
            {mettre("ArgP", "(+ p (%vec 0.0 0.0 150.0))")}
            {mettre("ArgQ", "j")}
            (`self.Trait` 14.0 -1)
            (if rage
              (bind cote (%vec (* (%cos (+ vers 90.0)) 90.0) (* (%sin (+ vers 90.0)) 90.0) 0.0))
              {mettre("ArgQ", "(+ j cote)")}
              (`self.Trait` 14.0 -1)
              {mettre("ArgQ", "(- j cote)")}
              (`self.Trait` 14.0 -1))
            {mettre("BMode", "0")}
            {mettre("BT", "1.7")})))
      (else
        (`self.Cap` 27 (+ $FCap[27] (* (%norm (- vers $FCap[27])) (%min 1.0 (* dt (select `bool` (> $FElan[27] 0.0) :`false` 6.0 :`true` 1.5))))))
        (if (and (<= $FElan[27] 0.0) (> d 200.0))
          {mettre("ArgP", "(%vec (.x j) (.y j) (.z p))")}
          (`self.Aller` 27 (select `bool` rage :`false` 260.0 :`true` 360.0) dt)
          (elif (<= $FElan[27] 0.0)
            (`self.Animer` 27 0 1.0)))
        (`self.Frapper` 27 dt 270.0 (select `bool` rage :`false` 16.0 :`true` 20.0) (select `bool` rage :`false` 0.8 :`true` 0.6) (select `bool` rage :`false` 1.5 :`true` 1.0) "La hallebarde vous entaille.")
        (if (== $Coup 2)
          {dire("Sa garde est ouverte. Déchaînez-vous !", 1.6)})
        (if (and (<= $BT 0.0) (and (<= $FElan[27] 0.0) (> d 360.0)))
          {mettre("BMode", "1")}
          {mettre("BT", "0.85")}
          {mettre("Charge", "(< (%hasard 0.0 1.0) 0.62)")}
          {dire('(select `bool` $Charge :`false` "Il arme son arbalète !" :`true` "Il va charger !")', 1.1)})))))''',
    mettre('GrifT', '(- $GrifT dt)'),
    f'(if (and (<= $FPv[27] 4.0) (not $Final))\n  {mettre("Final", "true")}\n  (%set $FPv 27 4.0)\n  (%set $FEtou 27 60.0)\n  (%set $FMarque 27 2)\n  {objectif("Sa garde est brisée. Approchez : brisez l’arme et l’homme (E).")})',
    jauge(2, 'Maître Corvin', '(/ (%max 0.0 $FPv[27]) 100.0)'),
])
agir[8] = '\n'.join([
    mettre('Fait', 'true'),
    f'''(if (<= $GrifT 0.0)
  {mettre("GrifT", "0.42")}
  {son("Siffle", 0.8, 1.4)}
  (bind d (%d2 (%pos $Figs[27]) (%pos $Joueur)))
  (if (and $Final (< d 260.0))
    (`self.Tuer` 27)
    (`self.Reussir` "Vous brisez la hallebarde sur votre genou, puis l’homme. Pas une once de magie : rien que des griffes.")
    (elif (and (> $FElan[27] 0.0) (and (< $FElan[27] 0.34) (< d 300.0)))
      {mettre("TPare", "0.4")}
      {dire("Parade !", 1.0)}
      (elif (< d 240.0)
        (bind fort (> $FEtou[27] 0.0))
        (%set $FPv 27 (- $FPv[27] (select `bool` fort :`false` 2.0 :`true` 4.0)))
        {son("Morsure", 0.5, 1.5)}
        (if fort
          (`self.Boire` 1.5))))))''',
])

# ------------------------------------------------------------------ 11. Domination en chaîne
GARNISON = [14, 15, 16, 17, 18, 19, 20, 21]
installer[11] = '\n'.join([
    depart(-10.2, 0, -10.6, PI - 0.35, 100), plan((9, 4, -11), (2, 3.4, -11), (0, 1.2, -18), (-6, 1.2, -20)),
    garde(14, 3, 0, -15.4, [(3.4, -15.6), (-3.4, -15.6)], vue=9, v=1.3), '(%set $FPv 14 150.0)',
    garde(15, -8, 0, -17, [(-8, -17), (-8, -23.4)], vue=9, v=1.3),
    garde(16, 8, 0, -17, [(8, -23.4), (8, -17)], vue=9, v=1.3),
    garde(17, -3.6, 0, -20.6, c=1.2, vue=9),
    garde(18, 3.6, 0, -20.6, c=-1.2, vue=9),
    garde(19, 0, 0, -12.6, [(3, -12.4), (-4, -12.4)], vue=9, v=1.3),
    placer(20, -8.6, 2.6, -25.2, 0), placer(21, 8.6, 2.6, -25.2, 0),
] + [f'(%set $FMord {i} false)' for i in GARNISON] + ['(%set $FRole 20 1)', '(%set $FRole 21 1)'] + [
    s for x in (-8.6, 8.6) for s in [boite('IBois', 4.4, 0.14, 2, x, 2.53, -25.3), boite('IBois', 4.4, 0.1, 0.08, x, 3.4, -24.35)]
    + [boite('IBois', 0.12, 2.5, 0.12, x + u, 1.25, -24.4) for u in (-2, 0, 2)]
] + [
    boite('IRideau', 0.1, 4, 0.34, x + (i % 2) * 0.1, 2, -11.9 + i * 0.32) for x in (-9.1, 9.1) for i in range(6)
] + [ombre(-10.3, -10.6, 1.7), ombre(10.3, -10.6, 1.7), mettre('Interdit', '0'),
     objectif('Garnison : 8 hommes. Choisissez votre première marionnette (H).')])
ev('Dominer', f'''(%set $FHyp i 11.0)
  (%set $FMarque i 3)
  (%set $FSoup i 0.0)
  {son("Lame", 0.7, 0.8)}
  {mettre("Vivants", "0")}
  (for k (range {N})
    (if (and $FA[k] (not $FM[k]))
      {mettre("Vivants", "(+ $Vivants 1)")}))
  (if (== $Vivants 1)
    {dire("Seul, épuisé, il retourne sa lame contre lui.", 3.0)}
    (%set $FColere i 1.6)
    (else
      {dire("Ses yeux deviennent violets.", 2.0)}))''', '(i :type Integer)')
# un coup reçu en mêlée : la riposte, et parfois la panique gagne les voisins
ev('Blessure', f'''(%set $FPv c (- $FPv[c] n))
  (if (and (< $FCible[c] 0) (>= par 0))
    (%set $FCible c par))
  (if (>= par 0)
    (for g (range {N})
      (if (and (and $FA[g] (not $FM[g])) (and (< $FCible[g] 0) (and (!= g par) (!= g c))))
        (if (and (< (%d2 (%pos $Figs[g]) (%pos $Figs[(`KismetMathLibrary.Max` 0 par)])) 500.0) (< (%hasard 0.0 1.0) 0.2))
          (%set $FCible g par)))))
  (if (<= $FPv[c] 0.0)
    (`self.Tuer` c))''', '(c :type Integer) (n :type Float) (par :type Integer)')
# l'homme vivant le plus proche -> $Proche
ev('PlusProche', f'''{mettre("Proche", "-1")}
  {mettre("DP", "999999.0")}
  (bind p (%pos $Figs[i]))
  (for g (range {N})
    (if (and (and $FA[g] (not $FM[g])) (and (!= g i) (or (not solseul) (< (.z (%pos $Figs[g])) 100.0))))
      (bind d (%d2 p (%pos $Figs[g])))
      (if (< d $DP)
        {mettre("DP", "d")}
        {mettre("Proche", "g")})))''', '(i :type Integer) (solseul :type Boolean)')

maj[11] = '\n'.join([
    mettre('Vivants', '0'), mettre('Mefiance', '0.0'), mettre('Pris', 'false'), mettre('Hypnotises', '0'),
    f'''(for i (range {N})
  (if (and $FA[i] (not $FM[i]))
    {mettre("Vivants", "(+ $Vivants 1)")}
    (if (> $FColere[i] 0.0)
      (%set $FColere i (- $FColere[i] dt))
      (if (<= $FColere[i] 0.0)
        (`self.Tuer` i))
      (else
        (%set $FHyp i (- $FHyp[i] dt))
        (if (> $FHyp[i] 0.0)
          {mettre("Hypnotises", "(+ $Hypnotises 1)")}
          (else
            (if (== $FMarque[i] 3)
              (%set $FMarque i 0))))
        (bind avant $FCible[i])
        (if (>= avant 0)
          (if (or $FM[avant] (== avant i))
            (%set $FCible i -1)))
        (if (and (> $FHyp[i] 0.0) (< $FCible[i] 0))
          (`self.PlusProche` i false)
          (%set $FCible i $Proche))
        (bind c $FCible[i])
        (bind k (`KismetMathLibrary.Max` 0 c))
        (if (and (>= c 0) (or (> $FHyp[i] 0.0) (or (> $FHyp[k] 0.0) (== $FCible[k] i))))
          (bind p (%pos $Figs[i]))
          (bind q (%pos $Figs[k]))
          (bind d (%d2 p q))
          (`self.Cap` i (+ $FCap[i] (* (%norm (- (%atan2 (- (.y q) (.y p)) (- (.x q) (.x p))) $FCap[i])) (%min 1.0 (* dt 8.0)))))
          (%set $FT i (- $FT[i] dt))
          (if (== $FRole[i] 1)
            (`self.Animer` i 0 1.0)
            (if (<= $FT[i] 0.0)
              (%set $FT i 1.5)
              {mettre("ArgP", "(+ p (%vec 0.0 0.0 140.0))")}
              {mettre("ArgQ", "(+ q (%vec 0.0 0.0 110.0))")}
              (`self.Trait` 30.0 k))
            (elif (> (.z q) 100.0)
              (`self.PlusProche` i true)
              (if (>= $Proche 0)
                (%set $FCible i $Proche)
                (else
                  (if (<= $FT[i] 0.0)
                    (%set $FT i 1.4)
                    (%set $FAnim i -1)
                    (`self.Animer` i 3 1.6)
                    (`self.Blessure` k 34.0 i))))
              (elif (> d 130.0)
                {mettre("ArgP", "q")}
                (`self.Aller` i 220.0 dt)
                (elif (<= $FT[i] 0.0)
                  (%set $FT i 1.0)
                  (%set $FAnim i -1)
                  (`self.Animer` i 3 1.6)
                  {son("Lame", 0.6, 1.0)}
                  (`self.Blessure` k (select `bool` (> $FHyp[i] 0.0) :`false` 16.0 :`true` 30.0) i)))))
          (else
            (%set $FCible i -1)
            (if (!= $FRole[i] 1)
              (`self.Garder` i dt)
              {mettre("Mefiance", "(%max $Mefiance $FSoup[i])")}
              (if $Alerte
                {mettre("Pris", "true")}))))))))''',
    objectif('(%cat "Garnison : " (%cat (%str $Vivants) (select `bool` (== $Vivants 1) :`false` ". Changez de marionnette quand elle tombe." :`true` ". Le dernier est à vous (H).")))'),
    jauge(2, 'Alerte', '$Mefiance'),
    '(if $Pris\n  (`self.Echouer` "« Là, derrière le rideau ! » On vous a vu."))',
    f'(if (and (== $Vivants 1) (< {lire("Sang")} 10.0))\n  {poser("Sang", "10.0")})',
    f'(if (and (> $Vivants 1) (and (< {lire("Sang")} 9.0) (== $Hypnotises 0)))\n  (`self.Echouer` "Plus assez de sang pour dominer : la garnison se ressaisit."))',
    '(if (== $Vivants 0)\n  (`self.Reussir` "Le dernier s’écroule. Vous écartez le rideau et traversez la salle sans une égratignure, sans avoir levé la main."))',
])
agir[11] = f'{mettre("Fait", "true")}\n{dire("Vos mains doivent rester propres.", 1.5)}'

# ------------------------------------------------------------------ 15. Le Pieu au cœur
RONDE_PIEU = [15, 16, 17, 18, 19, 21]
installer[15] = '\n'.join([
    depart(27.4, 0, 4, PI, 100), plan((24, 3, -2), (18, 2.4, 0), (27, 1.2, 4), (27, 1.4, 4)),
    garde(15, 15.4, 0, -4, [(15.4, -5), (15.4, 5)], vue=7.5, v=1.35),
    garde(16, 5.4, 0, -6, [(5.4, -6.6), (5.4, 5.6)], vue=7.5, v=1.35),
    garde(17, -5.4, 0, 5, [(-5.4, 5.6), (-5.4, -6.6)], vue=7.5, v=1.35),
    garde(18, 0, ETAGE, -6.8, [(7.6, -6.8), (-7.6, -6.8)], vue=7.5, v=1.35),
    garde(19, -14.4, ETAGE, -2.8, [(-14, -2.8), (-18.6, -7.2)], vue=7.5, v=1.35),
    garde(21, -4, 0, 7.4, [(-3.4, 7), (3.4, 7)], vue=7.5, v=1.35),
] + [ombre(x, z, r) for x, z, r in [(10.3, -7, 1.5), (-10.3, -7, 1.5), (10.3, -3, 1.4), (-10.3, -3, 1.4), (6.4, 6.6, 1.1), (-6.4, 6.6, 1.1)]] + [
    boite('IBois', 1.1, 0.7, 2.3, -24.3, ETAGE + 0.35, -2.2), boite('IVelours', 0.9, 0.06, 2.1, -24.3, ETAGE + 0.72, -2.2),
    repere(-22.8, ETAGE, -2.2), mettre('Gain', '0.0'), mettre('TCoeur', '0.0'), mettre('PasB', 'true'),
    objectif('Atteignez la Chambre du Comte, à l’étage, à l’ouest.'),
])
maj[15] = '\n'.join([
    mettre('TCoeur', '(- $TCoeur dt)'),
    f'(if (<= $TCoeur 0.0)\n  {mettre("TCoeur", "(%hasard 0.5 1.3)")}\n  {son("Coeur", 0.9, 1.0)})',
    surveiller(RONDE_PIEU),
    '\n'.join(f'(if (and (not $FM[{i}]) (< (%d2 (%pos $Figs[{i}]) (%pos $Joueur)) 80.0))\n  (if (< (%abs (- (- (.z (%pos $Joueur)) 95.0) (.z (%pos $Figs[{i}])))) 100.0)\n    (`self.Echouer` "Une épaule, dans le noir. Le choc enfonce le pieu.")))' for i in RONDE_PIEU),
    '(if $Pris\n  (`self.Echouer` "Vu. Un carreau, un seul, et le pieu fait le reste."))',
    '(`self.Cendres` 5.0)',
    jauge(1, 'Un seul point de vie', '0.02'), jauge(2, 'Alerte', '$Mefiance'),
    '(set `self.ArgP` $But)\n(`self.Sur` 130.0)\n(if $Vu\n  (`self.Reussir` "Vous arrachez le pieu dans un cri. La force revient, les loups hurlent dehors : votre chambre vous a rendu la nuit."))',
])

ICI = os.path.dirname(os.path.abspath(__file__))
for module in ('defis_outils.py', 'defis_lot2.py', 'defis_lot3.py'):
    exec(compile(open(os.path.join(ICI, module), encoding='utf-8').read(), module, 'exec'))

# ---------------------------------------------------------------- aiguillage
JOUABLES = sorted(installer)  # les défis déjà construits
def aiguiller(table, var):
    blocs = sorted(table)
    if not blocs:
        return ''
    s = ''
    for k in blocs:
        s += f'(if (== {var} {k})\n{table[k]})\n'
    return s
for k in JOUABLES:
    ev(f'Installer{k}', installer[k])
    ev(f'Maj{k}', maj[k], '(dt :type Float)')
    if k in agir:
        ev(f'Agir{k}', agir[k])
ev('Installer', aiguiller({k: f'(`self.Installer{k}`)' for k in JOUABLES}, 'n'), '(n :type Integer)')
ev('MajDefi', aiguiller({k: f'(`self.Maj{k}` dt)' for k in JOUABLES}, '$Defi'), '(dt :type Float)')
ev('Agir', aiguiller({k: f'(`self.Agir{k}`)' for k in agir}, '$Defi'))
ev('Refuser', aiguiller(refuser, '$Defi') or mettre('Fait', 'false'), '(i :type Integer)')
ev('HypnoseDefi', aiguiller(hypnose, '$Defi'))
ev('ApresMort', f'''(if (and (!= $Defi 2) (!= $Defi 12))
    (`self.Boire` $Gain))
  (if (== $PriseMode 0)
    {dire("Le sang réchauffe vos veines.", 1.5)})
''' + aiguiller(apresmort, '$Defi'), '(i :type Integer)')
ev('ApresGorgee', dire("Quelques gorgées. Il ne se souviendra de rien.", 2.0) + '\n' + aiguiller(apresgorgee, '$Defi'), '(i :type Integer)')

# ================================================================ à chaque image
ev('Vivre', f'''(if (== $Phase 1)
    (`self.MajIntro` dt)
    (elif (and (== $Phase 2) (not $PauseOuverte))
      {mettre("T", "(+ $T dt)")}
      {mettre("HJ1", '""')}
      {mettre("HJ2", '""')}
      (`self.MajPouvoirs` dt)
      (for i (range {N})
        (if (and $FA[i] (not $FM[i]))
          (if (> $FSom[i] 0.0)
            (%set $FSom i (- $FSom[i] dt)))
          (if (and (> $FEtou[i] 0.0) (!= i 27))
            (%set $FEtou i (- $FEtou[i] dt)))))
      (if (> $TBrume 0.0)
        {mettre("HJ1", '"Brume : insaisissable"')}
        {mettre("HV1", "(/ $TBrume 3.6)")}
        (elif $Cache
          {mettre("HJ1", '"Dissimulé dans l’ombre"')}
          {mettre("HV1", "1.0")}))
      (`self.MajPrise` dt)
      (if (and (> $Soif 0.0) (< $PriseFig 0))
        {poser("Sang", f"(- {lire('Sang')} (* $Soif dt))")})
      (`self.MajDefi` dt)
      (if (and (== $Phase 2) (== $Defi 11))
        (`self.Guet`))
      (`self.MajTraits` dt)
      (if (and (> $Limite 0.0) (>= $T $Limite))
        (`self.Echouer` $Tard))
      (if (and (== $Phase 2) (<= {lire("Sang")} 0.0))
        (`self.Echouer` $MortTexte))
      (elif (and (== $Phase 3) (> $TSuite 0.0))
        {mettre("TSuite", "(- $TSuite dt)")}
        (if (<= $TSuite 0.0)
          (`self.Suite`)))))
  (for i (range {N})
    (`self.Habiller` i))
  (`self.MajAmbiance` dt)
  (if $ButActif
    (bind e (+ 1.0 (* (%sin (* $T 200.0)) 0.06)))
    (`InstancedStaticMeshComponent.UpdateInstanceTransform` 0 (`KismetMathLibrary.MakeTransform` (+ $But (%vec 0.0 0.0 12.0)) (%rot :`Roll` 90.0 :`Yaw` (* $T 40.0)) (%vec e 1.0 e)) true true true :`self` $IRepere))''', '(dt :type Float)')

# ================================================================ le départ
CARNET = [
    (1, 'Le Régime strict', 'Les bas-fonds de Kilbrae', 'Traversez le quartier sans tuer un seul humain.', 'La milice a bouclé le village. La faim vous ronge, les rats couinent sous les grilles. Une seule mort humaine, et tout est perdu.', 'Aucune mort humaine. Mordez les rats (E). Un garde tient la porte du sud : hypnotisez-le (H), ou buvez à peine (tenez E, relâchez à temps).'),
    (2, 'Sangs nobles uniquement', 'La Grande Salle, un soir de réception', 'Trois sangs brillent d’or : ignorez tous les autres.',
     'Du haut du balcon, votre vision sanguine s’éveille : trois cœurs seulement battent d’or écarlate.',
     'Mordez les 3 nobles par derrière en tenant E. E près d’un vase : le briser attire le plus proche.'),
    (3, 'Contre-la-montre sanguin', 'Le pont en ruine du loch', 'La soif double : courez de proie en proie.', 'La malédiction du pont : votre cœur s’emballe, votre vue se ferme. Seul le sang chaud repousse le voile rouge.', 'Courez (Maj) vers l’ouest et mordez tout ce qui fuit (E). Le dernier archer donne l’élan : sautez (C) par-dessus le vide.'),
    (4, 'Résistance à la frénésie', 'Le marché nocturne', 'Affamé, traversez la foule sans toucher personne.', 'Lanternes, épices, viande fraîche. Et tous ces cous nus. Votre jauge est au plus bas : ne mordez personne.', 'Gagnez la ruelle du sud-est sans courir. Tenez E pour résister à l’appel du sang. Ne bousculez personne.'),
    (5, 'Danse avec l’aube', 'Les toits de Glencairn', 'Courez d’ombre en ombre pendant que le soleil se lève.', 'L’horizon est encore bleu nuit. Dans quelques instants, le soleil percera entre les cheminées : l’ardoise deviendra mortelle.', 'Filez d’ombre en ombre vers l’ouest (Maj, bond : C). La lucarne est au bout des toits.'),
    (6, 'Zéro brûlure', 'Les cachots et la crypte', 'Flèches, huile et torches : pas une seule brûlure.', 'L’Inquisition tient vos sous-sols. Braseros, huile et poix : un seul faux pas et tout s’embrase.', 'D’est en ouest, sans une brûlure. Un battement de cape (E) souffle une torche proche. Au bout : l’écluse.'),
    (7, 'Sans invitation', 'Le château, portes bénies', 'Entrez sans passer par les portes, et volez l’acte.', 'Un prêtre a béni les portes en votre absence. Un nouveau maître dort dans vos draps. Reprenez l’acte de propriété, sans passer par l’entrée.', 'Une aura garde chaque porte. F : chauve-souris. Trois accès : cheminée du toit ouest, égout à l’est, terrasse au sud. Évitez le tapis de l’entrée.'),
    (8, 'Vampire « pur jus »', 'La terrasse du donjon, sous la pleine lune', 'Sans pouvoirs : griffes, parades et esquives.',
     'Le chasseur plante son totem : votre magie se brise. Il ne vous reste que vos griffes, et des colonnes fissurées.',
     'Griffez (E). Quand sa lame s’élève, bondissez (C) ou griffez au dernier instant. Attirez sa charge contre une colonne.'),
    (9, 'Invisible de bout en bout', 'Le camp des chasseurs', 'Videz le camp sans un cri.', 'Tentes, miradors, un feu de garde. Six hommes. Le cor d’alarme est à portée de main : il ne doit jamais sonner.', 'Entrez par la brèche, à l’ouest. Endormez (H), mordez par derrière (E), soufflez le feu central (E) pour plonger le camp dans le noir.'),
    (10, 'Le Duel au sol', 'Les ruelles de Kilbrae', 'Traquez le renégat dans les venelles.', 'Un brouillard empoisonné couvre les toits. Le renégat connaît chaque ruelle. Vous le traquerez à pied, dans la boue.', 'Courez (Maj) et griffez le renégat (E). Évitez ses fumigènes. Une herse vous barre la route ? Contournez, ou arrachez-la (E).'),
    (11, 'Domination en chaîne', 'La Salle des Gardes', 'Faites s’entretuer la garnison, sans porter un coup.',
     'Un capitaine, cinq soldats, deux archers. Vous êtes derrière le rideau. Un regard suffira.',
     'Restez derrière les rideaux. Dominez (H) un homme : il frappe son voisin. Ne vous montrez jamais.'),
    (12, 'Le Bal des Masques', 'La Salle du Trône', 'Écoutez, flattez, isolez votre cible, puis dansez.', 'Lustres, violons, champagne. Sous l’un de ces masques, Lord Ravensworth finance vos chasseurs. Il ne doit pas voir la fin du bal.', 'Marchez (X), ne fixez personne, ne bousculez personne. Écoutez les trois conversations, puis parlez au baron (E).'),
    (13, 'Protéger le bétail', 'Kilbrae, assiégé par les torches', 'Sauvez le village sans montrer le monstre.', 'Ils sont venus brûler le village qu’ils croient hanté. Ces gens sont à vous. Personne ne touche à vos réserves.', 'Mordez les porteurs de torche (E) avant que les maisons ne brûlent. Aucun villageois ne doit vous voir à l’œuvre.'),
    (14, 'Zéro témoin', 'La grande place de Kilbrae', 'Tuez le bailli, puis effacez tout en 30 secondes.', 'Le bailli s’arrête chaque soir à la fontaine. Douze témoins, quatre ruelles. Dès le premier coup, vous aurez trente secondes.', 'Mordez le bailli (E). Puis onde d’oubli (H) sur les témoins, et traînez le corps (tenez E) dans un cercle à l’ombre d’une ruelle.'),
    (15, 'Le Pieu au cœur', 'Le château, froid comme une tombe', 'Un seul point de vie : atteignez votre chambre.',
     'L’éclat de pieu frôle votre cœur. Au moindre choc, il le percera. Votre cercueil est à l’étage.',
     'Un seul point de vie. Avancez sans courir, restez hors des regards. Gagnez l’étage, puis la Chambre du Comte.'),
    (16, 'Sans repos', 'Forêt, village, château', 'Quatre nuits d’affilée, blessures comprises.', 'Quatre nuits sans dormir : le camp des chasseurs, la traque du renégat, le duel sur le donjon. Puis le cercueil, avant l’aube.', 'Vos blessures vous suivent d’une nuit à l’autre.'),
]
TOMBEAU = (17, 'Le retour au tombeau', 'La crypte de Glencairn, à la dernière minute de la nuit', '',
           'Votre manteau est en lambeaux. Le sceau du caveau vient de céder, et le jour pointe derrière les collines.',
           'Courez jusqu’à la crypte par la porte du sud, et couchez-vous dans votre cercueil (E) avant l’aube.')
# dans le Livre, les défis déjà jouables viennent en premier
PRETS = [c for c in CARNET if c[0] in JOUABLES or c[0] == 16]
ORDRE = PRETS + [c for c in CARNET if c not in PRETS]
def texte(t):
    return '"' + t.replace('"', "'") + '"'
depart_livre = ['(%clear $NumLivre)', '(%clear $LignesLivre)', '(%clear $ResumeLivre)']
for num, titre, lieu, resume, scene, consigne in ORDRE:
    depart_livre += [f'(%add $NumLivre {num})', f'(%add $LignesLivre {texte(titre)})', f'(%add $ResumeLivre {texte(lieu + " — " + resume)})']
depart_livre += ['(%clear $Titres)', '(%clear $Lieux)', '(%clear $Scenes)', '(%clear $Consignes)', '(%clear $Faits)']
for num, titre, lieu, resume, scene, consigne in CARNET:
    depart_livre += [f'(%add $Titres {texte(titre)})', f'(%add $Lieux {texte(lieu)})', f'(%add $Scenes {texte(scene)})', f'(%add $Consignes {texte(consigne)})', '(%add $Faits false)']
num, titre, lieu, resume, scene, consigne = TOMBEAU
depart_livre += [f'(%add $Titres {texte(titre)})', f'(%add $Lieux {texte(lieu)})', f'(%add $Scenes {texte(scene)})', f'(%add $Consignes {texte(consigne)})']

zero = '(`KismetMathLibrary.MakeTransform` (%vec 0.0 0.0 -9000.0) (%rot :`Yaw` 0.0) (0.0 0.0 0.0))'
reserves = ''.join(f'\n  (for k (range {n})\n    (`InstancedStaticMeshComponent.AddInstance` {zero} true :`self` ${c}))'
                   for c, n in [(c, N) for c in ('ICone', 'IConeVu', 'ISigne', 'IDort', 'IGemOr', 'IGemRouge', 'IGemViolet')] + [('ITraits', NB_TRAITS), ('IBrume', 14)] + RESERVES_PLUS)

entrees.append(E(f'''(event `self.ReceiveBeginPlay`{reserves}
  {chr(10).join(depart_livre)}
  {mettre("Jouables", len(PRETS))}
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("Ciel", f'(cast `{CIEL}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{CIEL}.BP_Ciel_C"))')}
  (`self.Vider`))'''))
entrees.append(E('''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre))
    (if (> $Defi 0)
      (`self.Vivre` (%min DeltaSeconds 0.05)))))'''))
entrees.append('(event `Key|E` :consume false (:`Pressed` (`self.ToucheE`)) (:`Released` (set `self.EBas` false)))')
for touche, appel in (('F', '(`self.ToucheF`)'), ('L', '(`self.ToucheL`)'), ('H', '(`self.Hypnose`)'), ('V', '(`self.Brume`)'), ('C', '(`self.Bond`)'),
                      ('Up', '(`self.Choisir` -1)'), ('Down', '(`self.Choisir` 1)'), ('Z', '(`self.Choisir` -1)'), ('S', '(`self.Choisir` 1)'),
                      ('Enter', '(`self.Valider`)'), ('One', '(`self.Menu` 1)'), ('Two', '(`self.Menu` 2)'), ('Three', '(`self.Menu` 3)')):
    entrees.append(f'(event `Key|{touche}` :consume false (:`Pressed` {appel}))')
entrees.append('(event `Key|X` :consume false (:`Pressed` (set `self.Marche` (not (`self.Marche`)))))')
entrees.append('(event `Key|LeftShift` :consume false (:`Pressed` (set `self.Courir` true)) (:`Released` (set `self.Courir` false)))')

# les noms de compteurs et de liaisons doivent être uniques dans un évènement
def distincts(texte):
    nu = re.sub(r'"[^"]*"|`[^`]*`', lambda m: '_' * len(m.group()), texte)
    vus, rang = {}, 0
    motif = re.compile(r'\((?:for (\w+) |bind (\w+) |bind \((\w+) (\w+)\) )')
    while True:
        m = motif.search(nu, rang)
        if not m:
            return texte
        noms = [g for g in m.groups() if g]
        boucle = m.group(1) is not None
        # la portée : le bloc (for …) lui-même, ou le bloc qui contient le (bind …)
        if boucle:
            prof, fin = 0, m.start()
            while True:
                prof += {'(': 1, ')': -1}.get(nu[fin], 0)
                fin += 1
                if prof == 0:
                    break
        else:
            prof, fin = 0, m.start()
            while fin < len(nu):
                prof += {'(': 1, ')': -1}.get(nu[fin], 0)
                if prof < 0:
                    break
                fin += 1
        for nom in noms:
            vus[nom] = vus.get(nom, 0) + 1
            if vus[nom] > 1:
                neuf = f'{nom}_n{vus[nom]}'
                places = [x.start() for x in re.finditer(rf'(?<![\w.:$]){nom}(?![\w.])', nu[m.start():fin])]
                for p in reversed(places):
                    p += m.start()
                    texte = texte[:p] + neuf + texte[p + len(nom):]
                    nu = nu[:p] + neuf + nu[p + len(nom):]
        rang = m.start() + 4

print(nommer_cibles('\n\n'.join([distincts(E(g)) for g in graphes] + [distincts(e) for e in entrees])))
