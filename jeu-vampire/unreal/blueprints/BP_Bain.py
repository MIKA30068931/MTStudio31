# Le Bain de Sang : près de la vasque, E ; le Comte s'y plonge, la caméra change de plan, il en sort rajeuni.
# python3 BP_Bain.py > BP_Bain.dsl — la caméra, les sons, le geste et les repères sont posés par outils/unreal/bain_poser.py.
from commun import E, nommer_cibles

JEU, CIEL = '/Game/Glencairn/Jeu/BP_Jeu', '/Game/Glencairn/Jeu/BP_Ciel'
NB_GOUTTES, NB_ONDES, NB_VAPEUR = 12, 5, 16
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
J = '(%pos $Joueur)'
MOUV = '(`Character.CharacterMovement` $Joueur)'
CORPS = '(`Character.Mesh` $Joueur)'
LIBRE = f'(and (not {lire("EnDefi")}) (not {lire("Presentation")}) (not {lire("Chauve")}) (not (`{CIEL}.Dort` $Ciel)))'
def reel(i):
    return f'(`KismetMathLibrary.Conv_IntToDouble` {i})'
def frac(v):
    return f'(`KismetMathLibrary.Fraction` {v})'
def instance(comp, i, lieu, rot, taille):
    return (f'(`InstancedStaticMeshComponent.UpdateInstanceTransform` {i} (`KismetMathLibrary.MakeTransform` {lieu} {rot} {taille}) '
            f'true true true :`self` ${comp})')
def cache(comp, i):
    return instance(comp, i, '(%vec 0.0 0.0 -9000.0)', '(%rot :`Yaw` 0.0)', '(0.0 0.0 0.0)')
def eteindre():
    return (f'(for a (range {NB_GOUTTES})\n  {cache("Gouttes", "a")})\n(for b (range {NB_ONDES})\n  {cache("Ondes", "b")})\n'
            f'(for c (range {NB_VAPEUR})\n  {cache("Vapeur", "c")})\n(`SceneComponent.SetVisibility` false false :`self` $Lueur)')

ev('Commencer', f'''{mettre("Joue", "true")}
{mettre("Proche", "true")}
{mettre("T", "0.0")}
{mettre("Plan", "0")}
{mettre("Etape", "0")}
{mettre("AvantPos", J)}
{mettre("AvantRot", "(`Actor.K2_GetActorRotation` $Joueur)")}
{mettre("AvantCtrl", "(`Controller.GetControlRotation` :`self` $PC)")}
{mettre("AvantSang", lire("Sang"))}
{poser("Presentation", "true")}
{poser("Voile", "0.0")}
{poser("CarteNom", '"Le Bain de Sang"')}
{poser("CarteSous", '"La jeunesse a un prix"')}
{poser("CarteTexte", '"Le Comte s’y plonge jusqu’aux épaules."')}
{poser("CarteAide", '"E ou clic : sortir du bain"')}
(`Actor.DisableInput` :`PlayerController` $PC :`self` $Joueur)
(`MovementComponent.StopMovementImmediately` :`self` {MOUV})
(`CharacterMovementComponent.DisableMovement` :`self` {MOUV})
(`Actor.SetActorEnableCollision` $Joueur false)
(bind creux (- (.z {J}) (.z (`SceneComponent.K2_GetComponentLocation` :`self` {CORPS}))))
(%goto $Joueur (%vec (.x $Siege) (.y $Siege) (+ (.z $Siege) creux)) false true)
(%tourner $Joueur (%rot :`Yaw` 0.0) true)
(`SkeletalMeshComponent.PlayAnimation` {CORPS} $Geste false)
{mettre("Son", "(`GameplayStatics.SpawnSound2D` :`Sound` $Clapotis :`VolumeMultiplier` 0.7)")}
(`SceneComponent.SetVisibility` true false :`self` $Lueur)
(`self.Cadrer`)
(`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $Camera)''')

ev('Cadrer', '''(for n (range 5)
  (if (>= $T $Instants[n])
    (set `self.Plan` n)))
(bind debut $Instants[$Plan])
(bind fin (select `bool` (< $Plan 4) :`false` $Duree :`true` $Instants[(`KismetMathLibrary.Min` 4 (+ $Plan 1))]))
(bind k (%clamp (/ (- $T debut) (- fin debut)) 0.0 1.0))
(bind cam (`KismetMathLibrary.VLerp` $Places[$Plan] $PlacesFin[$Plan] k))
(`Actor.K2_SetActorLocationAndRotation` $Camera cam (`KismetMathLibrary.FindLookAtRotation` cam $Vises[$Plan]) false true)''')

# gouttes qui tombent des mains puis des cheveux, ronds dans le sang, vapeur et lueur rouge
ev('Effets', f'''(bind nappe (.z $Centre))
(bind main (`SceneComponent.GetSocketLocation` "RightHand" :`self` {CORPS}))
(bind tete (`SceneComponent.GetSocketLocation` "Head" :`self` {CORPS}))
(bind coule (and (> $T 4.6) (< $T 9.4)))
(bind ruisselle (and (> $T 12.0) (< $T 15.0)))
(for i (range {NB_GOUTTES})
  (bind r {reel("i")})
  (bind f {frac(f"(+ (* $T 1.7) (* r {1.0 / NB_GOUTTES}))")})
  (bind source (select `bool` ruisselle :`false` main :`true` tete))
  (bind lieu (+ source (%vec (* (%sin (* r 137.0)) 7.0) (* (%cos (* r 137.0)) 7.0) (- 0.0 (* (* f f) 70.0)))))
  (if (and (or coule ruisselle) (> (.z lieu) nappe))
    {instance("Gouttes", "i", "lieu", "(%rot :`Yaw` 0.0)", "(0.012 0.012 0.022)")}
    (else
      {cache("Gouttes", "i")})))
(bind vif (or (< $T 2.0) (and (> $T 9.8) (< $T 13.5))))
(for j (range {NB_ONDES})
  (bind g {frac(f"(+ (* $T (select `bool` vif :`false` 0.3 :`true` 0.8)) (* {reel('j')} {1.0 / NB_ONDES}))")})
  (bind large (+ 0.35 (* g 1.0)))
  (bind coeur (+ (.x $Siege) 5.0))
  {instance("Ondes", "j", "(%vec coeur (.y $Siege) (+ nappe 0.4))", "(%rot :`Roll` 90.0)", "(%vec large (* (- 1.0 g) 0.022) (* large 0.85))")})
(for v (range {NB_VAPEUR})
  (bind s {reel("v")})
  (bind h {frac(f"(+ (* $T 0.14) (* s {1.0 / NB_VAPEUR}))")})
  (bind ou (%vec (+ (.x $Centre) (* (%sin (* s 97.0)) 150.0)) (+ (.y $Centre) (* (%cos (* s 61.0)) 90.0)) (+ nappe (* h 130.0))))
  (bind gros (* (%sin (* h 180.0)) (+ 0.25 (* h 0.45))))
  {instance("Vapeur", "v", "ou", "(%rot :`Yaw` 0.0)", "(%vec gros gros (* gros 0.7))")})
(`LightComponent.SetIntensity` (+ 5.0 (+ (* (%sin (* $T 100.0)) 0.8) (select `bool` (and (> $T 12.4) (< $T 14.0)) :`false` 0.0 :`true` 8.0))) :`self` $Lueur)''')

ev('Finir', f'''(if $Joue
  {mettre("Joue", "false")}
  (if (`KismetSystemLibrary.IsValid` $Son)
    (`AudioComponent.FadeOut` $Son 1.0 0.0))
  {eteindre()}
  (`SkeletalMeshComponent.SetAnimationMode` {CORPS} "AnimationBlueprint")
  (`Actor.SetActorEnableCollision` $Joueur true)
  (%goto $Joueur $AvantPos false true)
  (%tourner $Joueur $AvantRot true)
  (`CharacterMovementComponent.SetMovementMode` {MOUV} "MOVE_Walking")
  (`Controller.SetControlRotation` $AvantCtrl :`self` $PC)
  (`Actor.EnableInput` :`PlayerController` $PC :`self` $Joueur)
  (`PlayerController.SetViewTargetWithBlend` :`self` $PC :`NewViewTarget` $Joueur)
  {poser("CarteNom", '""')}
  {poser("CarteSous", '""')}
  {poser("CarteTexte", '""')}
  {poser("Presentation", "false")}
  (if (> $T 2.0)
    {poser("Sang", "(%min 100.0 (+ $AvantSang 60.0))")}
    {mettre("Attente", "45.0")}
    {dire('"Le bain vous rend votre jeunesse (+60)."', 3.5)}
    (else
      {poser("Sang", "$AvantSang")})))''')

ev('Suivre', f'''{mettre("T", "(+ $T dt)")}
(`self.Cadrer`)
(`self.Effets`)
(if (and (< $Etape (%len $Quand)) (>= $T $Quand[(`KismetMathLibrary.Min` $Etape (- (%len $Quand) 1))]))
  (`GameplayStatics.PlaySound2D` :`Sound` $Bruits[(`KismetMathLibrary.Min` $Etape (- (%len $Quand) 1))])
  {mettre("Etape", "(+ $Etape 1)")})
(if (> $T 5.0)
  {poser("CarteNom", '""')}
  {poser("CarteSous", '""')}
  {poser("CarteTexte", '""')})
(if (> $T $Duree)
  (`self.Finir`))''', '(dt :type Float)')

ev('Guetter', f'''{mettre("Attente", "(- $Attente dt)")}
(bind p {J})
(bind pres (and (< (%d2 p $Centre) 370.0) (< (%abs (- (.z p) (+ (.z $Siege) 96.0))) 120.0) {LIBRE}))
(if (and pres (not $Proche))
  {dire('"E : prendre le bain de sang"', 3.5)})
{mettre("Proche", "pres")}''', '(dt :type Float)')

ev('Appui', f'''(if $Joue
  (if (> $T 0.8)
    (`self.Finir`))
  (else
    (if (and $Proche {LIBRE})
      (if (> $Attente 0.0)
        {dire('"Laissez la vasque se remplir…"', 2.0)}
        (else
          (`self.Commencer`))))))''')

ev('Quitter', '''(if (and $Joue (> $T 0.8))
  (`self.Finir`))''')

depart = ''.join(f'\n  (for {v} (range {n})\n    (`InstancedStaticMeshComponent.AddInstance` (`KismetMathLibrary.MakeTransform` (%vec 0.0 0.0 -9000.0) '
                 f'(%rot :`Yaw` 0.0) (0.0 0.0 0.0)) false :`self` ${c}))'
                 for v, c, n in (('a', 'Gouttes', NB_GOUTTES), ('b', 'Ondes', NB_ONDES), ('c', 'Vapeur', NB_VAPEUR)))
entrees.append(E(f'''(event `self.ReceiveBeginPlay`{depart}
  (`SceneComponent.SetVisibility` false false :`self` $Lueur)
  {mettre("Joueur", "(cast `Character` (`GameplayStatics.GetPlayerCharacter` 0))")}
  {mettre("PC", "(`GameplayStatics.GetPlayerController` 0)")}
  {mettre("Maitre", f'(cast `{JEU}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{JEU}.BP_Jeu_C"))')}
  {mettre("Ciel", f'(cast `{CIEL}` (`GameplayStatics.GetActorOfClass` :`ActorClass` "{CIEL}.BP_Ciel_C"))')}
  {mettre("Joue", "false")}
  {mettre("Proche", "false")}
  {mettre("Attente", "0.0")})'''))
entrees.append(E('''(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (and (`KismetSystemLibrary.IsValid` $Joueur) (`KismetSystemLibrary.IsValid` $Maitre) (`KismetSystemLibrary.IsValid` $Ciel))
    (if $Joue
      (`self.Suivre` DeltaSeconds)
      (else
        (`self.Guetter` DeltaSeconds)))))'''))
entrees.append('(event `Key|E` :consume false (:`Pressed` (`self.Appui`)))')
for touche in ('LeftMouseButton', 'Enter'):
    entrees.append(f'(event `Key|{touche}` :consume false (:`Pressed` (`self.Quitter`)))')

print(nommer_cibles('\n\n'.join([E(g) for g in graphes] + entrees)))
