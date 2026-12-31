# Le grand orgue : E près du clavier, le Comte s'assoit et joue ; la caméra change de plan. python3 BP_Orgue.py > BP_Orgue.dsl
# Le banc, les plans de caméra, le morceau et le geste sont posés dans le niveau (outils/unreal/orgue_poser.py).
from commun import E, nommer_cibles

JEU = '/Game/Glencairn/Jeu/BP_Jeu'
CIEL = '/Game/Glencairn/Jeu/BP_Ciel'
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
CORPS = '(`Character.Mesh` $Joueur)'
LIBRE = f'(and (not {lire("EnDefi")}) (not {lire("Presentation")}) (not {lire("Chauve")}) (not (`{CIEL}.Dort` $Ciel)))'

ev('Commencer', f'''{mettre("Joue", "true")}
{mettre("Proche", "true")}
{mettre("T", "0.0")}
{mettre("Plan", "0")}
{mettre("AvantPos", J)}
{mettre("AvantRot", "(`Actor.K2_GetActorRotation` $Joueur)")}
{mettre("AvantCtrl", "(`Controller.GetControlRotation` :`self` $PC)")}
{mettre("AvantSang", lire("Sang"))}
{poser("Presentation", "true")}
{poser("Voile", "0.0")}
{poser("CarteNom", '"Le grand orgue"')}
{poser("CarteSous", '"Toccata en ré mineur — J.-S. Bach"')}
{poser("CarteTexte", '"Le Comte joue pour lui seul."')}
{poser("CarteAide", '"E ou clic : se lever"')}
(`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
(`MovementComponent.StopMovementImmediately` :`self` {MOUV})
(`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
(`Actor.SetActorEnableCollision` $Joueur false)
(%goto $Joueur $Siege false true)
(%tourner $Joueur (%rot :`Yaw` 0.0) true)
(`SkeletalMeshComponent.PlayAnimation` {CORPS} $Geste false)
{mettre("Son", "(`GameplayStatics.SpawnSound2D` :`Sound` $Morceau)")}
(`self.Cadrer`)
(`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $Camera)''')

ev('Cadrer', f'''(for n (range 4)
  (if (>= $T $Instants[n])
    {mettre("Plan", "n")}))
(bind debut $Instants[$Plan])
(bind fin (select `bool` (< $Plan 3) :`false` $Duree :`true` $Instants[(%min 3 (+ $Plan 1))]))
(bind k (%clamp (/ (- $T debut) (- fin debut)) 0.0 1.0))
(bind cam (`KismetMathLibrary.VLerp` $Places[$Plan] $PlacesFin[$Plan] k))
(`Actor.K2_SetActorLocationAndRotation` $Camera cam (`KismetMathLibrary.FindLookAtRotation` cam $Vises[$Plan]) false true)''')

ev('Finir', f'''(if $Joue
  {mettre("Joue", "false")}
  (if (`KismetSystemLibrary.IsValid` $Son)
    (`AudioComponent.FadeOut` $Son 0.8 0.0))
  (`SkeletalMeshComponent.SetAnimationMode` {CORPS} "AnimationBlueprint")
  (`Actor.SetActorEnableCollision` $Joueur true)
  (%goto $Joueur $AvantPos false true)
  (%tourner $Joueur $AvantRot true)
  (`CharacterMovementComponent.SetMovementMode` {MOUV} "MOVE_Walking")
  (`Controller.SetControlRotation` $AvantCtrl :`self` $PC)
  (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
  (`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $Joueur)
  {poser("Presentation", "false")}
  {poser("Sang", "$AvantSang")})''')

ev('Suivre', f'''{mettre("T", "(+ $T dt)")}
(`self.Cadrer`)
(if (> $T 7.0)
  {poser("CarteNom", '""')}
  {poser("CarteSous", '""')}
  {poser("CarteTexte", '""')})
(if (> $T $Duree)
  (`self.Finir`))''', '(dt :type Float)')

ev('Guetter', f'''(bind p {J})
(bind pres (and (< (%d2 p $Siege) 280.0) (< (%abs (- (.z p) (.z $Siege))) 100.0) {LIBRE}))
(if (and pres (not $Proche))
  {dire('"E : jouer de l’orgue"', 3.0)})
{mettre("Proche", "pres")}''')

ev('Appui', f'''(if $Joue
  (if (> $T 0.6)
    (`self.Finir`))
  (else
    (if (and $Proche {LIBRE})
      (`self.Commencer`))))''')

ev('Quitter', f'''(if (and $Joue (> $T 0.6))
  (`self.Finir`))''')

entrees.append(E(f'''(event `self.ReceiveBeginPlay`
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("PC", "(`GameplayStatics.GetPlayerController` 0)")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("Ciel", f'(cast `{CIEL}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{CIEL}.BP_Ciel_C"))')}
  {mettre("Joue", "false")}
  {mettre("Proche", "false")})'''))
entrees.append(E('''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre) (`KismetSystemLibrary.IsValid` $Ciel))
    (if $Joue
      (`self.Suivre` DeltaSeconds)
      (else
        (`self.Guetter`)))))'''))
entrees.append('(event `Key|E` :consume false (:`Pressed` (`self.Appui`)))')
for touche in ('LeftMouseButton', 'Enter'):
    entrees.append(f'(event `Key|{touche}` :consume false (:`Pressed` (`self.Quitter`)))')

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
