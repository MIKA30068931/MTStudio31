# Présentation des 17 pièces : à la première visite, la caméra suit le Comte qui entre. python3 BP_Presentations.py > BP_Presentations.dsl
# Les lieux et les plans de caméra viennent de outils/unreal/presentations.mjs (posés dans le niveau).
from commun import E, cat, nommer_cibles

JEU = '/Game/Glencairn/Jeu/BP_Jeu'
CIEL = '/Game/Glencairn/Jeu/BP_Ciel'
DUREE, COUPE = 6.5, 2.73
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
    return f'(`{JEU}.Dire` $Maitre {texte} {duree})'
J = '(%pos $Joueur)'
MOUV = '(`Character.CharacterMovement` $Joueur)'
PRES = lire('Presentation')
def vers(a, b, k):
    return f'(`KismetMathLibrary.VLerp` {a} {b} {k})'

ev('Guetter', f'''(bind p {J})
(bind pied (- (.z p) 95.0))
(for i (range 17)
  (bind a $RectMin[i])
  (bind b $RectMax[i])
  (if (and (not {PRES}) (not {lire("EnDefi")}) (not $Vu[i]) (>= (.x p) (.x a)) (<= (.x p) (.x b)) (>= (.y p) (.y a)) (<= (.y p) (.y b)) (>= pied (.z a)) (< pied (.z b)))
    {mettre("Piece", "i")}
    (`self.Lancer`)))''')

ev('Lancer', f'''(%set $Vu $Piece true)
{mettre("T", "0.0")}
{mettre("AvantPos", J)}
{mettre("AvantRot", "(`Actor.K2_GetActorRotation` $Joueur)")}
{mettre("AvantCtrl", "(`Controller.GetControlRotation` :`self` $PC)")}
{mettre("AvantSang", lire("Sang"))}
{mettre("AvantVitesse", f"(`CharacterMovementComponent.MaxWalkSpeed` {MOUV})")}
{mettre("EnCours", "true")}
{poser("Presentation", "true")}
{poser("Voile", "0.0")}
{poser("CarteAide", '"Clic ou Entrée : passer     K : ne plus afficher"')}
{poser("CarteNom", "$Noms[$Piece]")}
{poser("CarteSous", "$Sous[$Piece]")}
{poser("CarteTexte", "$Textes[$Piece]")}
(`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
(`MovementComponent.StopMovementImmediately` :`self` {MOUV})
(set `CharacterMovementComponent.MaxWalkSpeed` {MOUV} 105.0)
(%goto $Joueur (+ $Departs[$Piece] (%vec 0.0 0.0 96.0)) false true)
(%tourner $Joueur (%rot :`Yaw` $Caps[$Piece]) true)
(`self.Cadrer`)
(`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $CameraP)''')

ev('Cadrer', f'''(bind p {J})
(bind un (< $T {COUPE}))
(bind t (%clamp (select `bool` un :`false` (/ (- $T {COUPE}) {DUREE - COUPE:.2f}) :`true` (/ $T {COUPE})) 0.0 1.0))
(bind k (select `bool` un :`false` (- 1.0 (* (- 1.0 t) (- 1.0 t))) :`true` t))
(bind cam (select `bool` un :`false` {vers("$LargeA[$Piece]", "$LargeB[$Piece]", "k")} :`true` {vers("$FaceA[$Piece]", "$FaceB[$Piece]", "k")}))
(bind dx (- (.x p) (.x cam)))
(bind dy (- (.y p) (.y cam)))
(bind n (%max 1.0 (%d2 p cam)))
(bind devant (%vec (+ (.x p) (* 75.0 (/ dy n))) (- (.y p) (* 75.0 (/ dx n))) (+ (.z p) 45.0)))
(bind cible (select `bool` un :`false` {vers("$ViseA[$Piece]", "$ViseB[$Piece]", "k")} :`true` devant))
(`Actor.K2_SetActorLocationAndRotation` $CameraP cam (`KismetMathLibrary.FindLookAtRotation` cam cible) false true)''')

ev('Jouer', f'''{mettre("T", "(+ $T dt)")}
(bind p {J})
(bind but $Arrets[$Piece])
(bind reste (%d2 p but))
(if (> reste 8.0)
  (`Pawn.AddMovementInput` $Joueur (%vec (/ (- (.x but) (.x p)) reste) (/ (- (.y but) (.y p)) reste) 0.0) 1.0))
(`self.Cadrer`)
(if (> $T {DUREE})
  (`self.Finir`))''', '(dt :type Float)')

ev('Finir', f'''(if $EnCours
  {mettre("EnCours", "false")}
  {poser("Presentation", "false")}
  (`MovementComponent.StopMovementImmediately` :`self` {MOUV})
  (set `CharacterMovementComponent.MaxWalkSpeed` {MOUV} $AvantVitesse)
  (%goto $Joueur $AvantPos false true)
  (%tourner $Joueur $AvantRot true)
  (`Controller.SetControlRotation` $AvantCtrl :`self` $PC)
  (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
  (`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $Joueur)
  {poser("Sang", "$AvantSang")}
  {poser("Piece", "0")})''')

ev('Passer', f'''(if (and $EnCours (> $T 0.5))
  (`self.Finir`))''')

ev('Basculer', f'''(if $EnCours
  {mettre("Actif", "false")}
  (`self.Finir`)
  {dire('"Présentations des pièces coupées (K pour les revoir)"', 3.0)}
  (else
    {mettre("Actif", "(not $Actif)")}
    (if $Actif
      (for i (range 17)
        (%set $Vu i false))
      {dire('"Présentations des pièces rétablies"', 3.0)}
      (else
        {dire('"Présentations des pièces coupées (K pour les revoir)"', 3.0)}))))''')

entrees.append(E(f'''(event `self.ReceiveBeginPlay`
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("PC", "(`GameplayStatics.GetPlayerController` 0)")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("Ciel", f'(cast `{CIEL}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{CIEL}.BP_Ciel_C"))')}
  {mettre("Actif", "true")}
  {mettre("EnCours", "false")}
  {mettre("Attente", "1.5")}
  (%clear $Vu)
  (for i (range 17)
    (%add $Vu false)))'''))
entrees.append(E(f'''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre) (`KismetSystemLibrary.IsValid` $Ciel))
    (if $EnCours
      (`self.Jouer` DeltaSeconds)
      (else
        {mettre("Attente", "(- $Attente DeltaSeconds)")}
        (if (and $Actif (<= $Attente 0.0) (not (`{CIEL}.Dort` $Ciel)) (not {lire("Chauve")}) (< (%abs (.z (`Actor.GetVelocity` $Joueur))) 50.0))
          (`self.Guetter`))))))'''))
for touche in ('LeftMouseButton', 'Enter', 'SpaceBar'):
    entrees.append(f'(event `Key|{touche}` :consume false (:`Pressed` (`self.Passer`)))')
entrees.append('(event `Key|K` :consume false (:`Pressed` (`self.Basculer`)))')

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
