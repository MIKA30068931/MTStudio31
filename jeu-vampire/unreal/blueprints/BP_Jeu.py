# Fabrique le texte des graphes de BP_Jeu (le langage des Blueprints d'Unreal) : python3 BP_Jeu.py > BP_Jeu.dsl
import re

def q(n):
    return '`' + n + '`'

def E(s):
    # raccourcis : $X = variable du Blueprint ; @T[i] = élément de tableau ; {pos a} = position d'un acteur
    while True:
        m = re.search(r'\$(\w+)\[', s)
        if not m:
            break
        prof, j = 1, m.end()
        while prof:
            prof += {'[': 1, ']': -1}.get(s[j], 0)
            j += 1
        s = s[:m.start()] + f'(`|GetArrayItem` (`self.{m.group(1)}`) {E(s[m.end():j - 1])})' + s[j:]
    s = re.sub(r'\$(\w+)', r'(`self.\1`)', s)
    for court, long in (('%set', '`KismetArrayLibrary.Array_Set`'), ('%add', '`KismetArrayLibrary.Array_Add`'), ('%len', '`KismetArrayLibrary.Array_Length`'),
                        ('%clear', '`KismetArrayLibrary.Array_Clear`'), ('%pos', '`Actor.K2_GetActorLocation`'), ('%goto', '`Actor.K2_SetActorLocation`'),
                        ('%tourner', '`Actor.K2_SetActorRotation`'), ('%cacher', '`Actor.SetActorHiddenInGame`'), ('%d2', '`KismetMathLibrary.Vector_Distance2D`'),
                        ('%vec', '`KismetMathLibrary.MakeVector`'), ('%rot', '`KismetMathLibrary.MakeRotator`'), ('%sin', '`KismetMathLibrary.DegSin`'),
                        ('%cos', '`KismetMathLibrary.DegCos`'), ('%atan2', '`KismetMathLibrary.DegAtan2`'), ('%norm', '`KismetMathLibrary.NormalizeAxis`'),
                        ('%abs', '`KismetMathLibrary.Abs`'), ('%min', '`KismetMathLibrary.FMin`'), ('%max', '`KismetMathLibrary.FMax`'), ('%clamp', '`KismetMathLibrary.FClamp`'),
                        ('%hasardi', '`KismetMathLibrary.RandomIntegerInRange`'), ('%hasard', '`KismetMathLibrary.RandomFloatInRange`'),
                        ('%cat', '`KismetStringLibrary.Concat_StrStr`'), ('%str', '`KismetStringLibrary.Conv_IntToString`'), ('%arrondi', '`KismetMathLibrary.Round`')):
        s = s.replace(court, long)
    return s

def cat(*l):
    return l[0] if len(l) == 1 else f'(%cat {l[0]} {cat(*l[1:])})'

J = '(%pos $Joueur)'
graphes = []
def ev(nom, corps, params=''):
    graphes.append(f'(event `{nom}`' + (f' (params {params})' if params else '') + '\n' + corps + ')')

def mettre(var, val):
    return f'(set `self.{var}` {val})'

def dire(texte, duree=3.0):
    return f'(`self.Dire` {texte} {duree})'

# ---------------------------------------------------------------- base
ev('Dire', f'{mettre("Msg", "Texte")}\n{mettre("TMsg", "Duree")}', '(Texte :type String) (Duree :type Float)')
ev('Blesser', f'{mettre("Sang", "(- $Sang N)")}\n{mettre("Voile", "0.25")}\n{dire("Texte")}', '(N :type Float) (Texte :type String)')
ev('Gagner', f'''(if (not $Sceaux[Id])
  (%set $Sceaux Id true)
  {mettre("NbSceaux", "(+ $NbSceaux 1)")}
  {mettre("Sang", "100.0")}
  (if (>= $NbSceaux 5)
    {dire('"Les cinq sceaux sont à vous ! Retournez à votre cercueil, dans la crypte."', 8.0)}
    (else {dire(cat('"Sceau obtenu ! Vous en avez "', '(%str $NbSceaux)', '" sur 5."'), 5.0)})))''', '(Id :type Integer)')

ev('MajPiece', f'''(bind p {J})
(bind x (.x p))
(bind y (.y p))
(bind bas (< (- (.z p) 95) 400))
(bind n1 (select `bool` (and bas (> x -3000) (< x -1200) (> y -2700) (< y -900)) :`false` 0 :`true` 1))
(bind n2 (select `bool` (and bas (> x -3000) (< x -1200) (> y -900) (< y 900)) :`false` 0 :`true` 2))
(bind n3 (select `bool` (and bas (> x -1200) (< x 1200) (> y -2700) (< y -900)) :`false` 0 :`true` 3))
(bind n4 (select `bool` (and bas (> x 1200) (< x 3000) (> y -900) (< y 900)) :`false` 0 :`true` 4))
(bind n5 (select `bool` (and (< (- (.z p) 95) 620) (> x 1200) (< x 3000) (> y -2700) (< y -900)) :`false` 0 :`true` 5))
(bind n (+ n1 n2 n3 n4 n5))
(if (!= n $Piece)
  {mettre("Piece", "n")}
  (if (> n 0)
    (if (not $Sceaux[(- n 1)])
      {dire("$TextesPieces[(- n 1)]", 6.0)})))''')

# ---------------------------------------------------------------- la chauve-souris
ev('Transformer', f'''(bind mouv (`Character.CharacterMovement` $Joueur))
(if $Chauve
  {mettre("Chauve", "false")}
  (`CharacterMovementComponent.SetMovementMode` :`self` mouv :`NewMovementMode` "MOVE_Falling")
  (`SceneComponent.SetVisibility` (`Character.Mesh` $Joueur) true false)
  (`SceneComponent.SetVisibility` $Nuee false true)
  (elif (< $Sang 10.0)
    {dire('"Trop faible pour vous transformer."', 2.0)}
    (else
      {mettre("Chauve", "true")}
      (set `CharacterMovementComponent.MaxFlySpeed` mouv 850.0)
      (set `CharacterMovementComponent.BrakingDecelerationFlying` mouv 2000.0)
      (`CharacterMovementComponent.SetMovementMode` :`self` mouv :`NewMovementMode` "MOVE_Flying")
      (`Actor.K2_AddActorWorldOffset` $Joueur (0 0 170) true)
      (`SceneComponent.SetVisibility` (`Character.Mesh` $Joueur) false false)
      (`SceneComponent.SetVisibility` $Nuee true true)
      {dire('"Espace : monter   C : descendre   F : redevenir humain"', 4.0)})))''')

ev('MajChauve', f'''(if $Chauve
  (bind mouv (`Character.CharacterMovement` $Joueur))
  (bind p {J})
  (if (and $Monte (< (.z p) 4500.0))
    (`Pawn.AddMovementInput` $Joueur (0 0 1) 1.0))
  (if $Descend
    (`Pawn.AddMovementInput` $Joueur (0 0 -1) 1.0))
  (bind dehors (or (> (%abs (.x p)) 3100.0) (< (.y p) -2800.0) (> (.y p) 2200.0) (> (.z p) 1200.0)))
  (set `CharacterMovementComponent.MaxFlySpeed` mouv (select `bool` dehors :`false` 850.0 :`true` 1300.0))
  (`SceneComponent.K2_SetWorldLocationAndRotation` $Nuee (+ p (%vec 0.0 0.0 (- (* (%sin (* $Temps 516.0)) 12.0) 20.0))) (%rot :`Yaw` (+ (.yaw (`Actor.K2_GetActorRotation` $Joueur)) 90.0)))
  (bind b (* (%sin (* $Temps 1031.0)) 43.0))
  (`SceneComponent.K2_SetRelativeRotation` $AileG (%rot :`Pitch` b))
  (`SceneComponent.K2_SetRelativeRotation` $AileD (%rot :`Pitch` (- 0.0 b))))''')

# ---------------------------------------------------------------- La Soif (cave)
ev('CacherRats', '(for i (range 8)\n  (%cacher $Rats[i] true))')
ev('LancerCave', f'''{mettre("CaveActive", "true")}
{mettre("CaveT", "45.0")}
{mettre("CavePris", "0")}
(for i (range 8)
  (%set $RatT i 0.1)
  (%set $RatCap i (%hasard 0.0 360.0))
  (%goto $Rats[i] (%vec (%hasard -2850.0 -1350.0) (%hasard -2550.0 -1050.0) 2.0))
  (%cacher $Rats[i] false))
{dire('"La Soif : 8 rats, 45 secondes. Mordez-les (E) !"', 4.0)}''')

ev('BougerRat', f'''(if (> $RatT[i] -500.0)
  (bind r $Rats[i])
  (bind p (%pos r))
  (bind j {J})
  (bind d (%d2 p j))
  (if (< d 400.0)
    (%set $RatCap i (+ (%atan2 (- (.y p) (.y j)) (- (.x p) (.x j))) (* (%sin (* $Temps 172.0)) 34.0)))
    (else
      (%set $RatT i (- $RatT[i] dt))
      (if (<= $RatT[i] 0.0)
        (%set $RatCap i (%hasard 0.0 360.0))
        (%set $RatT i (%hasard 0.5 2.0)))))
  (bind cap $RatCap[i])
  (bind v (* (select `bool` (< d 400.0) :`false` 200.0 :`true` 460.0) dt))
  (bind nx (+ (.x p) (* (%cos cap) v)))
  (bind ny (+ (.y p) (* (%sin cap) v)))
  (if (and (> nx -2930.0) (< nx -1270.0) (> ny -2630.0) (< ny -970.0))
    (`Actor.K2_SetActorLocationAndRotation` r (%vec nx ny 2.0) (%rot :`Yaw` (- cap 90.0)))
    (else
      (%set $RatCap i (+ cap (%hasard 86.0 258.0))))))''', '(i :type Integer) (dt :type Float)')

ev('MajCave', f'''(if (not $Sceaux[0])
  {mettre("CaveAttente", "(- $CaveAttente dt)")}
  (if (!= $Piece 1)
    (if $CaveActive
      {mettre("CaveActive", "false")}
      (`self.CacherRats`))
    (elif (not $CaveActive)
      (if (<= $CaveAttente 0.0)
        (`self.LancerCave`))
      (else
        {mettre("CaveT", "(- $CaveT dt)")}
        (for i (range 8)
          (`self.BougerRat` i dt))
        (if (<= $CaveT 0.0)
          {mettre("CaveActive", "false")}
          {mettre("CaveAttente", "3.0")}
          (`self.CacherRats`)
          (`self.Blesser` 15.0 "Trop lent… les rats se sont cachés. Nouvel essai dans un instant."))))))''', '(dt :type Float)')

ev('ActionCave', f'''(if (and (== $Piece 1) $CaveActive)
  (for i (range 8)
    (if (and (not $Fait) (> $RatT[i] -500.0) (< (%d2 (%pos $Rats[i]) {J}) 180.0))
      {mettre("Fait", "true")}
      (%set $RatT i -1000.0)
      (%cacher $Rats[i] true)
      {mettre("CavePris", "(+ $CavePris 1)")}
      {mettre("Sang", "(%min 100.0 (+ $Sang 6.0))")}
      (if (>= $CavePris 8)
        {mettre("CaveActive", "false")}
        (`self.Gagner` 0)))))''')

# ---------------------------------------------------------------- Le Grimoire (bibliothèque)
ev('Allumer', '(%set $Eclats i 0.45)', '(i :type Integer)')
ev('Montrer', f'{mettre("Montre", "true")}\n{mettre("IdxMontre", "0")}\n{mettre("TMontre", "1.0")}\n{mettre("Rang", "0")}')
ev('MajBiblio', f'''(for i (range 4)
  (%set $Eclats i (- $Eclats[i] dt))
  (bind s (select `bool` (> $Eclats[i] 0.0) :`false` (+ 1.0 (* (%sin (+ (* $Temps 400.0) (* i 57))) 0.11)) :`true` 3.4))
  (`Actor.SetActorScale3D` $Flammes[i] (%vec (* 0.18 s) (* 0.18 s) (* 0.3 s)))
  (bind l (cast `PointLight` $Lueurs[i]))
  (`LightComponent.SetIntensity` (`PointLight.PointLightComponent` l) (select `bool` (> $Eclats[i] 0.0) :`false` 8.0 :`true` 60.0)))
(if (!= $Piece 2)
  {mettre("Manche", "0")}
  {mettre("Montre", "false")}
  (elif $Montre
    {mettre("TMontre", "(- $TMontre dt)")}
    (if (<= $TMontre 0.0)
      (if (< $IdxMontre (%len $Suite))
        (`self.Allumer` $Suite[$IdxMontre])
        {mettre("IdxMontre", "(+ $IdxMontre 1)")}
        {mettre("TMontre", "0.75")}
        (else
          {mettre("Montre", "false")}
          {dire('"À vous : touchez les candélabres (E) dans le même ordre."', 4.0)})))))''', '(dt :type Float)')

ev('Toucher', f'''(`self.Allumer` i)
(if (!= i $Suite[$Rang])
  {mettre("Manche", "0")}
  (`self.Blesser` 15.0 "Le grimoire hurle ! Recommencez au lutrin.")
  (else
    {mettre("Rang", "(+ $Rang 1)")}
    (if (>= $Rang (%len $Suite))
      (if (>= $Manche 3)
        {mettre("Manche", "0")}
        (`self.Gagner` 1)
        (else
          {mettre("Manche", "(+ $Manche 1)")}
          (%add $Suite (%hasardi 0 3))
          (`self.Montrer`)
          {mettre("TMontre", "1.4")}
          {dire(cat('"Bien ! Manche "', '(%str $Manche)', '" sur 3."'), 2.0)})))))''', '(i :type Integer)')

ev('ActionBiblio', f'''(if (and (== $Piece 2) (not $Sceaux[1]) (not $Fait))
  (bind j {J})
  (if (< (%d2 j (-2100 0 0)) 220.0)
    {mettre("Fait", "true")}
    (if (== $Manche 0)
      {mettre("Manche", "1")}
      (%clear $Suite)
      (for k (range 3)
        (%add $Suite (%hasardi 0 3)))
      (`self.Montrer`)
      {dire('"Regardez bien l’ordre des flammes…"', 3.0)}
      (elif (not $Montre)
        (`self.Montrer`)
        {dire('"Le grimoire répète la séquence…"', 2.0)}))
    (else
      (for i (range 4)
        (if (and (not $Fait) (< (%d2 j (%pos $Flammes[i])) 220.0))
          {mettre("Fait", "true")}
          (if (or (== $Manche 0) $Montre)
            {dire('"Consultez d’abord le grimoire, au centre."', 3.0)}
            (else
              (`self.Toucher` i))))))))''')

# ---------------------------------------------------------------- La Chasse (salle des gardes)
ev('Jouer', '''(bind perso (cast `SkeletalMeshActor` $Gardes[g]))
(`SkeletalMeshComponent.PlayAnimation` (`SkeletalMeshActor.SkeletalMeshComponent` perso) anim boucle)''', '(g :type Integer) (anim :type "AnimSequence Object Reference") (boucle :type Boolean)')
ev('Allure', f'''(if (!= $GMarche[g] marche)
  (%set $GMarche g marche)
  (`self.Jouer` g (select `bool` marche :`false` $AnimIdle :`true` $AnimWalk) true))''', '(g :type Integer) (marche :type Boolean)')
ev('ResetGardes', '''(for g (range 3)
  (%set $GCible g 1)
  (%set $GPause g 0.0)
  (%set $GAlerte g 0.0)
  (%set $GMort g false)
  (%set $GMarche g false)
  (bind a $Ronde[$RondeDebut[g]])
  (bind b $Ronde[(+ $RondeDebut[g] 1)])
  (%set $GCap g (%atan2 (- (.y b) (.y a)) (- (.x b) (.x a))))
  (%goto $Gardes[g] a)
  (%tourner $Gardes[g] (%rot :`Yaw` (- $GCap[g] 90.0)))
  (%cacher $Cones[g] false)
  (`Actor.K2_SetActorLocationAndRotation` $Cones[g] (+ a (%vec 0.0 0.0 6.0)) (%rot :`Yaw` $GCap[g]))
  (`self.Jouer` g $AnimIdle true))''')

ev('MajGarde', f'''(if (not $GMort[g])
  (bind perso $Gardes[g])
  (bind p (%pos perso))
  (bind cible $Ronde[(+ $RondeDebut[g] $GCible[g])])
  (bind d (%d2 p cible))
  (bind vise (%atan2 (- (.y cible) (.y p)) (- (.x cible) (.x p))))
  (bind ecart (%norm (- vise $GCap[g])))
  (%set $GCap g (+ $GCap[g] (%clamp ecart (* -149.0 dt) (* 149.0 dt))))
  (if (> $GPause[g] 0.0)
    (%set $GPause g (- $GPause[g] dt))
    (`self.Allure` g false)
    (elif (< d 20.0)
      (%set $GCible g (mod (+ $GCible[g] 1) $RondeNb[g]))
      (%set $GPause g 1.0)
      (`self.Allure` g false)
      (elif (< (%abs ecart) 23.0)
        (%goto perso (+ p (%vec (* (%cos $GCap[g]) (* 190.0 dt)) (* (%sin $GCap[g]) (* 190.0 dt)) 0.0)))
        (`self.Allure` g true)
        (else
          (`self.Allure` g false)))))
  (%tourner perso (%rot :`Yaw` (- $GCap[g] 90.0)))
  (`Actor.K2_SetActorLocationAndRotation` $Cones[g] (+ (%pos perso) (%vec 0.0 0.0 6.0)) (%rot :`Yaw` $GCap[g]))
  (bind j {J})
  (bind o (%pos perso))
  (bind dj (%d2 o j))
  (bind a (%abs (%norm (- (%atan2 (- (.y j) (.y o)) (- (.x j) (.x o))) $GCap[g]))))
  (bind (hit touche) (`KismetSystemLibrary.LineTraceSingle` :`Start` (+ o (%vec 0.0 0.0 150.0)) :`End` j :`TraceChannel` "TraceTypeQuery1" :`ActorsToIgnore` (`|MakeArray` perso $Joueur) :`bIgnoreSelf` true))
  (bind vu (and (== $Piece 3) (<= $Immunite 0.0) (or (and (< dj 700.0) (< a 35.5)) (< dj 100.0)) (not touche)))
  (%set $GAlerte g (select `bool` vu :`false` (%max 0.0 (- $GAlerte[g] dt)) :`true` (+ $GAlerte[g] dt)))
  (bind cone (cast `StaticMeshActor` $Cones[g]))
  (`PrimitiveComponent.SetMaterial` (`StaticMeshActor.StaticMeshComponent` cone) 0 (select `bool` vu :`false` $MatCalme :`true` $MatVu))
  (if (> $GAlerte[g] 0.35)
    {mettre("Immunite", "2.0")}
    (`self.Blesser` 30.0 "Repéré ! Le chasseur brandit son pieu…")
    (if $Chauve
      (`self.Transformer`))
    (%goto $Joueur (0 -700 100))
    (`self.ResetGardes`)))''', '(g :type Integer) (dt :type Float)')

ev('Frapper', f'''(bind p (%pos $Gardes[g]))
(bind j {J})
(bind a (%abs (%norm (- (%atan2 (- (.y j) (.y p)) (- (.x j) (.x p))) $GCap[g]))))
(if (< a 92.0)
  {dire('"Il faut le surprendre par derrière."', 2.5)}
  (else
    (%set $GMort g true)
    (%cacher $Cones[g] true)
    (`self.Jouer` g $AnimMort false)
    {mettre("Sang", "(%min 100.0 (+ $Sang 20.0))")}
    (if (and $GMort[0] $GMort[1] $GMort[2])
      (`self.Gagner` 2)
      (else {dire('"Délicieux. Au suivant."', 2.0)}))))''', '(g :type Integer)')

ev('ActionGardes', f'''(if (and (== $Piece 3) (not $Sceaux[2]))
  (for g (range 3)
    (if (and (not $Fait) (not $GMort[g]) (< (%d2 (%pos $Gardes[g]) {J}) 220.0))
      {mettre("Fait", "true")}
      (`self.Frapper` g))))''')

# ---------------------------------------------------------------- Les Rayons de l'aube (chapelle)
ev('MajChapelle', f'''(bind fait $Sceaux[3])
(%cacher $Relique fait)
(%tourner $Relique (%rot :`Roll` 28.0 :`Yaw` (* $Temps 86.0)))
{mettre("TBrule", "(- $TBrule dt)")}
(for i (range 5)
  (bind r $Rayons[i])
  (bind p (%pos r))
  (bind y (* (%sin (* 57.3 (+ (* $Temps $RayonVit[i]) (* 1.9 (`KismetMathLibrary.Conv_IntToDouble` i))))) (* 100.0 $RayonAmp[i])))
  (%goto r (%vec (.x p) y 245.0))
  (%goto $Taches[i] (%vec (.x p) y 8.0))
  (%cacher r fait)
  (%cacher $Taches[i] fait)
  (if (and (not fait) (== $Piece 4) (< (%d2 (%pos r) {J}) 125.0))
    {mettre("Sang", "(- $Sang (* 38.0 dt))")}
    (if (<= $TBrule 0.0)
      {mettre("TBrule", "0.6")}
      {mettre("Voile", "0.2")}
      {dire('"La lumière vous consume !"', 1.2)})))''', '(dt :type Float)')

ev('ActionChapelle', f'''(if (and (== $Piece 4) (not $Sceaux[3]) (not $Fait) (< (%d2 (%pos $Relique) {J}) 230.0))
  {mettre("Fait", "true")}
  (`self.Gagner` 3))''')

# ---------------------------------------------------------------- Les Ailes de la nuit (cour)
ev('ResetAnneaux', f'''{mettre("AnneauxPris", "0")}
(for i (range 7)
  (%set $AnneauOk i false)
  (%cacher $Anneaux[i] false))''')
ev('MajCour', f'''(bind fait $Sceaux[4])
(for i (range 7)
  (`Actor.K2_AddActorWorldRotation` $Anneaux[i] (%rot :`Yaw` (* 69.0 dt)))
  (if fait
    (%cacher $Anneaux[i] true)))
(if (not fait)
  (if (!= $Piece 5)
    (if (> $AnneauxPris 0)
      (`self.ResetAnneaux`))
    (elif $Chauve
      (bind j {J})
      (for k (range 7)
        (if (and (not $AnneauOk[k]) (< (%d2 (%pos $Anneaux[k]) j) 115.0) (< (%abs (- (.z j) 220.0)) 140.0))
          (%set $AnneauOk k true)
          (%cacher $Anneaux[k] true)
          {mettre("AnneauxPris", "(+ $AnneauxPris 1)")}
          {mettre("Sang", "(%min 100.0 (+ $Sang 10.0))")}
          (if (>= $AnneauxPris 7)
            (`self.Gagner` 4)))))))''', '(dt :type Float)')

# ---------------------------------------------------------------- coupes, cercueil, actions
ev('MajCoupes', '''(for i (range 9)
  (if (> $CoupeT[i] 0.0)
    (%set $CoupeT i (- $CoupeT[i] dt))
    (if (<= $CoupeT[i] 0.0)
      (%cacher $Coupes[i] false))))''', '(dt :type Float)')
ev('ActionCoupes', f'''(for i (range 9)
  (bind c (%pos $Coupes[i]))
  (bind j {J})
  (if (and (not $Fait) (<= $CoupeT[i] 0.0) (< (%d2 c j) 220.0) (< (%abs (+ (- (.z c) (.z j)) 45.0)) 160.0))
    {mettre("Fait", "true")}
    (%set $CoupeT i 30.0)
    (%cacher $Coupes[i] true)
    {mettre("Sang", "(%min 100.0 (+ $Sang 30.0))")}
    {dire('"Le sang réchauffe vos veines (+30)."', 2.0)}))''')
ev('ActionCercueil', f'''(bind j {J})
(if (and (< (%d2 j (0 1800 0)) 280.0) (< (.z j) 300.0))
  {mettre("Fait", "true")}
  (if (>= $NbSceaux 5)
    {mettre("Fini", "true")}
    {dire('"Le Comte repose en paix. Les cinq sceaux de Glencairn sont à vous."', 60.0)}
    (else {dire(cat('"Il vous manque des sceaux : "', '(%str $NbSceaux)', '" sur 5."'), 4.0)})))''')
ev('Agir', f'''(if $Chauve
  {dire('"Reprenez forme humaine (F) pour cela."', 2.0)}
  (else
    {mettre("Fait", "false")}
    (`self.ActionCave`)
    (`self.ActionBiblio`)
    (`self.ActionGardes`)
    (`self.ActionChapelle`)
    (if (not $Fait)
      (`self.ActionCoupes`))
    (if (not $Fait)
      (`self.ActionCercueil`))))''')

ev('Torpeur', f'''{mettre("Sang", "60.0")}
(if $Chauve
  (`self.Transformer`))
(%goto $Joueur (0 1500 100))
{mettre("CaveActive", "false")}
(`self.CacherRats`)
{mettre("Manche", "0")}
(if (not $Sceaux[2])
  (`self.ResetGardes`))
(`self.ResetAnneaux`)
{dire('"Vous tombez en torpeur… et vous réveillez près de votre cercueil. Vos sceaux sont intacts."', 5.0)}''')

def marque(i, nom, lieu):
    return f'(select `bool` $Sceaux[{i}] :`false` "[  ] {nom} ({lieu})    " :`true` "[X] {nom}    ")'

ev('MajHud', f'''{mettre("HudSceaux", cat('"Sceaux "', '(%str $NbSceaux)', '"/5 :  "', marque(0, "La Soif", "cave"), marque(1, "Le Grimoire", "bibliothèque"), marque(2, "La Chasse", "gardes"), marque(3, "Les Rayons", "chapelle"), marque(4, "Les Ailes", "cour")))}
{mettre("HudInfo", '""')}
(if (and (== $Piece 1) $CaveActive)
  {mettre("HudInfo", cat('"Rats "', '(%str $CavePris)', '"/8   —   "', '(%str (%arrondi $CaveT))', '" s"'))})
(if (and (== $Piece 2) (> $Manche 0))
  {mettre("HudInfo", cat('"Grimoire : manche "', '(%str $Manche)', '"/3   —   "', '(%str $Rang)', '" sur "', '(%str (%len $Suite))'))})
(if (and (== $Piece 3) (not $Sceaux[2]))
  {mettre("HudInfo", '"Chasseurs : mordez-les par derrière (E), hors de leur cône de vue."')})
(if (and (== $Piece 5) (not $Sceaux[4]))
  {mettre("HudInfo", cat('"Anneaux "', '(%str $AnneauxPris)', '"/7   (en chauve-souris, F)"'))})''')

# ---------------------------------------------------------------- valeurs de départ
def tableau(var, vals):
    return mettre(var, '(`|MakeArray` ' + ' '.join(vals) + ')')
ronde = [(-900, -2400), (-900, -1200), (900, -1200), (900, -2400), (350, -2400), (350, -1200), (-300, -2050), (300, -2050), (300, -1600), (-300, -1600)]
ev('Initialiser', '\n'.join([
    mettre('Sang', '100.0'), tableau('Sceaux', ['false'] * 5), tableau('RatCap', ['0.0'] * 8), tableau('RatT', ['0.1'] * 8), tableau('Eclats', ['0.0'] * 4),
    tableau('GCible', ['1'] * 3), tableau('GPause', ['0.0'] * 3), tableau('GCap', ['0.0'] * 3), tableau('GAlerte', ['0.0'] * 3),
    tableau('GMort', ['false'] * 3), tableau('GMarche', ['false'] * 3),
    tableau('Ronde', ['(%d %d 0)' % p for p in ronde]), tableau('RondeDebut', ['0', '2', '6']), tableau('RondeNb', ['2', '4', '4']),
    tableau('RayonAmp', ['4.5', '6.5', '6.5', '6.0', '3.2']), tableau('RayonVit', ['1.1', '1.5', '1.9', '2.3', '1.6']),
    tableau('AnneauOk', ['false'] * 7), tableau('CoupeT', ['0.0'] * 9),
    tableau('TextesPieces', ['"La Soif : attrapez les rats de la cave."', '"Le Grimoire : approchez du lutrin et appuyez sur E."',
                             '"La Chasse : surprenez les trois chasseurs par derrière."', '"Les Rayons de l’aube : traversez la lumière jusqu’à la relique."',
                             '"Les Ailes de la nuit : transformez-vous (F) et passez dans les sept anneaux."'])]))

entrees = []
entrees.append(E(f'''(event `self.ReceiveBeginPlay`
  (bind perso (cast `Character` (`GameplayStatics.GetPlayerCharacter` 0)))
  {mettre("Joueur", "perso")}
  {mettre("PC", "(`GameplayStatics.GetPlayerController` 0)")}
  (`self.Initialiser`)
  (`self.CacherRats`)
  (`self.ResetGardes`)
  {mettre("HudAide", '"E : agir     F : chauve-souris     Espace / C : monter / descendre"')}
  {dire('"Cinq sceaux vous attendent dans le château. Trouvez la cave, la bibliothèque, la salle des gardes, la chapelle et la cour."', 9.0)})'''))
entrees.append(E(f'''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (`KismetSystemLibrary.IsValid` $Joueur)
    {mettre("Temps", "(+ $Temps DeltaSeconds)")}
    {mettre("TMsg", "(- $TMsg DeltaSeconds)")}
    {mettre("Voile", "(- $Voile DeltaSeconds)")}
    {mettre("Immunite", "(- $Immunite DeltaSeconds)")}
    (`self.MajPiece`)
    (`self.MajChauve`)
    (`self.MajCave` DeltaSeconds)
    (`self.MajBiblio` DeltaSeconds)
    (if (not $Sceaux[2])
      (`self.MajGarde` 0 DeltaSeconds)
      (`self.MajGarde` 1 DeltaSeconds)
      (`self.MajGarde` 2 DeltaSeconds))
    (`self.MajChapelle` DeltaSeconds)
    (`self.MajCour` DeltaSeconds)
    (`self.MajCoupes` DeltaSeconds)
    (bind p {J})
    (if (and (> (.x p) 1600.0) (< (.x p) 3000.0) (> (.y p) -2700.0) (< (.y p) -1300.0) (< (.z p) -200.0))
      (`self.Blesser` 25.0 "Le gouffre ! Vous remontez, meurtri.")
      (%goto $Joueur (1400 -1100 100)))
    (if (< (.z (%pos $Joueur)) -1500.0)
      (%goto $Joueur (0 1500 100)))
    (if (<= $Sang 0.0)
      (`self.Torpeur`))
    (`self.MajHud`)))'''))
entrees.append('(event `Key|E` :consume false (:`Pressed` (`self.Agir`)))')
entrees.append('(event `Key|F` :consume false (:`Pressed` (`self.Transformer`)))')
entrees.append('(event `Key|SpaceBar` :consume false (:`Pressed` (set `self.Monte` true)) (:`Released` (set `self.Monte` false)))')
entrees.append('(event `Key|C` :consume false (:`Pressed` (set `self.Descend` true)) (:`Released` (set `self.Descend` false)))')

# Sur les fonctions d'un autre objet, la cible doit être nommée (:`self`) : on la déplace en fin d'appel.
METHODES = ['Actor.K2_AddActorWorldOffset', 'Actor.K2_AddActorWorldRotation', 'Actor.K2_GetActorLocation', 'Actor.K2_SetActorLocation',
            'Actor.K2_SetActorRotation', 'Actor.K2_GetActorRotation', 'Actor.K2_SetActorLocationAndRotation', 'Actor.SetActorHiddenInGame',
            'Actor.SetActorScale3D', 'SceneComponent.SetVisibility', 'SceneComponent.K2_SetWorldLocationAndRotation', 'SceneComponent.K2_SetRelativeRotation',
            'SkeletalMeshComponent.PlayAnimation', 'LightComponent.SetIntensity', 'PrimitiveComponent.SetMaterial', 'Pawn.AddMovementInput']

def bout(s, i):
    # fin de l'expression qui commence en i
    prof = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == '"':
            j = s.index('"', j + 1)
        elif c == '`':
            j = s.index('`', j + 1)
        elif c == '(':
            prof += 1
        elif c == ')':
            if prof == 0:
                return j
            prof -= 1
            if prof == 0:
                return j + 1
        elif c.isspace() and prof == 0:
            return j
        j += 1
    return j

def nommer_cibles(s):
    debuts = sorted((m.start() for n in METHODES for m in re.finditer(re.escape('(`%s` ' % n), s)), reverse=True)
    for d in debuts:
        i = s.index('` ', d) + 2
        if s.startswith(':`self`', i):
            continue
        f = bout(s, i)
        cible = s[i:f]
        fin = bout(s, d) - 1
        reste = s[f:fin].strip()
        s = s[:i] + (reste + ' ' if reste else '') + ':`self` ' + cible + s[fin:]
    return s

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
